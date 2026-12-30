"""Resumable Garmin historical ingestion."""

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from io import BytesIO
from time import sleep
from zipfile import BadZipFile, ZipFile

from garmin_personal_api import (
    GarminPersonalApiClient,
    PersonalApiAuthenticator,
)
from psycopg.types.json import Jsonb
from requests.exceptions import ConnectionError, Timeout

from garmin_pulse.core.config import Settings
from garmin_pulse.db.connection import get_connection

REFERENCE_DATASETS = {
    "activity_types": "get_activity_types",
    "profile_settings": "get_user_profile_settings",
    "heart_rate_zones": "get_heart_rate_zones",
}

ACTIVITY_DATASETS = {
    "activity_details": "get_activity",
    "activity_workouts": "get_activity_workouts",
    "activity_files": "download_activity",
}

DAILY_DATASETS = {
    "heart_rate": "get_daily_heart_rate",
    "sleep": "get_daily_sleep",
    "hrv": "get_daily_hrv",
    "spo2": "get_daily_spo2",
    "fitness_age": "get_fitness_age",
    "food_logs": "get_daily_food_logs",
    "menstrual_cycle_summary": "get_menstrual_cycle_summary",
    "menstrual_cycle_day_view": "get_menstrual_cycle_day_view",
}

RANGE_DATASETS = {
    "daily_summaries": "get_daily_summaries",
    "steps": "get_daily_steps",
    "stress": "get_daily_stress",
    "body_battery": "get_daily_body_battery",
    "sleep_summaries": "get_daily_sleep_summaries",
    "hrv_summaries": "get_daily_hrv_summaries",
    "hydration": "get_daily_hydration",
    "vo2_max": "get_daily_vo2_max",
    "weight_measurements": "get_weight_measurements",
    "weight_goals": "get_effective_weight_goals",
    "wellness_activities": "get_wellness_activity_summaries",
}


@dataclass(frozen=True, slots=True)
class Request:
    dataset: str
    key: str
    method: str
    args: tuple
    activity_id: int | None = None
    period_start: date | None = None
    period_end: date | None = None


class StopIngestion(Exception):
    """A condition requiring ingestion to stop."""


class HistoricalIngestion:
    """Retrieve supported Garmin datasets with checkpoints."""

    def __init__(
        self,
        settings: Settings,
        delay: float = 1.0,
    ):
        self.settings = settings
        self.delay = delay
        self.stats = Counter()
        self.dataset_stats = {}
        self.completed = set()
        self.refresh = False

    def load_inventory(self, conn):
        rows = conn.execute("""
            SELECT garmin_activity_id
            FROM raw.activity_summaries
            ORDER BY garmin_activity_id
        """).fetchall()

        activity_ids = [row["garmin_activity_id"] for row in rows]

        rows = conn.execute("""
            SELECT dataset, request_key
            FROM raw.ingestion_checkpoints
            WHERE status IN ('success', 'empty')
        """).fetchall()

        self.completed = {(row["dataset"], row["request_key"]) for row in rows}

        return activity_ids

    @staticmethod
    def build_plan(
        activity_ids,
        start_date,
        end_date,
    ):
        plan = {}

        for dataset, method in REFERENCE_DATASETS.items():
            plan[dataset] = [
                Request(
                    dataset=dataset,
                    key="current",
                    method=method,
                    args=(),
                )
            ]

        for dataset, method in RANGE_DATASETS.items():
            requests = []
            current = start_date

            while current <= end_date:
                last = min(
                    current + timedelta(days=6),
                    end_date,
                )

                requests.append(
                    Request(
                        dataset=dataset,
                        key=f"{current}_{last}",
                        method=method,
                        args=(current, last),
                        period_start=current,
                        period_end=last,
                    )
                )

                current = last + timedelta(days=1)

            plan[dataset] = requests

        for dataset, method in ACTIVITY_DATASETS.items():
            plan[dataset] = [
                Request(
                    dataset=dataset,
                    key=str(activity_id),
                    method=method,
                    args=(activity_id,),
                    activity_id=activity_id,
                )
                for activity_id in activity_ids
            ]

        for dataset, method in DAILY_DATASETS.items():
            requests = []
            current = start_date

            while current <= end_date:
                args = (current,)

                if dataset == "menstrual_cycle_day_view":
                    args = (current, date.today())

                requests.append(
                    Request(
                        dataset=dataset,
                        key=current.isoformat(),
                        method=method,
                        args=args,
                        period_start=current,
                        period_end=current,
                    )
                )

                current += timedelta(days=1)

            plan[dataset] = requests

        return plan

    @staticmethod
    def checkpoint(
        conn,
        request,
        status,
        http_status=None,
        error_type=None,
        attempts=1,
    ):
        conn.execute(
            """
            INSERT INTO raw.ingestion_checkpoints AS existing (
                dataset,
                request_key,
                status,
                attempt_count,
                http_status,
                error_type,
                completed_at
            )
            VALUES (
                %s, %s, %s, %s, %s, %s,
                CASE WHEN %s THEN CURRENT_TIMESTAMP END
            )
            ON CONFLICT (dataset, request_key)
            DO UPDATE SET
                status = EXCLUDED.status,
                attempt_count =
                    existing.attempt_count
                    + EXCLUDED.attempt_count,
                http_status = EXCLUDED.http_status,
                error_type = EXCLUDED.error_type,
                last_attempted_at = CURRENT_TIMESTAMP,
                completed_at = EXCLUDED.completed_at
            """,
            (
                request.dataset,
                request.key,
                status,
                attempts,
                http_status,
                error_type,
                status in ("success", "empty", "unavailable"),
            ),
        )

    @staticmethod
    def store_json(conn, request, payload):
        conn.execute(
            """
            INSERT INTO raw.garmin_responses AS existing (
                dataset,
                request_key,
                garmin_activity_id,
                period_start,
                period_end,
                source_payload
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (dataset, request_key)
            DO UPDATE SET
                source_payload = EXCLUDED.source_payload,
                garmin_activity_id =
                    EXCLUDED.garmin_activity_id,
                period_start = EXCLUDED.period_start,
                period_end = EXCLUDED.period_end,
                last_updated_at = CURRENT_TIMESTAMP
            WHERE existing.source_payload
                IS DISTINCT FROM EXCLUDED.source_payload
                OR existing.period_start IS NOT NULL
            """,
            (
                request.dataset,
                request.key,
                request.activity_id,
                request.period_start,
                request.period_end,
                Jsonb(payload),
            ),
        )

    @staticmethod
    def store_archive(conn, request, payload):
        conn.execute(
            """
            INSERT INTO raw.activity_files AS existing (
                garmin_activity_id,
                file_format,
                file_content,
                file_size_bytes
            )
            VALUES (%s, 'zip', %s, %s)
            ON CONFLICT (garmin_activity_id)
            DO UPDATE SET
                file_content = EXCLUDED.file_content,
                file_size_bytes = EXCLUDED.file_size_bytes,
                last_updated_at = CURRENT_TIMESTAMP
            WHERE existing.file_content
                IS DISTINCT FROM EXCLUDED.file_content
            """,
            (
                request.activity_id,
                payload,
                len(payload),
            ),
        )

    @staticmethod
    def validate_archive(payload):
        if not isinstance(payload, bytes) or not payload:
            raise ValueError("Invalid binary response.")

        with ZipFile(BytesIO(payload)) as archive:
            if not any(not entry.is_dir() for entry in archive.infolist()):
                raise BadZipFile("Empty archive.")

    def retrieve(self, client, request):
        method = getattr(client, request.method)

        max_attempts = 4

        for attempt in range(1, max_attempts + 1):
            sleep(self.delay)

            try:
                payload = method(*request.args)

                if request.dataset == "activity_files":
                    self.validate_archive(payload)

                return payload, None, None, attempt

            except Exception as exc:
                status = getattr(exc, "status_code", None)

                if not isinstance(status, int):
                    status = None

                retryable = status in (408, 429, 500, 502, 503, 504) or isinstance(
                    exc, (ConnectionError, Timeout)
                )

                if retryable and attempt < max_attempts:
                    if status == 429:
                        wait = 60 * (2 ** (attempt - 1))
                    else:
                        wait = 5 * (2 ** (attempt - 1))

                    print(
                        f"  Retry {attempt}/{max_attempts - 1}"
                        f" | {type(exc).__name__}"
                        f" | HTTP={status}"
                        f" | Waiting {wait}s",
                        flush=True,
                    )

                    sleep(wait)
                    continue

                return (
                    None,
                    status,
                    type(exc).__name__,
                    attempt,
                )

        raise StopIngestion("Retry limit reached.")

    def process_request(self, conn, client, request):
        if (request.dataset, request.key) in self.completed:
            return "skipped", None, None

        payload, http_status, error, attempts = self.retrieve(
            client,
            request,
        )

        if error is not None:
            status = "unavailable" if http_status in (403, 404, 410) else "failed"

            with conn.transaction():
                self.checkpoint(
                    conn,
                    request,
                    status,
                    http_status=http_status,
                    error_type=error,
                    attempts=attempts,
                )

            return status, http_status, error

        empty = payload is None or payload == [] or payload == {} or payload == ""

        status = "empty" if empty else "success"

        with conn.transaction():
            if request.dataset == "activity_files":
                self.store_archive(conn, request, payload)
            else:
                self.store_json(conn, request, payload)

            self.checkpoint(
                conn,
                request,
                status,
                attempts=attempts,
            )

        self.completed.add((request.dataset, request.key))

        return status, None, None

    def process_dataset(self, conn, client, dataset, requests):
        counts = Counter()
        self.dataset_stats[dataset] = counts

        print()
        print(
            f"===== {dataset.upper()} ({len(requests)} requests) =====",
            flush=True,
        )

        consecutive_failures = 0

        for position, request in enumerate(requests, 1):
            status, http_status, error = self.process_request(
                conn,
                client,
                request,
            )

            counts[status] += 1
            self.stats[status] += 1

            if status == "failed":
                consecutive_failures += 1
            else:
                consecutive_failures = 0

            if error and counts[status] <= 3:
                print(
                    f"  {status}: {error} | HTTP={http_status}",
                    flush=True,
                )

            if http_status in (401, 429):
                raise StopIngestion(f"Execution stopped after HTTP {http_status}.")

            if http_status == 403:
                remaining = len(requests) - position

                counts["deferred"] += remaining
                self.stats["deferred"] += remaining

                print(
                    "  Access denied for this dataset. Remaining requests deferred.",
                    flush=True,
                )
                break

            if consecutive_failures >= 3:
                if http_status in (500, 502, 503, 504):
                    raise StopIngestion("Repeated Garmin server failures.")

                if error in ("ConnectionError", "Timeout"):
                    raise StopIngestion("Repeated network failures.")

                remaining = len(requests) - position

                counts["deferred"] += remaining
                self.stats["deferred"] += remaining

                print(
                    "  Repeated failures. Remaining dataset requests deferred.",
                    flush=True,
                )
                break

            if position == 1 or position % 10 == 0 or position == len(requests):
                print(
                    f"  {position:4d}/{len(requests):4d}"
                    f" | Stored: {counts['success']}"
                    f" | Empty: {counts['empty']}"
                    f" | Skipped: {counts['skipped']}"
                    f" | Unavailable: {counts['unavailable']}"
                    f" | Failed: {counts['failed']}",
                    flush=True,
                )

    def run(
        self,
        start_date: date,
        end_date: date,
        selected: set[str] | None = None,
    ):
        if start_date > end_date:
            raise ValueError("Invalid date range.")

        if end_date > date.today():
            raise ValueError("Future end date.")

        with get_connection(self.settings.database) as conn:
            conn.autocommit = True

            lock = conn.execute("""
                SELECT pg_try_advisory_lock(
                    71429114
                ) AS acquired
            """).fetchone()

            if not lock["acquired"]:
                raise StopIngestion("Another comprehensive import is running.")

            activity_ids = self.load_inventory(conn)

            if self.refresh:
                self.completed.clear()

            if not activity_ids:
                print("No activities stored; wellness imports remain available.")

            plan = self.build_plan(
                activity_ids,
                start_date,
                end_date,
            )

            if selected:
                unknown = selected - set(plan)

                if unknown:
                    raise ValueError("Unknown dataset selection.")

                plan = {
                    name: requests
                    for name, requests in plan.items()
                    if name in selected
                }

            total = sum(len(requests) for requests in plan.values())

            completed = sum(
                (request.dataset, request.key) in self.completed
                for requests in plan.values()
                for request in requests
            )

            print("Database connection: PASS")
            print("Existing activities:", len(activity_ids))
            print("Historical start:", start_date)
            print("Historical end:", end_date)
            print("Datasets:", len(plan))
            print("Planned logical requests:", total)
            print("Previously completed:", completed)
            print("Pending requests:", total - completed)
            print("Request delay:", self.delay, "seconds")

            if total == completed:
                self.stats["skipped"] = completed
                print("All planned requests already completed.")
                return

            with PersonalApiAuthenticator() as authenticator:
                token = authenticator.obtain_token(self.settings.garmin.api_key)

            print("Garmin authentication: PASS", flush=True)

            with GarminPersonalApiClient(token.access_token) as client:
                for dataset, requests in plan.items():
                    self.process_dataset(
                        conn,
                        client,
                        dataset,
                        requests,
                    )

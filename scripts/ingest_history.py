"""Retrieve and persist available Garmin activity history."""

from time import monotonic, sleep

from garmin_pulse.core.config import get_settings
from garmin_pulse.db.activity_summaries import (
    count_activity_summaries,
    upsert_activity_summary,
)
from garmin_pulse.db.connection import get_connection
from garmin_pulse.garmin.client import GarminClient


PAGE_SIZE = 20
REQUEST_DELAY = 1.0
MAX_PAGES = 5000


def main() -> int:
    started = monotonic()

    settings = get_settings()
    client = GarminClient(settings.garmin)

    print("Configuration loaded: PASS")
    print("Garmin client initialized: PASS")

    with get_connection(settings.database) as connection:
        before = count_activity_summaries(connection)

    print("Database connection: PASS")
    print(f"Existing raw activities: {before}")
    print(f"Activities per request: {PAGE_SIZE}")
    print(f"Request delay: {REQUEST_DELAY} seconds")

    offset = 0
    batch = 0
    total_retrieved = 0
    total_written = 0
    total_unchanged = 0

    seen_ids: set[int] = set()

    print()
    print("===== HISTORICAL IMPORT STARTED =====")
    print()

    while True:
        if batch >= MAX_PAGES:
            raise RuntimeError(
                "Safety limit reached before history was exhausted."
            )

        activities = client.get_activities(
            start=offset,
            limit=PAGE_SIZE,
        )

        if not activities:
            print("Empty page received.")
            break

        if len(activities) > PAGE_SIZE:
            raise RuntimeError(
                "Garmin returned more activities than requested."
            )

        page_ids: set[int] = set()

        for activity in activities:
            activity_id = activity.get("activityId")

            if (
                type(activity_id) is not int
                or not 0 < activity_id < 2**63
            ):
                raise ValueError(
                    "Invalid activity identifier."
                )

            if activity_id in page_ids:
                raise RuntimeError(
                    "Duplicate activity within a page."
                )

            if activity_id in seen_ids:
                raise RuntimeError(
                    "Overlapping pagination detected."
                )

            page_ids.add(activity_id)

        written = 0
        unchanged = 0

        with get_connection(settings.database) as connection:
            for activity in activities:
                changed = upsert_activity_summary(
                    connection,
                    activity,
                )

                if changed:
                    written += 1
                else:
                    unchanged += 1

        # Only record progress after a successful commit.
        batch += 1
        seen_ids.update(page_ids)

        total_retrieved += len(activities)
        total_written += written
        total_unchanged += unchanged
        offset += len(activities)

        print(
            f"Batch {batch:04d} | "
            f"Retrieved: {len(activities):3d} | "
            f"Written: {written:3d} | "
            f"Unchanged: {unchanged:3d} | "
            f"Total: {total_retrieved:6d}",
            flush=True,
        )

        sleep(REQUEST_DELAY)

    print()
    print("===== DATABASE VERIFICATION =====")

    with get_connection(settings.database) as connection:
        after = count_activity_summaries(connection)

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    COUNT(*) AS total_records,

                    COUNT(
                        DISTINCT garmin_activity_id
                    ) AS unique_records,

                    COUNT(*) FILTER (
                        WHERE jsonb_typeof(source_payload)
                            = 'object'
                    ) AS valid_payloads,

                    COUNT(*) FILTER (
                        WHERE (
                            source_payload ->> 'activityId'
                        )::BIGINT = garmin_activity_id
                    ) AS matching_ids,

                    COUNT(*) FILTER (
                        WHERE first_ingested_at IS NOT NULL
                        AND last_updated_at IS NOT NULL
                    ) AS valid_timestamps

                FROM raw.activity_summaries
            """)

            verification = cursor.fetchone()

            cursor.execute(
                """
                SELECT COUNT(*) AS matched
                FROM raw.activity_summaries
                WHERE garmin_activity_id = ANY(%s::bigint[])
                """,
                (list(seen_ids),),
            )

            matched = cursor.fetchone()["matched"]

    if not (
        verification["total_records"]
        == verification["unique_records"]
        == verification["valid_payloads"]
        == verification["matching_ids"]
        == verification["valid_timestamps"]
        == after
    ):
        raise RuntimeError(
            "Database integrity verification failed."
        )

    if matched != len(seen_ids):
        raise RuntimeError(
            "Not all retrieved activities were persisted."
        )

    elapsed = monotonic() - started

    print("Unique database identifiers: PASS")
    print("JSON payload integrity: PASS")
    print("Activity ID integrity: PASS")
    print("Ingestion timestamps: PASS")
    print("All retrieved activities persisted: PASS")

    print()
    print("==================================================")
    print(" HISTORICAL INGESTION SUMMARY")
    print("==================================================")

    print(f"Batches committed:          {batch}")
    print(f"Activities retrieved:       {total_retrieved}")
    print(f"Unique activities retrieved:{len(seen_ids):7d}")
    print(f"Inserted or updated:        {total_written}")
    print(f"Unchanged activities:       {total_unchanged}")
    print()
    print(f"Database records before:    {before}")
    print(f"Database records after:     {after}")
    print(f"Net new records:            {after - before}")
    print()
    print(f"Elapsed seconds:            {elapsed:.1f}")
    print(f"Elapsed minutes:            {elapsed / 60:.2f}")
    print()

    if total_retrieved == 0:
        print("STATUS: REVIEW REQUIRED - NO ACTIVITIES RETURNED")
        return 1

    print("STATUS: SUCCESS")
    print("Garmin returned an empty final page.")
    print("All retrieved activity summaries were verified.")
    print("==================================================")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())

    except KeyboardInterrupt:
        print()
        print("Historical ingestion interrupted.")
        print("Previously committed batches are retained.")
        raise SystemExit(130)

    except Exception as exc:
        print()
        print("===== HISTORICAL INGESTION STOPPED =====")
        print("Error type:", type(exc).__name__)

        if isinstance(exc, RuntimeError) and type(exc) is RuntimeError:
            print("Reason:", str(exc))

        status = getattr(exc, "status_code", None)

        if status is not None:
            print("HTTP status:", status)

        sqlstate = getattr(exc, "sqlstate", None)

        if sqlstate:
            print("Database error code:", sqlstate)

        print("Previously committed batches are retained.")
        print("Review the error before retrying.")

        raise SystemExit(1)

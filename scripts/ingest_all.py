"""Run resumable historical Garmin ingestion."""

import argparse
from datetime import date
from time import monotonic

from garmin_pulse.core.config import get_settings
from garmin_pulse.db.connection import get_connection
from garmin_pulse.ingestion.historical import (
    HistoricalIngestion,
    StopIngestion,
)


def database_report(settings):
    print()
    print("===== DATABASE INVENTORY =====")

    with get_connection(settings.database) as conn:
        conn.execute("SET TRANSACTION READ ONLY")

        inventory = conn.execute("""
            SELECT
                (SELECT COUNT(*)
                 FROM raw.activity_summaries)
                    AS activities,

                (SELECT COUNT(*)
                 FROM raw.garmin_responses)
                    AS responses,

                (SELECT COUNT(*)
                 FROM raw.activity_files)
                    AS files,

                (SELECT COUNT(*)
                 FROM raw.ingestion_checkpoints)
                    AS checkpoints,

                pg_size_pretty(
                    pg_database_size(current_database())
                ) AS database_size,

                pg_size_pretty(
                    (
                        SELECT COALESCE(
                            SUM(file_size_bytes), 0
                        )::bigint
                        FROM raw.activity_files
                    )
                ) AS archive_size
        """).fetchone()

        print("Activity summaries:", inventory["activities"])
        print("JSON responses:", inventory["responses"])
        print("Activity files:", inventory["files"])
        print("Checkpoints:", inventory["checkpoints"])
        print("Activity archive size:", inventory["archive_size"])
        print("Database size:", inventory["database_size"])

        print()
        print("===== PERSISTENT DATASET STATUS =====")

        rows = conn.execute("""
            SELECT
                dataset,
                COUNT(*) FILTER (
                    WHERE status = 'success'
                ) AS stored,
                COUNT(*) FILTER (
                    WHERE status = 'empty'
                ) AS empty,
                COUNT(*) FILTER (
                    WHERE status = 'unavailable'
                ) AS unavailable,
                COUNT(*) FILTER (
                    WHERE status = 'failed'
                ) AS failed
            FROM raw.ingestion_checkpoints
            GROUP BY dataset
            ORDER BY dataset
        """).fetchall()

        print(f"{'Dataset':<30}{'Stored':>8}{'Empty':>8}{'Unavail':>9}{'Failed':>8}")

        for row in rows:
            print(
                f"{row['dataset']:<30}"
                f"{row['stored']:>8}"
                f"{row['empty']:>8}"
                f"{row['unavailable']:>9}"
                f"{row['failed']:>8}"
            )

        missing = conn.execute("""
            SELECT COUNT(*) AS total
            FROM raw.ingestion_checkpoints c

            LEFT JOIN raw.garmin_responses r
                ON c.dataset = r.dataset
                AND c.request_key = r.request_key

            LEFT JOIN raw.activity_files f
                ON c.dataset = 'activity_files'
                AND c.request_key =
                    f.garmin_activity_id::text

            WHERE c.status IN ('success', 'empty')
            AND (
                (
                    c.dataset = 'activity_files'
                    AND f.garmin_activity_id IS NULL
                )
                OR (
                    c.dataset <> 'activity_files'
                    AND r.request_key IS NULL
                )
            )
        """).fetchone()["total"]

        print()
        print("Completed checkpoints missing payloads:", missing)

        if missing:
            raise RuntimeError("Checkpoint storage verification failed.")

        print("Checkpoint storage integrity: PASS")


def main():
    parser = argparse.ArgumentParser(
        description="Comprehensive Garmin historical ingestion."
    )

    parser.add_argument(
        "--start",
        type=date.fromisoformat,
        default=None,
    )

    parser.add_argument(
        "--end",
        type=date.fromisoformat,
        default=date.today(),
    )

    parser.add_argument(
        "--dataset",
        action="append",
        help="Restrict execution to a named dataset.",
    )

    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Report database inventory without Garmin requests.",
    )

    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Refresh previously completed requests.",
    )

    args = parser.parse_args()

    if args.start is None and not args.report_only:
        parser.error("--start is required")
    settings = get_settings()

    if args.report_only:
        database_report(settings)
        return 0

    service = HistoricalIngestion(settings)
    service.refresh = args.refresh
    started = monotonic()
    interrupted = False
    stopped = False

    print("==================================================")
    print(" GARMIN PULSE - COMPREHENSIVE INGESTION")
    print("==================================================")
    print()

    try:
        service.run(
            start_date=args.start,
            end_date=args.end,
            selected=set(args.dataset) if args.dataset else None,
        )

    except KeyboardInterrupt:
        interrupted = True
        print()
        print("Ingestion interrupted by user.")

    except StopIngestion as exc:
        stopped = True
        print()
        print("Ingestion stopped:", str(exc))

    except Exception as exc:
        stopped = True
        print()
        print("Unexpected error:", type(exc).__name__)

        sqlstate = getattr(exc, "sqlstate", None)

        if sqlstate:
            print("Database error code:", sqlstate)

        status = getattr(exc, "status_code", None)

        if isinstance(status, int):
            print("HTTP status code:", status)

    elapsed = monotonic() - started

    print()
    print("===== CURRENT EXECUTION SUMMARY =====")

    for status in (
        "success",
        "empty",
        "skipped",
        "unavailable",
        "failed",
        "deferred",
    ):
        print(f"{status:<20} {service.stats[status]:>8}")

    print(f"Elapsed minutes: {elapsed / 60:.2f}")
    print("Previously committed requests are retained.")

    database_report(settings)

    if interrupted:
        return 130

    if stopped:
        print("STATUS: STOPPED - RESUMABLE")
        return 1

    if (
        service.stats["failed"]
        or service.stats["deferred"]
        or service.stats["unavailable"]
    ):
        print("STATUS: FINISHED WITH GAPS - REVIEW REQUIRED")
        return 2

    print("STATUS: PLANNED REQUESTS COMPLETED")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print("Execution error:", type(exc).__name__)
        print("Previously committed requests are retained.")
        raise SystemExit(1) from exc

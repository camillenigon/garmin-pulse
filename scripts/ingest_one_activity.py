"""Ingest and verify one Garmin activity summary."""

from garmin_pulse.core.config import get_settings
from garmin_pulse.db.activity_summaries import (
    count_activity_summaries,
)
from garmin_pulse.db.connection import get_connection
from garmin_pulse.ingestion.service import IngestionService


def main() -> int:
    settings = get_settings()

    print("Configuration loaded: PASS")

    with get_connection(settings.database) as connection:
        before = count_activity_summaries(connection)

    print(f"Raw records before ingestion: {before}")

    service = IngestionService(settings)

    print("Requesting Garmin activity...")

    result = service.ingest_one_activity()

    print(f"Activities retrieved: {result.retrieved}")
    print(f"Activities inserted or updated: {result.written}")
    print(f"Activities unchanged: {result.unchanged}")

    if result.activity_id is None:
        print("No Garmin activities available.")
        return 1

    print("Database transaction committed: PASS")

    with get_connection(settings.database) as connection:
        after = count_activity_summaries(connection)

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    jsonb_typeof(source_payload) AS payload_type,
                    (
                        source_payload ->> 'activityId'
                    )::BIGINT = garmin_activity_id AS id_matches,
                    first_ingested_at IS NOT NULL AS has_first,
                    last_updated_at IS NOT NULL AS has_updated
                FROM raw.activity_summaries
                WHERE garmin_activity_id = %s
                """,
                (result.activity_id,),
            )

            record = cursor.fetchone()

    if record is None:
        raise RuntimeError("Activity verification failed.")

    if not (
        record["payload_type"] == "object"
        and record["id_matches"]
        and record["has_first"]
        and record["has_updated"]
    ):
        raise RuntimeError("Stored activity integrity failed.")

    print()
    print("===== DATABASE VERIFICATION =====")
    print(f"Raw records after ingestion: {after}")
    print(f"Net new records: {after - before}")
    print("Activity persisted: PASS")
    print("JSON payload type: PASS")
    print("Activity ID integrity: PASS")
    print("Ingestion timestamps: PASS")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Ingestion failed: {type(exc).__name__}")

        sqlstate = getattr(exc, "sqlstate", None)

        if sqlstate:
            print(f"Database error code: {sqlstate}")

        raise SystemExit(1)

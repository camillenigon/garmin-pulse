"""Persistence of raw Garmin activity summaries."""

from typing import Any

import psycopg
from psycopg.types.json import Jsonb


def upsert_activity_summary(
    connection: psycopg.Connection,
    activity: dict[str, Any],
) -> bool:
    """Insert or update an activity when its payload changes."""

    activity_id = activity.get("activityId")

    if (
        type(activity_id) is not int
        or not 0 < activity_id < 2**63
    ):
        raise ValueError("Invalid Garmin activity ID.")

    query = """
        INSERT INTO raw.activity_summaries AS existing (
            garmin_activity_id,
            source_payload
        )
        VALUES (%s, %s)
        ON CONFLICT (garmin_activity_id)
        DO UPDATE SET
            source_payload = EXCLUDED.source_payload,
            last_updated_at = CURRENT_TIMESTAMP
        WHERE existing.source_payload
            IS DISTINCT FROM EXCLUDED.source_payload
        RETURNING garmin_activity_id
    """

    with connection.cursor() as cursor:
        cursor.execute(
            query,
            (activity_id, Jsonb(activity)),
        )

        return cursor.fetchone() is not None


def count_activity_summaries(
    connection: psycopg.Connection,
) -> int:
    """Return the number of stored activity summaries."""

    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM raw.activity_summaries
        """)

        return cursor.fetchone()["total"]

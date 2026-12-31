"""Read-only access to Garmin Pulse analytical views."""

from __future__ import annotations

import pandas as pd

from garmin_pulse.core.config import get_settings
from garmin_pulse.db.connection import get_connection


VIEWS = {
    "health": """
        SELECT
            calendar_date,
            steps,
            resting_hr,
            stress,
            battery_max,
            battery_min,
            battery_range,
            calories,
            sleep_hours,
            sleep_score,
            sleep_hr
        FROM analytics.daily_health
        ORDER BY calendar_date
    """,

    "activities": """
        SELECT
            activity_id,
            started_at,
            sport,
            distance_km,
            duration_min,
            average_hr,
            max_hr,
            calories,
            training_load
        FROM analytics.activities
        ORDER BY started_at DESC NULLS LAST
    """,

    "monthly": """
        SELECT *
        FROM analytics.monthly_health
        ORDER BY month DESC
    """,

    "inventory": """
        SELECT *
        FROM analytics.inventory
    """,

    "coverage": """
        SELECT *
        FROM analytics.coverage
        ORDER BY dataset
    """,

    "measurements": """
        SELECT *
        FROM analytics.measurement_coverage
    """,

    "ingestion": """
        SELECT
            dataset,
            request_key,
            status,
            attempt_count,
            last_attempted_at,
            completed_at
        FROM ops.ingestion_status
        ORDER BY last_attempted_at DESC NULLS LAST
        LIMIT 2000
    """,

    "latest": """
        SELECT
            MAX(completed_at) AS last_completed,
            MAX(completed_at) FILTER (
                WHERE status = 'success'
            ) AS last_success
        FROM ops.ingestion_status
    """,
}


def read_view(name: str) -> pd.DataFrame:
    if name not in VIEWS:
        raise ValueError("Unknown analytical view")

    settings = get_settings()

    with get_connection(settings.database) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        conn.execute("SET LOCAL statement_timeout = '60s'")

        cursor = conn.execute(VIEWS[name])
        columns = [column.name for column in cursor.description]

        rows = cursor.fetchall()

    frame = pd.DataFrame(rows, columns=columns)

    for column in (
        "calendar_date",
        "started_at",
        "month",
        "last_attempted_at",
        "completed_at",
        "last_completed",
        "last_success",
    ):
        if column in frame:
            frame[column] = pd.to_datetime(
                frame[column],
                errors="coerce",
            )

    return frame


def check_connection() -> bool:
    settings = get_settings()

    with get_connection(settings.database) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        row = conn.execute("SELECT 1 AS connected").fetchone()

    return row["connected"] == 1


def describe_error(exc: Exception) -> str:
    code = getattr(exc, "sqlstate", None)

    descriptions = {
        "42P01": "The requested database view does not exist.",
        "42501": "The database user lacks permission to read this view.",
        "28P01": "PostgreSQL authentication failed.",
        "3D000": "The configured PostgreSQL database does not exist.",
        "57014": "The database query exceeded the time limit.",
        "42703": "A requested database column does not exist.",
    }

    description = descriptions.get(
        code,
        "Check the database configuration and container status.",
    )

    return (
        f"{type(exc).__name__} · "
        f"SQLSTATE: {code or 'not supplied'} · "
        f"{description}"
    )

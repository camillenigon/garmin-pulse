"""PostgreSQL connection management for Garmin Pulse."""

from contextlib import contextmanager
from collections.abc import Iterator

import psycopg
from psycopg.rows import dict_row

from garmin_pulse.core.config import DatabaseSettings


@contextmanager
def get_connection(
    settings: DatabaseSettings,
) -> Iterator[psycopg.Connection]:
    """Open a transactional PostgreSQL connection."""

    with psycopg.connect(
        host=settings.host,
        port=settings.port,
        dbname=settings.database,
        user=settings.username,
        password=settings.password,
        connect_timeout=10,
        application_name="garmin_pulse",
        row_factory=dict_row,
    ) as connection:
        yield connection

"""Garmin activity ingestion orchestration."""

from dataclasses import dataclass

from garmin_pulse.core.config import Settings
from garmin_pulse.db.activity_summaries import (
    upsert_activity_summary,
)
from garmin_pulse.db.connection import get_connection
from garmin_pulse.garmin.client import GarminClient


@dataclass(frozen=True, slots=True)
class IngestionResult:
    retrieved: int
    written: int
    unchanged: int
    activity_id: int | None = None


class IngestionService:
    """Coordinate Garmin retrieval and database persistence."""

    def __init__(self, settings: Settings):
        self._settings = settings
        self._client = GarminClient(settings.garmin)

    def ingest_one_activity(self) -> IngestionResult:
        """Retrieve and persist one Garmin activity."""

        activity = self._client.get_first_activity()

        if activity is None:
            return IngestionResult(
                retrieved=0,
                written=0,
                unchanged=0,
            )

        with get_connection(
            self._settings.database
        ) as connection:

            written = upsert_activity_summary(
                connection,
                activity,
            )

        return IngestionResult(
            retrieved=1,
            written=int(written),
            unchanged=int(not written),
            activity_id=activity["activityId"],
        )

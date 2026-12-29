"""Garmin Connect Personal API integration."""

from typing import Any

from garmin_personal_api import (
    GarminPersonalApiClient,
    PersonalApiAuthenticator,
)

from garmin_pulse.core.config import GarminSettings


class GarminClient:
    """Retrieve Garmin activity data."""

    def __init__(self, settings: GarminSettings):
        self._settings = settings

    def get_activities(
        self,
        start: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Retrieve a page of Garmin activity summaries."""

        if start < 0:
            raise ValueError("Start must be non-negative.")

        if limit < 1:
            raise ValueError("Limit must be positive.")

        with PersonalApiAuthenticator() as authenticator:
            token = authenticator.obtain_token(
                self._settings.api_key
            )

        with GarminPersonalApiClient(
            token.access_token
        ) as client:
            activities = client.search_activities(
                start=start,
                limit=limit,
            )

        if not isinstance(activities, list):
            raise ValueError(
                "Unexpected Garmin activity response."
            )

        if not all(isinstance(item, dict) for item in activities):
            raise ValueError(
                "Invalid Garmin activity record."
            )

        return activities

    def get_first_activity(self) -> dict[str, Any] | None:
        """Retrieve the first available activity."""

        activities = self.get_activities(start=0, limit=1)

        return activities[0] if activities else None

"""Centralized configuration for Garmin Pulse."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values


PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"


class ConfigurationError(ValueError):
    """Raised when application configuration is invalid."""


@dataclass(frozen=True, slots=True)
class DatabaseSettings:
    host: str
    port: int
    database: str
    username: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class GarminSettings:
    api_key: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class Settings:
    environment: str
    log_level: str
    database: DatabaseSettings
    garmin: GarminSettings


def get_settings(env_file: Path = ENV_FILE) -> Settings:
    """Load and validate application configuration."""

    config = {
        **dotenv_values(env_file, interpolate=False),
        **os.environ,
    }

    def required(name: str) -> str:
        value = config.get(name)

        if value is None or not value.strip():
            raise ConfigurationError(
                f"Missing required configuration: {name}"
            )

        return value

    try:
        port = int(required("POSTGRES_PORT"))
    except ConfigurationError:
        raise
    except ValueError:
        raise ConfigurationError(
            "POSTGRES_PORT must be an integer."
        ) from None

    if not 1 <= port <= 65535:
        raise ConfigurationError(
            "POSTGRES_PORT must be between 1 and 65535."
        )

    log_level = required("LOG_LEVEL").strip().upper()

    if log_level not in {
        "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"
    }:
        raise ConfigurationError("Invalid LOG_LEVEL.")

    return Settings(
        environment=required("APP_ENV"),
        log_level=log_level,
        database=DatabaseSettings(
            host=required("POSTGRES_HOST"),
            port=port,
            database=required("POSTGRES_DB"),
            username=required("POSTGRES_APP_USER"),
            password=required("POSTGRES_APP_PASSWORD"),
        ),
        garmin=GarminSettings(
            api_key=required("GARMIN_API_KEY"),
        ),
    )

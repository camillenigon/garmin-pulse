"""Private Garmin Pulse configuration."""

import json
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOCAL = ROOT / ".local"
STATE = LOCAL / "database.json"
KEY = LOCAL / "garmin.key"


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    port: int
    database: str
    username: str
    password: str = field(repr=False)


@dataclass(frozen=True)
class GarminSettings:
    api_key: str = field(repr=False)


@dataclass(frozen=True)
class Settings:
    database: DatabaseSettings
    garmin: GarminSettings


def load_state():
    if not STATE.is_file():
        raise RuntimeError("Run ./garmin db init first.")

    return json.loads(STATE.read_text(encoding="utf-8"))


def get_settings():
    state = load_state()

    key = KEY.read_text(encoding="utf-8").strip() if KEY.is_file() else ""

    return Settings(
        database=DatabaseSettings(
            host="127.0.0.1",
            port=state["port"],
            database="garmin_pulse",
            username="garmin_app",
            password=state["app_password"],
        ),
        garmin=GarminSettings(api_key=key),
    )

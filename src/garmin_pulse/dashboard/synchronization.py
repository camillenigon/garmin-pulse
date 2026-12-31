"""Run the existing Garmin CLI without duplicating ingestion logic."""

from __future__ import annotations

import fcntl
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]

STATE = (
    Path.home()
    / "Library"
    / "Application Support"
    / "GarminPulse"
    / "dashboard"
)

ALLOWED = {
    "daily_summaries",
    "sleep_summaries",
    "heart_rate",
    "hrv",
    "hrv_summaries",
    "stress",
    "body_battery",
    "steps",
    "spo2",
    "vo2_max",
    "weight_measurements",
    "hydration",
}


def run_cli(arguments: list[str], lock_fd: int) -> int:
    command = [
        sys.executable,
        "-c",
        (
            "import sys; "
            "from garmin_pulse.cli import main; "
            "sys.exit(main())"
        ),
        *arguments,
    ]

    env = os.environ.copy()

    env["PYTHONPATH"] = (
        str(ROOT / "src")
        + os.pathsep
        + env.get("PYTHONPATH", "")
    )

    result = subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        pass_fds=(lock_fd,),
        check=False,
    )

    return result.returncode


def synchronize(
    days: int,
    datasets: list[str],
    activities: bool,
    progress,
) -> list[str]:
    if not 1 <= days <= 365:
        raise ValueError("Invalid synchronization period.")

    if not datasets or not set(datasets).issubset(ALLOWED):
        raise ValueError("Select supported synchronization datasets.")

    STATE.mkdir(parents=True, exist_ok=True)

    results = []

    with (STATE / "streamlit-sync.lock").open("a") as lock:
        try:
            fcntl.flock(
                lock.fileno(),
                fcntl.LOCK_EX | fcntl.LOCK_NB,
            )
        except BlockingIOError:
            raise RuntimeError(
                "Another dashboard synchronization is already running."
            ) from None

        arguments = ["sync", "--days", str(days)]

        for dataset in datasets:
            arguments.extend(["--dataset", dataset])

        progress("Refreshing Garmin wellness measurements…")

        code = run_cli(arguments, lock.fileno())

        if code != 0:
            raise RuntimeError(
                f"Garmin wellness synchronization exited with code {code}. "
                "Inspect the existing Garmin CLI in Terminal."
            )

        results.append("Wellness synchronization command completed.")

        if activities:
            progress("Importing Garmin activity summaries…")

            code = run_cli(
                ["import", "activities"],
                lock.fileno(),
            )

            if code != 0:
                raise RuntimeError(
                    "Wellness synchronization completed, but activity "
                    f"import exited with code {code}."
                )

            results.append("Activity import command completed.")

    return results

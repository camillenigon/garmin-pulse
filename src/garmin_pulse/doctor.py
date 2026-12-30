"""Garmin Pulse command-line interface."""

import argparse
import platform
import shutil
import subprocess
import sys

from garmin_pulse import __version__


def tool_version(command: str) -> str | None:
    """Return a command version when available."""

    executable = shutil.which(command)

    if executable is None:
        return None

    try:
        result = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except OSError, subprocess.TimeoutExpired:
        return None

    if result.returncode != 0:
        return None

    output = result.stdout.strip() or result.stderr.strip()

    if not output:
        return None

    return output.splitlines()[0]


def doctor() -> int:
    """Check development prerequisites without modifying services."""

    print("=" * 60)
    print("             GARMIN PULSE — SYSTEM CHECK")
    print("=" * 60)

    print()
    print(f"Garmin Pulse:  {__version__}")
    print(f"OS:            {platform.system()}")
    print(f"OS release:    {platform.release()}")
    print(f"Architecture:  {platform.machine()}")
    print(f"Python:        {platform.python_version()}")
    print()

    versions = {name: tool_version(name) for name in ("git", "uv", "podman", "docker")}

    for name, value in versions.items():
        status = value or "Not installed or unavailable"
        print(f"{name:<15}{status}")

    problems = []

    if sys.version_info[:2] != (3, 14):
        problems.append("Python 3.14 is required.")

    if versions["uv"] is None:
        problems.append("uv is required.")

    if not versions["podman"] and not versions["docker"]:
        problems.append("Podman or Docker is required.")

    print()

    if problems:
        for problem in problems:
            print(f"ERROR: {problem}")

        return 1

    print("Prerequisite executables: PASS")
    print("Database connectivity: not tested")
    print("Garmin API connectivity: not tested")
    print()
    print("No services or personal data modified.")

    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the Garmin Pulse CLI."""

    parser = argparse.ArgumentParser(
        prog="garmin",
        description="Garmin Pulse — local-first Garmin analytics",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"Garmin Pulse {__version__}",
    )

    commands = parser.add_subparsers(dest="command")

    commands.add_parser(
        "doctor",
        help="Check local system prerequisites",
    )

    args = parser.parse_args(argv)

    if args.command == "doctor":
        return doctor()

    parser.print_help()

    return 0

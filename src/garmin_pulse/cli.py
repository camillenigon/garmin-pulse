"""Garmin Pulse command-line interface."""

import argparse
import getpass
import json
import os
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

from garmin_pulse import __version__
from garmin_pulse.core.config import KEY, ROOT, get_settings, load_state
from garmin_pulse.db.activity_summaries import upsert_activity_summary
from garmin_pulse.db.connection import get_connection
from garmin_pulse.doctor import doctor
from garmin_pulse.ingestion.historical import (
    ACTIVITY_DATASETS,
    DAILY_DATASETS,
    RANGE_DATASETS,
    REFERENCE_DATASETS,
)
from garmin_pulse.runtime import (
    database_command,
    owned_container,
    private_write,
)

DATASETS = REFERENCE_DATASETS | DAILY_DATASETS | RANGE_DATASETS | ACTIVITY_DATASETS


def script(name, *options):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / name), *options],
        cwd=ROOT,
        check=False,
    ).returncode


def configure():
    load_state()

    if KEY.exists():
        answer = input("Replace key for the SAME Garmin account? [y/N] ")

        if answer.strip().lower() != "y":
            return

    key = getpass.getpass("Garmin Personal API key: ").strip()

    if not key:
        raise RuntimeError("API key cannot be empty.")

    private_write(KEY, key + "\n")

    print("API key saved privately.")
    print("Authentication will be checked during import.")


def local_import(filename):
    data = json.loads(Path(filename).expanduser().read_text(encoding="utf-8"))

    if not isinstance(data, list):
        raise RuntimeError("Expected a JSON array of activity summaries.")

    settings = get_settings()
    changed = 0

    with get_connection(settings.database) as conn:
        for activity in data:
            if not isinstance(activity, dict):
                raise RuntimeError("Invalid activity record.")

            changed += int(upsert_activity_summary(conn, activity))

    print("Processed:", len(data))
    print("Inserted or updated:", changed)
    print("Unchanged:", len(data) - changed)


def main(argv=None):
    os.umask(0o077)

    parser = argparse.ArgumentParser(
        prog="garmin",
        description="Garmin Pulse — local Garmin database and analytics",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"Garmin Pulse {__version__}",
    )

    commands = parser.add_subparsers(dest="command")

    commands.add_parser("doctor", help="Check system prerequisites")
    commands.add_parser("configure", help="Configure Garmin API key")
    commands.add_parser("datasets", help="List supported datasets")
    commands.add_parser("coverage", help="Report database inventory")

    db = commands.add_parser("db", help="Manage PostgreSQL")
    actions = db.add_subparsers(dest="action", required=True)

    descriptions = {
        "init": "Initialize PostgreSQL and apply migrations",
        "start": "Start the database",
        "stop": "Stop the database",
        "status": "Display database status",
        "migrate": "Apply pending migrations",
        "migrations": "Display migration history",
        "verify": "Verify database structure and logins",
        "backup": "Create a PostgreSQL backup",
    }

    for action, description in descriptions.items():
        actions.add_parser(action, help=description)

    restore = actions.add_parser(
        "restore",
        help="Restore a trusted backup into a separate database",
    )

    restore.add_argument("file")

    imports = commands.add_parser("import", help="Import Garmin data")
    kinds = imports.add_subparsers(dest="kind", required=True)

    kinds.add_parser("activities", help="Import activity summaries")

    history = kinds.add_parser("history", help="Import historical datasets")

    history.add_argument(
        "--start",
        type=date.fromisoformat,
        required=True,
    )

    history.add_argument(
        "--end",
        type=date.fromisoformat,
        default=date.today(),
    )

    history.add_argument(
        "--dataset",
        choices=sorted(DATASETS),
        action="append",
    )

    history.add_argument("--refresh", action="store_true")

    local = kinds.add_parser("file", help="Import activity-summary JSON")
    local.add_argument("file")

    sync = commands.add_parser("sync", help="Refresh recent wellness data")

    sync.add_argument("--days", type=int, default=7)

    sync.add_argument(
        "--dataset",
        choices=sorted(DAILY_DATASETS | RANGE_DATASETS),
        action="append",
    )

    args = parser.parse_args(argv)

    try:
        if not args.command:
            parser.print_help()
            return 0

        if args.command == "doctor":
            return doctor()

        if args.command == "db":
            database_command(args.action, getattr(args, "file", None))
            return 0

        if args.command == "configure":
            configure()
            return 0

        if args.command == "datasets":
            for dataset in sorted(DATASETS):
                print(dataset)

            print(f"Total datasets: {len(DATASETS)}")
            return 0

        owned_container(load_state())

        if args.command == "coverage":
            return script("ingest_all.py", "--report-only")

        if args.command == "import" and args.kind == "file":
            local_import(args.file)
            return 0

        if not get_settings().garmin.api_key:
            raise RuntimeError("Run ./garmin configure first.")

        if args.command == "import" and args.kind == "activities":
            return script("ingest_history.py")

        if args.command == "sync":
            if not 1 <= args.days <= 365:
                raise RuntimeError("Choose between 1 and 365 days.")

            start = date.today() - timedelta(days=args.days - 1)
            end = date.today()
            refresh = True
        else:
            start = args.start
            end = args.end
            refresh = args.refresh

        if start > end or end > date.today():
            raise RuntimeError("Invalid date range.")

        datasets = args.dataset or [
            "daily_summaries",
            "sleep_summaries",
        ]

        if any(name in ACTIVITY_DATASETS for name in datasets):
            print("Activity datasets use all stored activity IDs.")

        options = [
            "--start",
            start.isoformat(),
            "--end",
            end.isoformat(),
        ]

        for dataset in datasets:
            options.extend(["--dataset", dataset])

        if refresh:
            options.append("--refresh")

        return script("ingest_all.py", *options)

    except KeyboardInterrupt:
        return 130

    except Exception as exc:
        print("ERROR:", type(exc).__name__, file=sys.stderr)

        if type(exc) is RuntimeError:
            print(str(exc), file=sys.stderr)

        code = getattr(exc, "sqlstate", None)

        if code:
            print("PostgreSQL error code:", code, file=sys.stderr)

        return 1

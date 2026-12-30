#!/usr/bin/env bash

set -euo pipefail
umask 077

ROOT="$(cd "$(dirname "$0")" && pwd)"

cd "$ROOT"

echo "============================================================"
echo "                                                            "
echo "                   GARMIN PULSE                             "
echo "                DATABASE INSTALLER                          "
echo "                                                            "
echo "============================================================"

command -v uv >/dev/null || {
    echo "ERROR: Install uv first."
    exit 1
}

if ! command -v podman >/dev/null 2>&1 &&
   ! command -v docker >/dev/null 2>&1; then

    echo "ERROR: Install and start Podman or Docker."
    exit 1

fi

echo
echo "1/4 — Installing locked dependencies"
uv sync --locked

echo
echo "2/4 — Checking prerequisites"
./garmin doctor

echo
echo "3/4 — Initializing PostgreSQL"
./garmin db init

echo
echo "4/4 — Checking database status"
./garmin db status

echo
echo "============================================================"
echo "                GARMIN PULSE INSTALLED"
echo "============================================================"

echo
echo "Next commands:"
echo "  ./garmin configure"
echo "  ./garmin import activities"
echo "  ./garmin import history --start YYYY-MM-DD"
echo "  ./garmin sync"
echo

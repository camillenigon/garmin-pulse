#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo ""
echo "Starting Garmin Pulse Dashboard..."
echo ""

export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"

exec uv run --frozen python -u local_dashboard/server.py

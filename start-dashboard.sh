#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"

echo ""
echo "===================================================="
echo " GARMIN PULSE - STREAMLIT"
echo "===================================================="
echo ""
echo " Dashboard: http://127.0.0.1:8501"
echo " Stop with Ctrl+C"
echo ""

exec uv run --frozen --group dashboard \
    streamlit run streamlit_app.py \
    --server.address 127.0.0.1 \
    --server.port 8501 \
    --server.headless false \
    --browser.gatherUsageStats false \
    --theme.primaryColor "#DC2626" \
    --theme.base light

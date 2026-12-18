#!/bin/sh
# Starts the API and UI with synthetic data and a frozen clock. Ctrl-C stops both.
set -eu
cd "$(dirname "$0")/.."
export MOMENTUM_NOW="${MOMENTUM_NOW-2026-12-10T16:00:00+00:00}"
export MOMENTUM_DB="${MOMENTUM_DB:-momentum-demo.db}"
API_PORT="${API_PORT:-8000}"
UI_PORT="${UI_PORT:-5173}"
export API_PORT UI_PORT

(cd backend && .venv/bin/python -m momentum.demo_seed)
(cd backend && exec .venv/bin/uvicorn --factory momentum.api.app:from_env \
    --host 127.0.0.1 --port "$API_PORT") &
API_PID=$!
UI_PID=""
trap 'kill "$API_PID" $UI_PID 2>/dev/null || true' EXIT INT TERM

(cd frontend && exec node_modules/.bin/vite) &
UI_PID=$!
echo "Momentum AI: http://localhost:$UI_PORT  (API :$API_PORT). Press Ctrl-C to stop."
wait "$UI_PID"

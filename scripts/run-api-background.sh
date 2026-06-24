#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PORT="${API_PORT:-8000}"

bash "$ROOT/scripts/prepare-api.sh"

echo "Starting PrivacyLens API in background at http://127.0.0.1:$PORT"
.venv/bin/python -m uvicorn api.main:app --reload --host 127.0.0.1 --port "$PORT" &
echo $! > "$ROOT/.api.pid"

echo "Waiting for API to become ready ..."
ready=0
for _ in $(seq 1 45); do
  if curl -sf "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 1
done

if [[ "$ready" -ne 1 ]]; then
  echo "API did not start in time. Check the terminal output above."
  exit 1
fi

echo "API is ready at http://127.0.0.1:$PORT"

bash "$ROOT/scripts/run-worker-background.sh"

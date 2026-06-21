#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ "${ENVIRONMENT:-development}" == "development" ]]; then
  echo "Skipping RQ worker in development — analysis runs in the API process."
  exit 0
fi

REDIS_URL="${REDIS_URL:-redis://127.0.0.1:6379}"

if ! redis-cli -h 127.0.0.1 ping >/dev/null 2>&1; then
  echo "Redis not available — analysis will run in the API process."
  exit 0
fi

echo "Starting analysis worker (RQ) ..."
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
.venv/bin/rq worker analysis --url "$REDIS_URL" --worker-class rq.worker.SimpleWorker &
echo $! > "$ROOT/.worker.pid"

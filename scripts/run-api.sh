#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PORT="${API_PORT:-8000}"

bash "$ROOT/scripts/prepare-api.sh"

echo "Starting PrivacyLens API at http://127.0.0.1:$PORT"
exec .venv/bin/python -m uvicorn api.main:app --reload --host 127.0.0.1 --port "$PORT"

#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${API_PORT:-8000}"

echo "Stopping PrivacyLens API on port $PORT ..."
"$ROOT/scripts/free-port.sh" "$PORT"

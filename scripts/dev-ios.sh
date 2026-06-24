#!/usr/bin/env bash
# Start backend for Xcode iOS Simulator testing.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PORT="${API_PORT:-8000}"

if curl -sf "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
  echo "PrivacyLens API already running at http://127.0.0.1:$PORT"
else
  bash "$ROOT/scripts/run-api-background.sh"
fi

echo ""
echo "Ready for Xcode Simulator."
echo "  API: http://localhost:$PORT"
echo "  Open ios/PrivacyLens.xcodeproj and Run (Cmd+R)"
echo ""
echo "Stop later with: npm run stop:api"

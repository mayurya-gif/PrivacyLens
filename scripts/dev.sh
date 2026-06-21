#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

cleanup() {
  bash "$ROOT/scripts/stop-api.sh" 2>/dev/null || true
}

trap cleanup EXIT INT TERM

echo "==> PrivacyLens dev (API + web)"
echo ""

bash "$ROOT/scripts/run-api-background.sh"

echo ""
echo "==> Starting web dashboard at http://localhost:3000"
echo "    Press Ctrl+C to stop both API and web."
echo ""

npm --prefix web run dev

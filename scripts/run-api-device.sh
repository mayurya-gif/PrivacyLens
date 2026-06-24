#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PORT="${API_PORT:-8000}"

bash "$ROOT/scripts/prepare-api.sh"

LAN_IP="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || true)"
if [ -z "$LAN_IP" ]; then
  LAN_IP="<your-mac-lan-ip>"
fi

echo ""
echo "PrivacyLens API (device testing)"
echo "  Mac URL:     http://127.0.0.1:$PORT"
echo "  iPhone URL:  http://$LAN_IP:$PORT"
echo ""
echo "On your iPhone:"
echo "  Tools → Developer → API URL → http://$LAN_IP:$PORT"
echo "  (or set PRIVACYLENS_API_BASE_URL in the Xcode scheme)"
echo ""
echo "Ensure iPhone and Mac are on the same Wi‑Fi."
echo ""

exec .venv/bin/python -m uvicorn api.main:app --reload --host 0.0.0.0 --port "$PORT"

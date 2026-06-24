#!/usr/bin/env bash
# Shared API startup preparation (venv, deps, free port).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PORT="${API_PORT:-8000}"

if [[ ! -d .venv ]]; then
  echo "Creating Python virtualenv in .venv ..."
  python3 -m venv .venv
fi

if [[ ! -x .venv/bin/uvicorn ]]; then
  echo "Installing Python dependencies ..."
  .venv/bin/pip install -q -r requirements.txt
fi

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

if ! bash "$ROOT/scripts/check-db.sh" >/dev/null 2>&1; then
  echo "PostgreSQL is not running on 127.0.0.1:5432."
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    echo "Starting database dependencies via Docker ..."
    bash "$ROOT/scripts/start-deps.sh"
  elif command -v brew >/dev/null 2>&1; then
    echo "Starting database dependencies via Homebrew ..."
    bash "$ROOT/scripts/start-deps-brew.sh"
  else
    cat <<'EOF'

⚠️  Database not available — analysis and scoring will not work.

Install Homebrew (https://brew.sh) or Docker Desktop, then run:

  npm run dev:deps

EOF
  fi
fi

"$ROOT/scripts/free-port.sh" "$PORT"

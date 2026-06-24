#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

ensure_venv() {
  if [[ ! -d .venv ]]; then
    python3 -m venv .venv
  fi
  if [[ ! -x .venv/bin/alembic ]]; then
    echo "Installing Python dependencies ..."
    .venv/bin/pip install -q -r requirements.txt
  fi
}

ensure_env() {
  if [[ ! -f .env ]]; then
    cp .env.example .env
    echo "Created .env from .env.example"
  fi
}

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker not found — using Homebrew instead."
  exec "$ROOT/scripts/start-deps-brew.sh"
fi

if ! docker info >/dev/null 2>&1; then
  echo "Docker is installed but not running — using Homebrew instead."
  exec "$ROOT/scripts/start-deps-brew.sh"
fi

ensure_env
ensure_venv

echo "Starting PostgreSQL and Redis (Docker) ..."
docker compose up -d db redis

echo "Waiting for PostgreSQL ..."
ready=0
for _ in $(seq 1 45); do
  if docker compose exec -T db pg_isready -U privacylens -d privacylens >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 1
done

if [[ "$ready" -ne 1 ]]; then
  echo "PostgreSQL did not become ready. Check: docker compose logs db"
  exit 1
fi

echo "Applying database migrations ..."
.venv/bin/alembic upgrade head

echo "PostgreSQL and Redis are ready (Docker)."

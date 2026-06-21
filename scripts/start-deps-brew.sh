#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if ! command -v brew >/dev/null 2>&1; then
  cat <<'EOF'
Neither Docker nor Homebrew is available.

Install one of:

  • Homebrew (recommended on Mac without Docker):
      /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
      npm run dev:deps

  • Docker Desktop:
      https://www.docker.com/products/docker-desktop/
      npm run dev:deps
EOF
  exit 1
fi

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

install_if_missing() {
  local formula="$1"
  if ! brew list "$formula" >/dev/null 2>&1; then
    echo "Installing $formula ..."
    brew install "$formula"
  fi
}

install_if_missing postgresql@16
install_if_missing redis

PG_PREFIX="$(brew --prefix postgresql@16)"
PG_BIN="$PG_PREFIX/bin"
export PATH="$PG_BIN:$PATH"

ensure_env
ensure_venv

echo "Starting PostgreSQL and Redis (Homebrew) ..."
brew services start postgresql@16
brew services start redis

echo "Waiting for PostgreSQL on 127.0.0.1:5432 ..."
pg_ready=0
for _ in $(seq 1 45); do
  if "$PG_BIN/pg_isready" -h 127.0.0.1 -p 5432 -q 2>/dev/null; then
    pg_ready=1
    break
  fi
  sleep 1
done

if [[ "$pg_ready" -ne 1 ]]; then
  echo "PostgreSQL did not become ready."
  echo "Try: brew services restart postgresql@16"
  echo "Logs: $(brew --prefix)/var/log/postgresql@16.log"
  exit 1
fi

echo "Waiting for Redis on 127.0.0.1:6379 ..."
redis_ready=0
for _ in $(seq 1 30); do
  if redis-cli -h 127.0.0.1 ping >/dev/null 2>&1; then
    redis_ready=1
    break
  fi
  sleep 1
done

if [[ "$redis_ready" -ne 1 ]]; then
  echo "Redis did not become ready. Try: brew services restart redis"
  exit 1
fi

echo "Creating database role and database (if needed) ..."
if ! "$PG_BIN/psql" postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='privacylens'" | grep -q 1; then
  "$PG_BIN/psql" postgres -c "CREATE USER privacylens WITH PASSWORD 'localpass' CREATEDB;"
else
  "$PG_BIN/psql" postgres -c "ALTER USER privacylens WITH PASSWORD 'localpass';" >/dev/null
fi

if ! "$PG_BIN/psql" postgres -tAc "SELECT 1 FROM pg_database WHERE datname='privacylens'" | grep -q 1; then
  "$PG_BIN/createdb" -O privacylens privacylens
fi

echo "Applying database migrations ..."
.venv/bin/alembic upgrade head

cat <<EOF

PostgreSQL and Redis are ready (Homebrew).

  Postgres: postgresql+asyncpg://privacylens:localpass@127.0.0.1:5432/privacylens
  Redis:    redis://127.0.0.1:6379

Next: npm run dev:api
EOF

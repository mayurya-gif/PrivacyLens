#!/usr/bin/env bash
# Free a TCP port and stop stale PrivacyLens uvicorn reloaders.
PORT="${1:?usage: free-port.sh <port>}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

kill_pids() {
  local signal="$1"
  shift
  local pid
  for pid in "$@"; do
    [[ -n "$pid" ]] || continue
    kill "-$signal" "$pid" 2>/dev/null || true
  done
}

collect_port_pids() {
  lsof -ti :"${PORT}" 2>/dev/null | sort -u | tr '\n' ' '
}

collect_uvicorn_pids() {
  pgrep -f "uvicorn api.main:app" 2>/dev/null | sort -u | tr '\n' ' '
}

collect_worker_pids() {
  pgrep -f "rq worker analysis" 2>/dev/null | sort -u | tr '\n' ' '
}

stop_processes() {
  local uvicorn_pids port_pids worker_pids
  uvicorn_pids="$(collect_uvicorn_pids)"
  worker_pids="$(collect_worker_pids)"
  port_pids="$(collect_port_pids)"

  if [[ -z "$uvicorn_pids$worker_pids$port_pids" ]]; then
    return 0
  fi

  if [[ -n "$worker_pids" ]]; then
    echo "Stopping RQ worker processes: $worker_pids"
    kill_pids TERM $worker_pids
  fi

  if [[ -n "$uvicorn_pids" ]]; then
    echo "Stopping uvicorn processes: $uvicorn_pids"
    kill_pids TERM $uvicorn_pids
  fi

  if [[ -n "$port_pids" ]]; then
    echo "Stopping processes on port $PORT: $port_pids"
    kill_pids TERM $port_pids
  fi

  sleep 1

  uvicorn_pids="$(collect_uvicorn_pids)"
  worker_pids="$(collect_worker_pids)"
  port_pids="$(collect_port_pids)"
  kill_pids 9 $worker_pids $uvicorn_pids $port_pids
  sleep 0.5
}

port_is_bindable() {
  "$ROOT/.venv/bin/python" - <<PY 2>/dev/null
import socket
import sys

port = int("${PORT}")
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    s.bind(("127.0.0.1", port))
except OSError:
    sys.exit(1)
finally:
    s.close()
PY
}

stop_processes

for _ in 1 2 3 4 5; do
  if port_is_bindable; then
    echo "Port $PORT is free."
    exit 0
  fi
  echo "Port $PORT still busy, retrying..."
  stop_processes
  sleep 1
done

echo "Could not free port $PORT. Run manually:"
echo "  pgrep -fl uvicorn"
echo "  lsof -nP -i :$PORT"
echo "  kill -9 <PID>"
exit 1

#!/usr/bin/env bash
# Returns 0 if PostgreSQL accepts connections on 127.0.0.1:5432
if command -v pg_isready >/dev/null 2>&1; then
  pg_isready -h 127.0.0.1 -p 5432 -q 2>/dev/null
  exit $?
fi

python3 - <<'PY'
import socket
import sys

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.settimeout(1)
try:
    s.connect(("127.0.0.1", 5432))
except OSError:
    sys.exit(1)
finally:
    s.close()
PY

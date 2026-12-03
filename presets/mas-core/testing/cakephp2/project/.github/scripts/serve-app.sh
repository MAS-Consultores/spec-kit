#!/usr/bin/env bash
# Sirve CakePHP 2 con el built-in server de PHP sobre WEBROOT.
# Uso: serve-app.sh [url]   (default PORTAL_BASE_URL o http://127.0.0.1:8000)
# Requiere WEBROOT (cake-env.sh) o lo detecta.
set -euo pipefail

if [ -z "${WEBROOT:-}" ]; then
  # shellcheck disable=SC1091
  source "$(dirname "$0")/cake-env.sh"
fi

TARGET="${1:-${PORTAL_BASE_URL:-http://127.0.0.1:8000}}"
TARGET="${TARGET#http://}"
TARGET="${TARGET#https://}"
TARGET="${TARGET%%/*}"
HOST="${TARGET%%:*}"
PORT="${TARGET##*:}"
if [ "$HOST" = "$PORT" ]; then
  HOST="127.0.0.1"
  PORT="8000"
fi

LOG="${SERVE_LOG:-/tmp/cakephp-serve.log}"
php -S "${HOST}:${PORT}" -t "$WEBROOT" >"$LOG" 2>&1 &
echo $! > /tmp/cakephp-serve.pid

URL="http://${HOST}:${PORT}"
for _ in $(seq 1 30); do
  if curl -fsS -o /dev/null "$URL" 2>/dev/null; then
    echo "CakePHP arriba en $URL (docroot=$WEBROOT)"
    exit 0
  fi
  sleep 1
done

echo "CakePHP no respondió en $URL. Últimas líneas del log:" >&2
tail -n 40 "$LOG" >&2 || true
exit 1

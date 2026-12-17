#!/usr/bin/env bash
# Sirve la app Laravel en background con `php artisan serve`.
# Uso: serve-app.sh [host:port|url]
#   serve-app.sh                         → 127.0.0.1:8000
#   serve-app.sh http://127.0.0.1:8001   → toma host/puerto de la URL
#   serve-app.sh 127.0.0.1:8001
#
# Escribe el log en /tmp/laravel-serve.log y comprueba que responde.
set -euo pipefail

TARGET="${1:-${APP_URL:-http://127.0.0.1:8000}}"
TARGET="${TARGET#http://}"
TARGET="${TARGET#https://}"
TARGET="${TARGET%%/*}"
HOST="${TARGET%%:*}"
PORT="${TARGET##*:}"
if [ "$HOST" = "$PORT" ]; then
  HOST="127.0.0.1"
  PORT="8000"
fi
[ -z "$HOST" ] && HOST="127.0.0.1"
[ -z "$PORT" ] && PORT="8000"

LOG="${SERVE_LOG:-/tmp/laravel-serve.log}"
php artisan serve --host="$HOST" --port="$PORT" >"$LOG" 2>&1 &
echo $! > /tmp/laravel-serve.pid

URL="http://${HOST}:${PORT}"
for _ in $(seq 1 30); do
  if curl -fsS -o /dev/null "$URL" 2>/dev/null || curl -fsS -o /dev/null "$URL/up" 2>/dev/null; then
    echo "Laravel arriba en $URL"
    exit 0
  fi
  sleep 1
done

echo "Laravel no respondió en $URL. Últimas líneas del log:" >&2
tail -n 40 "$LOG" >&2 || true
exit 1

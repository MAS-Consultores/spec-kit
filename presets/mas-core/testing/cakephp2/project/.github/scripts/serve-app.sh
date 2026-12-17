#!/usr/bin/env bash
# Sirve CakePHP 2 con el built-in server de PHP sobre WEBROOT.
# Uso: serve-app.sh [url]   (default PORTAL_BASE_URL o http://127.0.0.1:8000)
# Requiere WEBROOT (cake-env.sh) o lo detecta. SERVE_LOG y SERVE_PID_FILE cambian el log y el archivo del pid.
# Salud: CAKE_HEALTH_PATH (default /) responde con cualquier código HTTP < 500.
# Con debug=0 el home del starter (Pages/home.ctp) da 404, y eso basta para saber
# que el servidor y Cake están arriba; no hace falta rerutear "/" (K11).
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
echo $! > "${SERVE_PID_FILE:-/tmp/cakephp-serve.pid}"

URL="http://${HOST}:${PORT}"
HEALTH_PATH="${CAKE_HEALTH_PATH:-/}"
code=000
for _ in $(seq 1 30); do
  code=$(curl -sS -o /dev/null -w '%{http_code}' "${URL}${HEALTH_PATH}" 2>/dev/null || true)
  case "$code" in
    [1234][0-9][0-9])
      echo "CakePHP arriba en $URL (docroot=$WEBROOT; ${HEALTH_PATH} -> HTTP ${code})"
      exit 0
      ;;
  esac
  sleep 1
done
echo "Última respuesta de ${URL}${HEALTH_PATH}: HTTP ${code}" >&2

echo "CakePHP no respondió en $URL. Últimas líneas del log:" >&2
tail -n 40 "$LOG" >&2 || true
exit 1

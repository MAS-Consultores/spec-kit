#!/usr/bin/env bash
# Espera a que MySQL acepte conexiones. Variables: DB_HOST, DB_PORT, DB_USERNAME/DB_USER, DB_PASSWORD/DB_PASS.
set -euo pipefail

DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USERNAME:-${DB_USER:-root}}"
DB_PASS="${DB_PASSWORD:-${DB_PASS:-}}"

args=(-h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" --protocol=TCP --silent)
[ -n "$DB_PASS" ] && args+=("-p$DB_PASS")

for _ in $(seq 1 30); do
  if mysqladmin ping "${args[@]}" >/dev/null 2>&1; then
    echo "MySQL listo en ${DB_HOST}:${DB_PORT}"
    exit 0
  fi
  sleep 2
done

echo "MySQL en ${DB_HOST}:${DB_PORT} no responde." >&2
exit 1

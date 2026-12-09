#!/usr/bin/env bash
# Crea la base MySQL de CI (idempotente). Default utf8mb4: lo que la validación acepta (emoji incluidos) se puede guardar (principio I, control 3).
set -euo pipefail

DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_NAME="${DB_NAME:-cakephp_test}"
DB_USER="${DB_USER:-root}"
DB_PASS="${DB_PASS:-root}"
DB_CHARSET="${DB_CHARSET:-utf8mb4}"
DB_COLLATION="${DB_COLLATION:-utf8mb4_unicode_ci}"

args=(-h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" --protocol=TCP)
[ -n "$DB_PASS" ] && args+=("-p$DB_PASS")

for i in $(seq 1 30); do
  if mysql "${args[@]}" -e "SELECT 1" >/dev/null 2>&1; then break; fi
  [ "$i" -eq 30 ] && { echo "MySQL en $DB_HOST no responde." >&2; exit 1; }
  sleep 2
done

mysql "${args[@]}" -e "CREATE DATABASE IF NOT EXISTS \`$DB_NAME\` CHARACTER SET $DB_CHARSET COLLATE $DB_COLLATION;"
echo "MySQL: base '$DB_NAME' lista ($DB_CHARSET / $DB_COLLATION)."

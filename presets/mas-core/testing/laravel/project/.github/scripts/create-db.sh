#!/usr/bin/env bash
# Crea la base MySQL/MariaDB/Postgres de CI (idempotente).
# Variables: DB_CONNECTION|DB_TYPE, DB_HOST, DB_PORT, DB_DATABASE|DB_NAME, DB_USERNAME|DB_USER, DB_PASSWORD|DB_PASS, DB_COLLATION.
set -euo pipefail

DB_TYPE="${DB_CONNECTION:-${DB_TYPE:-mysql}}"
DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-}"
DB_NAME="${DB_DATABASE:-${DB_NAME:-laravel_testing}}"
DB_USER="${DB_USERNAME:-${DB_USER:-root}}"
DB_PASS="${DB_PASSWORD:-${DB_PASS:-}}"
DB_COLLATION="${DB_COLLATION:-utf8mb4_unicode_ci}"

case "$DB_TYPE" in
  mysql|mariadb)
    DB_PORT="${DB_PORT:-3306}"
    args=(-h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" --protocol=TCP)
    [ -n "$DB_PASS" ] && args+=("-p$DB_PASS")
    for i in $(seq 1 30); do
      if mysql "${args[@]}" -e "SELECT 1" >/dev/null 2>&1; then break; fi
      [ "$i" -eq 30 ] && { echo "MySQL en $DB_HOST no responde." >&2; exit 1; }
      sleep 2
    done
    mysql "${args[@]}" -e "CREATE DATABASE IF NOT EXISTS \`$DB_NAME\` CHARACTER SET utf8mb4 COLLATE $DB_COLLATION;"
    echo "MySQL: base '$DB_NAME' lista ($DB_COLLATION)."
    ;;
  pgsql|postgres|postgresql)
    DB_PORT="${DB_PORT:-5432}"
    export PGPASSWORD="$DB_PASS"
    args=(-h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER")
    psql "${args[@]}" -tc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'" | grep -q 1 \
      || psql "${args[@]}" -c "CREATE DATABASE \"$DB_NAME\";"
    echo "Postgres: base '$DB_NAME' lista."
    ;;
  *)
    echo "DB_TYPE/DB_CONNECTION='$DB_TYPE' no soportado para create-db (mysql|mariadb|pgsql)." >&2
    exit 1
    ;;
esac

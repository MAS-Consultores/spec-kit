#!/usr/bin/env bash
# Crea la base de datos vacía del Moodle de CI (idempotente).
# Usa las mismas variables que write-config.sh: DB_TYPE, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS, DB_COLLATION.
set -euo pipefail

DB_TYPE="${DB_TYPE:-mysqli}"
DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-}"
DB_NAME="${DB_NAME:-moodle}"
DB_USER="${DB_USER:-root}"
DB_PASS="${DB_PASS:-}"
DB_COLLATION="${DB_COLLATION:-utf8mb4_unicode_ci}"

case "$DB_TYPE" in
  mysqli|mariadb)
    args=(-h "$DB_HOST" -u "$DB_USER" --protocol=TCP)
    [ -n "$DB_PORT" ] && args+=(-P "$DB_PORT")
    [ -n "$DB_PASS" ] && args+=("-p$DB_PASS")
    # Espera a que el servicio acepte conexiones (el health-check del runner puede ir por delante).
    for i in $(seq 1 30); do
      if mysql "${args[@]}" -e "SELECT 1" >/dev/null 2>&1; then break; fi
      [ "$i" -eq 30 ] && { echo "MySQL en $DB_HOST no responde." >&2; exit 1; }
      sleep 2
    done
    mysql "${args[@]}" -e "CREATE DATABASE IF NOT EXISTS \`$DB_NAME\` CHARACTER SET utf8mb4 COLLATE $DB_COLLATION;"
    echo "MySQL: base '$DB_NAME' lista ($DB_COLLATION)."
    ;;
  pgsql)
    export PGPASSWORD="$DB_PASS"
    args=(-h "$DB_HOST" -U "$DB_USER")
    [ -n "$DB_PORT" ] && args+=(-p "$DB_PORT")
    psql "${args[@]}" -tc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'" | grep -q 1 \
      || psql "${args[@]}" -c "CREATE DATABASE \"$DB_NAME\";"
    echo "Postgres: base '$DB_NAME' lista."
    ;;
  *)
    echo "DB_TYPE='$DB_TYPE' no soportado (mysqli|mariadb|pgsql)." >&2
    exit 1
    ;;
esac

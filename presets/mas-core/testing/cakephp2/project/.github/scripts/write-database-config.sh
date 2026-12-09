#!/usr/bin/env bash
# Escribe app/Config/database.php (o Config/database.php) para CI.
# Variables: DB_HOST, DB_PORT (se escribe en 'port'; antes se ignoraba), DB_NAME, DB_USER, DB_PASS, DB_ENCODING, APP_PATH|CAKE_ROOT
set -euo pipefail

DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_NAME="${DB_NAME:-cakephp_test}"
DB_USER="${DB_USER:-root}"
DB_PASS="${DB_PASS:-root}"
DB_ENCODING="${DB_ENCODING:-utf8mb4}"

WORKSPACE="${GITHUB_WORKSPACE:-$(pwd)}"
APP_PATH="${APP_PATH:-}"

if [ -z "$APP_PATH" ]; then
  if [ -d "$WORKSPACE/app/Config" ]; then
    APP_PATH="$WORKSPACE/app"
  elif [ -d "$WORKSPACE/Config" ]; then
    APP_PATH="$WORKSPACE"
  else
    echo "No se encontró app/Config ni Config/." >&2
    exit 1
  fi
fi

CONFIG_DIR="$APP_PATH/Config"
mkdir -p "$CONFIG_DIR"

cat > "$CONFIG_DIR/database.php" <<EOF
<?php
class DATABASE_CONFIG {
	public \$default = array(
		'datasource' => 'Database/Mysql',
		'persistent' => false,
		'host' => '${DB_HOST}',
		'port' => '${DB_PORT}',
		'login' => '${DB_USER}',
		'password' => '${DB_PASS}',
		'database' => '${DB_NAME}',
		'prefix' => '',
		'encoding' => '${DB_ENCODING}',
	);
	public \$test = array(
		'datasource' => 'Database/Mysql',
		'persistent' => false,
		'host' => '${DB_HOST}',
		'port' => '${DB_PORT}',
		'login' => '${DB_USER}',
		'password' => '${DB_PASS}',
		'database' => '${DB_NAME}',
		'prefix' => '',
		'encoding' => '${DB_ENCODING}',
	);
}
EOF

echo "database.php escrito en $CONFIG_DIR/database.php (db=$DB_NAME)"

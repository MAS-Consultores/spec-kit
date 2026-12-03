#!/usr/bin/env bash
# Escribe el config.php del Moodle de CI (MySQL 8.4 por defecto; Moodle 5.1 exige MySQL >= 8.4).
#
# Uso: write-config.sh <wwwroot> [--behat]
#   write-config.sh http://localhost                 → integración (PHPUnit)
#   write-config.sh http://127.0.0.1:8000 --behat    → esa URL es behat_wwwroot (wwwroot pasa a
#                                                     MOODLE_NON_BEHAT_WWWROOT, default http://localhost)
#                                                     y añade $CFG->behat_* con el perfil chrome
#   write-config.sh http://127.0.0.1:8001            → sitio web para Playwright
#
# Variables:
#   MOODLE_DIR, MOODLE_PUBLIC_DIR   obligatorias (ver moodle-env.sh)
#   DB_TYPE        mysqli (default) | mariadb | pgsql
#   DB_HOST / DB_PORT / DB_NAME / DB_USER / DB_PASS   default 127.0.0.1 / '' / moodle / root / ''
#   DB_COLLATION   solo MySQL/MariaDB; default utf8mb4_unicode_ci
#   EXTRA_CONFIG_FILE   fragmento PHP (sin "<?php") con $CFG propios del proyecto, se inyecta
#                       antes de lib/setup.php. Default: .github/ci-config-extra.php si existe.
set -euo pipefail

: "${MOODLE_DIR:?Falta MOODLE_DIR}"
: "${MOODLE_PUBLIC_DIR:?Falta MOODLE_PUBLIC_DIR}"

DB_TYPE="${DB_TYPE:-mysqli}"
DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-}"
DB_NAME="${DB_NAME:-moodle}"
DB_USER="${DB_USER:-root}"
DB_PASS="${DB_PASS:-}"
DB_COLLATION="${DB_COLLATION:-utf8mb4_unicode_ci}"

case "$DB_TYPE" in
  mysqli|mariadb)
    DBOPTIONS="[
    'dbpersist'   => 0,
    'dbport'      => '${DB_PORT}',
    'dbsocket'    => '',
    'dbcollation' => '${DB_COLLATION}',
]"
    ;;
  pgsql)
    DBOPTIONS="['dbport' => '${DB_PORT}']"
    ;;
  *)
    echo "DB_TYPE='$DB_TYPE' no soportado (mysqli|mariadb|pgsql)." >&2
    exit 1
    ;;
esac

WWWROOT="${1:?Uso: $0 <wwwroot> [--behat]}"
shift || true
WITH_BEHAT=0
BEHAT_WWWROOT=""
if [ "${1:-}" = "--behat" ]; then
  WITH_BEHAT=1
  # Moodle aborta si behat_wwwroot es igual a wwwroot ("must be different"): el sitio Behat
  # se sirve en la URL pedida y wwwroot queda en un host que nadie sirve.
  BEHAT_WWWROOT="$WWWROOT"
  WWWROOT="${MOODLE_NON_BEHAT_WWWROOT:-http://localhost}"
  if [ "$WWWROOT" = "$BEHAT_WWWROOT" ]; then
    echo "MOODLE_NON_BEHAT_WWWROOT no puede ser igual a la URL de Behat ($BEHAT_WWWROOT)." >&2
    exit 1
  fi
fi

WORKSPACE="${GITHUB_WORKSPACE:-$(pwd)}"
EXTRA_CONFIG_FILE="${EXTRA_CONFIG_FILE:-$WORKSPACE/.github/ci-config-extra.php}"

DATAROOT="$HOME/moodledata"
PHPUNIT_DATAROOT="$HOME/moodledata_phpunit"
BEHAT_DATAROOT="$HOME/moodledata_behat"
mkdir -p "$DATAROOT" "$PHPUNIT_DATAROOT" "$BEHAT_DATAROOT"
chmod 0777 "$DATAROOT" "$PHPUNIT_DATAROOT" "$BEHAT_DATAROOT"

{
  cat <<EOF
<?php
unset(\$CFG);
global \$CFG;
\$CFG = new stdClass();
\$CFG->dbtype    = '${DB_TYPE}';
\$CFG->dblibrary = 'native';
\$CFG->dbhost    = '${DB_HOST}';
\$CFG->dbname    = '${DB_NAME}';
\$CFG->dbuser    = '${DB_USER}';
\$CFG->dbpass    = '${DB_PASS}';
\$CFG->prefix    = 'm_';
\$CFG->dboptions = ${DBOPTIONS};
\$CFG->wwwroot   = '${WWWROOT}';
\$CFG->dataroot  = '${DATAROOT}';
\$CFG->admin     = 'admin';
\$CFG->directorypermissions = 02777;

// PHPUnit (admin/tool/phpunit/cli/init.php)
\$CFG->phpunit_dataroot = '${PHPUNIT_DATAROOT}';
\$CFG->phpunit_prefix   = 't_';
EOF

  if [ "$WITH_BEHAT" = 1 ]; then
    cat <<EOF

// Behat (admin/tool/behat/cli/init.php). El sitio Behat se sirve con "php -S" en behat_wwwroot
// y el navegador lo maneja chromedriver en el puerto 4444.
\$CFG->behat_wwwroot  = '${BEHAT_WWWROOT}';
\$CFG->behat_prefix   = 'b_';
\$CFG->behat_dataroot = '${BEHAT_DATAROOT}';
\$CFG->behat_profiles = [
    'chrome' => [
        'browser' => 'chrome',
        'wd_host' => 'http://127.0.0.1:4444/wd/hub',
        'capabilities' => [
            'extra_capabilities' => [
                'goog:chromeOptions' => [
                    'args' => ['headless', 'no-sandbox', 'disable-dev-shm-usage'],
                ],
            ],
        ],
    ],
];
EOF
  fi

  if [ -n "$EXTRA_CONFIG_FILE" ] && [ -f "$EXTRA_CONFIG_FILE" ]; then
    echo ""
    echo "// --- Fragmento propio del proyecto ($EXTRA_CONFIG_FILE) ---"
    sed -e '1{/^<?php/d;}' "$EXTRA_CONFIG_FILE"
  fi

  cat <<'EOF'

require_once(__DIR__ . '/lib/setup.php');
EOF
} > "$MOODLE_DIR/config.php"

# En Moodle 5.x el docroot es public/; algunos scripts y "php -S" esperan un config.php ahí.
if [ "$MOODLE_PUBLIC_DIR" != "$MOODLE_DIR" ]; then
  printf "%s\n" "<?php require_once dirname(__DIR__) . '/config.php';" > "$MOODLE_PUBLIC_DIR/config.php"
fi

echo "config.php escrito en $MOODLE_DIR/config.php (db=$DB_TYPE, wwwroot=$WWWROOT, behat=${BEHAT_WWWROOT:-no})"

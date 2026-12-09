#!/usr/bin/env bash
# Layout "plugin" (el repo ES un plugin): instala moodle-plugin-ci, Moodle y el plugin FUERA del
# checkout y exporta MOODLE_DIR / MOODLE_PUBLIC_DIR / MOODLE_PLUGIN_COMPONENT.
#
# Antes el workflow hacía `moodle-plugin-ci install --plugin .` con ci/ y moodle/ dentro del
# checkout: moodle-plugin-ci clona Moodle en ./moodle y después copia el plugin (`.`, que ya
# contiene moodle/ y ci/) dentro de moodle/<tipo>/<nombre>. Se copiaba el core dentro de sí mismo.
# Ahora el plugin se copia limpio a $RUNNER_TEMP/plugin-src (sin .git, .github, e2e, ci, ...).
#
# Solo lo usa el job de Behat: el kit no corre el PHPUnit del core, así que se instala con
# --no-init y se inicializa únicamente Behat. El config.php de moodle-plugin-ci trae
# $CFG->behat_faildump_path (capturas y HTML de cada fallo); el script borra esa línea porque
# el kit no guarda capturas.
#
# Uso: plugin-ci-install.sh            (necesita DB_*, MOODLE_BRANCH, MOODLE_PLUGIN_CI_CONSTRAINT)
# Variables opcionales: DB_PORT (se pasa como --db-port), MOODLE_CI_ROOT (default $RUNNER_TEMP o /tmp), MOODLE_PLUGIN_CI_NO_INIT=1
# (no inicializa ni Behat).
set -euo pipefail

WORKSPACE="${GITHUB_WORKSPACE:-$(pwd)}"
ROOT="${MOODLE_CI_ROOT:-${RUNNER_TEMP:-/tmp}/moodle-ci}"
CI_DIR="$ROOT/ci"
SRC="$ROOT/plugin-src"
MOODLE="$ROOT/moodle"
DATA="$ROOT/moodledata"
mkdir -p "$ROOT"

if [ ! -x "$CI_DIR/bin/moodle-plugin-ci" ]; then
  composer create-project -n --no-dev --prefer-dist moodlehq/moodle-plugin-ci "$CI_DIR" \
    "${MOODLE_PLUGIN_CI_CONSTRAINT:-^4}"
fi
[ -n "${GITHUB_PATH:-}" ] && echo "$CI_DIR/bin" >> "$GITHUB_PATH"
export PATH="$CI_DIR/bin:$PATH"

rm -rf "$SRC"
mkdir -p "$SRC"
tar -C "$WORKSPACE" \
  --exclude=./.git --exclude=./.github --exclude=./.specify --exclude=./e2e \
  --exclude=./node_modules --exclude=./reports --exclude=./ci --exclude=./moodle \
  --exclude=./moodledata --exclude=./moodle-core --exclude=./vendor \
  -cf - . | tar -C "$SRC" -xf -

ARGS=(install --plugin "$SRC" --moodle "$MOODLE" --data "$DATA"
  --db-host="${DB_HOST:-127.0.0.1}" --db-user="${DB_USER:-root}" --db-pass="${DB_PASS:-}"
  --no-plugin-node --no-init)
# Puerto de la base de datos: moodle-plugin-ci usa el del motor por defecto si no se le pasa.
[ -n "${DB_PORT:-}" ] && ARGS+=(--db-port="$DB_PORT")

# `install` hace `npm install grunt` en el directorio actual: se corre desde $ROOT (con un
# package.json mínimo) para no dejar node_modules/ en el checkout ni subir a un package.json ajeno.
[ -f "$ROOT/package.json" ] || echo '{ "private": true }' > "$ROOT/package.json"
cd "$ROOT"

# moodle-plugin-ci lee DB (mysqli | mariadb | pgsql) y MOODLE_BRANCH del entorno.
# También lee NODE_VERSION: el workflow lo fija en la versión de Playwright (Node 26), pero
# `npx grunt ignorefiles` del core exige el Node de su .nvmrc (Moodle 5.3: >=22.11 <23) y
# falla con "Node version not satisfied". Se quita NODE_VERSION para que use el .nvmrc de
# Moodle vía nvm (NVM_DIR viene en los runners ubuntu-latest).
env -u NODE_VERSION \
  DB="${DB:-${DB_TYPE:-mysqli}}" MOODLE_BRANCH="${MOODLE_BRANCH:-MOODLE_503_STABLE}" \
  moodle-plugin-ci "${ARGS[@]}"

if [ -f "$MOODLE/public/lib/setup.php" ]; then
  PUBLIC="$MOODLE/public"
else
  PUBLIC="$MOODLE"
fi
# Sin capturas de Behat: Moodle solo guarda capturas/HTML de fallos si behat_faildump_path existe.
sed -i '/behat_faildump_path/d' "$MOODLE/config.php"
if [ "${MOODLE_PLUGIN_CI_NO_INIT:-0}" != 1 ]; then
  php "$PUBLIC/admin/tool/behat/cli/init.php"
fi
COMPONENT="$(sed -n "s/.*\$plugin->component[[:space:]]*=[[:space:]]*['\"]\([a-z0-9_]*\)['\"].*/\1/p" "$SRC/version.php" | head -n 1)"

echo "MOODLE_DIR=$MOODLE"
echo "MOODLE_PUBLIC_DIR=$PUBLIC"
echo "MOODLE_PLUGIN_COMPONENT=$COMPONENT"
if [ -n "${GITHUB_ENV:-}" ]; then
  {
    echo "MOODLE_DIR=$MOODLE"
    echo "MOODLE_PUBLIC_DIR=$PUBLIC"
    echo "MOODLE_PLUGIN_COMPONENT=$COMPONENT"
  } >> "$GITHUB_ENV"
fi

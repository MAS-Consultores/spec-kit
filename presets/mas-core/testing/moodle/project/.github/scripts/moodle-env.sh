#!/usr/bin/env bash
# Detecta el layout del repo, localiza (o clona) el core de Moodle y exporta:
#   MOODLE_LAYOUT      public | classic | plugins | plugin
#   MOODLE_DIR         raíz del core: config.php, lib/, vendor/, admin/cli/ (Moodle 5.x)
#   MOODLE_PUBLIC_DIR  docroot web: public/ en Moodle 5.x; igual a MOODLE_DIR en layout clásico
#   MOODLE_PLUGIN_COMPONENT  (solo layout plugin) p. ej. local_ejemplo, mod_foo
#
# Casos (en este orden):
#   a) public   El checkout ES un Moodle 5.x   → public/lib/setup.php            → no clona
#   b) classic  El checkout ES un Moodle 3/4   → lib/setup.php en la raíz        → no clona
#   c) plugin   El checkout es UN plugin       → version.php con $plugin->component
#               → no clona (integración y Behat usan moodle-plugin-ci), salvo --with-core
#   d) plugins  El checkout trae local/* o public/local/* y/o una app propia → clona el core
#
# Antes se tomaba cualquier version.php en la raíz como "Moodle clásico", así que un repo de
# plugin único terminaba con composer install sobre el plugin y sin core. Ahora se mira
# lib/setup.php para el core y $plugin->component para el plugin.
#
# Uso: moodle-env.sh [--with-core]
# Variables: MOODLE_BRANCH (default @@MOODLE_BRANCH@@), GITHUB_WORKSPACE (default cwd).
# Si GITHUB_ENV existe, además persiste las variables para los siguientes steps.
set -euo pipefail

MOODLE_BRANCH="${MOODLE_BRANCH:-@@MOODLE_BRANCH@@}"
WORKSPACE="${GITHUB_WORKSPACE:-$(pwd)}"
WITH_CORE=0
if [ "${1:-}" = "--with-core" ]; then
  WITH_CORE=1
fi

MOODLE_PLUGIN_COMPONENT=""

clone_core() {
  MOODLE_DIR="$WORKSPACE/moodle-core"
  if [ ! -d "$MOODLE_DIR" ]; then
    echo "Clonando moodle/moodle@$MOODLE_BRANCH en $MOODLE_DIR"
    git clone --depth 1 --branch "$MOODLE_BRANCH" https://github.com/moodle/moodle.git "$MOODLE_DIR"
  fi
  if [ -f "$MOODLE_DIR/public/version.php" ]; then
    MOODLE_PUBLIC_DIR="$MOODLE_DIR/public"
  else
    MOODLE_PUBLIC_DIR="$MOODLE_DIR"
  fi
}

# shellcheck disable=SC2016  # el $ es literal (texto PHP)
if [ -f "$WORKSPACE/public/lib/setup.php" ]; then
  MOODLE_LAYOUT="public"
  MOODLE_DIR="$WORKSPACE"
  MOODLE_PUBLIC_DIR="$WORKSPACE/public"
  echo "El checkout ya es un Moodle 5.x (public/); no se clona el core."
elif [ -f "$WORKSPACE/lib/setup.php" ] && [ -f "$WORKSPACE/version.php" ]; then
  MOODLE_LAYOUT="classic"
  MOODLE_DIR="$WORKSPACE"
  MOODLE_PUBLIC_DIR="$WORKSPACE"
  echo "El checkout ya es un Moodle sin public/ separado; no se clona el core."
elif [ -f "$WORKSPACE/version.php" ] && grep -Eq '\$plugin->component[[:space:]]*=' "$WORKSPACE/version.php"; then
  MOODLE_LAYOUT="plugin"
  MOODLE_PLUGIN_COMPONENT="$(sed -n "s/.*\$plugin->component[[:space:]]*=[[:space:]]*['\"]\([a-z0-9_]*\)['\"].*/\1/p" "$WORKSPACE/version.php" | head -n 1 || true)"
  echo "El checkout es un plugin único (${MOODLE_PLUGIN_COMPONENT:-componente sin leer})."
  if [ "$WITH_CORE" = 1 ]; then
    clone_core
  else
    MOODLE_DIR=""
    MOODLE_PUBLIC_DIR=""
    echo "Integración y Behat usan moodle-plugin-ci, que instala su propio core."
  fi
else
  MOODLE_LAYOUT="plugins"
  clone_core
fi

echo "MOODLE_LAYOUT=$MOODLE_LAYOUT"
echo "MOODLE_DIR=$MOODLE_DIR"
echo "MOODLE_PUBLIC_DIR=$MOODLE_PUBLIC_DIR"
[ -n "$MOODLE_PLUGIN_COMPONENT" ] && echo "MOODLE_PLUGIN_COMPONENT=$MOODLE_PLUGIN_COMPONENT"

if [ -n "${GITHUB_ENV:-}" ]; then
  {
    echo "MOODLE_LAYOUT=$MOODLE_LAYOUT"
    echo "MOODLE_DIR=$MOODLE_DIR"
    echo "MOODLE_PUBLIC_DIR=$MOODLE_PUBLIC_DIR"
    echo "MOODLE_PLUGIN_COMPONENT=$MOODLE_PLUGIN_COMPONENT"
    if [ "$MOODLE_LAYOUT" = "plugin" ] && [ "$WITH_CORE" = 0 ]; then
      echo "LOCAL_PLUGIN_COUNT=0"
    fi
  } >> "$GITHUB_ENV"
fi

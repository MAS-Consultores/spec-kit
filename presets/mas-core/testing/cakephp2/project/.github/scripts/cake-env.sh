#!/usr/bin/env bash
# Localiza el layout CakePHP 2 y exporta:
#   CAKE_ROOT   raíz del proyecto (donde está Console/ o app/)
#   CAKE_BIN    ruta al ejecutable Console/cake
#   APP_PATH    carpeta app/
#   WEBROOT     docroot (app/webroot)
#
# Casos:
#   a) Repo estándar Cake 2: Console/cake + app/
#   b) app/ en la raíz con Console dentro de app/
set -euo pipefail

WORKSPACE="${GITHUB_WORKSPACE:-$(pwd)}"

CAKE_ROOT=""
CAKE_BIN=""
APP_PATH=""
WEBROOT=""

if [ -f "$WORKSPACE/Console/cake" ] && [ -d "$WORKSPACE/app" ]; then
  CAKE_ROOT="$WORKSPACE"
  CAKE_BIN="$WORKSPACE/Console/cake"
  APP_PATH="$WORKSPACE/app"
  WEBROOT="$WORKSPACE/app/webroot"
elif [ -f "$WORKSPACE/app/Console/cake" ] && [ -d "$WORKSPACE/app" ]; then
  CAKE_ROOT="$WORKSPACE"
  CAKE_BIN="$WORKSPACE/app/Console/cake"
  APP_PATH="$WORKSPACE/app"
  WEBROOT="$WORKSPACE/app/webroot"
elif [ -f "$WORKSPACE/Console/cake" ]; then
  CAKE_ROOT="$WORKSPACE"
  CAKE_BIN="$WORKSPACE/Console/cake"
  APP_PATH="$WORKSPACE/app"
  WEBROOT="$WORKSPACE/app/webroot"
else
  echo "No se encontró Console/cake. ¿Es un proyecto CakePHP 2?" >&2
  exit 1
fi

chmod +x "$CAKE_BIN" 2>/dev/null || true

echo "CAKE_ROOT=$CAKE_ROOT"
echo "CAKE_BIN=$CAKE_BIN"
echo "APP_PATH=$APP_PATH"
echo "WEBROOT=$WEBROOT"

if [ -n "${GITHUB_ENV:-}" ]; then
  {
    echo "CAKE_ROOT=$CAKE_ROOT"
    echo "CAKE_BIN=$CAKE_BIN"
    echo "APP_PATH=$APP_PATH"
    echo "WEBROOT=$WEBROOT"
  } >> "$GITHUB_ENV"
fi

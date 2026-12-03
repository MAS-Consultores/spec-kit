#!/usr/bin/env bash
# Ejecuta un script CLI del core sin importar el layout del árbol Moodle.
# En Moodle 5.x admin/cli/ vive FUERA de public/ (en MOODLE_DIR); admin/tool/*/cli
# vive DENTRO de public/ (MOODLE_PUBLIC_DIR). Este wrapper busca en ambos.
#
# Uso: moodle-cli.sh <ruta-relativa-cli> [args...]
#   moodle-cli.sh admin/cli/install_database.php --agree-license ...
#   moodle-cli.sh admin/tool/phpunit/cli/init.php
#
# Requiere MOODLE_DIR y/o MOODLE_PUBLIC_DIR exportados (ver moodle-env.sh).
set -uo pipefail

if [ "$#" -lt 1 ]; then
  echo "Uso: $0 <admin/cli/script.php> [argumentos...]" >&2
  exit 2
fi

script="$1"
shift

for root in "${MOODLE_DIR:-}" "${MOODLE_PUBLIC_DIR:-}"; do
  [ -z "$root" ] && continue
  if [ -f "$root/$script" ]; then
    echo "Ejecutando $root/$script"
    exec php "$root/$script" "$@"
  fi
done

echo "No se encontró $script en MOODLE_DIR='${MOODLE_DIR:-}' ni MOODLE_PUBLIC_DIR='${MOODLE_PUBLIC_DIR:-}'." >&2
exit 1

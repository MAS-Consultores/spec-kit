#!/usr/bin/env bash
# H15. A Moodle plugin that already exists needs a db/upgrade.php step when the
# PR changes its db/install.xml and bumps version.php.
#
# install.xml only runs on a fresh install. A site that already has the plugin
# runs xmldb_<plugin>_upgrade() from db/upgrade.php up to the new version; with
# no step there, the new table or field never reaches that site (the kit's tests
# install from scratch, so they do not see it).
#
# For each changed <plugin>/db/install.xml (repo root too, for a single-plugin
# repo):
#   - <plugin>/version.php added in this diff: new plugin, install.xml is enough;
#   - version.php not changed: AVISO (if the change touches tables, bump the
#     version and add the step);
#   - version.php changed: <plugin>/db/upgrade.php must be in the diff and name
#     the new $plugin->version (upgrade_plugin_savepoint(true, <version>, ...)).
#     Otherwise BLOQUEA.
# "mas-hygiene: sin-upgrade <motivo>" in version.php turns the block into
# INFORMA (for example a plugin that was never deployed). Same behaviour as
# check-moodle-upgrade.ps1.
set -eu

names=""
added=""
root="."
while [ "$#" -gt 0 ]; do
  case "$1" in
    --names) names=$2; shift 2 ;;
    --added) added=$2; shift 2 ;;
    --root) root=$2; shift 2 ;;
    *) echo "argumento no reconocido: $1" >&2; exit 2 ;;
  esac
done
if [ -z "$names" ]; then
  echo "uso: check-moodle-upgrade.sh --names names.txt [--added added.txt] [--root .]" >&2
  exit 2
fi

in_list() {
  # in_list <path> <file>: exact line match, CRLF tolerant.
  [ -n "$2" ] && [ -f "$2" ] && tr -d '\r' < "$2" | grep -Fxq -- "$1"
}

fail=0
while IFS= read -r path || [ -n "$path" ]; do
  path=${path%$'\r'}
  case "/$path" in
    */db/install.xml) ;;
    *) continue ;;
  esac
  case "/$path" in
    */vendor/*|*/node_modules/*|/moodle-core/*|*/.*/*) continue ;;
  esac
  dir=${path%db/install.xml}
  version_rel="${dir}version.php"
  upgrade_rel="${dir}db/upgrade.php"
  label=${dir%/}
  [ -n "$label" ] || label="(raíz)"
  if in_list "$version_rel" "$added"; then
    echo "INFORMA: ${label}: plugin nuevo, install.xml basta" >&2
    continue
  fi
  if ! in_list "$version_rel" "$names"; then
    echo "AVISO: ${path} cambió sin subir ${version_rel}; si el cambio toca tablas o campos, sube la versión y agrega el paso en ${upgrade_rel}" >&2
    continue
  fi
  version_file="$root/$version_rel"
  version=""
  if [ -f "$version_file" ]; then
    version=$(tr -d '\r' < "$version_file" | sed -n 's/^[[:space:]]*\$plugin->version[[:space:]]*=[[:space:]]*\([0-9][0-9.]*\).*/\1/p' | head -n 1)
  fi
  if [ -f "$version_file" ] && grep -q 'mas-hygiene: sin-upgrade' "$version_file"; then
    echo "INFORMA: ${label}: sin paso de upgrade por marcador mas-hygiene: sin-upgrade en ${version_rel}" >&2
    continue
  fi
  upgrade_file="$root/$upgrade_rel"
  if ! in_list "$upgrade_rel" "$names" || [ ! -f "$upgrade_file" ]; then
    echo "BLOQUEA: ${path} y ${version_rel} cambiaron sin paso en ${upgrade_rel}: en un sitio con el plugin ya instalado la tabla o el campo nuevo no se crea. Agrega xmldb_*_upgrade() con \$dbman y upgrade_plugin_savepoint(true, ${version:-<versión>}, ...)" >&2
    fail=1
    continue
  fi
  if [ -n "$version" ] && ! grep -Fq -- "$version" "$upgrade_file"; then
    echo "BLOQUEA: ${upgrade_rel} no tiene un paso para la versión ${version} de ${version_rel} (upgrade_plugin_savepoint(true, ${version}, ...))" >&2
    fail=1
    continue
  fi
  echo "OK: ${label}: install.xml, version.php y db/upgrade.php (${version:-?}) van juntos" >&2
done < "$names"

exit "$fail"

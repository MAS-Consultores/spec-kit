#!/usr/bin/env bash
# Modularization hygiene (warning only, never fails). Lists the shared starter
# files a PR modifies: auth, base config, layouts, shared UI, build config.
# shared_globs in .specify/hygiene.yml holds the stack's list. Feature code goes
# in its own module; a shared file changes only for the wiring the spec needs,
# and the PR body says why. Same behaviour as check-shared-files.ps1.
#   check-shared-files.sh --config .specify/hygiene.yml --modified modified.txt
# modified.txt: git diff --diff-filter=M --name-only <base>..HEAD
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
# shellcheck disable=SC1091
. "$here/hygiene-lib.sh"

config=".specify/hygiene.yml"
modified=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --config) config=$2; shift 2 ;;
    --modified) modified=$2; shift 2 ;;
    *) echo "argumento no reconocido: $1" >&2; exit 2 ;;
  esac
done
if [ -z "$modified" ] || [ ! -f "$modified" ]; then
  echo "uso: check-shared-files.sh --config .specify/hygiene.yml --modified modified.txt" >&2
  exit 2
fi
globs=""
[ ! -f "$config" ] || globs=$(hygiene_yaml_list shared_globs "$config" || true)
if [ -z "$globs" ]; then
  echo "INFORMA: shared_globs vacio; no se revisan archivos compartidos"
  exit 0
fi
# The globs are case patterns ("*" spans "/"), never filename expansion.
set -f
count=0
hits=""
while IFS= read -r path || [ -n "$path" ]; do
  path=${path%$'\r'}
  [ -n "$path" ] || continue
  for glob in $globs; do
    # shellcheck disable=SC2254
    case "$path" in
      $glob)
        count=$((count + 1))
        hits="${hits}  - ${path}
"
        break
        ;;
    esac
  done
done < "$modified"
if [ "$count" -eq 0 ]; then
  echo "OK: el PR no modifica archivos compartidos del starter"
  exit 0
fi
echo "AVISO: el PR modifica ${count} archivo(s) compartido(s) del starter (no bloquea):"
printf '%s' "$hits"
echo "  Deja la logica nueva en el modulo de la feature; en estos archivos solo el cableado que pide el spec, y explica el porque en el cuerpo del PR."
exit 0

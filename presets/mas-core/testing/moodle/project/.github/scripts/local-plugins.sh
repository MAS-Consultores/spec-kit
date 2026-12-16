#!/usr/bin/env bash
# Descubre plugins locales del repo: public/local/<plugin> (Moodle 5.x) o local/<plugin> (layout clásico).
#
# Uso:
#   local-plugins.sh list     → una ruta por plugin con version.php (relativa al cwd)
#   local-plugins.sh names    → solo el nombre (basename) de cada plugin
#   local-plugins.sh phpunit  → plugins que tienen tests/*_test.php
#   local-plugins.sh behat    → plugins que tienen tests/behat/*.feature
#
# Ejecutar siempre desde la raíz del repositorio.
set -euo pipefail
shopt -s nullglob

plugin_roots() {
  local root
  for root in public/local local; do
    if [[ -d "$root" ]]; then
      printf '%s\n' "$root"
    fi
  done
}

# Imprime una ruta por plugin que tenga version.php (componente Moodle).
list_local_plugins() {
  local root dir
  while IFS= read -r root; do
    for dir in "$root"/*/; do
      [[ -d "$dir" ]] || continue
      [[ -f "${dir}version.php" ]] || continue
      printf '%s\n' "${dir%/}"
    done
  done < <(plugin_roots)
}

plugin_name() {
  basename "$1"
}

has_phpunit_tests() {
  local dir="$1"
  [[ -d "$dir/tests" ]] || return 1
  # -print -quit: find corta en el primer hallazgo. Sin eso, con pipefail, grep -q cierra
  # la tubería antes de que find termine, find recibe SIGPIPE (141) y la función da
  # "sin tests" de forma intermitente cuando el plugin tiene muchos archivos.
  [[ -n "$(find "$dir/tests" -type f \( -name '*_test.php' -o -name '*Test.php' \) -print -quit)" ]]
}

has_behat_tests() {
  local dir="$1"
  [[ -d "$dir/tests/behat" ]] || return 1
  [[ -n "$(find "$dir/tests/behat" -type f -name '*.feature' -print -quit)" ]]
}

cmd="${1:-list}"
case "$cmd" in
  list) list_local_plugins ;;
  names)
    while IFS= read -r p; do
      plugin_name "$p"
    done < <(list_local_plugins)
    ;;
  phpunit)
    while IFS= read -r p; do
      has_phpunit_tests "$p" && printf '%s\n' "$p"
    done < <(list_local_plugins)
    ;;
  behat)
    while IFS= read -r p; do
      has_behat_tests "$p" && printf '%s\n' "$p"
    done < <(list_local_plugins)
    ;;
  *)
    echo "Uso: $0 {list|names|phpunit|behat}" >&2
    exit 1
    ;;
esac

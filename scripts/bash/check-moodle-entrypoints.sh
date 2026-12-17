#!/usr/bin/env bash
# H9. New Moodle entry PHP must require login, or declare why it is public.
#
# A web entrypoint is a PHP file that a browser can request directly. These are
# NOT entrypoints and are skipped:
#   - files under classes/, db/, lang/, tests/, amd/, templates/, backup/,
#     vendor/ or node_modules/ at any depth, including the repo root of a
#     single-plugin repo (classes/x.php);
#   - files under a dot directory (.github/, .specify/): CI helpers are not
#     deployed;
#   - library includes guarded with defined('MOODLE_INTERNAL') || die(); that do
#     not load config.php (version.php, lib.php, settings.php, ...);
#   - lib.php and locallib.php that do not load config.php: Moodle's library
#     files, included by core. moodle-cs (moodle.Files.MoodleInternal) rejects a
#     MOODLE_INTERNAL guard in a file that only declares functions, so the guard
#     cannot be required there;
#   - CLI scripts that define CLI_SCRIPT.
# Anything else must call require_login(), require_capability(), or carry the
# marker "mas-hygiene: public" with the reason.
set -eu

names=""
root=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --names) names=$2; shift 2 ;;
    --root) root=$2; shift 2 ;;
    *) echo "argumento no reconocido: $1" >&2; exit 2 ;;
  esac
done

guard_re="defined[[:space:]]*\([[:space:]]*['\"]MOODLE_INTERNAL['\"][[:space:]]*\)[[:space:]]*(\|\||or)[[:space:]]*die"
config_re="require(_once)?[[:space:](]*.*config\.php"
cli_re="define[[:space:]]*\([[:space:]]*['\"]CLI_SCRIPT['\"]"

fail=0
while IFS= read -r path || [ -n "$path" ]; do
  path=${path%$'\r'}
  [ -n "$path" ] || continue
  case "$path" in
    *.php) ;;
    *) continue ;;
  esac
  case "/$path" in
    */classes/*|*/db/*|*/lang/*|*/tests/*|*/amd/*|*/templates/*|*/backup/*|*/vendor/*|*/node_modules/*|*/.*/*) continue ;;
  esac
  file="$path"
  if [ -n "$root" ]; then
    file="$root/$path"
  fi
  if [ ! -f "$file" ]; then
    echo "no se puede leer ${path}" >&2
    fail=1
    continue
  fi
  if grep -Eq 'require_login[[:space:]]*\(|require_capability[[:space:]]*\(|mas-hygiene: public' "$file"; then
    continue
  fi
  if grep -Eq "$cli_re" "$file"; then
    continue
  fi
  if grep -Eq "$guard_re" "$file" && ! grep -Eq "$config_re" "$file"; then
    continue
  fi
  case "${path##*/}" in
    lib.php|locallib.php)
      if ! grep -Eq "$config_re" "$file"; then
        continue
      fi
      ;;
  esac
  echo "entrypoint sin require_login ni declaración pública: ${path}" >&2
  fail=1
done < "$names"

exit "$fail"

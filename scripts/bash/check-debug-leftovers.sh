#!/usr/bin/env bash
# H13. Debug on added lines blocks. Deleting protected files informs.
# Not counted: whole-line comments, configuration files (*.json, *.yml, eslint/tsconfig
# and other *.config.* files) and `exit(` in framework entry points (artisan,
# public/index.php, webroot/index.php, Cake *.ini.php guards).
# Skips the hygiene scripts, Markdown, the .specify/ tree, and
# debug_leftovers_exclude from hygiene.yml. Moodle stacks (entrypoint_kind:
# moodle) also skip Moodle core (moodle-core/ and size_excludes) and accept the
# mandatory `defined('MOODLE_INTERNAL') || die();` guard in their own code.
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
# shellcheck disable=SC1091
. "$here/hygiene-lib.sh"

diff=""
protected=""
config=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --diff) diff=$2; shift 2 ;;
    --deleted) protected=$2; shift 2 ;;
    --config) config=$2; shift 2 ;;
    *) echo "argumento no reconocido: $1" >&2; exit 2 ;;
  esac
done

excludes=""
moodle=0
if [ -n "$config" ] && [ -f "$config" ]; then
  excludes=$(hygiene_yaml_list debug_leftovers_exclude "$config" || true)
  if [ "$(hygiene_yaml_value entrypoint_kind "$config")" = "moodle" ]; then
    moodle=1
    excludes="$excludes
$(hygiene_yaml_list size_excludes "$config" || true)"
  fi
fi
moodle_guard='^[[:space:]]*defined[[:space:]]*\([[:space:]]*['"'"'"]MOODLE_INTERNAL['"'"'"][[:space:]]*\)[[:space:]]*(\|\||or)[[:space:]]*die[[:space:]]*(\([[:space:]]*\))?[[:space:]]*;[[:space:]]*$'

debug_skip() {
  path=$1
  case "$path" in
    "") return 1 ;;
    *.md|.specify|.specify/*|*/.specify|*/.specify/*) return 0 ;;
    moodle-core/*|*/moodle-core/*) return 0 ;;
    check-debug-leftovers.sh|check-debug-leftovers.ps1|*/check-debug-leftovers.sh|*/check-debug-leftovers.ps1) return 0 ;;
    *.json|*.jsonc|*.json5|*.yml|*.yaml|*.toml|*.ini|*.cfg|*.lock) return 0 ;;
    eslint.config.*|*/eslint.config.*|.eslintrc*|*/.eslintrc*|*.config.js|*.config.mjs|*.config.cjs|*.config.ts|*.config.mts) return 0 ;;
    scripts/bash/check-*.sh|scripts/powershell/check-*.ps1|*/scripts/bash/check-*.sh|*/scripts/powershell/check-*.ps1) return 0 ;;
  esac
  if [ -n "$excludes" ]; then
    # shellcheck disable=SC2086
    set -f
    # shellcheck disable=SC2086
    if hygiene_excluded "$path" $excludes; then
      set +f
      return 0
    fi
    set +f
  fi
  return 1
}

# Entry points where `exit(` is the framework's own code, not a leftover.
exit_allowed() {
  case "$1" in
    artisan|*/artisan|public/index.php|*/public/index.php|webroot/index.php|*/webroot/index.php|*.ini.php) return 0 ;;
  esac
  return 1
}

debug_pattern='(^|[^A-Za-z0-9_$>:.\\])(var_dump|print_r|var_export|error_log|dd|dump|debug|pr|ray|die|exit)[[:space:]]*\(|(^|[^A-Za-z0-9_.])console\.(log|debug|trace)[[:space:]]*\(|(^|[^A-Za-z0-9_$-])debugger([^A-Za-z0-9_$]|$)'

fail=0
file=""
if [ -n "$diff" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      "+++ "*)
        file=${line#+++ }
        file=${file%%$'\t'*}
        case "$file" in
          b/*) file=${file#b/} ;;
        esac
        case "$file" in
          /dev/null) file="" ;;
        esac
        continue
        ;;
      +++*) continue ;;
      +*)
        if debug_skip "$file"; then
          continue
        fi
        # A whole-line comment is not code.
        if printf '%s\n' "${line#+}" | grep -Eq '^[[:space:]]*(//|/\*|\*|#)'; then
          continue
        fi
        if [ "$moodle" -eq 1 ] && printf '%s\n' "${line#+}" | grep -Eq "$moodle_guard"; then
          continue
        fi
        # A call only counts when the name is not part of a longer word or a
        # method/static call: `array(` and `$log->debug(` are not leftovers.
        hit=$(printf '%s\n' "${line#+}" | grep -oE "$debug_pattern" | head -n 1 || true)
        if [ -n "$hit" ]; then
          hit=$(printf '%s' "$hit" | sed -E 's/^[^A-Za-z_]+//; s/[[:space:]]+//g; s/[^A-Za-z_(.]+$//')
          if [ "$hit" = "exit(" ] && exit_allowed "$file"; then
            continue
          fi
          echo "MAS-DEBUG ${hit} ${line}" >&2
          fail=1
        fi
        ;;
    esac
  done < "$diff"
fi

if [ -n "$protected" ]; then
  while IFS= read -r path; do
    [ -n "$path" ] || continue
    case "$path" in
      .env.example|.dockerignore|.gitignore|.github|".github/"*|.github/*)
        echo "INFORMA: se borró un archivo protegido: ${path}" >&2
        ;;
    esac
  done < "$protected"
fi

exit "$fail"

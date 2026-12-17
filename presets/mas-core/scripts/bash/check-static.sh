#!/usr/bin/env bash
# Static analysis gates listed in static_gates of .specify/hygiene.yml. They
# block in every stack (legacy too): phpcs only counts the lines a change adds,
# and Larastan has a baseline for inherited code that a change may only shrink.
#   phpcs     the project's phpcs.xml.dist / phpcs.xml, else .specify/templates/phpcs.xml,
#             on the changed PHP files (--names). With --diff only added lines count;
#             without it every finding counts.
#   larastan  vendor/bin/phpstan analyse with phpstan.neon.dist (level 6 or higher).
#             With --diff, new entries in phpstan-baseline.neon fail (only the
#             commit that adds the baseline may fill it, and never for files that
#             commit adds).
#   tsc       tsc --noEmit -p for each tsc_projects entry (default tsconfig.json).
#             With --names, an error in a file the change does not touch is
#             HEREDADO (inherited starter code, K3) and informs; errors in changed
#             files block. Without --names (push to main, audit) every error counts.
# A gate that cannot run fails: code that was not analysed is not clean.
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
# shellcheck disable=SC1091
. "$here/hygiene-lib.sh"

config=""
names=""
diff=""
root="."
only=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --config) config=$2; shift 2 ;;
    --names) names=$2; shift 2 ;;
    --diff) diff=$2; shift 2 ;;
    --root) root=$2; shift 2 ;;
    --only) only=$2; shift 2 ;;
    *) echo "argumento no reconocido: $1" >&2; exit 2 ;;
  esac
done
[ -n "$config" ] || config="$root/.specify/hygiene.yml"
if [ ! -f "$config" ]; then
  echo "falta ${config}" >&2
  exit 2
fi
abs_root=$(CDPATH= cd -- "$root" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
# A names list written on Windows ends its lines with CRLF; keep the paths exact.
if [ -n "$names" ] && [ -f "$names" ] && grep -q "$(printf '\r')" "$names"; then
  tr -d '\r' < "$names" > "$work/names.lf"
  names="$work/names.lf"
fi
failed=0
summary=""

gates=$(hygiene_yaml_list static_gates "$config" || true)
if [ -n "$only" ]; then
  gates=$(printf '%s\n' "$gates" | grep -Fx "$only" || true)
fi
if [ -z "$gates" ]; then
  echo "INFORMA: static_gates vacio en ${config}; no hay gates estaticos que correr"
  exit 0
fi

resolve_tool() {
  for candidate in "$abs_root/vendor/bin/$1" "$abs_root/node_modules/.bin/$1"; do
    if [ -x "$candidate" ]; then
      printf '%s' "$candidate"
      return 0
    fi
  done
  command -v "$1" 2>/dev/null || true
}

note() {
  summary="${summary}${summary:+, }$1"
}

gate_failed() {
  echo "$1" >&2
  if [ -n "${2:-}" ] && [ -s "$2" ]; then
    sed -n '1,30p' "$2" >&2
  fi
  failed=1
}

# 0 when the diff adds line $2 of file $1 (always 0 without --diff).
added_line() {
  [ -n "$diff" ] || return 0
  awk -v file="$1" -v want="$2" '
    /^\+\+\+ / { cur = $2; sub(/^b\//, "", cur); next }
    /^@@/ { if (match($0, /\+[0-9]+/)) start = substr($0, RSTART + 1, RLENGTH - 1) + 0; next }
    cur == file && /^\+/ { if (start == want) found = 1; start++; next }
    cur == file && /^ / { start++ }
    END { exit found ? 0 : 1 }
  ' "$diff"
}

relative() {
  rel=${1#"$abs_root"/}
  rel=${rel#./}
  printf '%s' "$rel"
}

run_phpcs() {
  : > "$work/php"
  if [ -n "$names" ]; then
    excludes=$(hygiene_yaml_list size_excludes "$config" || true)
    while IFS= read -r path; do
      [ -n "$path" ] || continue
      [ -f "$abs_root/$path" ] || continue
      case "$path" in
        *.blade.php) continue ;;
        moodle-core/*|*/moodle-core/*|.specify/*|.github/*|vendor/*|*/vendor/*|node_modules/*) continue ;;
        *.php) ;;
        *) continue ;;
      esac
      set -f
      # shellcheck disable=SC2086
      if [ -n "$excludes" ] && hygiene_excluded "$path" $excludes; then
        set +f
        continue
      fi
      set +f
      printf '%s\n' "$abs_root/$path" >> "$work/php"
    done < "$names"
    if [ ! -s "$work/php" ]; then
      note "phpcs sin archivos PHP en el cambio"
      return 0
    fi
  fi
  phpcs_bin=$(resolve_tool phpcs)
  if [ -z "$phpcs_bin" ]; then
    gate_failed "falta phpcs: el gate phpcs es obligatorio (composer require --dev squizlabs/php_codesniffer, o moodlehq/moodle-cs en Moodle)"
    note "phpcs no corrio"
    return 0
  fi
  ruleset=""
  for candidate in phpcs.xml.dist phpcs.xml .phpcs.xml.dist .phpcs.xml; do
    if [ -f "$abs_root/$candidate" ]; then ruleset="$abs_root/$candidate"; break; fi
  done
  [ -n "$ruleset" ] || ruleset="$abs_root/.specify/templates/phpcs.xml"
  if [ ! -f "$ruleset" ]; then
    gate_failed "falta el ruleset de phpcs (.specify/templates/phpcs.xml o phpcs.xml.dist)"
    note "phpcs no corrio"
    return 0
  fi
  set --
  if [ -s "$work/php" ]; then
    while IFS= read -r target; do set -- "$@" "$target"; done < "$work/php"
  else
    set -- "$abs_root"
  fi
  set +e
  (cd "$abs_root" && "$phpcs_bin" -q -s --no-colors --report=emacs --standard="$ruleset" "$@") > "$work/phpcs.out" 2>&1
  rc=$?
  set -e
  # phpcs 3: 0 clean, 1 or 2 findings. phpcs 4 is a bitmask: 1 fixable, 2 not
  # fixable, 3 both (K10). Anything above 3 (phpcs 4: 16 = could not run), or a
  # ruleset error in the output, did not measure.
  if [ "$rc" -gt 3 ] || grep -qE '^ERROR: |is not installed|Referenced sniff' "$work/phpcs.out"; then
    gate_failed "phpcs no pudo medir el cambio (exit ${rc}):" "$work/phpcs.out"
    note "phpcs no corrio"
    return 0
  fi
  count=0
  # "/abs/file.php:12:5: error - Message (Sniff.Code)"
  while IFS= read -r row; do
    file=${row%%:*}
    rest=${row#*:}
    line=${rest%%:*}
    case "$line" in ''|*[!0-9]*) continue ;; esac
    file=$(relative "$file")
    if added_line "$file" "$line"; then
      echo "phpcs: ${file}:${line}:${rest#*:}" >&2
      count=$((count + 1))
    fi
  done < "$work/phpcs.out"
  if [ "$count" -gt 0 ]; then
    failed=1
    note "phpcs ${count} hallazgo(s)"
  else
    note "phpcs ok"
  fi
}

# Added baseline entries. A new baseline file (adoption) may list inherited code,
# but not files the same change adds.
baseline_growth() {
  [ -n "$diff" ] || return 0
  awk '
    /^--- / { from = $2; next }
    /^\+\+\+ / {
      cur = $2; sub(/^b\//, "", cur)
      if (from == "/dev/null") added[cur] = 1
      newfile = (from == "/dev/null")
      inbase = (cur ~ /(^|\/)phpstan-baseline\.neon$/)
      if (inbase) basenew = newfile
      lastremoved = -1
      next
    }
    !inbase { next }
    /^-[[:space:]]*count:[[:space:]]*[0-9]+/ { v = $0; sub(/.*count:[[:space:]]*/, "", v); lastremoved = v + 0; next }
    /^\+/ {
      row = substr($0, 2)
      if (basenew) {
        if (row ~ /path:/) { p = row; sub(/.*path:[[:space:]]*/, "", p); gsub(/["'\'']/, "", p); paths[p] = 1 }
        next
      }
      if (row ~ /message:|path:|identifier:/) { print "entrada nueva: " row; next }
      if (row ~ /count:[[:space:]]*[0-9]+/) {
        v = row; sub(/.*count:[[:space:]]*/, "", v)
        if (lastremoved < 0 || v + 0 > lastremoved) print "count sube: " row
        lastremoved = -1
      }
    }
    END { for (p in paths) if (p in added) print "archivo nuevo en la baseline: " p }
  ' "$diff"
}

run_larastan() {
  neon=""
  for candidate in phpstan.neon.dist phpstan.neon phpstan.dist.neon; do
    if [ -f "$abs_root/$candidate" ]; then neon="$candidate"; break; fi
  done
  if [ -z "$neon" ]; then
    gate_failed "falta phpstan.neon.dist en la raiz (lo instala specify init); Larastan es obligatorio"
    note "larastan no corrio"
    return 0
  fi
  level=$(awk '/^[[:space:]]*level:/ { sub(/.*level:[[:space:]]*/, ""); gsub(/["'\'' ]/, ""); print; exit }' "$abs_root/$neon")
  case "$level" in
    max) ;;
    ''|*[!0-9]*) gate_failed "${neon} no declara level; MAS exige level 6 o mayor"; note "larastan sin level"; return 0 ;;
    *) if [ "$level" -lt 6 ]; then gate_failed "${neon} usa level ${level}; MAS exige level 6 o mayor"; note "larastan level ${level}"; return 0; fi ;;
  esac
  baseline_growth > "$work/baseline" || true
  if [ -s "$work/baseline" ]; then
    gate_failed "phpstan-baseline.neon solo puede achicarse: el codigo nuevo se arregla, no se agrega a la baseline:" "$work/baseline"
    note "larastan baseline crece"
  fi
  phpstan_bin=$(resolve_tool phpstan)
  if [ -z "$phpstan_bin" ]; then
    gate_failed "falta vendor/bin/phpstan: composer require --dev larastan/larastan y composer install"
    note "larastan no corrio"
    return 0
  fi
  set +e
  (cd "$abs_root" && "$phpstan_bin" analyse --no-progress --no-interaction --error-format=raw --memory-limit=1G -c "$neon") > "$work/phpstan.out" 2>&1
  rc=$?
  set -e
  if [ "$rc" -eq 0 ]; then
    note "larastan ok (level ${level})"
    return 0
  fi
  count=$(grep -cE '^[^[:space:]].*:[0-9]+:' "$work/phpstan.out" || true)
  if [ "$rc" -eq 1 ] && [ "$count" -gt 0 ]; then
    sed 's/^/larastan: /' "$work/phpstan.out" | grep -E ':[0-9]+:' >&2 || true
    failed=1
    note "larastan ${count} error(es)"
    return 0
  fi
  gate_failed "phpstan no pudo analizar (exit ${rc}):" "$work/phpstan.out"
  note "larastan no corrio"
}

run_tsc() {
  tsc_bin=$(resolve_tool tsc)
  if [ -z "$tsc_bin" ]; then
    gate_failed "falta tsc (typescript en devDependencies y npm ci); el gate tsc es obligatorio"
    note "tsc no corrio"
    return 0
  fi
  projects=$(hygiene_yaml_list tsc_projects "$config" || true)
  [ -n "$projects" ] || projects="tsconfig.json"
  total=0
  inherited=0
  for project in $projects; do
    if [ ! -f "$abs_root/$project" ]; then
      gate_failed "falta ${project} para tsc --noEmit"
      note "tsc no corrio"
      return 0
    fi
    set +e
    (cd "$abs_root" && "$tsc_bin" --noEmit --pretty false -p "$project") > "$work/tsc.out" 2>&1
    rc=$?
    set -e
    errors=$(grep -c 'error TS' "$work/tsc.out" || true)
    if [ "$rc" -ne 0 ] && [ "$errors" -eq 0 ]; then
      gate_failed "tsc no pudo correr sobre ${project} (exit ${rc}):" "$work/tsc.out"
      note "tsc no corrio"
      return 0
    fi
    if [ "$errors" -gt 0 ]; then
      while IFS= read -r row; do
        # "resources/js/app.tsx(3,7): error TS2322: ..." (path relative to the root)
        # A global error ("error TS5023: ...") has no file and always counts.
        case "$row" in
          *"("[0-9]*","[0-9]*"): error TS"*) file=${row%%(*}; file=${file#./} ;;
          *) file="" ;;
        esac
        if [ -n "$names" ] && [ -n "$file" ] && ! grep -qxF -- "$file" "$names"; then
          printf 'tsc HEREDADO: %s\n' "$row" >&2
          inherited=$((inherited + 1))
        else
          printf 'tsc: %s\n' "$row" >&2
          total=$((total + 1))
        fi
      done <<EOF_TSC
$(grep 'error TS' "$work/tsc.out")
EOF_TSC
    fi
  done
  extra=""
  [ "$inherited" -eq 0 ] || extra=" (${inherited} heredado(s) fuera del cambio)"
  if [ "$total" -gt 0 ]; then
    failed=1
    note "tsc ${total} error(es)${extra}"
  else
    note "tsc ok${extra}"
  fi
}

for gate in $gates; do
  case "$gate" in
    phpcs) run_phpcs ;;
    larastan) run_larastan ;;
    tsc) run_tsc ;;
    *) gate_failed "gate estatico desconocido en static_gates: ${gate}"; note "${gate} desconocido" ;;
  esac
done

echo "STATIC: ${summary}."
exit "$failed"

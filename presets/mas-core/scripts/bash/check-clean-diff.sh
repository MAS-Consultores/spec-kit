#!/usr/bin/env bash
# Clean code on the changed files: PHPMD for PHP, ESLint (sonarjs) for JS/TS,
# jscpd for duplication. Only findings on added lines count.
# clean_code_mode info warns and block fails on new findings. A tool that
# clean_langs needs and that cannot run fails in both modes: an unmeasured
# diff is not a clean diff.
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
# shellcheck disable=SC1091
. "$here/hygiene-lib.sh"

config=""
findings=""
baseline=""
mode=""
names=""
diff=""
root="."
while [ "$#" -gt 0 ]; do
  case "$1" in
    --config) config=$2; shift 2 ;;
    --findings) findings=$2; shift 2 ;;
    --baseline) baseline=$2; shift 2 ;;
    --mode) mode=$2; shift 2 ;;
    --names) names=$2; shift 2 ;;
    --diff) diff=$2; shift 2 ;;
    --root) root=$2; shift 2 ;;
    *) echo "argumento no reconocido: $1" >&2; exit 2 ;;
  esac
done

if [ -z "$mode" ] && [ -n "$config" ]; then
  mode=$(hygiene_yaml_value clean_code_mode "$config")
fi
[ -n "$mode" ] || mode=info

new=0
tool_error=0
abs_root=$(CDPATH= cd -- "$root" 2>/dev/null && pwd || printf '%s' "$root")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# 0 when the diff adds any line in [first, last] of file.
added_range() {
  ar_file=$1
  ar_first=$2
  ar_last=$3
  [ -n "$diff" ] || return 0
  awk -v file="$ar_file" -v first="$ar_first" -v last="$ar_last" '
    /^\+\+\+ / {
      cur = $2
      sub(/^b\//, "", cur)
      next
    }
    /^@@/ {
      if (match($0, /\+[0-9]+/)) {
        start = substr($0, RSTART + 1, RLENGTH - 1) + 0
      }
      next
    }
    cur == file && /^\+/ {
      if (start >= first && start <= last) found = 1
      start++
      next
    }
    cur == file && /^ / { start++ }
    END { exit found ? 0 : 1 }
  ' "$diff"
}

relative() {
  rel=$1
  rel=${rel#"$abs_root"/}
  rel=${rel#"$root"/}
  rel=${rel#./}
  printf '%s' "$rel"
}

record() {
  item=$1
  if [ -n "$baseline" ] && [ -f "$baseline" ] && grep -Fxq "$item" "$baseline"; then
    return 0
  fi
  echo "clean-code: ${item}" >&2
  new=$((new + 1))
}

# Project copy first (vendor/bin, node_modules/.bin), then PATH.
resolve_tool() {
  for candidate in "$abs_root/vendor/bin/$1" "$abs_root/node_modules/.bin/$1"; do
    if [ -x "$candidate" ]; then
      printf '%s' "$candidate"
      return 0
    fi
  done
  command -v "$1" 2>/dev/null || true
}

tool_failed() {
  echo "$1" >&2
  if [ -n "${2:-}" ] && [ -s "$2" ]; then
    sed -n '1,20p' "$2" >&2
  fi
  tool_error=1
}

# "file:line<sep>rest", where sep is ":" (fake tools, eslint unix) or blanks
# (phpmd 2.15 and 3 text). Prints "file<TAB>line<TAB>rest".
split_locations() {
  awk '
    match($0, /:[0-9]+([:[:space:]]|$)/) {
      file = substr($0, 1, RSTART - 1)
      num = substr($0, RSTART + 1, RLENGTH - 1)
      sub(/[:[:space:]]$/, "", num)
      rest = substr($0, RSTART + RLENGTH)
      sub(/^[:[:space:]]+/, "", rest)
      gsub(/[[:space:]]+/, " ", rest)
      print file "\t" num "\t" rest
    }
  ' "$1"
}

record_locations() {
  split_locations "$1" > "$work/locations"
  while IFS="$(printf '\t')" read -r loc_file loc_num loc_rest; do
    loc_file=$(relative "$loc_file")
    if added_range "$loc_file" "$loc_num" "$loc_num"; then
      record "${loc_file}:${loc_num} ${loc_rest}"
    fi
  done < "$work/locations"
}

run_phpmd() {
  phpmd_bin=$(resolve_tool phpmd)
  if [ -z "$phpmd_bin" ]; then
    tool_failed "falta phpmd: es obligatorio para los archivos PHP del diff (instálalo o usa el job pr-hygiene)"
    return 0
  fi
  rules="$root/.specify/templates/phpmd.xml"
  [ -f "$rules" ] || rules="$here/../../templates/phpmd.xml"
  targets=$(paste -sd, "$work/php")
  set +e
  # --suffixes: phpmd skips any other suffix without a word, so CakePHP views
  # (.ctp, PHP with inline HTML) would pass unmeasured.
  "$phpmd_bin" "$targets" text "$rules" --suffixes php,ctp > "$work/phpmd.out" 2>&1
  rc=$?
  set -e
  # 0 clean, 2 violations. 1 is an exception and 3 a file phpmd could not parse.
  if [ "$rc" -ne 0 ] && [ "$rc" -ne 2 ]; then
    tool_failed "phpmd no pudo medir el diff (exit ${rc}):" "$work/phpmd.out"
    return 0
  fi
  record_locations "$work/phpmd.out"
}

# clean_prerequisites in hygiene.yml: "path => command". Typed ESLint (nestjs-react)
# needs generated code, such as the Prisma client and the built @demo/contracts.
# Without it every import is `any` and ESLint reports false no-unsafe-* findings.
# A missing path is built with its command first; if that fails, the gate fails
# with the reason instead of reporting false findings. MAS_CLEAN_NO_BUILD=1 only
# checks.
clean_prerequisites_ready() {
  [ -n "$config" ] || return 0
  hygiene_yaml_list clean_prerequisites "$config" > "$work/prereqs" || true
  ready=0
  while IFS= read -r prereq; do
    [ -n "$prereq" ] || continue
    pr_path=${prereq%% => *}
    pr_cmd=${prereq#* => }
    [ "$pr_cmd" != "$prereq" ] || pr_cmd=""
    [ -e "$abs_root/$pr_path" ] && continue
    if [ -z "$pr_cmd" ] || [ "${MAS_CLEAN_NO_BUILD:-0}" = "1" ]; then
      tool_failed "falta ${pr_path}, que ESLint tipado necesita (genéralo con: ${pr_cmd:-ver hygiene.yml}); sin eso da hallazgos no-unsafe-* falsos y el gate no mide JS/TS"
      ready=1
      continue
    fi
    echo "clean-code: falta ${pr_path}; se genera con: ${pr_cmd}" >&2
    set +e
    (cd "$abs_root" && sh -c "$pr_cmd") > "$work/prereq.out" 2>&1
    pr_rc=$?
    set -e
    if [ "$pr_rc" -ne 0 ] || [ ! -e "$abs_root/$pr_path" ]; then
      tool_failed "no se pudo generar ${pr_path} con '${pr_cmd}' (exit ${pr_rc}); sin eso ESLint tipado da hallazgos falsos y el gate no mide JS/TS:" "$work/prereq.out"
      ready=1
    fi
  done < "$work/prereqs"
  return "$ready"
}

run_eslint() {
  clean_prerequisites_ready || return 0
  eslint_bin=$(resolve_tool eslint)
  if [ -z "$eslint_bin" ]; then
    tool_failed "falta eslint: es obligatorio para los archivos JS/TS del diff (corre la instalación del proyecto)"
    return 0
  fi
  if [ ! -f "$abs_root/eslint.clean.config.mjs" ]; then
    tool_failed "falta eslint.clean.config.mjs en la raíz del proyecto; el gate no puede medir JS/TS"
    return 0
  fi
  set --
  while IFS= read -r eslint_path; do
    set -- "$@" "$abs_root/$eslint_path"
  done < "$work/js"
  set +e
  # From the project root: the config's imports resolve there.
  (cd "$abs_root" && "$eslint_bin" --no-config-lookup -c "$abs_root/eslint.clean.config.mjs" \
    --format json "$@") > "$work/eslint.json" 2> "$work/eslint.err"
  rc=$?
  set -e
  # 2 means the config or a plugin did not load. That is not "0 findings".
  if [ "$rc" -ge 2 ]; then
    cat "$work/eslint.json" >> "$work/eslint.err"
    tool_failed "eslint no pudo cargar la configuración o un plugin (exit ${rc}); el gate no midió JS/TS:" "$work/eslint.err"
    return 0
  fi
  if ! node -e '
    const fs = require("fs");
    const results = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
    for (const result of results) {
      for (const m of result.messages) {
        // A file no `files` block matches is skipped by ESLint with a warning:
        // say so instead of counting it as clean. Ignore patterns are fine.
        if (!m.ruleId && !m.fatal && /^File ignored/.test(String(m.message))) {
          if (/no matching configuration/.test(String(m.message))) {
            console.log(["UNMEASURED", result.filePath, 0, "", ""].join("\t"));
          }
          continue;
        }
        const kind = m.fatal ? "FATAL" : "RULE";
        const text = String(m.message).replace(/\s+/g, " ");
        console.log([kind, result.filePath, m.line || 0, m.ruleId || "", text].join("\t"));
      }
    }
  ' "$work/eslint.json" > "$work/eslint.tsv" 2>> "$work/eslint.err"; then
    tool_failed "no se pudo leer la salida de eslint:" "$work/eslint.err"
    return 0
  fi
  while IFS="$(printf '\t')" read -r kind es_file es_line es_rule es_text; do
    es_file=$(relative "$es_file")
    if [ "$kind" = "UNMEASURED" ]; then
      echo "AVISO: eslint no mide ${es_file}: ningún bloque \"files\" de eslint.clean.config.mjs lo cubre" >&2
      continue
    fi
    if [ "$kind" = "FATAL" ]; then
      # A parse error means the file was not measured.
      tool_failed "eslint no pudo analizar ${es_file}:${es_line}: ${es_text}"
      continue
    fi
    if added_range "$es_file" "$es_line" "$es_line"; then
      record "${es_file}:${es_line} ${es_rule} ${es_text}"
    fi
  done < "$work/eslint.tsv"
}

run_jscpd() {
  jscpd_bin=$(resolve_tool jscpd)
  if [ -z "$jscpd_bin" ]; then
    tool_failed "falta jscpd: es obligatorio para medir duplicación en el diff"
    return 0
  fi
  set --
  while IFS= read -r jscpd_path; do
    set -- "$@" "$abs_root/$jscpd_path"
  done < "$work/all"
  set +e
  "$jscpd_bin" --reporters console --min-lines=8 --min-tokens=50 "$@" > "$work/jscpd.out" 2>&1
  rc=$?
  set -e
  if [ "$rc" -ne 0 ]; then
    tool_failed "jscpd no pudo medir el diff (exit ${rc}):" "$work/jscpd.out"
    return 0
  fi
  # " - a.js [1:1 - 9:2] (8 lines, 141 tokens)" then "   b.js [1:1 - 9:2]".
  sed 's/\x1b\[[0-9;]*m//g' "$work/jscpd.out" | awk '
    /^[[:space:]]+(- )?[^[:space:]].* \[[0-9]+:[0-9]+ - [0-9]+:[0-9]+\]/ {
      line = $0
      sub(/^[[:space:]]+(- )?/, "", line)
      at = index(line, " [")
      file = substr(line, 1, at - 1)
      span = substr(line, at + 2)
      split(span, parts, /[^0-9]+/)
      if ($0 ~ /^[[:space:]]+- /) { first = file "\t" parts[1] "\t" parts[3]; next }
      if (first != "") { print first "\t" file "\t" parts[1] "\t" parts[3]; first = "" }
    }
  ' > "$work/clones"
  while IFS="$(printf '\t')" read -r a_file a_first a_last b_file b_first b_last; do
    a_file=$(relative "$a_file")
    b_file=$(relative "$b_file")
    if added_range "$a_file" "$a_first" "$a_last" || added_range "$b_file" "$b_first" "$b_last"; then
      record "${a_file}:${a_first}-${a_last} duplicado en ${b_file}:${b_first}-${b_last} (jscpd)"
    fi
  done < "$work/clones"
}

if [ -n "$findings" ]; then
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    record "$line"
  done <"$findings"
fi

if [ -n "$names" ]; then
  langs=""
  excludes=""
  if [ -n "$config" ]; then
    # One language per line in hygiene.yml; match on " php ".
    langs=" $(hygiene_yaml_list clean_langs "$config" | tr '\n' ' ') "
    excludes=$(hygiene_yaml_list size_excludes "$config" || true)
  fi
  : > "$work/php"
  : > "$work/js"
  : > "$work/all"
  while IFS= read -r path; do
    [ -n "$path" ] || continue
    # A deleted file is not measured (deleting dead code must not fail).
    [ -e "$root/$path" ] || continue
    # Vendored code, Moodle core and the kit itself are not the project's code.
    case "$path" in
      moodle-core/*|*/moodle-core/*|.specify/*) continue ;;
    esac
    if [ -n "$excludes" ]; then
      set -f
      # shellcheck disable=SC2086
      if hygiene_excluded "$path" $excludes; then
        set +f
        continue
      fi
      set +f
    fi
    case "$path" in
      # Blade templates are not PHP classes; phpmd cannot parse them.
      *.blade.php) continue ;;
    esac
    case "$langs:$path" in
      *" php "*:*.php|*" php "*:*.ctp) printf '%s\n' "$path" >> "$work/php" ;;
    esac
    case "$langs:$path" in
      *" js "*:*.js|*" js "*:*.jsx|*" js "*:*.ts|*" js "*:*.tsx|*" js "*:*.mjs|*" js "*:*.cjs) printf '%s\n' "$path" >> "$work/js" ;;
      *" ts "*:*.js|*" ts "*:*.jsx|*" ts "*:*.ts|*" ts "*:*.tsx|*" ts "*:*.mjs|*" ts "*:*.cjs) printf '%s\n' "$path" >> "$work/js" ;;
    esac
    case "$path" in
      *.php|*.js|*.jsx|*.ts|*.tsx|*.mjs|*.cjs|*.vue|*.css|*.scss) printf '%s\n' "$path" >> "$work/all" ;;
    esac
  done <"$names"
  [ -s "$work/php" ] && run_phpmd
  [ -s "$work/js" ] && run_eslint
  [ -s "$work/all" ] && run_jscpd
fi

if [ -z "$findings" ] && [ -z "$names" ]; then
  echo "falta la lista de archivos del diff" >&2
  exit 1
fi

if [ "$tool_error" -eq 1 ]; then
  echo "clean-code: una herramienta obligatoria no corrió; el diff no está medido" >&2
  exit 1
fi
if [ "$new" -eq 0 ]; then
  exit 0
fi
if [ "$mode" = "block" ]; then
  echo "${new} hallazgos nuevos de clean code" >&2
  exit 1
fi
echo "INFORMA: ${new} hallazgos de clean code (modo info)" >&2
exit 0

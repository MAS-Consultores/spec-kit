#!/usr/bin/env bash
# Security gate (Constitution principle I): Semgrep SAST and gitleaks secret
# scanning. CI (.github/workflows/security.yml) runs this same script.
#
#   check-security.sh [--root DIR] [--config FILE] [--base REF] [--report-only]
#                     [--skip semgrep|gitleaks] [--offline]
#                     [--changed FILE] [--write-baseline]
#
# --base REF  diff mode: only findings introduced after REF count (Semgrep
#             --baseline-commit, gitleaks over REF..HEAD). Always blocking.
# no --base   full mode: the whole tree. Blocking unless security_full_mode is
#             "report" in hygiene.yml or --report-only is given.
# Full mode never blocks on inherited code (the pattern behind K3/K4/K5):
#   - .specify/security-baseline.txt lists "path<TAB>rule" pairs found before the
#     kit was adopted; a full-scan finding with that pair is HEREDADO (informs).
#     --write-baseline writes the current full-scan ERROR pairs there. The rule
#     itself never changes, and diff mode ignores the baseline, so a new finding
#     still blocks.
#   - --changed FILE (the PR's changed paths, one per line): a full-scan finding
#     in a file the PR does not touch is HEREDADO.
# Semgrep ERROR/CRITICAL/HIGH findings and any gitleaks secret block; WARNING
# informs. A required tool that is missing or crashes fails in every mode:
# an unscanned tree is not a clean tree.
set -eu
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
# shellcheck disable=SC1091
. "$here/hygiene-lib.sh"

root="."
config=""
base=""
report_only=0
offline=${MAS_SEMGREP_OFFLINE:-0}
skip_semgrep=0
skip_gitleaks=0
changed=""
write_baseline=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --root) root=$2; shift 2 ;;
    --config) config=$2; shift 2 ;;
    --base) base=$2; shift 2 ;;
    --report-only) report_only=1; shift ;;
    --changed) changed=$2; shift 2 ;;
    --write-baseline) write_baseline=1; shift ;;
    --offline) offline=1; shift ;;
    --skip)
      case "$2" in
        semgrep) skip_semgrep=1 ;;
        gitleaks) skip_gitleaks=1 ;;
        *) echo "--skip acepta semgrep o gitleaks: $2" >&2; exit 2 ;;
      esac
      shift 2 ;;
    *) echo "argumento no reconocido: $1" >&2; exit 2 ;;
  esac
done

[ -z "$changed" ] || changed=$(CDPATH= cd -- "$(dirname "$changed")" && pwd)/$(basename "$changed")
cd "$root"
[ -n "$config" ] || config=.specify/hygiene.yml
packs=""
excludes=""
full_mode=block
if [ -f "$config" ]; then
  packs=$(hygiene_yaml_list semgrep_packs "$config")
  excludes=$(hygiene_yaml_list security_excludes "$config")
  value=$(hygiene_yaml_value security_full_mode "$config")
  [ -n "$value" ] && full_mode=$value
fi
if [ -n "$base" ]; then
  scan=diff
  gate=block
else
  scan=full
  gate=$full_mode
fi
[ "$report_only" = 1 ] && gate=report

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
tool_error=0
blocking=0
warnings=0
inherited=0
leaks=0
baseline_file=.specify/security-baseline.txt
if [ "$write_baseline" = 1 ] && [ -n "$base" ]; then
  echo "--write-baseline solo vale en modo completo (sin --base)" >&2
  exit 2
fi

python_bin=$(command -v python3 || command -v python || true)

if [ "$skip_semgrep" = 0 ]; then
  if ! command -v semgrep >/dev/null 2>&1; then
    echo "FALLA: semgrep no está instalado (pipx install semgrep==1.186.0)." >&2
    tool_error=1
  elif [ -z "$python_bin" ]; then
    echo "FALLA: se necesita python3 para leer el resultado de semgrep." >&2
    tool_error=1
  else
    set -- scan --metrics=off --disable-version-check --quiet
    found_rules=0
    for rule in .specify/semgrep/*.yml .semgrep.yml; do
      [ -f "$rule" ] || continue
      set -- "$@" --config "$rule"
      found_rules=1
    done
    if [ "$offline" != 1 ]; then
      for pack in $packs; do
        set -- "$@" --config "$pack"
      done
    fi
    if [ "$found_rules" = 0 ]; then
      echo "FALLA: no hay reglas en .specify/semgrep ni .semgrep.yml." >&2
      tool_error=1
    fi
    set -f  # exclude patterns such as *.min.js go to semgrep unexpanded
    for pattern in $excludes; do
      set -- "$@" --exclude "$pattern"
    done
    set +f
    [ "$scan" = diff ] && set -- "$@" --baseline-commit "$base"
    set -- "$@" --json-output "$work/semgrep.json" .
    if [ "$found_rules" = 1 ]; then
      rc=0
      semgrep "$@" >"$work/semgrep.txt" 2>&1 || rc=$?
      if [ "$rc" -ne 0 ] || [ ! -s "$work/semgrep.json" ]; then
        tail -n 20 "$work/semgrep.txt" >&2 || true
        echo "FALLA: semgrep terminó con código $rc sin resultado legible." >&2
        tool_error=1
      else
        counts=$(MAS_SCAN="$scan" MAS_CHANGED="$changed" MAS_BASELINE="$baseline_file" MAS_WRITE="$write_baseline" \
          "$python_bin" - "$work/semgrep.json" <<'PY'
import json, os, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
full = os.environ.get("MAS_SCAN") == "full"
baseline_path = os.environ.get("MAS_BASELINE", "")
known = set()
if full and baseline_path and os.path.isfile(baseline_path) and os.environ.get("MAS_WRITE") != "1":
    for row in open(baseline_path, encoding="utf-8"):
        row = row.strip()
        if row and not row.startswith("#") and "\t" in row:
            known.add(tuple(row.split("\t", 1)))
changed = None
if full and os.environ.get("MAS_CHANGED"):
    changed = {line.strip().replace("\\", "/") for line in open(os.environ["MAS_CHANGED"], encoding="utf-8") if line.strip()}
block = warn = inherited = 0
pairs = set()
for result in data.get("results", []):
    severity = str(result.get("extra", {}).get("severity", "")).upper()
    path = str(result.get("path", "")).replace("\\", "/")
    if path.startswith("./"):
        path = path[2:]
    where = f'{path}:{result.get("start", {}).get("line")}'
    rule = result.get("check_id", "").rsplit(".", 1)[-1]
    message = " ".join(str(result.get("extra", {}).get("message", "")).split())[:160]
    if severity in ("ERROR", "CRITICAL", "HIGH"):
        pairs.add((path, rule))
        if (path, rule) in known:
            inherited += 1
            print(f"HEREDADO {where} {rule} (security-baseline): {message}", file=sys.stderr)
        elif changed is not None and path not in changed:
            inherited += 1
            print(f"HEREDADO {where} {rule} (archivo fuera del PR): {message}", file=sys.stderr)
        else:
            block += 1
            print(f"BLOQUEA {where} {rule}: {message}", file=sys.stderr)
    else:
        warn += 1
        print(f"AVISO {where} {rule}: {message}", file=sys.stderr)
errors = [e for e in data.get("errors", []) if str(e.get("level", "")).lower() == "error"]
for error in errors:
    print(f"ERROR semgrep: {str(error.get('message', ''))[:200]}", file=sys.stderr)
if full and os.environ.get("MAS_WRITE") == "1" and not errors:
    with open(baseline_path, "w", encoding="utf-8", newline="\n") as out:
        out.write("# Hallazgos heredados (path<TAB>regla) que el escaneo completo informa sin bloquear.\n")
        out.write("# Lo escribe check-security.sh --write-baseline; el diff del PR los sigue bloqueando.\n")
        for path, rule in sorted(pairs):
            out.write(f"{path}\t{rule}\n")
    print(f"INFORMA: {len(pairs)} par(es) escritos en {baseline_path}", file=sys.stderr)
    inherited += block
    block = 0
print(block, warn, len(errors), inherited)
PY
)
        set -- $counts
        blocking=$1
        warnings=$2
        inherited=$4
        if [ "$3" -gt 0 ]; then
          echo "FALLA: semgrep reportó $3 error(es) de análisis." >&2
          tool_error=1
        fi
      fi
    fi
  fi
fi

if [ "$skip_gitleaks" = 0 ]; then
  if ! command -v gitleaks >/dev/null 2>&1; then
    echo "FALLA: gitleaks no está instalado (v8.24.3)." >&2
    tool_error=1
  else
    leaks_config=.specify/templates/gitleaks.toml
    [ -f .gitleaks.toml ] && leaks_config=.gitleaks.toml
    if [ ! -f "$leaks_config" ]; then
      echo "FALLA: falta la configuración de gitleaks ($leaks_config)." >&2
      tool_error=1
    else
      rc=0
      if [ "$scan" = diff ]; then
        gitleaks git --no-banner --redact --exit-code 1 --config "$leaks_config" \
          --report-format json --report-path "$work/gitleaks.json" \
          --log-opts="${base}..HEAD" . >"$work/gitleaks.log" 2>&1 || rc=$?
      else
        gitleaks dir --no-banner --redact --exit-code 1 --config "$leaks_config" \
          --report-format json --report-path "$work/gitleaks.json" . >"$work/gitleaks.log" 2>&1 || rc=$?
      fi
      if [ "$rc" -eq 1 ]; then
        leaks=$(grep -c '"RuleID"' "$work/gitleaks.json" || true)
        [ "$leaks" -gt 0 ] || leaks=1
        if [ -n "$python_bin" ]; then
          "$python_bin" - "$work/gitleaks.json" <<'PY' >&2 || true
import json, sys
for leak in json.load(open(sys.argv[1], encoding="utf-8")) or []:
    print(f'SECRETO {leak.get("File")}:{leak.get("StartLine")} {leak.get("RuleID")}')
PY
        fi
      elif [ "$rc" -ne 0 ]; then
        cat "$work/gitleaks.log" >&2
        echo "FALLA: gitleaks terminó con código $rc." >&2
        tool_error=1
      fi
    fi
  fi
fi

echo "SECURITY ($scan, $gate): semgrep $blocking bloqueante(s), $warnings aviso(s) y $inherited heredado(s); gitleaks $leaks secreto(s)." >&2
if [ "$tool_error" = 1 ]; then
  exit 1
fi
if [ "$gate" = block ] && { [ "$blocking" -gt 0 ] || [ "$leaks" -gt 0 ]; }; then
  echo "FALLA: corrige los hallazgos o márcalos con 'nosemgrep: <regla> -- <motivo>' / 'gitleaks:allow' justificados en el PR." >&2
  exit 1
fi
exit 0

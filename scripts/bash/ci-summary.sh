#!/usr/bin/env bash
# Resumen de un check de CI para $GITHUB_STEP_SUMMARY, en español.
# Una sola pieza compartida por todos los workflows del kit: explica qué revisa el
# check y por qué importa (para quien llega al proyecto sin conocerlo) y muestra
# una tabla con el estado de cada paso o gate. Nunca cambia el resultado del job:
# `report` siempre sale 0 y `gate` devuelve el código del comando que envuelve.
#
#   ci-summary.sh gate <archivo> <etiqueta> <como-arreglarlo> -- <comando...>
#       Ejecuta el comando, deja pasar su salida y anota una fila (ok/fail) en <archivo>.
#   ci-summary.sh report --titulo T --que W --porque Y [--gates <archivo>] \
#       [--paso "etiqueta::outcome::como-arreglarlo"]...
#       Escribe el resumen. outcome es steps.<id>.outcome: success, failure, skipped, cancelled.
#       Una etiqueta que empieza con ~ es preparación: solo se muestra si falla o se omite.
#       --anexo <archivo.md> agrega ese markdown (por ejemplo el detalle de mutantes) tras la tabla.
#   ci-summary.sh intro --titulo T --que W --porque Y
#       Solo la presentación del check (para jobs de pruebas, que ya traen su propio informe).
set -u

# Un @algo suelto en el markdown de GitHub menciona a un usuario o equipo (y le manda una notificación):
# todo @palabra que no esté ya dentro de un code span se envuelve en backticks. Un correo (a@b.com) no cambia.
escape_mentions() {
  if command -v perl >/dev/null 2>&1; then
    perl -CSDA -pe 'my @p = split(/(`[^`\n]*`)/, $_, -1); for my $i (0 .. $#p) { next if $p[$i] =~ /^`/; $p[$i] =~ s/(^|[^A-Za-z0-9_`\\\/.\-])(@[A-Za-z0-9_][A-Za-z0-9_\/.\-]*[A-Za-z0-9_\/]|@[A-Za-z0-9_])/$1`$2`/g; } $_ = join("", @p);'
  else
    sed -E 's/(^|[^A-Za-z0-9_`.\/-])(@[A-Za-z0-9_][A-Za-z0-9_\/-]*)/\1`\2`/g'
  fi
}

# Escribe el markdown en el resumen del job y, en CI, lo repite en el log dentro de un grupo
# plegado: así también se puede leer con `gh run view --log` y desde la API de logs.
emit() {
  md=$(mktemp)
  escape_mentions > "$md"
  if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
    cat "$md" >> "$GITHUB_STEP_SUMMARY"
    echo "::group::Resumen del check (markdown)"
    cat "$md"
    echo "::endgroup::"
  else
    cat "$md"
  fi
  rm -f "$md"
}
strip_ansi() { sed -e 's/\x1b\[[0-9;]*[A-Za-z]//g' -e 's/\r//g'; }
one_line() { tr '\t\n' '  ' | sed -e 's/  */ /g' -e 's/^ //' -e 's/ $//'; }
cell() { printf '%s' "$1" | one_line | sed -e 's/|/\\|/g'; }

gate() {
  file=$1; label=$2; hint=$3; shift 3
  [ "${1:-}" = "--" ] && shift
  out=$(mktemp)
  "$@" 2>&1 | tee "$out"
  rc=${PIPESTATUS[0]}
  clean=$(strip_ansi < "$out" | grep -v '^[[:space:]]*$' || true)
  if [ "$rc" -eq 0 ]; then
    status=ok
    detail=$(printf '%s\n' "$clean" | grep -E '^(AVISO|INFORMA)' | head -n 2 | one_line)
  else
    status=fail
    # Sin el ruido típico de los runners de tests (consejos de rendimiento, tiempos).
    detail=$(printf '%s\n' "$clean" | grep -vE '^(AVISO|INFORMA)' | grep -viE 'vitest\.dev|faster with isolate|tracked time|^ *[✓✔✗×] |\([0-9]+ tests?\)|^ *(duration|start at|tests|test files|import|transform|setup|collect|environment|prepare) ' | tail -n 3 | one_line)
  fi
  detail=$(printf '%s' "$detail" | cut -c1-400)
  rm -f "$out"
  mkdir -p "$(dirname "$file")"
  printf '%s\t%s\t%s\t%s\n' "$(printf '%s' "$label" | one_line)" "$status" "$(printf '%s' "$hint" | one_line)" "$detail" >> "$file"
  return "$rc"
}

report() {
  title=""; what=""; why=""; gates=""; anexo=""
  rows=$(mktemp)
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --titulo) title=$2; shift 2 ;;
      --que) what=$2; shift 2 ;;
      --porque) why=$2; shift 2 ;;
      --gates) gates=$2; shift 2 ;;
      --anexo) anexo=$2; shift 2 ;;
      --paso)
        label=${2%%::*}; rest=${2#*::}
        outcome=${rest%%::*}; hint=""
        case "$rest" in *::*) hint=${rest#*::} ;; esac
        case "$outcome" in
          success) status=ok ;;
          failure) status=fail ;;
          skipped|"") status=skipped ;;
          cancelled) status=cancelled ;;
          *) status=unknown ;;
        esac
        printf '%s\t%s\t%s\t\n' "$label" "$status" "$hint" >> "$rows"
        shift 2 ;;
      *) shift ;;
    esac
  done
  if [ -n "$gates" ] && [ -s "$gates" ] && [ ! -s "$rows" ]; then
    cp "$gates" "$rows"
  elif [ -n "$gates" ] && [ -s "$gates" ]; then
    # Una fila de --paso con la misma etiqueta que un gate toma de él el motivo del fallo. Los
    # gates sin fila propia (los que corren dentro de un solo paso) van primero, en su orden.
    awk -F '\t' -v OFS='\t' '
      FNR == NR { rl[++n] = $0; rlab[$1] = 1; next }
      { if (!($1 in rlab)) { un[++u] = $0 } else if (!($1 in det) || $2 == "fail") { det[$1] = $4 } }
      END {
        for (i = 1; i <= u; i++) print un[i]
        for (i = 1; i <= n; i++) { split(rl[i], f, "\t"); d = f[4]; if (d == "" && (f[1] in det)) d = det[f[1]]; print f[1], f[2], f[3], d }
      }' "$rows" "$gates" > "$rows.all"
    mv "$rows.all" "$rows"
  fi
  # Las etiquetas que empiezan con ~ son preparación (instalar, generar...): solo se muestran si fallan o se omiten.
  awk -F '\t' -v OFS='\t' '{ if (substr($1, 1, 1) == "~") { if ($2 == "ok") next; $1 = substr($1, 2) } print }' "$rows" > "$rows.vis"
  mv "$rows.vis" "$rows"
  total=$(wc -l < "$rows" | tr -d ' ')
  failed=$(awk -F '\t' '$2=="fail"' "$rows" | wc -l | tr -d ' ')
  ok=$(awk -F '\t' '$2=="ok"' "$rows" | wc -l | tr -d ' ')
  cancelled=$(awk -F '\t' '$2=="cancelled"' "$rows" | wc -l | tr -d ' ')
  {
    printf '## %s\n\n' "$title"
    [ -n "$what" ] && printf '**Qué revisa:** %s\n\n' "$what"
    [ -n "$why" ] && printf '**Por qué importa:** %s\n\n' "$why"
    if [ "$failed" -gt 0 ]; then
      printf '### ❌ Resultado: el check falló (%s de %s pasos con error)\n\n' "$failed" "$total"
    elif [ "$cancelled" -gt 0 ]; then
      printf '### 🚫 Resultado: el check se canceló\n\n'
    elif [ "$ok" -eq 0 ]; then
      printf '### ⏭️ Resultado: el check no ejecutó ningún paso\n\n'
    else
      printf '### ✅ Resultado: el check pasó\n\n'
    fi
    printf '| Estado | Paso | Detalle |\n|:---:|---|---|\n'
    while IFS="$(printf '\t')" read -r label status hint detail; do
      case "$status" in
        ok) icon="✅"; note=$(cell "$detail"); [ -n "$note" ] || note="Sin problemas." ;;
        fail)
          icon="❌"
          if [ -n "$detail" ]; then note=$(cell "$detail"); else note="El paso falló; revisa su log en este job."; fi ;;
        skipped) icon="⏭️"; note="No se ejecutó (un paso anterior falló o no aplica a este PR)." ;;
        cancelled) icon="🚫"; note="Cancelado." ;;
        *) icon="❔"; note="Estado desconocido." ;;
      esac
      printf '| %s | %s | %s |\n' "$icon" "$(cell "$label")" "$note"
    done < "$rows"
    if [ -n "$anexo" ] && [ -s "$anexo" ]; then
      printf '\n'
      cat "$anexo"
    fi
    if [ "$failed" -gt 0 ]; then
      printf '\n### Cómo arreglarlo\n\n'
      awk -F '\t' '$2=="fail" { print "- **" $1 "**: " ($3 != "" ? $3 : "Abre el paso en el log del job y corrige el error indicado.") }' "$rows"
      printf '\nEl detalle completo está en el log de este job: pestaña **Checks** del PR, este check, y el paso en rojo.\n'
    fi
  } | emit
  rm -f "$rows"
  return 0
}

intro() {
  title=""; what=""; why=""
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --titulo) title=$2; shift 2 ;;
      --que) what=$2; shift 2 ;;
      --porque) why=$2; shift 2 ;;
      *) shift ;;
    esac
  done
  {
    printf '## %s\n\n' "$title"
    [ -n "$what" ] && printf '**Qué revisa:** %s\n\n' "$what"
    [ -n "$why" ] && printf '**Por qué importa:** %s\n\n' "$why"
    printf '_El resultado de cada prueba aparece más abajo._\n\n'
  } | emit
  return 0
}

mode=${1:-}
[ "$#" -gt 0 ] && shift
case "$mode" in
  gate) gate "$@"; exit $? ;;
  report) report "$@"; exit 0 ;;
  intro) intro "$@"; exit 0 ;;
  *) echo "uso: ci-summary.sh gate|report|intro ..." >&2; exit 2 ;;
esac

#!/usr/bin/env bash
# Copia dentro del Moodle de CI todo el código propio que hay que probar.
#
#   public/local/<plugin>  (o local/<plugin>)  → $MOODLE_PUBLIC_DIR/local/<plugin>
#   repo de plugin único   (MOODLE_LAYOUT=plugin) → $MOODLE_PUBLIC_DIR/<dir del tipo>/<nombre>
#   $CUSTOM_APP_DIR        (opcional)          → $MOODLE_PUBLIC_DIR/<basename>
#   tests/integration/                         → $MOODLE_DIR/tests/integration
#   tests/behat/*.feature  (solo con --behat)  → $MOODLE_PUBLIC_DIR/local/$PROJECT_BEHAT_COMPONENT/tests/behat
#
# Si el checkout YA es el Moodle (origen == destino) no copia nada.
# Exporta LOCAL_PLUGIN_COUNT (número de plugins locales encontrados) a GITHUB_ENV.
#
# Variables:
#   MOODLE_DIR, MOODLE_PUBLIC_DIR   obligatorias (ver moodle-env.sh)
#   CUSTOM_APP_DIR                  ruta relativa de una app PHP propia que no es componente
#                                   Moodle (p. ej. "public/miportal"). Vacío = no hay.
#   MOODLE_PLUGIN_DIR               (plugin único) ruta relativa al docroot si el tipo no está
#                                   en plugin_type_dir, p. ej. "mod/miplugin"
#   PROJECT_BEHAT_COMPONENT         nombre (sin "local_") del plugin temporal donde se montan
#                                   las features de tests/behat. Default: projecttests
set -euo pipefail

: "${MOODLE_DIR:?Falta MOODLE_DIR (ejecuta moodle-env.sh antes)}"
: "${MOODLE_PUBLIC_DIR:?Falta MOODLE_PUBLIC_DIR (ejecuta moodle-env.sh antes)}"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${GITHUB_WORKSPACE:-$(pwd)}"
WITH_BEHAT=0
if [ "${1:-}" = "--behat" ]; then
  WITH_BEHAT=1
fi

same_path() {
  [ "$(realpath -m "$1")" = "$(realpath -m "$2")" ]
}

# copy_tree <origen> <destino>: reemplaza destino por una copia de origen.
copy_tree() {
  local src="$1" dst="$2"
  if same_path "$src" "$dst"; then
    echo "Ya está en su sitio: $src"
    return
  fi
  rm -rf "$dst"
  mkdir -p "$(dirname "$dst")"
  cp -a "$src" "$dst"
  echo "Copiado $src → $dst"
}

# 1) Plugins locales.
COUNT=0
while IFS= read -r plugin; do
  [ -z "$plugin" ] && continue
  copy_tree "$WORKSPACE/$plugin" "$MOODLE_PUBLIC_DIR/local/$(basename "$plugin")"
  COUNT=$((COUNT + 1))
done < <(cd "$WORKSPACE" && bash "$HERE/local-plugins.sh" list)

# 1b) Repo de plugin único (MOODLE_LAYOUT=plugin, core clonado con moodle-env.sh --with-core):
#     se copia el repo a la carpeta que le toca según el tipo del componente.
plugin_type_dir() {
  case "$1" in
    local|mod|theme|auth|enrol|filter|report|repository|portfolio|plagiarism|webservice|dataformat|h5plib|communication|mnetservice|calendartype)
      echo "$1" ;;
    block) echo "blocks" ;;
    tool) echo "admin/tool" ;;
    format) echo "course/format" ;;
    coursereport) echo "course/report" ;;
    qtype) echo "question/type" ;;
    qbank) echo "question/bank" ;;
    qbehaviour) echo "question/behaviour" ;;
    qformat) echo "question/format" ;;
    availability) echo "availability/condition" ;;
    gradereport) echo "grade/report" ;;
    gradeexport) echo "grade/export" ;;
    gradeimport) echo "grade/import" ;;
    gradingform) echo "grade/grading/form" ;;
    customfield) echo "customfield/field" ;;
    profilefield) echo "user/profile/field" ;;
    message) echo "message/output" ;;
    logstore) echo "admin/tool/log/store" ;;
    media) echo "media/player" ;;
    fileconverter) echo "files/converter" ;;
    antivirus) echo "lib/antivirus" ;;
    cachestore) echo "cache/stores" ;;
    search) echo "search/engine" ;;
    paygw) echo "payment/gateway" ;;
    smsgateway) echo "sms/gateway" ;;
    aiprovider) echo "ai/provider" ;;
    aiplacement) echo "ai/placement" ;;
    contenttype) echo "contentbank/contenttype" ;;
    editor) echo "lib/editor" ;;
    tiny) echo "lib/editor/tiny/plugins" ;;
    atto) echo "lib/editor/atto/plugins" ;;
    assignsubmission) echo "mod/assign/submission" ;;
    assignfeedback) echo "mod/assign/feedback" ;;
    quiz) echo "mod/quiz/report" ;;
    quizaccess) echo "mod/quiz/accessrule" ;;
    booktool) echo "mod/book/tool" ;;
    datafield) echo "mod/data/field" ;;
    ltisource) echo "mod/lti/source" ;;
    ltiservice) echo "mod/lti/service" ;;
    scormreport) echo "mod/scorm/report" ;;
    workshopform) echo "mod/workshop/form" ;;
    workshopallocation) echo "mod/workshop/allocation" ;;
    workshopeval) echo "mod/workshop/eval" ;;
    *) return 1 ;;
  esac
}

if [ "${MOODLE_LAYOUT:-}" = "plugin" ]; then
  component="${MOODLE_PLUGIN_COMPONENT:-}"
  if [ -n "${MOODLE_PLUGIN_DIR:-}" ]; then
    rel="$MOODLE_PLUGIN_DIR"
  elif [ -n "$component" ] && typedir="$(plugin_type_dir "${component%%_*}")"; then
    rel="$typedir/${component#*_}"
  else
    echo "::error::No se pudo ubicar el plugin '${component:-?}'. Define MOODLE_PLUGIN_DIR (p. ej. mod/miplugin)." >&2
    exit 1
  fi
  dest="$MOODLE_PUBLIC_DIR/$rel"
  rm -rf "$dest"
  mkdir -p "$dest"
  # Copia el repo sin el core clonado, dependencias ni artefactos de e2e.
  tar -C "$WORKSPACE" \
    --exclude=./moodle-core --exclude=./.git --exclude=./.github --exclude=./e2e --exclude=./node_modules \
    --exclude=./reports --exclude=./ci -cf - . | tar -C "$dest" -xf -
  echo "Plugin único $component copiado a $dest"
fi

# 2) App propia que no es componente Moodle (opcional).
if [ -n "${CUSTOM_APP_DIR:-}" ]; then
  if [ -d "$WORKSPACE/$CUSTOM_APP_DIR" ]; then
    copy_tree "$WORKSPACE/$CUSTOM_APP_DIR" "$MOODLE_PUBLIC_DIR/$(basename "$CUSTOM_APP_DIR")"
  else
    echo "::warning::CUSTOM_APP_DIR='$CUSTOM_APP_DIR' no existe en el repo; se ignora."
  fi
fi

# 3) Tests de integración del proyecto (advanced_testcase contra el core).
if [ -d "$WORKSPACE/tests/integration" ]; then
  if ! same_path "$WORKSPACE/tests/integration" "$MOODLE_DIR/tests/integration"; then
    mkdir -p "$MOODLE_DIR/tests/integration"
    cp -a "$WORKSPACE/tests/integration/." "$MOODLE_DIR/tests/integration/"
    echo "Copiado tests/integration → $MOODLE_DIR/tests/integration"
  fi
fi

# 4) Features Behat de proyecto: Behat solo descubre features dentro de un componente,
#    así que se montan en un plugin local temporal que existe solo en CI.
if [ "$WITH_BEHAT" = 1 ] && [ -d "$WORKSPACE/tests/behat" ] \
   && [ -n "$(find "$WORKSPACE/tests/behat" -type f -name '*.feature' -print -quit)" ]; then
  comp="${PROJECT_BEHAT_COMPONENT:-projecttests}"
  # requires = versión del core que corre en CI (antes estaba fijo en Moodle 5.0 y
  # rompía la instalación del componente temporal en Moodle 3.x).
  # shellcheck disable=SC2016  # el $ es literal (texto PHP)
  CORE_VERSION="$(sed -n 's/^\$version[[:space:]]*=[[:space:]]*\([0-9]*\).*/\1/p' "$MOODLE_PUBLIC_DIR/version.php" 2>/dev/null | head -n 1 || true)"
  CORE_VERSION="${CORE_VERSION:-2021051700}"
  dest="$MOODLE_PUBLIC_DIR/local/$comp"
  mkdir -p "$dest/tests/behat" "$dest/lang/en"
  cp -a "$WORKSPACE/tests/behat/." "$dest/tests/behat/"
  cat > "$dest/version.php" <<PHP
<?php
defined('MOODLE_INTERNAL') || die();
\$plugin->component = 'local_${comp}';
\$plugin->version   = $(date +%Y%m%d)00;
\$plugin->requires  = ${CORE_VERSION}; // La del core de CI: vale para Moodle 3.x y 5.x
PHP
  cat > "$dest/lang/en/local_${comp}.php" <<PHP
<?php
\$string['pluginname'] = 'Project Behat harness';
PHP
  echo "Features de tests/behat montadas en local_${comp}"
fi

echo "LOCAL_PLUGIN_COUNT=$COUNT"
if [ -n "${GITHUB_ENV:-}" ]; then
  echo "LOCAL_PLUGIN_COUNT=$COUNT" >> "$GITHUB_ENV"
fi
if [ "$COUNT" -eq 0 ]; then
  echo "No hay plugins en public/local ni local/ (en un repo de plugin único, integración y Behat usan moodle-plugin-ci)."
fi

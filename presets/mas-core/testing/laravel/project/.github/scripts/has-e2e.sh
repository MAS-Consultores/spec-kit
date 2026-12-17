#!/usr/bin/env bash
# Imprime "playwright=true|false" según existan specs Playwright en e2e tests/e2e.
#
# Recorre solo las carpetas que existen: `find e2e tests/e2e` con una carpeta ausente
# sale con 1 y, con pipefail, daba "false" aunque la otra carpeta tuviera specs.
set -euo pipefail

found=""
for dir in e2e tests/e2e; do
  [ -d "$dir" ] || continue
  found="$(find "$dir" -type f \( -name '*.spec.ts' -o -name '*.spec.js' \) -not -path '*/node_modules/*' -print -quit)"
  [ -n "$found" ] && break
done

if [ -n "$found" ]; then
  echo "playwright=true"
else
  echo "playwright=false"
fi

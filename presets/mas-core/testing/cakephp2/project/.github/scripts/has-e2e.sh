#!/usr/bin/env bash
# Imprime "playwright=true|false" según existan specs Playwright en e2e.
#
# Recorre solo las carpetas que existen: `find e2e tests/e2e` con una carpeta ausente
# sale con 1 y, con pipefail, daba "false" aunque la otra carpeta tuviera specs.
set -euo pipefail

# CakePHP 2 solo usa e2e/ (con su package.json); si falta, no hay Playwright.
found=""
if [ -d e2e ]; then
  found="$(find e2e -type f \( -name '*.spec.ts' -o -name '*.spec.js' \) -not -path '*/node_modules/*' -print -quit)"
fi

if [ -n "$found" ]; then
  echo "playwright=true"
else
  echo "playwright=false"
fi

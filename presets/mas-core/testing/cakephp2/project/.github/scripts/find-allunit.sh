#!/usr/bin/env bash
# Imprime la ruta del AllUnitTest.php si existe (varios layouts Cake 2).
set -euo pipefail

for f in \
  Test/Case/AllUnitTest.php \
  app/Test/Case/AllUnitTest.php \
  app/tests/Case/AllUnitTest.php
do
  if [ -f "$f" ]; then
    echo "$f"
    exit 0
  fi
done
exit 1

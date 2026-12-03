# MAS Stack Scaffold: Laravel + Inertia + React

This placeholder marks the bundled MAS stack preset for Laravel, Inertia, and
React projects. Future slices will add stack-specific templates, commands,
security guidelines, and memory materialization.

## Conventional Commits

`specify init` does not change `.git`. Activate the shared commit-msg hook once:

```bash
mkdir -p .githooks
cp .specify/templates/githooks/commit-msg .githooks/commit-msg
chmod +x .githooks/commit-msg
git config core.hooksPath .githooks
```

Copy `.specify/templates/ci/conventional-commits.yml` to
`.github/workflows/conventional-commits.yml`. The workflow has
`permissions: contents: read` and checks the pull request title and every
commit from the merge base to HEAD with `.specify/scripts/bash/check-commit-msg.sh`.

## Higiene y código limpio

Incluye la base mas-core. Larastan usa baseline. El back mide PHPMD y jscpd. El front mide ESLint con sonarjs y jscpd (`templates/eslint.clean.config.mjs`) solo sobre archivos tocados. Más de 300 líneas sin tests en `tests/` o Vitest bloquean. `storage/app/` no se versiona.

## Testing automático

`specify init --stack laravel-inertia-react` instala el kit de `mas-core/testing`: `.github/workflows/tests.yml`, `.github/scripts/` y `e2e/` (solo los archivos que no existían). La copia completa, los ejemplos y `kit.json` quedan en `.specify/testing/`. Capas: PHPUnit `Unit` → `Feature` con MySQL 8.4 → Vitest si existe → Playwright si hay specs en `e2e/` (sesión `file`, no `array`). Reglas: Node 26.13.1, runners `ubuntu-latest`, Playwright sin screenshots, video ni trace, y cero tests en una capa obligatoria = rojo. Revisa con `python3 .specify/testing/check_testing_config.py` o la skill `mas-testing-config`.

Reglas de tests del principio V para este stack:

- Cada criterio de aceptación tiene al menos un test. Reglas de negocio, servicios y validaciones van en `tests/Unit`. Rutas, controladores, políticas y base de datos van en `tests/Feature` con `RefreshDatabase` sobre MySQL real. Componentes React con lógica van en Vitest. Playwright cubre solo los flujos críticos.
- Los datos de prueba salen de factories y seeders versionados. No se usan datos reales de usuarios ni IDs fijos.
- Cada Policy, Gate o middleware de autorización nuevo tiene un test `Feature` que espera 403 (o redirect a login) para un usuario sin permiso y éxito para uno con permiso. Cada FormRequest nuevo tiene un test con una entrada inválida.
- Los cálculos con dinero, fechas o plazos se prueban con casos límite: redondeo, cambio de período y zona horaria.
- `markTestSkipped()` lleva el motivo y no cuenta como cobertura. Un test que pasa solo con el reintento de Playwright es inestable: se corrige o se reemplaza.

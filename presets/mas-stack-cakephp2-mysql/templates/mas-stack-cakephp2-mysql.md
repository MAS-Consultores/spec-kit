# MAS Stack Scaffold: CakePHP 2.x + MySQL

This placeholder marks the bundled MAS stack preset for legacy CakePHP 2.x and
MySQL projects. Future slices will add stack-specific templates, commands,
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

Incluye la base mas-core (principios XII y XIII). Legacy: PHPMD, jscpd y phpcs informan sobre el diff, con baseline. Bloquean datos versionados, `Auth->allow()` nuevo sin justificación, permisos por ID de usuario y archivos basura. `check-base-branch` exige `master` desde `testing` o `hotfix/*`. Más de 300 líneas sin tests informan y piden Validación manual.

## Testing automático

`specify init --stack cakephp2-mysql` instala el kit de `mas-core/testing`: `.github/workflows/tests.yml`, `.github/scripts/` y `e2e/` (solo los archivos que no existían). La copia completa, los ejemplos y `kit.json` quedan en `.specify/testing/`. Capas: unitarios con `AllUnit` (CakeTestCase) → integración con MySQL 5.7 (`AllIntegration` si existe) → Playwright si hay specs en `e2e/`. MySQL 5.7 corre en `ubuntu-latest` con `--ulimit nofile=65536:65536`. Reglas: Node 26.13.1, runners `ubuntu-latest`, Playwright sin screenshots, video ni trace, y cero tests en una capa obligatoria = rojo. Revisa con `python3 .specify/testing/check_testing_config.py` o la skill `mas-testing-config`.

Reglas de tests del principio V para este stack (legacy, sin reescribir módulos fuera de la spec):

- Cada criterio de aceptación tiene al menos un test automatizado. Si el código tocado no se puede aislar, la spec lo justifica y la sección "Validación manual" del PR describe los pasos. Lógica de modelos, componentes y helpers va en `app/Test/Case/Unit/` (`AllUnit`). Lo que necesita MySQL va en integración con fixtures de CakePHP (`$fixtures`). Playwright cubre solo los flujos críticos.
- Los datos de prueba salen de fixtures versionados y de `PlaywrightSeedShell` para el e2e. No se copian datos de producción.
- Cada acción nueva en `Auth->allow()` o regla de `isAuthorized()` tiene un test que verifica el acceso denegado y el permitido.
- Un bug corregido lleva primero un test que lo reproduce, cuando el código tocado lo permite.
- `markTestSkipped()` lleva el motivo y no cuenta como cobertura. Un test que pasa solo con el reintento de Playwright es inestable: se corrige o se reemplaza.

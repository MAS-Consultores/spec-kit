# MAS Stack: Moodle 5 Portal

Institution-facing Moodle 5 portal workflows. Canonical stack rules live in
`src/specify_cli/mas.py` (`moodle5-portal`) and are materialized into
`.specify/memory/stack-context.md` during `specify init --stack moodle5-portal`.
This file mirrors that catalog for maintainers.

## Native Capability Reuse (Moodle)

**MUST**

- Reuse Moodle core APIs, database tables, capabilities, events, logging mechanisms,
  enrolment models, course and user APIs, access tracking, completion tracking, and
  reporting facilities before introducing custom tables or duplicated logic.
- Before creating a custom Moodle database table, document in the plan's
  `Native Capability Reuse Review` which Moodle core tables and APIs were evaluated.
- If Moodle already stores or exposes the required information, consume the existing
  Moodle source of truth instead of duplicating data.

**SHOULD**

- Prefer official Moodle documentation and supported extension points over custom
  persistence, services, or parallel abstractions.

**MUST NOT**

- Duplicate core Moodle data such as users, courses, roles, enrolments, capabilities,
  logs, grades, access records, last access or activity records, or activity
  completion unless a documented architectural reason exists in the plan.
- Create custom tables for last access, activity, enrolment, grade, capability, or log
  data when Moodle core already provides the required information.

Custom Moodle plugin tables MUST be limited to plugin-owned domain data not already
represented by Moodle core or an existing supported plugin API.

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

Incluye la base mas-core. El core de Moodle en `public/` se excluye del presupuesto. Los plugins propios usan `moodle-plugin-ci`. Un upgrade de core no se mezcla con cambios funcionales. PHPMD y jscpd bloquean solo líneas nuevas.

## Testing automático

`specify init --stack moodle5-portal` instala el kit de `mas-core/testing`: `.github/workflows/tests.yml`, `.github/scripts/` y `e2e/` (solo los archivos que no existían). La copia completa, los ejemplos y `kit.json` quedan en `.specify/testing/`. Capas: unitarios sin Moodle → PHPUnit y Behat de Moodle (`moodle-plugin-ci`, MOODLE_503_STABLE, PHP 8.3, MySQL 8.4) → Playwright contra `php -S`. Detecta `public/` (Moodle 5.1+), Moodle clásico o solo plugins `local_*`; la app propia va en `CUSTOM_APP_DIR`. Reglas: Node 26.13.1, runners `ubuntu-latest`, Playwright sin screenshots, video ni trace, y cero tests en una capa obligatoria = rojo. Revisa con `python3 .specify/testing/check_testing_config.py` o la skill `mas-testing-config`.

Reglas de tests del principio V para este stack:

- Cada criterio de aceptación tiene al menos un test. La lógica pura (cálculos, validaciones, transformaciones) va en unitarios sin Moodle (`tests/unit/` y `public/local/<plugin>/tests/` con su `phpunit.xml`). Lo que usa la API, la base de datos o las capabilities de Moodle va en PHPUnit con `advanced_testcase` (`resetAfterTest()`). Los flujos de usuario críticos van en Behat; Playwright queda para flujos de punta a punta que Behat no cubre.
- Los datos de prueba se crean con los generadores de Moodle (`$this->getDataGenerator()`, generadores del plugin en `tests/generator/`) o con los pasos `the following "..." exist` de Behat. No se usan usuarios, cursos ni correos reales, ni se depende de IDs fijos.
- Cada `require_capability()`, `require_login()` o regla de visibilidad nueva tiene un test con un rol permitido y otro sin permiso. Las funciones externas (web services) nuevas tienen un test que valida parámetros y estructura de retorno.
- Cálculos de calificaciones, fechas o plazos se prueban con casos límite: redondeo, cambio de período y zona horaria del usuario.
- `markTestSkipped()` o un escenario Behat sin pasos llevan el motivo y no cuentan como cobertura. Un test que pasa solo con el reintento de Playwright es inestable: se corrige o se reemplaza.

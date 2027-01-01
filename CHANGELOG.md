# Changelog

<!-- insert new changelog below this comment -->

## [1.5.1+mas.1] - 2026-12-15

MAS fork release based on upstream Spec Kit 1.5.1. Package version uses the local `+mas.N` convention; Git tags for this fork remain `vX.Y.Z-mas.N`.

Upstream 1.5.1 is included in full from the published release tag `v1.5.1`. Notable upstream changes: PowerShell 7 requirement in the install docs, PowerShell coverage on `pwsh` only, FileHelper `stat` and in-place byte rewrite, extension info showing installed version and disabled state, workflow status keeping bracketed step IDs, `uvx` self-upgrade in relocated caches, bash registry layer priority on Windows, setup-uv 10.4.2, and catalog/preset updates. There are no new or removed `/speckit-*` commands in this sync. The MAS stacks, constitution (principles XI, XII, and XIII), guidelines, workflows, release workflows (tags `vX.Y.Z-mas.N` installing from MAS-Consultores/spec-kit), nestjs-react quality gates (including `no-magic-numbers` as error), Conventional Commits, hygiene/clean-code, testing kits, and the PR rule stay in place. The bundled git extension stays at 1.0.12 because this release does not change its helpers.

## [1.5.0+mas.1] - 2026-12-15

MAS fork release based on upstream Spec Kit 1.5.0. Package version uses the local `+mas.N` convention; Git tags for this fork remain `vX.Y.Z-mas.N`.

Upstream 1.4.6, 1.4.7, 1.4.8, 1.4.9, and 1.5.0 are included in full. Notable upstream changes: PowerShell 5.1 deprecation notice, commit messages with double quotes kept intact on Windows PowerShell 5.1 (`git commit -F`), re-init keeps other installed integrations, workflow expression fixes (boolean and/or, pairwise comparisons, exponent literals), UTF-8 BOM handling, and generated community catalog docs. There are no new or removed `/speckit-*` commands in this sync. The MAS stacks, constitution (principles XI, XII, and XIII), guidelines, workflows, release workflows (tags `vX.Y.Z-mas.N` installing from MAS-Consultores/spec-kit), nestjs-react quality gates (including `no-magic-numbers` as error), Conventional Commits, hygiene/clean-code, and the PR rule stay in place. The bundled git extension moves to 1.0.12 so existing installs pick up the PowerShell helpers: they keep the file-based commit, take upstream's `try/finally` cleanup, and write the trailing newline the bash helpers already write. This sync also keeps 1.4.5+mas.7 from PR #35 (testing kits, J18-J25, CI only on pull requests), merged to `main` on 2026-12-16.


## [Unreleased]

## [1.4.5+mas.7] - 2026-12-09

Reúne en `auto-tests` dos líneas de trabajo: las mejoras de las rondas J18 a J25 (que se integraron sobre `main` hasta 1.4.5+mas.5) y el arreglo de ramas de feature de `main` (PR #33, que se publicó como mas.6 y aquí se renumera a mas.7 para no chocar con esta rama). Las mejoras J18 a J25 son: summaries de GitHub Actions en todos los workflows, Moodle sin PHPUnit del core, tamaño de PR que solo avisa, gates de seguridad y código limpio sobre el diff, y las correcciones encontradas con `act` y con CI real. Lo de `main` se conserva: `ci.yml` con shards y plan de tests, `lint-gates.yml`, logging con pino y audit, telemetría del arnés en la rama `metrics`, `check-new-deps`, `check-gate-gaming`, `check-spec-traceability` y la fusión de `hygiene.yml` al reinstalar.

### Ramas de feature (de `main`, PR #33)

- `create-new-feature` (sh, ps1 y py): al numerar la feature cuenta también las ramas `NNN-*` locales y remotas que aún no se fusionaron, no solo `specs/`; volver a la base ya no repite `001` (D28-17). El dry-run no cuenta ramas git.
- Un re-run de `/speckit.specify` en la rama de la feature la reutiliza con `--reuse-current` (`-ReuseCurrent` en PowerShell) en vez de hacer `git checkout -b` otra vez (D28-18). `speckit.specify.md` prohíbe volver a correr `create-new-feature-branch`, así que el hook `before_specify` de la extensión git no crea una segunda rama (D28-20).
- `finish-feature` (sh y ps1) no inventa `main` en el primer commit cuando la base del repo es `testing`, `master` o `develop` (D28-19).
- Tests: `tests/test_mas_branch_sprawl.py`. Detalle en `presets/mas-stack-nestjs-react/REGRESIONES.md`, sección «Ramas de feature (v1.4.5-mas.7)».

### Métricas del arnés: se quita `harness-weekly.yml`

- Se elimina `presets/mas-stack-nestjs-react/reference/.github/workflows/harness-weekly.yml`, el workflow que publicaba `docs/metrics/runs.jsonl` y `harness.md` en la rama `metrics`. Guardar las métricas se retoma más adelante.
- Se conservan `scripts/merge-week-metrics.mjs` (con su `--self-test`), `harness-telemetry.mjs` (lo corre `pnpm verify`) y el artefacto `harness-telemetry` que sube el smoke del kit (`nestjs-react-smoke.yml`), además de `pnpm metrics`, que lee `origin/metrics`.
- Se ajustan las referencias: las reglas de CI minutos (`AGENTS.md`, `ci-minutes.mdc` y la constitución de nestjs-react) ya no citan `publish-metrics` como ejemplo; `REGRESIONES.md` suma D28-21; los tests de `mas3`, `mas4`, `mas5` y `ci_summary` dejan de exigir el workflow, y `test_mas_v145_mas7.py` comprueba que no queda rastro.

### Los workflows solo corren en pull requests a `testing`, `master` y `main`

- Los workflows que el kit instala en cada proyecto ya no corren en `push` ni en `schedule`. `pull_request` queda filtrado a `branches: [testing, master, main]` (conserva sus `types`) y `workflow_dispatch` se mantiene donde estaba. Afecta a `presets/mas-core/templates/ci/{pr-hygiene,security,conventional-commits}.yml`, a los `tests.yml` de cakephp2, laravel y moodle y a los workflows de `presets/mas-stack-nestjs-react/reference/.github/workflows/`. Los workflows propios del repo del kit no cambian.
- `ci.yml` de nestjs-react: se elimina el job `post-merge` (la suite completa en push y de noche), la rama de `prepare` que clasificaba eventos que no son PR y los `if` por `push`/`schedule`. La suite completa sigue corriendo en un PR cuando el plan de tests no puede acotar el diff, y siempre en un PR a `main` o `master`. `e2e.yml` pierde `push` y su `if` solo mira el borrador.
- `gitleaks.yml` (antes push a `main`) y `visual.yml` (antes `schedule`) quedan solo manuales; en un PR gitleaks ya lo corre `lint-gates.yml`. `commits.yml` y `upgrade-on-data.yml` siguen solo manuales y no reciben `pull_request` hasta que Simón decida.
- Costo: un commit que llega a una rama sin PR (por ejemplo un push directo) ya no dispara CI, y no hay corrida nocturna.
- Se actualizan `AGENTS.md`, `ci-minutes.mdc`, la constitución de nestjs-react, `docs/mas/security-gate.md`, las guías de testing, `REGRESIONES.md` (D28-22) y los tests `mas5` y `security_gate`; `test_mas_v145_mas7.py` fija los disparadores de los 19 workflows.

### Conventional Commits activo en el PR de todos los stacks

- `specify init` instala `.github/workflows/conventional-commits.yml` en cakephp2-mysql, laravel-inertia-react, moodle3, moodle5-plugin y moodle5-portal cuando la integración no es `none` (la misma condición que `security.yml`). Antes solo quedaba la plantilla en `.specify/templates/ci/` y había que copiarla a mano. Se escribe si falta y, en un init posterior, se actualiza solo si sigue idéntica a la copia anterior del kit; si el proyecto la editó, se conserva y se lista.
- Disparador: `pull_request` a `testing`, `master` y `main` (opened, edited, synchronize, reopened), sin `push` ni `workflow_dispatch` (la plantilla no lo tenía).
- La plantilla busca `check-commit-msg.sh` y `ci-summary.sh` en `.specify/scripts/bash` y, si no están (proyectos `--script ps`), en `.specify/presets/mas-core/scripts/bash`.
- nestjs-react no recibe el workflow genérico: `lint-gates.yml` ya corre `scripts/check-commits.mjs --title` (commitlint del merge-base a HEAD y del título del PR) en cada PR; `commits.yml` sigue manual.
- El hook local `commit-msg` no cambia. `visual.yml` sigue solo manual.
- Docs: plantillas de los cinco stacks PHP, `GUIA.md`, `docs/mas/initialization-contract.md`, `AGENTS.md`, `ci-minutes.mdc` y la constitución de nestjs-react. `REGRESIONES.md` suma D28-23; `test_mas_v145_mas7.py` lo prueba.

### Seguridad del esqueleto de auth de Nest (Agentic Security Review)

Tres hallazgos del review del PR en `presets/mas-stack-nestjs-react/reference/apps/api/src/modules/auth/`.

- Login CSRF (alto, D28-24): `CsrfGuard` ahora rechaza `Sec-Fetch-Site: cross-site` y un `Origin` fuera de `CORS_ORIGIN` también en los handlers `@Public()`, login incluido; el chequeo corre antes del atajo público y un handler público solo se salta el token. `@SkipCsrf()` sigue siendo la exención Bearer.
- Intentos de contraseña sin límite (alto, D28-25): bloqueo por cuenta con contador en `rate_limit_buckets` (clave por hash del email normalizado, también para emails inexistentes) actualizado en la misma transacción que `users.failed_login_count` y `users.locked_until` (migración `20261209000000_login_lockout`). Por defecto 5 fallos en 15 min bloquean 15 min (`LOGIN_LOCKOUT_THRESHOLD`, `LOGIN_LOCKOUT_WINDOW_SECONDS`, `LOGIN_LOCKOUT_COOLDOWN_SECONDS`); un login correcto reinicia el contador; la respuesta es el mismo 401 y Argon2 corre en todos los caminos. `POST /auth/login` suma un throttler propio por IP (`SensitiveThrottle("credentials")`, `LOGIN_IP_THROTTLE_LIMIT`, 10/min) que `skipIf` aplica solo a esas rutas. El componente `nest-throttler` exige ahora el contador por cuenta, no solo el paquete. `.env.example` y los workflows de e2e (esqueleto y `nestjs-react-smoke.yml`) suman las variables.
- Cookie de refresh (medio, D28-26): pasa de `__Secure-refresh_token` en `/api/v1/auth` a `__Host-refresh_token` con `Path=/` y sin `Domain`; en HTTP local sigue `refresh_token`, también en `/`. Emitir y limpiar expiran la cookie vieja en su ruta anterior.
- Docs alineadas: controles 2, 6 y 7 de la plantilla del stack, la constitución, `security_controls` y `anti_patterns` de `mas.py`, `components.yml` (y `docs/mas/components.md` regenerado), `apps/api/AGENTS.md` y el snapshot de API pública de `throttle/index.ts` (exporta `sensitiveKind`). `REGRESIONES.md` suma D28-24, D28-25 y D28-26; los prueban `test_mas_v145_mas7.py` y `test_mas_security_controls.py`. La versión no cambia.

### Arreglos de los 4 checks que fallaron en el PR #35 (D28-27 a D28-31)

Corridos sobre `9d23a0f1`; ninguno depende de los arreglos de auth (D28-24 a D28-26).

- `Lint & dependency audit` (D28-27): el `pip-audit` pasó (sin vulnerabilidades); fallaban `ruff` (`F821 kit_refresh`, `F401 MAS_STACKS`), la guardia de `FileHelper`, `git diff --check` y `markdownlint`. `__init__.py` delega la E/S del esqueleto en `kit_refresh.py`; `kit_refresh.py`, `mas.py`, `mas_components.py` y `mas_testing.py` quedan en la lista de límites de bajo nivel de la guardia y en `design/file-helper.md`.
- `NestJS React stack smoke / reference` (D28-28): `check-shadcn.mjs` se salta `.specify`, cuyo `components.json` es el registro de componentes del kit y no una configuración de shadcn.
- Rutas de archivo en el esqueleto de Nest (D28-31): `check-shadcn.mjs`, `check-colors`, `check-i18n`, `check-lint-fixtures`, `check-duplicate-contract-fixtures`, `check-settings-card`, `check-skips`, `check-prerelease`, `check-mjml`, `run-knip` y `generate-openapi`, más `eslint.config.js`, `apps/web/vite.config.ts`, `apps/web/e2e/global-setup.ts` y `apps/api/test/api.e2e.ts`, pasan de `new URL(..., import.meta.url).pathname` a `fileURLToPath(...)` de `node:url`. `pathname` deja los espacios como `%20` (todos esos scripts fallaban con `ENOENT` si el proyecto vivía en una ruta con espacios) y en Windows da `/C:/...`.
- `NestJS React D18 gates / e2e-critical`: el job tiene Postgres, variables de CI y `db:generate`, migrate y seed antes de Playwright, porque el config crítico levanta la API real.
- `Test Python / pytest (windows-latest, 3.14)` (D28-30): los tests de scripts bash usan `requires_bash` (en el runner `bash` es el lanzador de WSL), los escenarios `ps` con herramientas falsas en bash se saltan en Windows, y `report.py` y `check_testing_config.py` escriben UTF-8.

### Integración de las dos ramas

- Runners: se mantiene `ubuntu-latest` (la decisión de `main`/auto-tests), también en los workflows nuevos de esta ronda (`e2e.yml` de nestjs-react).
- Constitución 1.9.0: suma a la 1.8.0 de esta rama las secciones **CI minutes** y **Flujo de agentes** de `main` (que allí eran la 1.3.0).
- `specify init` sin TTY y sin `--integration`: reutiliza la integración ya instalada (`main`, D25-01); en un proyecto sin integración sigue sin elegir copilot en silencio y exige `--integration` o `SPECKIT_INTEGRATION_DEFAULT`.
- `hygiene.yml`: `merge_hygiene_yml` de `main` (conserva overrides al reinstalar el mismo stack) ahora también conoce `clean_prerequisites`, `static_gates`, `tsc_projects`, `security_full_mode`, `semgrep_packs`, `security_excludes` y `shared_globs`. `own_code_block` ya no se escribe; si un archivo viejo lo trae, se conserva como clave desconocida y nadie lo lee.
- nestjs-react: `diff-quality`, `mutation`, `security`, `e2e-critical` (con sus shards) conservan la estructura de `main` (concurrency, `ready_for_review`, borradores, detección de diff de docs, shards, publicación en `metrics`) y suman el summary de `ci-summary.sh`, los gates con motivo y la base e2e. `lint-gates.yml` también escribe su summary. El código limpio del diff corre solo en `lint-gates` (pr-hygiene). `gitleaks.yml` queda manual como en `main`. `e2e.yml` (suite completa) respeta borradores y la concurrencia de `main`. Los jobs que levantan la API reciben `CSRF_SECRET` y `COOKIE_SECURE`.
- nestjs-react, API: el login combina el `requestId` y los eventos de audit de `main` con las cookies de sesión (`csrf-csrf`) de esta rama; `AppModule` carga `LoggingModule` y `ErrorsModule`.
- Moodle: se quitan el job `integracion` (PHPUnit con core), `register-integration-suite.php` y los ejemplos `tests/integration/example_integration_test.php` y `local/ejemplo/tests/repository_integration_test.php` con sus referencias en workflows, docs y tests.

### J18: Moodle sin PHPUnit del core, tamaño de PR que solo avisa y mejoras del benchmark de kits

- Moodle (moodle3, moodle5-plugin, moodle5-portal): el kit de testing ya no corre PHPUnit del core. Quedan PHPUnit aislado (`unitarios`), Behat y Playwright; los jobs e2e dependen de `unitarios` y `e2e_gate`. Se borran `register-integration-suite.php` y los ejemplos de integración. El camino denegado se prueba con Playwright (`nopermissions`) y Behat; los controles 1, 2, 7 y 9 del registro pasan a Behat/Playwright. Límite: no hay test de la capa de datos fuera del navegador ni test del upgrade en ejecución (H15 lo revisa estático).
- Behat y Playwright no guardan capturas ni video: `plugin-ci-install.sh` quita `behat_faildump_path` del `config.php` de moodle-plugin-ci, CI no usa `--dump`, y `check_testing_config.py` marca ambos (regla `behat`).
- Tamaño del PR: nunca bloquea en ningún stack. Más de 800 líneas propias imprime `AVISO`; se va `own_code_block` (1500) de `hygiene.yml`. Un segundo spec en el mismo PR sigue bloqueando (salvo `pr-grande-justificado`). Constitución, mensaje de `check-pr-size` (sh/ps1) y tests al día.
- H15 `check-moodle-upgrade` (sh/ps1, K12): un `db/install.xml` cambiado en un plugin existente con `version.php` subido exige `db/upgrade.php` en el diff con un paso para la nueva versión. Plugin nuevo: informa. Sin subir versión: aviso. Marcador `mas-hygiene: sin-upgrade`: informa. Corre en `pr-hygiene.yml` y `check-hygiene.sh` para Moodle.
- Semgrep Cake (K2): `mas-cake-security-check-disabled` (`csrfCheck`/`validatePost` en `false`), `mas-cake-security-component-unloaded` y `mas-cake-unlocked-actions`, con fixture en `tests/fixtures/semgrep/`. Nest (K1): `mas-nest-public-endpoint` (WARNING) lista cada `@Public()`.
- Código heredado sin bloquear (K3, K4, K5): `check-security` en modo completo acepta `--changed` (los workflows lo pasan en PR) y `.specify/security-baseline.txt` (`--write-baseline`); esos hallazgos salen como `HEREDADO`. El diff sigue bloqueando todo hallazgo nuevo. `tsc` con `--names` informa errores de archivos fuera del cambio. Las exclusiones de Moodle son nombres sueltos (`classes`, `db`), así que un plugin en la raíz del repo ya no marca sus clases. phpcs 4 con exit 3 cuenta hallazgos (K10).
- CakePHP (K11): el health check de `serve-app.sh` acepta cualquier HTTP < 500 (`CAKE_HEALTH_PATH`), así que el home con `debug` 0 (404) no rompe el e2e ni obliga a rerutear `/`.
- nestjs-react: el esqueleto trae `.github/workflows/e2e.yml` (job `e2e-full`: Postgres limpio, `migrate deploy` que falla con `No migration found`, seed, API real con health 200, `test:e2e:api`, MCP y Playwright). `playwright.critical.config.ts` junta todo `@critical` bajo `e2e/` con los servidores de la suite completa, y `e2e-critical` prepara la base (B5). `upgrade-on-data.mjs` lista las migraciones de la base con `ls-tree <dir>/` (B3).
- nestjs-react (B6): `apps/api` `test:e2e` ya no lista archivos a mano. Corre `vitest run --config vitest.e2e.ts --exclude test/mcp.e2e.ts`, así que un `*.e2e.ts` que agregue una feature entra en la suite. MCP sigue en `test:mcp`.
- Modularización: `check-shared-files` (sh/ps1, solo aviso) lista los archivos compartidos del starter que el PR modifica (`shared_globs` por stack en `hygiene.yml`); la constitución pide dejar la lógica en el módulo de la feature.
- Laravel: `hygiene_tools` ya no promete un 80 % de cobertura del diff que ningún gate mide.
- Constitución 1.8.0.

### Fase B (v6 de los seis stacks): correcciones encontradas al construir dos features por stack

- Moodle: `check-moodle-entrypoints` (sh/ps1) no exige `config.php` en `lib.php` ni `locallib.php` (chocaba con `MoodleInternalNotNeeded` de moodle-cs). Las plantillas PHPMD de Moodle aceptan las globales de Moodle en `UnusedLocalVariable` (moodle-cs rechaza `@SuppressWarnings`). `test_globs` de moodle5-plugin suma `tests/*` y `*_test.php`, y portal `*_test.php`. Las plantillas phpcs (Moodle y CakePHP) y `check-static` excluyen `.github/` (scripts de CI del kit, no código de la app).
- CakePHP: el kit de testing usa `utf8mb4` en la base, la conexión de prueba y los usuarios de Playwright.
- nestjs-react, esqueleto: los guards eximen solo por metadata. `guarded-request.guard.ts` devuelve el request solo en HTTP y sin `@Public()` (handler o controller); el MCP es público por los decoradores que aplica `McpModule.forRoot({ decorators })`. Se borran `isMcpTransport`, `restrictedSessionAllows` y `requestPath`; `@AllowRestrictedSession()` marca `me` y `logout`. `permissionRule()` reemplaza la inflexión de `subjectFor()` (`records:read` → acción `read` sobre `records`; un código mal formado lanza). El sello de cambio de contraseña compara en segundos enteros (`iat >= floor(passwordChangedAt / 1000)`): un login en el mismo segundo del cambio ya no se rechaza; los tokens anteriores siguen fallando por `tokenVersion` y por los refresh revocados. Los specs de los tres guards prueban que una URL nunca exime. Se va también el clon jscpd entre `jwt-auth.guard.ts` y `permissions.guard.ts`, que hacía fallar la higiene del PR que adopta el esqueleto.
- nestjs-react: `quality-gates.json` del esqueleto nombra solo módulos que existen (`auth`); `nomina` y `permisos` no existían y la mutación no mutaba nada real. Snapshot de API pública del módulo `errors` (faltaba) y de `auth` con su justificación.
- nestjs-react, `check-mutation.mjs`: los mutantes estáticos no traen `coveredBy` (Stryker los corre contra todos los tests), así que ya no invalidan la cobertura perTest; Stryker corre con `break: null` y el gate es solo `mutationScore()` (muertos / (muertos + sobrevivientes + timeout)).
- nestjs-react: el test de token CSRF alterado en `session-cookies.service.spec.ts` es determinista (el sufijo fijo `00` coincidía con el token 1 de cada 256 veces). `apps/api/tsconfig.build.json` excluye `src/**/*.spec.ts`: `nest build` compilaba los specs y uno que importa `test/` rompía el build.

### Gates estáticos y filtro de errores de NestJS (paso 4b)

- `check-static.sh` / `check-static.ps1` (mismo comportamiento) corren los gates de `static_gates` en `.specify/hygiene.yml`, desde `check-hygiene.sh` y desde un paso nuevo de `pr-hygiene.yml`. Bloquean en todos los stacks, también los legacy. Un gate cuya herramienta falta o no corre falla.
- Laravel: Larastan (PHPStan nivel 6) es obligatorio. `specify init` escribe `phpstan.neon.dist` y `phpstan-baseline.neon` si faltan (son del proyecto). La baseline solo lista código heredado y solo puede achicarse: con el diff, una entrada nueva o un `count` mayor fallan, y solo el cambio que agrega la baseline puede llenarla (nunca con archivos que ese cambio agrega). `tsc --noEmit` sobre `tsc_projects` (`tsconfig.json`) también es gate.
- CakePHP y Moodle: phpcs es obligatorio y cuenta solo las líneas agregadas. Moodle usa `moodle-extra` de moodle-cs 3.9 (el estándar de `moodle-plugin-ci`) más funciones de debug prohibidas, `eval`, backticks, `@` y anidamiento máximo 4. CakePHP usa `MAS-CakePHP2`: las reglas de PSR-12 que no chocan con CakePHP 2 más sus convenciones (tabs, llaves K&R, `_` en miembros protegidos, docblocks en columna 0, `(int)$x`). Ni PSR-12 puro (marcaría casi cada línea) ni el estándar CakePHP (5.x es para CakePHP 4/5; 1.x no corre en phpcs 3). PHPMD sigue a cargo de tamaño y complejidad; phpcs no repite esas reglas. Detalle en `docs/mas/clean-code-gate.md`.
- `security.yml` (core y esqueleto nestjs-react): un paso "Kit scripts" elige `.specify/scripts/bash` o, en proyectos `--script ps`, la copia de `.specify/presets/mas-core/scripts/bash`; el escaneo y `check-components` usan `${MAS_SCRIPTS}`. `pr-hygiene.yml` hace lo mismo para `check-static`.
- nestjs-react, esqueleto: `AllExceptionsFilter` global (`apps/api/src/modules/errors`, `APP_FILTER`). Todo error responde `{ code, message, requestId }` y el header `X-Request-Id`; el error completo va al log con el mismo `requestId`; los 5xx, los errores de Prisma y los mensajes internos nunca llegan al cliente (P2002 y P2025 se responden como 409 y 404 genéricos). `mas/module-layout` acepta el rol `filter`, y un spec puede importar las clases de error de `@prisma/client/runtime/` (sin cliente). Tests: 12 unitarios (incluye que los errores de Prisma no se filtran) y 2 e2e de la forma compartida. Lockfile sin cambios; TypeScript sigue en 6.0.3.
- Registro: `laravel-larastan` y `cake-phpcs`/`moodle-phpcs` pasan a obligatorios; nuevos `laravel-tsc` y `nest-exception-filter`. Plantillas de stack, `hygiene_tools`, `mas.py` (RFC 9457 → `{ code, message, requestId }`) y `stack-catalog.md` al día.

### Componentes obligatorios: un registro por stack (paso 4)

- Fuente única: `presets/mas-core/components.yml` (componentes compartidos, con los `stacks` a los que aplican) y `presets/mas-stack-<id>/components.yml` (los del stack, `mode`, `applies_when` y `gate_config`). Cada componente tiene `id`, categoría (`security`, `quality`, `sast`, `supply-chain`, `testing`), controles del principio I, `why`, herramienta o paquete, `proof` (gate, regla Semgrep, test del kit, test del proyecto), `evidence` verificable y `docs`: el texto exacto que cada copia en prosa (plantilla de stack, constitución, `mas.py`) debe conservar. `specify_cli.mas_components` lo carga y valida.
- `specify init` escribe `.specify/components.json` y la sección `# Mandatory Components` de `.specify/memory/stack.md`. `docs/mas/components.md` se genera desde el registro.
- `check-components.sh` / `check-components.ps1` (mismo comportamiento): verifican cada componente en el proyecto. Falta = falla en stacks `block` y se informa en `report` (cakephp2-mysql, moodle3). Sin código de aplicación todavía: `PENDIENTE`. Sin `components.json` (kit anterior): se omite. Una brecha aceptada va en `.specify/components-debt.yml`, que el kit no toca. `security.yml` (core y esqueleto nestjs-react) corre el check.
- `tests/test_mas_components.py`: registro válido, anclas en cada copia, `gate_config` igual a `MasStack` y `hygiene.yml`, controles 1–9 (10 en portal) cubiertos, doc generado al día, scripts sh/ps1 iguales en resultado, esqueleto nestjs-react completo.
- Deriva corregida: la plantilla CakePHP decía `APP_DEBUG` (el proyecto y CI usan `CAKE_DEBUG`, `CAKE_SECURITY_SALT`, `CAKE_CIPHER_SEED`); `mas.py` del portal no tenía escape de salida ni "no forzar `$CFG->debug`"; nestjs-react no mencionaba `helmet()`.
- CakePHP: el hallazgo `tainted-filename` en `app/webroot/index.php` es código del framework (el front controller compara `PHP_SELF` con `WWW_ROOT` para el servidor integrado); queda como WARNING, sin `nosemgrep`. Documentado en `security-gate.md` y la plantilla del stack.
- nestjs-react: `pnpm-workspace.yaml` del esqueleto activa `minimumReleaseAge: 10080`, `trustPolicy: no-downgrade` y `blockExoticSubdeps: true`, con `trustPolicyExclude` por versión exacta para `chokidar@4.0.3` y `prisma@7.10.1` (mismo publicador npm que la versión anterior, revisado el 2026-11-30). Plantilla y constitución lo exigen.

### Seguridad, paso 3: decisiones aplicadas al kit

- `security_full_mode: block` en moodle5-portal, moodle5-plugin, laravel-inertia-react y nestjs-react: el escaneo completo en `main` falla con un hallazgo bloqueante. cakephp2-mysql y moodle3 siguen en `report`. En nestjs-react, `security.yml` y `gitleaks.yml` del esqueleto ahora corren también en `push` a `main` y a mano (antes solo en PR), así que el escaneo completo llega a `main`; el gate de diff sigue solo en PR.
- GitHub Actions: toda acción de las plantillas de workflow va fijada al SHA completo del commit con un comentario de versión (`actions/checkout@3d3c42e… # v7.0.1`). La regla de Semgrep sobre tags mutables sigue en WARNING. `test_kit_workflows_use_latest_verified_action_majors` exige el SHA y el comentario.
- Laravel, denegado por defecto: `bootstrap/app.php` agrega `auth` a todo el grupo `web`, y cada ruta pública lo quita con `->withoutMiddleware('auth') // public: <motivo>` (más `guest` donde corresponde). Reemplaza el `nosemgrep` por ruta. Reglas nuevas: `mas-laravel-route-without-auth` (ERROR, `bootstrap/app.php` sin `auth` global), `mas-laravel-public-route-without-reason` (ERROR, `withoutMiddleware('auth')` sin `// public:` en la línea) y `mas-laravel-public-route-review` (WARNING, lista cada ruta pública; en modo diff, solo las nuevas). Plantilla de stack, checklist de seguridad, `docs/mas/security-gate.md` y tests al día.
- nestjs-react, esqueleto: `csrf-csrf` 4.1.0 (double-submit firmado con `CSRF_SECRET`, atado al claim `csrf` del access token) reemplaza el guard CSRF hecho a mano; `CsrfGuard` además rechaza `Sec-Fetch-Site: cross-site` y un `Origin` fuera de `CORS_ORIGIN`. `JwtAuthGuard` extiende `AuthGuard('jwt')` con `JwtStrategy` (passport-jwt). `SessionCookies` es el único lugar que escribe las cookies: `Secure`, `HttpOnly`, `SameSite=Lax`, `__Host-access_token`, `__Host-csrf_token` y `__Secure-refresh_token` (el refresh vive en `/api/v1/auth`, por eso no puede llevar `__Host-`); `COOKIE_SECURE=false` los apaga solo en desarrollo local con HTTP. Variables nuevas en `.env.example`: `CSRF_SECRET` (obligatoria) y `COOKIE_SECURE`. Lockfile con `csrf-csrf`; TypeScript sigue en 6.0.3. Tests nuevos: `session-cookies.service.spec.ts`, `csrf.guard.spec.ts`, `config/env.spec.ts`, el guard con passport y e2e de cookies en modo producción y de mutaciones sin token o de otro sitio.
- CakePHP: `cake-env.sh` genera `CAKE_SECURITY_SALT` y `CAKE_CIPHER_SEED` por corrida cuando faltan (enmascarados en Actions), para proyectos que leen `Security.salt` y `Security.cipherSeed` del entorno. `mas-cake-view-echo-without-h` ignora `View/Errors/`, porque `ExceptionRenderer` ya escapa `$name`, `$message` y `$url`.

### Gate de seguridad: Semgrep + gitleaks en los seis stacks

- `check-security.sh` y `check-security.ps1` (mismo comportamiento): Semgrep con las reglas del stack en `.specify/semgrep`, `mas-hygiene.yml`, el `.semgrep.yml` del proyecto y los paquetes del registro de `semgrep_packs`; gitleaks con `.gitleaks.toml` o `.specify/templates/gitleaks.toml`. Con `--base` solo cuenta lo nuevo y siempre bloquea; el escaneo completo bloquea salvo `security_full_mode: report` (cakephp2-mysql, moodle3). Una herramienta que falta o falla hace fallar el gate. Detalle y ajuste de falsos positivos en `docs/mas/security-gate.md`.
- Reglas nuevas `mas-security-laravel.yml` y `mas-security-nest.yml`; `mas-security-moodle.yml` y `mas-security-cake.yml` reescritas (acceso, CSRF, SQL concatenado, escape, secretos y `debug`). Cada stack recibe solo su archivo; re-init borra los de otro stack.
- `.github/workflows/security.yml` se instala en los cinco stacks PHP (solo si falta, o si sigue igual a la copia anterior del kit) y corre el script en modo diff y completo. nestjs-react: el `security.yml` del esqueleto corre el script (gitleaks sigue en `gitleaks.yml`).
- `hygiene.yml` suma `security_full_mode`, `semgrep_packs` y `security_excludes`. El allowlist de `gitleaks.toml` cubre fixtures, `.env.example`, `.specify/`, `node_modules/`, `vendor/` y `moodle-core/`.
- Decisiones de seguridad: denegación por defecto obligatoria en los puntos de entrada nuevos o tocados y revisión (tarea obligatoria) de los no tocados, cuya falla va como deuda de seguridad; throttling del login obligatorio en todos los stacks (Moodle: `lockoutthreshold` activado y probado); cookies `Secure` + `__Host-` en producción; en NestJS `@nestjs/passport` y `csrf-csrf` obligatorios y MFA opcional.

### Constitución 1.7.0: Principio I operado (seguridad)

El principio I deja de ser solo una lista de estándares: ahora se opera como se hizo con V (tests) y con VII, VIII y XIII (diseño). Es un bump MINOR, porque un `PASS` de seguridad ahora necesita evidencia.

- Constitución: sección "Security controls in plans, tasks, and gates" con nueve controles base verificables (acceso en cada punto de entrada con denegación por defecto, CSRF y nada de GET que cambie estado, validación en el borde, escape de salida, secretos y `debug` desde el entorno, cookies `Secure`/`HttpOnly`/`SameSite`/`__Host-`, throttling del login, sin fuga de errores en producción y registro de seguridad). La deuda de seguridad va a la tabla de problemas heredados, y la Definition of Done suma la revisión de seguridad.
- `plan-template.md` (base y mas-core): tabla obligatoria **Security Controls** (punto de entrada o amenaza, control, mecanismo nativo, test del camino denegado, estado). La tabla de problemas heredados suma la columna de categoría. `PASS` de seguridad no vale con la tabla vacía o con una fila sin test.
- `tasks-template.md` (base y mas-core), `speckit.plan`, `speckit.tasks` y `speckit.implement`: una tarea de seguridad por fila y por historia, con su test denegado, y una revisión final de seguridad.
- Las seis plantillas de stack suman "Controles de seguridad nativos" (se copia a `.specify/memory/stack.md`), y `security-guidelines.md` se alinea (Cake: `debug`, logout por POST, throttle, cookies, `utf8mb4`; Moodle: `sesskey`, `debugdisplay`; Laravel: cookie de sesión).

### 1.4.4+mas.5 (kit; la constitución sigue en 1.6.0)

Solo herramientas y redacción de plantillas: ningún principio cambia, así que la constitución no sube de versión. Sube la versión del kit para que `specify init` sepa que hay contenido nuevo que refrescar.

`specify init --here --force --stack <id>` sobre un proyecto existente ahora actualiza lo que el kit administra (`src/specify_cli/kit_refresh.py`, documentado en `docs/mas/initialization-contract.md`):

- Reinstala `mas-core` y `mas-stack-<id>` cuando el contenido instalado difiere del preset del kit (antes solo instalaba si faltaban). Con eso se renuevan `phpmd.xml`, `pr-hygiene.yml`, `eslint.clean.config.mjs` y los comandos y skills del agente.
- Reemplaza `.specify/memory/constitution.md` cuando es una copia sin cambios de un kit (hash en `.constitution-template.json` o de una versión conocida, 1.3.0 a 1.6.0). Si el proyecto la enmendó y su versión es menor que la del kit, la conserva, escribe la propuesta en `constitution.kit-<versión>.md` y no dice "Project ready".
- Los archivos de la raíz que vinieron del kit (kit de testing, tooling del esqueleto nestjs-react: `eslint/`, `scripts/`, `.github/workflows/`, `eslint.config.js`, `knip.json`, …) se actualizan solo si siguen idénticos a la copia anterior del kit; si el proyecto los cambió se conservan y se listan. `specs/`, el código de la aplicación, `package.json` y los lockfiles no se tocan.
- Imprime un panel "Kit refresh" con lo actualizado, lo conservado y lo que sigue atrasado. Solo dice `Project ready.` si nada quedó atrasado.

`check-moodle-entrypoints` (sh y ps1): acepta repos de un solo plugin (`classes/`, `db/`, `lang/`, `tests/`, `amd/`, `templates/`, `backup/` también en la raíz), no mide carpetas con punto (`.github/`), ni includes con `defined('MOODLE_INTERNAL') || die();` que no cargan `config.php`, ni scripts `CLI_SCRIPT`. Una página que carga `config.php` sin `require_login` sigue fallando. En moodle5-plugin v5 pasa de 6 falsos positivos a 0.

`tasks-template.md` (base y mas-core), `speckit.tasks`, `speckit.implement` y las seis plantillas de stack: los `FR-xxx` se prohíben solo en el código de producción, como dice XIII. Los tests los conservan como mapeo de requisitos; los comentarios de historial siguen prohibidos también en los tests.

Gate de código limpio (`check-clean-diff.sh` y `.ps1`):

- `clean_prerequisites` en `hygiene.yml` (`ruta => comando`). nestjs-react declara el cliente Prisma y `@demo/contracts`: si faltan, el gate los genera; si no puede, falla diciendo por qué. Antes ESLint tipado daba hallazgos `no-unsafe-*` falsos sin avisar. `MAS_CLEAN_NO_BUILD=1` solo verifica.
- Un archivo JS/TS que ningún bloque `files` de `eslint.clean.config.mjs` cubre se informa con `AVISO: eslint no mide …` en vez de contarse como limpio.
- Las vistas `.ctp` de CakePHP pasan por phpmd con `--suffixes php,ctp` (phpmd las saltaba en silencio). `check-debug-leftovers` ya las medía.

Laravel: `eslint.clean.config.mjs` cubre `e2e/**/*.{js,cjs,mjs,ts}` (specs de Playwright con las reglas de tests; config y scripts pueden usar consola y números).

nestjs-react: `diff-quality.yml` suma el paso "Clean code on the diff", que corre `check-clean-diff.sh`. `check-diff-coverage.mjs` ya no cuenta `.specify/**` (copias de referencia del kit) como código de producto.

La plantilla de constitución pasa a 1.6.0 (MINOR). El gate de código limpio que antes daba verde sin medir ahora bloquea, y XIII aclara que un componente obligatorio del stack no es código muerto.

Gate de código limpio (`check-clean-diff.sh` y `.ps1`):

- Lee la salida real de phpmd 2.15/3 (`archivo:línea<espacios>Regla<espacios>mensaje`). Antes esperaba `archivo:línea:Regla`, el formato de los phpmd falsos de los tests, y todo stack PHP daba 0 hallazgos.
- `clean_langs` con varios lenguajes funciona: Laravel corre phpmd y ESLint. Antes la lista salía por líneas, `case " $langs "` no coincidía y no corría ninguno.
- ESLint corre siempre que el diff tenga JS/TS (front de Laravel; api y web de nestjs-react), con `--format json` y desde la raíz del proyecto. Usa primero `node_modules/.bin/eslint` y después el del PATH. Ya no hace falta `eslint-formatter-unix`. Un error de parseo cuenta como herramienta que no pudo medir.
- jscpd se lee de verdad: los bloques `Clone found` se cruzan con las líneas agregadas. Antes corría con `--silent` y nunca reportaba un clon.
- Una herramienta obligatoria que falta, se cae (phpmd con exit 1 o 3, ESLint con exit 2, jscpd con exit distinto de 0) o no tiene `eslint.clean.config.mjs` hace fallar el gate en los dos modos. Los hallazgos siguen informando en cakephp2 y moodle3.
- No mide `moodle-core/`, `.specify/` ni las rutas de `size_excludes` (vendor y los directorios del core de Moodle). Las plantillas Blade se saltan porque phpmd no las puede parsear.

PHPMD obligatorio con un ruleset por stack (`presets/mas-stack-<id>/templates/phpmd.xml`, que `specify init` instala en `.specify/templates/phpmd.xml`). Todos usan cleancode, codesize, design, naming y unusedcode. Los umbrales son complejidad 10, NPath 200, 60 líneas por método, 400 por clase, 5 parámetros, 15 métodos públicos, variables de 3 a 30 caracteres, y `ElseExpression` queda fuera.

- **Moodle**: los globales `$DB`, `$CFG`, `$USER`, `$PAGE`, `$OUTPUT`, `$SITE` y `$COURSE` se aceptan como nombres cortos. Quedan fuera `StaticAccess`, `MissingImport`, `UndefinedVariable` (los scripts de entrada y `lang/`, `db/` y `version.php` llenan variables que lee el core) y `LongClassName` (frankenstyle). El ruleset excluye `*/moodle-core/*`.
- **Laravel**: quedan fuera `StaticAccess` (facades y Eloquent). Excluye `bootstrap/cache` y `storage`.
- **CakePHP 2**: quedan fuera `StaticAccess`, `MissingImport` (no hay namespaces) y `UnusedFormalParameter` (callbacks como `beforeValidate($options)`).

Laravel: `eslint.clean.config.mjs` usa el parser de `typescript-eslint` (antes cada `.ts`/`.tsx` daba error de parseo), y suma `complexity` 10 y `max-lines-per-function` 60. Los stacks PHP reciben `.github/workflows/pr-hygiene.yml`, que instala `eslint@9.39.1`, `eslint-plugin-sonarjs@3.0.1` y `typescript-eslint@8.46.2` en el proyecto. nestjs-react recibe un `eslint.clean.config.mjs` que reexporta su `eslint.config.js` con `HARNESS_ESLINT_FULL=1`: una sola fuente de reglas.

`check-debug-leftovers` (sh y ps1), solo en stacks Moodle (`entrypoint_kind: moodle`): acepta la línea exacta `defined('MOODLE_INTERNAL') || die();` y no mide el core (`moodle-core/` y `size_excludes`). Un `die()` en cualquier otro lugar sigue fallando. `moodle-core/` se agrega a `size_excludes` de los tres stacks Moodle.

`templates/tasks-template.md` (la base que init copia a `.specify/templates/`) trae las tareas obligatorias: tests REQUIRED por el principio V, la tarea de API nativa e i18n por historia, y en la fase final las tareas de código que solo usan los tests y de revisión contra VII, VIII, XII y XIII. Se cambió la base, igual que con `plan-template.md`, para no romper el refresco de shared infra. La checklist del plan ya no dice "(or the spec names its production caller)".

nestjs-react:

- CASL es un componente obligatorio. `PermissionsGuard` decide `@Can()` con la ability de `createAppAbility` en vez de `scopes.includes(...)`, y tiene un spec que cubre el permiso concedido y el 403.
- La constitución del stack, `stack.md` y la memoria de seguridad dicen que CASL no es código muerto bajo XIII y que quitarlo exige cambiar la regla del stack. XIII de mas-core suma "Required stack components are not dead code".
- `mas/module-layout` acepta el sufijo `pipe`.
- `knip.json` ignora `@prisma/client` y `eslint.clean.config.mjs`.

`specify init` sin `--integration` ya no elige copilot en silencio. Con TTY muestra el selector. Sin TTY, o con `--non-interactive`, falla con un mensaje que lista las integraciones, salvo que `SPECKIT_INTEGRATION_DEFAULT` nombre una válida (es una elección explícita del operador).

La plantilla de constitución pasa a 1.5.0 (MINOR: endurece obligaciones) con lo aprendido en la v3 de los proyectos de prueba. VII: un fallback ante entrada inválida falla explícitamente o deja rastro (log o `debugging()`) con la causa; documentarlo en el plan ya no basta. XIII: el código sin llamador de producción se borra salvo que la feature actual lo necesite (sin la salida "la spec nombra el llamador"); el código que solo existe para cumplir una regla de lint se corrige en la configuración del lint; los problemas heredados vistos y no tocados se listan en el plan. VIII: "usa la API nativa" conserva el comportamiento necesario con la llamada nativa y borra el helper que nadie usa. El plan suma la tabla "Inherited problems left untouched".

La plantilla base `templates/plan-template.md`, la que `specify init` copia a `.specify/templates/`, incluye Test Strategy, Design & Code Quality e Inherited problems. (Corrección en 1.6.0: este párrafo decía que init escribía las plantillas MAS resueltas de plan y tasks; ese cambio se descartó porque rompía el refresco de shared infra, y `tasks-template.md` siguió siendo la base hasta 1.6.0.) `language-policy.md` aclara que `lang/en` (y los demás archivos en inglés) llevan valores en inglés y el español va en `lang/es`. El `stack.md` de Moodle explica cómo cubrir una denegación por `require_capability()` (PHPUnit con `required_capability_exception` y/o Playwright sobre la página de error), porque Behat no puede. El de Laravel fija la solución para una regla duplicada back/front: calcular en PHP y pasarla como prop de Inertia.

Correcciones del kit:

- `check-clean-diff.sh` ya no mide archivos borrados (`check-hygiene.sh` y `pr-hygiene.yml` usan `--diff-filter=d`, y el script salta rutas que no existen): borrar código muerto hacía fallar jscpd/phpmd con ENOENT, que se contaba como hallazgos.
- `check-clean-diff.sh` (y su gemelo PowerShell) normaliza las rutas que imprimen phpmd y ESLint (`$root/…`, absolutas, `./…`) antes de buscarlas en el diff, y `added_line` ya no pisa `$line` del bucle. Antes ningún hallazgo real de phpmd o ESLint coincidía con el diff y el gate pasaba siempre.
- Laravel: el gate de ESLint corre desde la raíz del proyecto y falla (exit 1, también en modo info) cuando ESLint no puede cargar el config, `eslint-plugin-sonarjs` o el formato `unix`, en vez de informar 0 hallazgos. El CI de higiene instala el plugin y el formato en el proyecto (`npm install --no-save`), porque el import del config no ve un paquete global.
- `check-debug-leftovers.sh` y `.ps1` solo marcan llamadas reales (`debug(`, `pr(`, `var_dump(`, `print_r(`, `var_export(`, `error_log(`, `dd(`, `dump(`, `ray(`, `die(`, `exit(`, `console.log(`, `debugger`) que no son parte de otra palabra ni un método: `array(` de CakePHP 2 y `$log->debug(` ya no fallan. El mensaje muestra la llamada encontrada en vez de `dd(` siempre.
- nestjs-react: `@typescript-eslint/no-extraneous-class` admite clases decoradas, y se quitó el `readonly label` que los módulos del esqueleto y `gen-module.mjs` tenían solo para pasar el lint.

La plantilla de constitución pasa a 1.4.0. Los principios VII, VIII y XIII se bajan al plan y a las tareas como se hizo con el V: el plan tiene una sección obligatoria `Design & Code Quality` (API nativa por tema, i18n, fuente única de cada regla de negocio con sus copias, capa de invariantes y camino de error), `tasks-template.md` agrega tareas obligatorias (API nativa e i18n por historia; borrar código que solo usan los tests; revisión contra VII, VIII, XII y XIII) y la Definition of Done incluye esa revisión. Reglas nuevas: un helper de producción que solo llaman los tests es código muerto; una regla de negocio duplicada (back y front) se cambia en las dos copias o se unifica; sin parámetros ni exports solo para tests en la API de producción; sin comentarios de historial, `FR-xxx` ni "lo usa Playwright" en el código; sin fallbacks silenciosos ante entrada inválida y con mensajes de validación veraces. Cada stack agrega la sección "APIs nativas y código limpio" con sus ejemplos (`core_text::specialtoascii`, `get_string`, `require_capability`, `Str::slug`, `Inflector::slug`, `__()`, validación en el borde en NestJS).

`specify init --stack` copia las secciones de `mas-stack-<id>/templates/mas-stack-<id>.md` (entre ellas "Testing automático") a `.specify/memory/stack.md`, bajo `# Stack Conventions`. Antes la constitución apuntaba a esa sección en `stack.md` y la sección no estaba.

Kits de testing automático por stack en `presets/mas-core/testing/`, basados en los kits de Moodle 5, Laravel y CakePHP 2. `specify init --stack` los renderiza, copia todo a `.specify/testing/` y escribe en la raíz `.github/workflows/tests.yml`, `.github/scripts/` y `e2e/` solo si no existen. Todos usan Node 26.13.1, runners `ubuntu-latest` y Playwright 1.65 con `screenshot`, `video` y `trace` en `'off'`. Nuevos: el revisor `check_testing_config.py`, la skill `mas-testing-config` y `python -m specify_cli.mas_testing render`. Correcciones sobre los kits originales: caché de npm sin lockfile, falsos "sin tests" por `pipefail`, repos de un solo plugin Moodle, Behat de proyecto atado a Moodle 5.0, pasos que no propagaban el código de salida, sesión `array` en el e2e de Laravel, `DB_PORT` ignorado en CakePHP y el parser de texto de PHPUnit en `report.py`.

Los stacks `moodle5-portal` y `moodle5-plugin` pasan a Moodle 5.3 (`MOODLE_503_STABLE`): PHP 8.3, MySQL 8.4, PHPUnit `^12` y `moodle-plugin-ci ^4.5.12`. El e2e de todos los kits usa TypeScript `^7.0.2`. Las acciones de los kits suben a `checkout@v7`, `setup-node@v7`, `cache@v6`, `upload-artifact@v7` y `setup-chromedriver@v3`. Las de nestjs-react suben a `setup-node` v7.1.0 y `cache` v6.1.0 por SHA. El revisor avisa cuando un workflow usa un major anterior.

El kit agrega al `.gitignore` de la raíz `/reports/` (todos los kits) y `/moodle-core/` (stacks Moodle). Si el archivo existe, solo agrega las líneas que faltan, sin duplicarlas y con sus mismos saltos de línea; si no existe, lo crea. `kit.json` registra `gitignore` y `gitignore_added`, y el revisor avisa cuando falta alguna de esas líneas.

La plantilla de constitución pasa a 1.3.0. El principio V suma estrategia de tests y cobertura de criterios de aceptación (cada criterio con al menos un test, en la capa que elige el plan), calidad de tests (independientes y repetibles, datos sintéticos, política de tests inestables, sin capturas, la cobertura no es un objetivo en sí), gates de CI (sin verde por saltar tests) y una Definition of Done. El plan tiene una sección `Test Strategy` y en `tasks-template.md` las tareas de test pasan de opcionales a obligatorias. Cada stack agrega en "Testing automático" las reglas concretas: generadores de Moodle y tests de capabilities, factories y Policies en Laravel, fixtures y `Auth->allow()` en CakePHP 2. nestjs-react remite a sus mínimos de "Real Tests and Hard Gates".

`report.py` avisa, sin cambiar el exit code, de los tests saltados sin motivo y de los que Playwright marca como inestables: una sección de avisos en el resumen y una anotación `::warning::` en GitHub Actions. El motivo se toma del JUnit, de las anotaciones `skip`/`fixme` de Playwright o de la salida de PHPUnit pasada con `--log`, porque el JUnit de PHPUnit no lo trae. El `playwright.config.ts` del kit activa `includeRetries` en el reporter JUnit para que los flaky queden marcados. La regla de cero tests sigue en rojo.

Correcciones:

- `plan-template.md` citaba las secciones VI y VII de la constitución para el manejo de errores y la reutilización nativa; ahora cita VII y VIII, que son las correctas.
- El layout de plugin único usa `plugin-ci-install.sh`. Ese script instala Moodle fuera del checkout (antes `--plugin .` copiaba el core dentro de sí mismo), quita `NODE_VERSION` para que `grunt` use el Node del `.nvmrc` de Moodle y corre PHPUnit y Behat con JUnit válido.
- Las clases de test del ejemplo de plugin cumplen la regla de PHPUnit 10+ (namespace del componente y el mismo nombre que el archivo).
- El spec de ejemplo de Moodle ya no choca con el modo estricto de Playwright en Moodle 5.3 y ya no usa `/my/courses.php`, que no existe en Moodle 3.11.
- El proyecto `setup` de Playwright usa el mismo user agent que `chromium`, porque CakePHP 2 ata la sesión al user agent.
- Los jobs de nestjs-react con pnpm habilitan Corepack, que Node 25 y posteriores ya no incluyen.
- `write-config.sh --behat` usa la URL pedida como `behat_wwwroot` y deja `wwwroot` en `MOODLE_NON_BEHAT_WWWROOT` (default `http://localhost`), porque Moodle aborta si son iguales.
- Los kits pasan shellcheck sin avisos: `has-e2e.sh` de CakePHP 2 pierde un bucle de un solo elemento (SC2043) y el workflow de Moodle usa `cmd || STATUS=1` en vez de revisar `$?` (SC2181).
- El revisor ignora `app/Vendor/`, las dependencias de Composer en CakePHP 2. Antes revisaba los workflows de esos paquetes.
## [1.4.5+mas.5] - 2026-12-02

Tercer corte. Stryker sigue en `--incremental` con el mismo `thresholds.break` y solo corre, e instala, si el diff tiene código mutable. El job `mutation` espera a `diff-quality`. En un pull request borrador no corren mutation, diff-quality ni los e2e que no son critical; arrancan en `ready_for_review` y el check obligatorio termina en skipped. verify, lint-gates, security y e2e-critical sí corren en borrador. La constitución pasa a 1.3.0. La sección `## Flujo de agentes` (ocho puntos y la excepción de agentes en la nube, el mismo texto) queda en la constitución del stack, en `AGENTS.md` y en `.cursor/rules/ci-minutes.mdc`, y `specify preset update` la repone. `pnpm lint:fast` y `pnpm typecheck` ya están en el `package.json` raíz. El `.gitignore` ignora `*:Zone.Identifier`, `.env*` salvo `.env.example`, `dist` y `build`.

## Unreleased — CI minutos (2/3)

En un pull request que no apunta a `main` ni a `master`, Vitest corre con `--changed origin/<base>`. La base es `github.base_ref`. Si un archivo de producto cambiado no tiene test hermano, corre la suite completa: el gate no pasa con cobertura cero. La cobertura del diff (≥ 80 %) usa el lcov de esos tests. El ratchet global y `quality-baseline` solo corren con la suite completa (push, cron `30 6 * * *` o PR a `main`/`master`) y un PR no ejecuta `--update`. Los jobs `verify`, `integration` y `e2e-critical` agregan shards `--shard` y fallan si falla alguno. Hay caché de Vitest 5.1.0 y de los navegadores de Playwright, clavadas al lockfile.

## Unreleased — CI minutos (1/3)

El preset `nestjs-react` cancela corridas obsoletas, salvo los workflows que publican. `integration` y `upgrade-datos` esperan a `verify` y reutilizan el install y el build que `verify` publica como artefacto. Los gates baratos comparten un solo `pnpm install`. `ci.yml` ya no repite `pnpm audit`. Un diff de solo docs o markdown no instala. El push a `testing` o `main` es un eco. `visual.yml` sale del pull request. La caché de pnpm y la de los builds se clavean con `pnpm-lock.yaml`. El job unificado de lint-gates conserva la caché `schema-2` de `check-new-deps`. `minimatch` 11.0.0–11.0.6 (GHSA-cf2h-pxjq-68xw, vía `@nestjs/cli`) queda fijado en `11.0.7`.

## [1.4.5+mas.4] - 2026-12-01

Parche de seguridad del preset `nestjs-react` y de los commits del fork. La extensión git pasa a 1.0.11 porque el commit deja de interpolar el mensaje en el shell. El asunto de un commit se escribe en un archivo y entra con `git commit -F`; los workflows pasan los datos de `${{ }}` por `env`. `publish-metrics` solo publica el artefacto `harness-telemetry` del workflow de CI fijado, en un push exitoso a `main` del mismo repositorio, y solo después de validar el JSONL. `check-new-deps` no acepta una caché versionada: la caché vive en `actions/cache`, atada al hash del lockfile, y la licencia consultada es la de la versión pineada. `writeRolledLog` no resuelve hasta `logger.flush` y el `finish` del archivo, así el spec de logging no lee una línea a medias.

## [1.4.5+mas.3] - 2026-11-27

Parche del preset `nestjs-react` y del desempate de `specify preset list`. Oxlint corre `no-magic-numbers` en error, `max-lines`, `max-params` y `complexity`. El historial de harness vive en la rama `metrics`. Los logs de la API son JSON con pino y, si `LOG_FILE` tiene ruta, archivo rotado. Cada criterio de aceptación lleva un id que los tests citan. Una dependencia nueva se comprueba contra npm, 30 días y la allowlist de licencias.

## [1.4.5+mas.2] - 2026-11-27

`specify init` sin `--integration`, en modo no interactivo, reutiliza la integración ya instalada (manifiesto, estado o carpeta única) y no elige Copilot en silencio. Si hay varias y ninguna es la registrada, el comando falla y pide `--integration`. `specify preset update` con `mas-core` y `mas-stack-*` en la misma prioridad deja el stack encima del core, así que los `.composed` no se pierden. La guía de presets documenta el orden recomendado (stack 5, core 10). `specify init --force` mezcla `.specify/hygiene.yml` con lo que el proyecto ya configuró (`debug_leftovers_exclude` y el resto de claves) en lugar de resetearlo. Al cerrar `/speckit.implement` el agente recomienda el PR con `.github/pull_request_template.md` y, si el dev acepta, lo crea y lo publica sin mergearlo. `specify init` instala esa regla en `.cursor/rules/pr.mdc` o en `AGENTS.md`. La constitución pasa a 1.2.1: el cambio es un parche y no vuelve el PR bloqueante. `check-pr-body` sigue solo avisando.

## [1.4.5+mas.1] - 2026-11-26

MAS fork release based on upstream Spec Kit 1.4.5. Package version uses the local `+mas.N` convention; Git tags for this fork remain `vX.Y.Z-mas.N`.

Upstream 1.4.5 is included in full. There are no new or removed `/speckit-*` commands. The release is bugfixes: UTF-8 (BOM, streams, CLI credentials, template output), preset and extension command resolution, Copilot hook output, and shared infrastructure writes through FileHelper. The MAS stacks, constitution (principles XI, XII, and XIII), guidelines, workflows, release tag patterns, nestjs-react quality gates, Conventional Commits, and hygiene standards stay in place. The bundled git extension stays at 1.0.10 because upstream did not change its helpers. This merge also keeps the v1.4.4-mas.4 hygiene fixes: `check-debug-leftovers` skips its own scripts, Markdown, and `.specify/`, `specify init` does not add `.specify/` to the root `.gitignore`, `specify preset update` keeps the installed priority, and the line budget ignores the copied PR template and the `commits`, `pr-hygiene`, and `security` workflows under `.github/`.

## [1.4.4+mas.4] - 2026-11-26

Parche de la higiene de v1.4.4-mas.3. `check-debug-leftovers` ya no marca el propio script, Markdown ni `.specify/`, y acepta `debug_leftovers_exclude`. `specify init` no agrega `.specify/` al `.gitignore` de la raíz. `specify preset update` conserva la prioridad instalada si no se pasa `--priority`. El presupuesto de líneas ignora las copias de la plantilla de PR y de los workflows `commits`, `pr-hygiene` y `security` que viven en `.github/`.

## [1.4.4+mas.3] - 2026-11-26

Higiene de código y PRs en los seis stacks (principios XII y XIII, plantilla de constitución 1.2.0). La exención `Merge ` queda limitada al formato exacto de git y no aplica al título del PR. Los stacks PHP miden PHPMD y jscpd sobre el diff; laravel también mide el front con ESLint y sonarjs. En cakephp2 y moodle3 el código limpio informa. En moodle5 y laravel bloquea solo hallazgos nuevos.

## [1.4.4+mas.2] - 2026-11-25

Conventional Commits 1.0.0 es obligatorio en los seis stacks MAS (principio XI de la constitución, versión de plantilla 1.1.0). Los commits de fase usan `docs(spec|plan|tasks): ...`. Los validadores `check-commit-msg.sh` y `check-commit-msg.ps1`, el hook `commit-msg` y la plantilla de CI `conventional-commits.yml` se instalan con `specify init --stack`. El esqueleto nestjs-react valida con commitlint 21.2.4 en el hook y en el job `commits`. Si la extensión git se instala junto al stack, `commit_style` queda en `conventional` y el commit inicial es `chore: initial commit`.

## [1.4.4+mas.1] - 2026-11-24

MAS fork release based on upstream Spec Kit 1.4.4. Package version uses the local `+mas.N` convention; Git tags for this fork remain `vX.Y.Z-mas.N`.

Upstream 1.4.4 is included in full: FileHelper project-root discovery, UTF-8 handling in the Python and PowerShell helpers, and the catalog/extension fixes shipped with that tag. The MAS stacks, constitution, guidelines, workflows, release tag patterns, and nestjs-react quality gates stay in place. Preset manifest diagnostics in PowerShell still report the Python exit code and now read the UTF-8 diagnostic file passed as an argument.

## [1.4.3+mas.4.1] - 2026-11-21

Parche del preset `nestjs-react`: el gate de mutación mide `merge-base(HEAD, base)..HEAD`. La base sale de `--base`, `GITHUB_BASE_REF`, la rama por defecto (`origin/HEAD`), `origin/main` u `origin/master`, y al final `HEAD^`. Stryker usa `@stryker-mutator/vitest-runner` 10.1.1 y `thresholds.break` del umbral (80).

## [1.4.3+mas.4] - 2026-11-21

Gates del preset `nestjs-react` para la línea `v1.4.3-mas.4`:

- Stryker solo sobre el diff de los módulos críticos (`quality-gates.json`, umbral).
- Snapshot de la API pública de cada `index.ts`. Un cambio en el diff exige justificación.
- Presupuesto de líneas por archivo y por módulo, y `size-limit` para el bundle web inicial.
- Contrato de `packages/contracts` contra la respuesta de health.
- `pnpm audit` y Semgrep en el CI del esqueleto.
- Oxlint 1.94.0 y `eslint-plugin-oxlint` 1.94.0. ESLint sigue siendo el gate de verify, del trinquete y del diff.
- Telemetría local del harness en `.specify/telemetry/runs.jsonl`, artefacto de CI y agregado semanal.
- Playwright `@critical` en un job bloqueante. La protección de ramas la configura Manuel.
- Regresión visual opt-in, informativa, con tope de 2 minutos.

## [1.4.3+mas.3.1] - 2026-11-21

Parche del preset `nestjs-react` al sincronizar un producto con v1.4.3-mas.3:

- `check-diff-quality` compara el merge-base de la rama base del PR (`--base`, `GITHUB_BASE_REF`, `origin/main` o el primer padre) y carga `eslint.config.js`. El workflow del esqueleto hace checkout con `fetch-depth: 0`.
- `check-diff-coverage` ya no sale 0 sin lcov. `pnpm lint` queda en el self-test. `pnpm verify` y el CI corren `--gate` con lcov y diff reales.
- Los tests de componentes recorren `quality-gates.json` (`componentRoots`), no `apps/web/src/shell`.
- El trinquete de jscpd reconoce el script de fitness por el flag o por `jscpdSkipScripts`, sin exigir el nombre `check-gen-fitness.mjs`.
- dependency-cruiser trae `enhancedResolveOptions`. `knip.product.json` es el sitio de los ignores del producto.
- `mas/no-hidden-service-deps` entra por adopción: warn en lo existente, error en las líneas nuevas.
- `specify init --stack nestjs-react` deja cuatro `AGENTS.md` (raíz, api, web, contracts). `pnpm verify` falla si falta uno o si un path no existe. Un `{{placeholder}}` no se resuelve.

## [1.4.3+mas.3] - 2026-11-20

Clean code y quality gates del preset `nestjs-react`:

- Reglas F1, G30, C5 y G25, con adopción por diff: lo existente en warn, lo nuevo en error (`scripts/check-diff-quality.mjs`). Knip, `sonarjs/no-identical-functions` y jscpd quedan en el trinquete `quality-baseline.json`.
- Skill `clean-code-typescript`, adaptada de `ertugrul-dmr/clean-code-skills` (MIT, `skills/typescript`). Cubre N7, F3, G36, guard clauses y T5. G23 es sugerencia. T9 solo se menciona en unitarios. `/speckit.converge` y el quality loop (hasta 3 vueltas) reportan el código de regla y no terminan con hallazgos nuevos sin una excepción escrita.
- Cobertura del diff al 80 % (líneas y ramas, sin umbral global), test de componente con Testing Library, `Clock` e `IdGenerator` inyectados, `exactOptionalPropertyTypes` y gitleaks en cada PR.
- El trinquete de jscpd ignora archivos sin seguimiento, así el snapshot de `check-gen-fitness` no cuenta los dos dominios desechables como clones nuevos.
- El e2e web elige los puertos de Playwright bajo un candado. Sin él, dos cargas paralelas de la config se quedan con puertos distintos y el navegador recibe `ERR_CONNECTION_REFUSED`.
- `check-gen-fitness` corre `pnpm lint -- --skip-jscpd-ratchet`. El trinquete de jscpd sigue activo en `pnpm verify` y en el CI sobre el código real.

## [1.4.3+mas.2] - 2026-11-20

Estándares nuevos del preset `nestjs-react`:

- Subida de archivos: el linter exige `multipart` con `limits.fileSize` y validación de tipo. El JSON en base64 queda limitado a 1 MiB y requiere una supresión justificada.
- Librerías aprobadas y parsers: no se escriben a mano lectores de xlsx, CSV, ZIP, XML ni PDF. Se usan exceljs, csv-parse, page.pdf, pdf-lib y unpdf. La regla `mas/no-handrolled-format-parsers` prohíbe el paquete `xlsx` y un PDF armado a mano.
- Paquete de reglas `mas/*`: HTML, correo MJML, timers en warn, gráficos, fechas, tipo real del archivo, LLM, secretos, helmet, throttle y formularios. Las imágenes aceptan solo PNG y JPG; sharp genera variantes fijas. BullMQ queda pendiente de decisión.
- Modularidad verificable: dependency-cruiser 18.8.0 falla si un módulo importa internals ajenos, si hay un ciclo o si un controller importa Prisma (`no-controller-prisma`), con fixtures inválidos y un grafo válido. `mas/thin-controllers` deja los controllers en delegación al service. El plan exige la sección **Reutilización**. `/speckit.analyze` marca CRITICAL si importar tablas, subir archivos o imágenes, o enviar correo queda en un módulo de negocio, o si falta esa sección. Guías de esqueleto: `tabular-import`, `file-upload` y `mail`.

## [1.4.3+mas.1] - 2026-11-20

MAS fork release based on upstream Spec Kit 1.4.3. Package version uses the local `+mas.N` convention; Git tags for this fork remain `vX.Y.Z-mas.N`.
## [1.5.1] - 2026-12-15

### Changed

- Update Architecture Governance preset to v0.6.6 (#5864)
- fix(workflows): preserve bracketed step IDs in status (#5841)
- fix(extensions): link the git extension README by URL in the github extension README (#5847)
- Add Wiremark Wireframes extension to community catalog (#5844)
- Update iSAQB Architecture Governance preset to v0.2.6 (#5845)
- Update Checkwright extension to v0.85.0 (#5843)
- Update Checkwright extension to v0.80.0 (#5819)
- fix(extensions): show installed version and disabled state in extension info (#5817)
- docs: clarify when installation requires Git (#5816)
- fix(self-upgrade): recognize uvx environments in relocated caches (#5801)
- fix(bash): preserve Windows registry layer priority (#5812)
- chore(deps): bump astral-sh/setup-uv from 10.4.0 to 10.4.2 (#5808)
- feat(file-helper): add public stat and in-place byte rewrite (#5493)
- Update Checkwright extension to v0.79.0 (#5814)
- docs: replace retiring gpt-5 in integration examples (#5802)
- fix: link implementation plans to their feature spec (#5806)
- docs: require PowerShell 7 for Spec Kit scripts (#5795)
- Update Intake Review Governance preset to v0.2.9 (#5807)
- test: run PowerShell coverage on pwsh only (#5794)
- chore: release 1.5.0, begin 1.5.1.dev0 development (#5793)

## [1.5.0] - 2026-12-09

### Changed

- Clarify PowerShell support in installation guides (#5789)
- feat: deprecate Windows PowerShell 5.1 support (#5788)
- docs: clarify workflow resume coordination (#5787)
- Add CodeNeter to the community integrations catalog (#5786)
- Treat trailing-whitespace YAML opening delimiters as front matter in rep (#5779)
- fix: require the feature spec before generating a checklist (#5785)
- Update DocGuard — CDD Enforcement to v0.52.0 (#5784)
- Update Checkwright extension to v0.77.0 (#5783)
- Add EPIC Framework Spec Quality extension to community catalog (#5777)
- Update Quality Gates (Enforcement Layer) extension to v0.7.1 (#5775)
- Update Checkwright extension to v0.76.0 (#5774)
- Update Checkwright extension to v0.75.0 (#5768)
- docs: refresh In the news entries (#5767)
- chore: clarify code review scope (#5766)
- [preset] Update Cross-Platform Governance preset to v0.2.6 (#5761)
- fix: abort plan setup when the staged template cannot be read (#5710)
- Update Checkwright extension to v0.74.0 (#5760)
- docs: clarify the project scope and exit status of specify check (#5739)
- perf(scripts): skip the per-byte loop in bash json_escape when there is nothing to escape (#5430)
- chore: release 1.4.9, begin 1.4.10.dev0 development (#5762)

## [1.4.9] - 2026-12-08

### Changed

- docs: list the saved workflow definition (#5758)
- fix(workflows): keep and/or boolean, point default values at the default filter (#5686)
- Add 简体中文 preset to community catalog (#5756)
- Update Spec Status extension to v0.6.1 (#5744)
- Update Agent Parity Governance preset to v0.4.6 (#5755)
- Update A11Y Governance preset to v0.4.7 (#5753)
- Add Agent BDD extension to community catalog (#5752)
- docs: add kwant to community friends (#5722)
- docs: clarify workflow run JSON outcomes (#5748)
- docs: use a bundled preset in the init example (#5747)
- fix(git): ignore YAML comments in git-config.yml values (#5733)
- docs: make project filesystem policy discoverable to coding agents (#5716)
- Recognize section headings and frontmatter after a UTF-8 BOM (#5693)
- docs: fix the dead Spec Kit docs link in the extension template README (#5713)
- [preset] Update Model Routing Governance preset to v0.2.9 (#5745)
- Update Checkwright extension to v0.73.0 (#5743)
- Add Kodrudder extension to community catalog (#5736)
- Add Spec Flow-Forward extension to community catalog (#5737)
- [extension] Add Multirepo Workspace Orchestration extension to community catalog (#5639)
- chore: release 1.4.8, begin 1.4.9.dev0 development (#5712)

## [1.4.8] - 2026-12-04

### Changed

- chore(deps): bump the codeql-action group with 2 updates (#5698)
- fix(workflows): do not coerce numeric strings when comparing against booleans (#5629)
- Ignore HTML comment blocks during Markdown section replacement (#5683)
- docs: add November 2026 newsletter (#5707)
- Update Intake Authoring Governance preset to v0.3.14 (#5706)
- Add Checkwright extension to community catalog (#5704)
- fix(cli): preserve the exact self-upgrade dry-run command (#5675)
- docs(assess): align decide's needs-clarification step with the assessment guide (#5329)
- Update Secure Development Assurance Governance preset to v0.1.11 (#5690)
- Update Spec Status extension to v0.6.0 (#5691)
- Update DocGuard — CDD Enforcement to v0.51.0 (#5680)
- docs: add environment variables reference (#5673)
- Update Superpowers Implementation Bridge extension to v1.4.0 (#5671)
- fix(workflows): support exponent literals and chained list indexing (#5624)
- docs: add printable Spec Kit cheat sheet (#5672)
- fix(presets): tolerate trailing whitespace on command frontmatter fences (#5660)
- docs: align Chinese README with current process discovery (#5653)
- test: match the broken workflow package namespace (#5652)
- fix(junie): stop unrelated prose from suppressing the hook command note (#5602)
- chore(deps): bump astral-sh/setup-uv from 10.3.3 to 10.4.0 (#5596)
- chore: release 1.4.7, begin 1.4.8.dev0 development (#5670)

## [1.4.7] - 2026-12-02

### Changed

- fix(scripts): emit UTF-8 from the bash feature.json readers (#5594)
- fix: hide placeholder extension statistics (#5641) (#5642)
- fix(workflows): escape lone surrogates in to_json output (#5637)
- fix: emit plain hook context as UTF-8 (#5627) (#5628)
- feat: announce PowerShell 5.1 deprecation (#5662)
- feat(docs): generate community integrations directory (#5659)
- fix(workflows): evaluate chained comparisons pairwise like Python (#5203)
- feat(docs): generate community extensions directory (#5650)
- fix(workflows): use project file mode on fresh URL installs (#5613)
- docs: fix the Oh My Pi workflow configuration link (#5612)
- fix(presets): tolerate trailing whitespace on the front matter end (#5609)
- fix(init): remove a new project directory when shared infra fails (#5481)
- Recompose or retire surviving composed skills on preset removal (#5579)
- fix(git): keep double quotes in commit messages on PowerShell 5.1 (#5606)
- fix(extensions): reject historical releases with an unsafe download_url (#5605)
- fix(hermes): use --format stream-json and always pass -q in build_exec_args (#5604)
- docs: add spec-kit-codec to community friends (#5598)
- feat(workflows): add opt-in output_encoding for shell steps (#5542)
- fix(integrations): accept a UTF-8 BOM when reading integration.json (#5592)
- chore: release 1.4.6, begin 1.4.7.dev0 development (#5657)

## [1.4.6] - 2026-12-01

### Changed

- fix(presets): keep the next heading on its own line after replace-section (#5586)
- fix: escape catalog names in catalog remove output (#5582)
- Update Security Governance preset to v0.7.5 (#5656)
- Add Spekkr Codec extension to community catalog (#5655)
- Add GitLab Integration extension to community catalog (#5654)
- feat(docs): generate community workflow step directory (#5648)
- feat(docs): generate community workflow directory (#5645)
- feat(docs): host searchable community bundle directory (#5644)
- fix: substitute [DATE] in create-new-feature and setup-plan scripts (#5608)
- chore(deps): bump DavidAnson/markdownlint-cli2-action (#5597)
- chore(deps): bump the codeql-action group with 2 updates (#5595)
- Update Project Statistics Governance preset to v0.1.5 (#5640)
- Add Spec Kit lifecycle for Jira bundle to community catalog (#5540)
- Add specview — browser review for Spec Kit features extension to community catalog (#5636)
- fix(artifacts): read artifact descriptions after a UTF-8 BOM (#5577)
- Update Spec Status extension to v0.4.1 (#5576)
- fix(presets): split replace-section lines only at Markdown line endings (#5572)
- fix(init): keep other installed integrations on re-init (#5536)
- fix(presets): detect command frontmatter after a UTF-8 BOM (#5568)
- chore: release 1.4.5, begin 1.4.6.dev0 development (#5573)

## [1.4.5] - 2026-11-25

### Changed

- fix(extensions): keep TOML command prompts identical to the body (#5570)
- fix(scripts): reconfigure setup_plan.py streams as UTF-8 (#5569)
- Update SpecKit Grill Me extension to v1.0.3 (#5565)
- fix(extensions): parse command frontmatter after a UTF-8 BOM (#5562)
- fix(extensions): fall back to in-memory archive when the unlinked download file can't be written (#5561)
- fix(presets): report preset layers hidden by project overrides (#5560)
- fix: accept UTF-8 BOM in bundler JSON readers (#5557)
- fix(extensions): keep edited skill resources on an unforced integration switch (#5495)
- fix(integrations): decode captured dispatch_command output as UTF-8 (#5535)
- chore: migrate shared infrastructure writes to FileHelper (#5543)
- fix(presets): resolve script artifacts through the CLI (#5415)
- fix(scripts): reconfigure stdout and stderr as UTF-8 in setup_tasks.py (#5555)
- docs: add spec-visualizer to community friends (#5549)
- [Copilot Dreaming] Avoid rejecting valid extension IDs with digits (#5548)
- fix(copilot): suppress discarded prompt hook output (#5547)
- fix(scripts): emit raw UTF-8 bytes without newline mangling in resolve_template.py (#5539)
- fix(auth): decode az and gh CLI credentials as UTF-8 in caller thread (#5500)
- fix: allow more time for loopback TLS in integration tests (#5513)
- Add Task Consolidation extension to community catalog (#5530)
- chore: release 1.4.4, begin 1.4.5.dev0 development (#5537)

## [1.4.4] - 2026-11-23

### Changed

- Update T-Shirt Sizing Gate to v0.2.1 (#5529)
- Exit non-zero from integration upgrade when no integration is installed (#5526)
- fix: prevent integration catalog removal under environment override (#5525)
- Update Parallel Autonomous Run Governance preset to v0.2.13 (#5519)
- fix(extensions): clarify the remove prompt when keeping config (#5518)
- fix: close HTTP error responses in open_url (#5516) (#5517)
- fix(presets): escape preset names in add status lines (#5511)
- fix(extensions): fall back to the ID when add sees no name (#5510)
- fix(powershell): preserve non-ASCII preset paths and manifest diagnostics in Resolve-TemplateContent (#5502)
- fix(git): handle UTF-8 git output and narrow stderr pipes in remaining Python helpers (#5506)
- fix(self): decode installer registry and verification subprocess output as UTF-8 (#5504)
- fix: preserve FileHelper atomic writes for long names and strict modes (#5498)
- Add ghp-lifecycle to community catalog (#5443)
- fix(extensions): describe extension list options accurately (#5496)
- Add Deliberate extension to community catalog (#5497)
- refactor: use FileHelper for project root discovery (#5494)
- chore: add FileHelper migration primitives and guard (#5484)
- [bug-fix] Fix resume-stuck-running: persist resume state before log writes (#5492)
- Add Spec Review Layout preset to community catalog (#5490)
- chore: release 1.4.3, begin 1.4.4.dev0 development (#5491)

## [1.4.3] - 2026-11-19

### Changed

- fix(extensions): report missing command files on install (#5479)
- test(integrations): make unknown integration checks independent of network (#5486)
- fix(git): handle non-ASCII branches over legacy pipes in create_new_feature_branch.py (#5475)
- feat(extensions): copy declared resources into extension skills (#5383)
- fix(integrations): keep shared scripts executable when the default integration changes (#5425)
- fix(workflows): decode gh api output as UTF-8 in github step (#5477)
- docs: sync Korean README with the current English README (#5473)
- fix: preserve option-like feature descriptions (#5096) (#5124)
- Update DocGuard — CDD Enforcement to v0.49.0 (#5472)
- [extension] Add Spec Kit for GitHub Projects - human-gated lifecycle extension to community catalog (#5463)
- fix(extensions): write -Json output of extension PowerShell helpers as ASCII (#5466)
- fix(extensions): read git extension inputs as UTF-8 on Windows PowerShell 5.1 (#5390)
- fix(integrations): roll back a built-in upgrade or init that fails before its manifest commit (#5402)
- fix(agents): apply argument-hint and skill post-processing in render_skill_command (#5449)
- feat(presets): add bounded Markdown section replacement (#5462)
- [Copilot Dreaming] Prevent metadata-only download checks and unwarranted test demands (#5455)
- feat(docs): host searchable community preset directory (#5461)
- Add jira-lifecycle to community workflow catalog (#5434)
- fix(workflows): preserve run artifacts on invalid startup inputs (#5435)
- chore: release 1.4.2, begin 1.4.3.dev0 development (#5464)

## [1.4.2+mas.1] - 2026-11-18

MAS fork release based on upstream Spec Kit 1.4.2. Package version uses the local `+mas.N` convention; Git tags for this fork remain `vX.Y.Z-mas.N`.

## [1.4.2] - 2026-11-17

### Changed

- fix(extensions): omit config hint when no scaffolding fails (#5459)
- fix(powershell): write -Json output of the PowerShell helpers as ASCII (#5417)
- Add ghp community bundle entry (#5457)
- fix(bundles): honor bundle integration during init (#5111)
- Update ado community bundle to v0.4.0 (#5454)
- Update A·I·DID·IT — Agile Expansion Pack to v0.2.4 (#5451)
- Update Autonomous Run Governance preset to v0.4.12 (#5446)
- feat(tasks): cite canonical field constraints and analyze drift (#5458)
- Update Spec Kit for Azure DevOps — human-gated lifecycle extension to v0.4.0 (#5453)
- Update DocGuard — CDD Enforcement extension to v0.48.0 (#5450)
- Update SpecKit Companion extension to v0.27.0 (#5447)
- feat: add version provenance to generated skills (#5456)
- fix(5076): escape Rich markup in workflow output (#5112)
- Update ado-lifecycle to 0.4.0 (#5427)
- chore: shorten stale lifecycle to 30/30 days (#5440)
- Add Spec Status extension to community catalog (#5414)
- fix: opt-in OpenCode discovery of hidden Spec Kit files (#5032)
- test: pin the suite interpreter on PATH for parity script subprocesses (#5361)
- chore(deps): bump the codeql-action group with 2 updates (#5420)
- chore: release 1.4.1, begin 1.4.2.dev0 development (#5445)

## [1.4.1+mas.1] - 2026-11-16

MAS fork release based on upstream Spec Kit 1.4.1. Package version uses the local `+mas.N` convention; Git tags for this fork remain `vX.Y.Z-mas.N`.

## [1.4.1] - 2026-11-16

### Changed

- Add Elephant-Goldfish Model extension to community catalog (#5444)
- Add Spec Kit lifecycle for Jira extension to community catalog (#5438)
- [preset] Add OKR Bet Spec Section preset to community catalog (#5439)
- Add Multi-Repo Workspace Orchestration extension to community catalog (#5436)
- fix(powershell): treat bracketed project paths literally in the git extension (#5404)
- fix(powershell): treat bracketed project paths literally in create-new-feature (#5399)
- fix(powershell): treat project and preset template paths literally (#5396)
- docs(extensions): list the converge hook events (#5328)
- [extension] Add OKR Bets extension to community catalog (#5412)
- Update T-Shirt Sizing Gate extension to v0.2.0 (#5407)
- Update Intake Sequencing Governance preset to v0.2.13 (#5406)
- fix(workflows): expose bundled review verdict inputs (#5392)
- Update Intake Review Governance preset to v0.2.8 (#5388)
- fix(integrations): honor shared refresh for installed targets (#5377)
- Update ado-lifecycle to 0.3.2 (#5345)
- Use handle-based deletion in FileHelper (#5352)
- [extension] Add A·I·DID·IT — Agile Expansion Pack extension to community catalog (#5375)
- Update DocGuard — CDD Enforcement to v0.47.0 (#5374)
- Update Intake Authoring Governance preset to v0.3.12 (#5372)
- chore: release 1.4.0, begin 1.4.1.dev0 development (#5371)

## [1.4.0] - 2026-11-10

### Changed

- Use handle-based reads in FileHelper (#5351)
- chore: limit automatic Python 3.11 tests to Linux (#5367)
- Harden initial URL validation in HTTP helpers (#5350)
- Update SpecKit Companion extension to v0.26.0 (#5365)
- Use handle-based text overwrites in FileHelper (#5353)
- Require HTTPS consistently for catalog sources (#5355)
- feat(workflows): workflow functions - project-installed custom pipe filters (#5303)
- feat(integrations): map reasoning effort and context size for Copilot, Codex, and Claude Code (#5249)
- [bundle] Update Spec Kit for Azure DevOps bundle to v0.3.2 (#5346)
- [extension] Add T-Shirt Sizing Gate extension to community catalog (#5332)
- fix(scripts): treat option-like feature descriptions as text in create-new-feature.sh (#5245)
- fix(self-upgrade): don't offer a .dev0/.post0 build's base tag as the rollback version (#5358)
- fix: preserve existing priority from registry when installing/refreshing bundles (#5331)
- test(workflows): pin numeric equality on captured shell stdout with trailing newline (#5357)
- fix(extensions): show catalog entries missing name, version or description (#5308)
- Use handle-based exclusive creation in FileHelper (#5354)
- Validate release tags before running release steps (#5356)
- feat(omp): support integration args and options in build_exec_args (#4876)
- Add Spec Kit for Azure DevOps — human-gated lifecycle extension to community catalog (#5348)
- chore: release 1.3.3, begin 1.3.4.dev0 development (#5349)

## [1.3.3] - 2026-11-09

### Changed

- test: make script help assertion resilient to wrapping (#5347)
- Add Spec Kit for Azure DevOps bundle to community catalog (#5335)
- fix(workflows): reject non-standard JSON in shell output (#5330)
- fix(presets): keep user files when removing preset skills (#5233)
- Add ado-lifecycle to community workflow catalog (#5312)
- fix(presets): render missing preset IDs as literal text (#5314)
- fix(presets): report catalog fallback order after removal (#5313)
- fix(workflows): coerce numeric strings for == and != like ordering operators (#5310)
- Update Model Routing Governance preset to v0.2.8 (#5341)
- ci: consolidate lint and dependency audit jobs (#5301)
- feat(workflows): add per-step reasoning effort and context size settings (#5248)
- [extension] Update Quality Gates (Enforcement Layer) extension to v0.6.1 (#5264)
- ci: focus default Python matrix on minimum and maintained releases (#5302)
- [extension] Add Sanduq Progress Report extension to community catalog (#5300)
- docs: document shared integration and workflow-step APIs (#5296)
- docs: add constitution-only persistence and separate evolution guidance (#5299)
- fix: use printf instead of echo for feature description to avoid -n/-e/-E option interpretation (#5247)
- Add User Manual extension to community catalog (#5295)
- docs: add Project Room to community friends (#5298)
- chore: release 1.3.2, begin 1.3.3.dev0 development (#5297)

## [1.3.2] - 2026-11-06

### Changed

- [extension] Add Assure extension to community catalog (#5293)
- Update Sanduq Workflow to v2.3.2 (#5292)
- docs: clarify uvx environment caching (#5291)
- ci: streamline routine Python test matrix (#5290)
- docs: align existing-project examples with Copilot skills (#5288)
- docs: link installation prerequisites to integration directory (#5287)
- chore(deps): bump astral-sh/setup-uv from 10.0.1 to 10.3.3 (#5280)
- community: update Model Routing Governance to v0.2.6 (#5279)
- chore(deps): bump actions/setup-dotnet from 6.0.0 to 6.1.0 (#5281)
- docs: correct offline Windows PowerShell prerequisite (#5277)
- ci: add Python 3.15 to test and audit matrices (#5278)
- docs: standardize local development on a checkout virtualenv (#5276)
- fix(integrations): refresh the fallback's manifest hashes on uninstall (#5274)
- Add deja-vu session recall extension to community catalog (#5255)
- docs: align installation verification with Copilot skills (#5275)
- Add Illustrate extension to community catalog (#5273)
- Add Pull Request Workflow extension to community catalog (#5268)
- Add Sanduq Workflow extension to community catalog (#5266)
- Add GitHub Project Lifecycle Sync extension to community catalog (#5265)
- chore: release 1.3.1, begin 1.3.2.dev0 development (#5271)

## [1.3.1] - 2026-11-05

### Changed

- Update Quality Gates (Enforcement Layer) extension to v0.6.0 (#5253)
- fix(catalogs): name a scheme-less catalog URL instead of reporting "got ://" (#5251)
- fix(extensions): keep git warnings from failing initialize-repo.ps1 on Windows PowerShell 5.1 (#5252)
- fix(workflows): reject non-JSON constants in from_json (#5250)
- docs: give workflow steps a dedicated category (#5243)
- docs: refresh homepage figures and community examples (#5242)
- Update DocGuard — CDD Enforcement to v0.46.0 (#5238)
- Update Agent Parity Governance preset to v0.4.5 (#5236)
- docs: consolidate overview navigation and source pages (#5234)
- fix(agent-context): skip non-file plan candidates (#5222)
- docs: add October 2026 newsletter (#5235)
- docs: organize usage guides under How to (#5230)
- docs: extend project history through early November 2026 (#5231)
- docs: simplify integrations navigation dropdown (#5229)
- Update Quality Gates (Enforcement Layer) extension to v0.5.1 (#5228)
- docs: consolidate bundle documentation and remove unusable examples (#5226)
- Update Cross-Platform Governance preset to v0.2.5 (#5218)
- docs: consolidate and correct workflow documentation (#5225)
- fix(cli): don't self-upgrade uv tool installs on Windows (#5149)
- chore: release 1.3.0, begin 1.3.1.dev0 development (#5224)

## [1.3.0] - 2026-11-03

### Changed

- docs: consolidate and correct preset documentation (#5223)
- [bug-fix] Fix oversized-number-crash: bound Python --number parsing (#5200)
- docs: consolidate and correct extension documentation (#5221)
- fix: detect relocated uv and pipx tool installations (#5103)
- chore(ci): test Python 3.11 and 3.12 (#5220)
- fix: invoke registered command hook only once (#5219)
- [Copilot Dreams] Avoid rejecting supported extension submissions (#5216)
- fix(cline): keep .md extension on speckit.* file names in command bodies (#5168)
- feat(integrations): add process_registered_command hook with source_id (#5215)
- [preset] Update A11Y Governance preset to v0.4.6 (#5212)
- feat!: remove taskstoissues from core (#5053)
- Add Guildwork: request, verdict, register extension to community catalog (#5214)
- fix(extensions): stop the git extension's fetch from waiting on a credential prompt (#5201)
- fix(workflows): decode code-page shell output in Python's UTF-8 mode (#5209)
- feat(workflows): parse workflow expressions with a Lark LALR grammar (#5171)
- feat(copilot): add --no-model-invocation integration option (#5118)
- fix: preserve Windows drive paths in bundle catalog config (#5205)
- fix(extensions): skip catalog entries without a version on update (#5108)
- feat(integrations): add a preflight_setup() hook that runs before shared writes (#5198)
- chore: release 1.2.6, begin 1.2.7.dev0 development (#5211)

## [1.2.6] - 2026-11-02

### Changed

- feat(droid): add --no-model-invocation integration option (#5116)
- fix(extensions): make extension add name optional with --from (#5197)
- fix(extensions): skip non-UTF-8 catalog responses (#5196)
- feat: add `specify workflow definition` for run-scoped definitions (#4912)
- fix(integrations): refresh manifest hashes after init --force and switch rollback (#5193)
- fix(workflows): stop dispatching "None" as command step arguments (#5016)
- feat(workflows): add opt-in strict shell execution (#5181)
- chore(deps): bump DavidAnson/markdownlint-cli2-action (#5191)
- chore(deps): bump the codeql-action group with 2 updates (#5189)
- fix: reject symlinked integration state (#5176)
- fix: reject trailing newlines in extension IDs (#5186)
- fix: reject trailing newlines in preset IDs (#5188)
- fix(templates): start spec.md from the composed spec-template (#5187)
- docs: move extension API reference into documentation (#5174)
- Update iSAQB Architecture Governance preset to v0.2.5 (#5183)
- fix: reject unsafe self-upgrade installer paths (#5172)
- fix(bundles): refuse to build when bundle.yml or README.md is a symlink (#5169)
- docs(assess): clarify README invocation guidance (#5068)
- fix(integrations): refresh manifest hashes after preset registration on switch and use (#5145)
- chore: release 1.2.5, begin 1.2.6.dev0 development (#5167)

## [1.2.5] - 2026-10-28

### Changed

- docs: publish extension development guide on docs site (#5166)
- docs: publish extensions overview and navigation (#5165)
- fix(extensions): load top-level defaults from extension.yml (#5164)
- fix(bundles): reject integration mappings without an id (#5161)
- docs: publish extension publishing guide on the docs site (#5163)
- feat(workflows): expose installed workflow listing through MCP (#5115)
- fix(extensions): reject hook commands that are not strings (#5146)
- fix(workflows): accept equivalent version spellings in archive updates (#5155)
- Add Domain Spec Maintenance extension to community catalog (#5162)
- Update Architecture Governance preset to v0.6.5 (#5153)
- Update Quality Gates (Enforcement Layer) extension to v0.5.0 (#5151)
- Update SFSpeckit — Salesforce Spec-Driven Development to v2.0.1 (#5154)
- docs(workflows): correct filtered-count comparison guidance (#5148)
- fix: validate collected extension events (#5133)
- test(workflows): pin untested workflow expression behavior (#5130)
- fix(presets): treat non-mapping command frontmatter as empty (#5125)
- fix(workflows): handle undecodable shell output as a step failure (#5064)
- fix(vibe): keep user comments that follow a managed hook block (#5109)
- [extension] Add Shared Knowledge extension to community catalog (#5140)
- chore: release 1.2.4, begin 1.2.5.dev0 development (#5142)

## [1.2.4] - 2026-10-27

### Changed

- Update Secure Development Assurance Governance preset to v0.1.8 (#5139)
- feat(bundles): allow bundles to reference other bundles (#5067)
- fix: report a non-file .extensionignore or .presetignore as a validation error (#5131)
- fix(presets): attribute core templates with overrides-prefixed names correctly (#5129)
- ci: select pytest worker count automatically (#5132)
- feat(vibe): add --no-model-invocation integration option (#5119)
- refactor(workflows): split the expression evaluator into a package (#5114)
- fix: make bundle step refresh rollback transactional (#4827)
- Update Security Governance preset to v0.7.4 (#5128)
- Update Quality Gates (Enforcement Layer) extension to v0.4.2 (#5127)
- Update Product Spec Extension to v2.1.0 (#5126)
- Fix local bundle installation for uppercase .ZIP artifacts (#5106)
- fix: preserve feature numbering during reinitialization (#5101)
- fix: retain event hooks when override omits events (#5102)
- feat(auth): support GitHub CLI credentials (#4960)
- fix(integrations): pass the Junie dispatch prompt via --task (#5065)
- chore(deps): bump the codeql-action group with 2 updates (#5066)
- Add CSDD — Controlled Spec-Driven Development extension to community catalog (#5062)
- Add Entalpa to Community Friends (#4993)
- chore: release 1.2.3, begin 1.2.4.dev0 development (#5063)

## [1.2.3] - 2026-10-22

### Changed

- Feat/4913 workflow mcp inventory (#5054)
- docs: correct built-in workflow step source paths (#5059)
- fix(events): preserve dispatcher ownership during cleanup (#5055)
- feat: add .presetignore support (#5020)
- fix(scripts): write --json output of the Python helpers as ASCII (#5048)
- Update Linear Weave extension to v1.0.2 (#5049)
- fix(events): preserve unowned Vibe hooks files (#4646)
- ci: shorten test runs with two workers and faster fixture shutdown (#5051)
- fix(powershell): treat bracketed feature paths literally (#4970)
- fix(cli): align integration guidance with available output (#5041)
- fix(integrations): map Pi JSON dispatch to --mode json (#5043)
- docs: organize agent-specific integration documentation (#5034)
- feat(integration): add none for shared scaffolding only (#5030)
- fix(extensions): reject malformed catalog entries before removal (#5033)
- fix(integrations): map Kimi Code JSON dispatch to --output-format stream-json (#5031)
- docs: streamline README onboarding and process guides (#5029)
- docs: distinguish extension events from hooks (#5026)
- fix(workflows): keep integer number inputs exact instead of rounding them (#5027)
- docs: say how to replace an older install before specify init (#5004)
- chore: release 1.2.2, begin 1.2.3.dev0 development (#5024)

## [1.2.2] - 2026-10-19

### Changed

- Update SpecKit Grill Me extension to v1.0.2 (#5023)
- fix(workflows): report a run failed by a raised step error under --json (#5015)
- docs: point the upgrade guide's Copilot checks at .github/skills (#5010)
- fix(events): leave JSON hook configs untouched when nothing is owned (#5017)
- fix(extensions): scaffold new config templates on extension update (#5011)
- fix(integrations): drop unsupported --model flag from ZCode dispatch (#5009)
- fix(bundles): reject non-positive preset and extension priorities in validation (#5012)
- fix(integrations): validate required options before switch uninstalls (#5008)
- fix(presets): reject malformed catalog entries before removal (#4992)
- Document the implemented extension architecture (#4978)
- fix(bundles): don't refresh installed components on a repeated bundle init (#4963)
- chore(deps): bump actions/download-artifact from 8.0.1 to 8.0.2 (#4989)
- chore(deps): bump actions/setup-node from 7.0.0 to 7.1.0 (#4987)
- Update Applied Epistemic Engineering extension to v1.5.2 (#5000)
- Update DocGuard — CDD Enforcement to v0.45.1 (#5001)
- Update Evaluator Contract extension to v1.1.2 (#4999)
- Update Applied Epistemic Engineering extension to v1.5.1 (#4995)
- chore(deps): bump the codeql-action group with 2 updates (#4985)
- docs: define shared catalog contracts (#4977)
- chore: release 1.2.1, begin 1.2.2.dev0 development (#4996)

## [1.2.1] - 2026-10-16

### Changed

- docs: add catalog reference (#4976)
- Update Applied Epistemic Engineering extension to v1.5.0 (#4982)
- Update Evaluator Contract extension to v1.1.1 (#4980)
- test(integrations): characterize delivery boundaries (#4975)
- fix(extensions): list commands the way the active agent registers them (#4964)
- feat(workflows): add opt-in output capture to command and prompt steps (#4957)
- docs: add README capability map (#4974)
- docs: target Windows PowerShell 5.1 (#4973)
- docs(mcp): document the first-class version and artifact tools (#4969)
- fix(workflows): load custom steps before update (#4768)
- Add gh-address-cr extension to community catalog (#4971)
- [bug-fix] Fix missing-plan-template: reject empty plan setup (#4962)
- fix(powershell): preserve plans in literal feature paths (#4956)
- fix(extensions): delete the catalog config when the last entry is removed (#4909)
- fix(integrations): move extension artifacts on integration uninstall (#4911)
- fix(integrations): show hyphenated command names for docker-agent and junie (#4910)
- Update Reconcile Extension to v1.3.1 (#4950)
- docs: add Korean (한국어) README (#4939)
- docs: distinguish extension reconciliation from core SDD (#4948)
- chore: release 1.2.0, begin 1.2.1.dev0 development (#4949)

## [1.2.0] - 2026-10-13

### Changed

- fix: explain community submission title mismatches (#4946)
- fix(workflows): confine workflow and step catalog cache writes (#4931)
- docs: clarify delivery versus post-delivery spec persistence (#4945)
- fix(bundles): allow newer packaged patch releases with warnings (#4942)
- Update Applied Epistemic Engineering extension to v1.4.0 (#4941)
- Update Applied Epistemic Engineering extension to v1.3.0 (#4936)
- Persist project symlink policy at command boundaries (#4934)
- [extension] Update DocGuard — CDD Enforcement extension to v0.44.3 (#4927)
- fix(workflows): skip the right side of and/or when the left side decides (#4923)
- Update OpenProject preset to v1.0.3 (#4928)
- fix: narrow exceptions in get_speckit_version() from Exception to specific types (#3917)
- Update adrkit extension to v0.1.5 (#4932)
- Update OpenProject Integration extension to v0.2.0 (#4929)
- feat(claude): add --no-model-invocation integration option (#4919)
- Add built-in GitHub workflow step (#4905)
- Add scoped FileHelper foundation for filesystem policy (#4908)
- feat: add maintainer-triggered PR description assessment (#4902)
- Update Architecture Governance preset to v0.6.2 (#4907)
- Update Security Governance preset to v0.7.1 (#4903)
- chore: release 1.1.3, begin 1.1.4.dev0 development (#4904)

## [1.1.3] - 2026-10-09

### Changed

- Update Intake Sequencing Governance preset to v0.2.8 (#4900)
- feat(bundles): reconcile exact component pins and version conflicts (#4844)
- feat(workflows): compose workflows with a unified execution tree (#4764)
- [extension] Update Applied Epistemic Engineering extension to v1.2.0 (#4895)
- Update Intake Review Governance preset to v0.2.4 (#4894)
- Add Epic extension to community catalog (#4896)
- feat: automate community workflow step submissions (#4873)
- Add OpenProject Integration extension to community catalog (#4893)
- Add OpenProject Work Packages preset to community catalog (#4897)
- Update Verified Codebase Context preset to v1.1.0 (#4898)
- feat: support catalog-installed external agent adapters (#4862)
- feat(mcp): add artifact info adapter (#4885)
- Add lifecycle hooks to the bug workflow (#4878)
- refactor(artifact): extract info operation (#4882)
- Deprecate the core taskstoissues command (#4879)
- [extension] Update Quality Gates (Enforcement Layer) extension to v0.4.1 (#4880)
- docs: define integration delivery and design review boundaries (#4881)
- fix(workflows): keep non-ASCII text readable in run artifacts (#4877)
- community: add decision v0.9.0 workflow step catalog entry (#4872)
- chore: release 1.1.2, begin 1.1.3.dev0 development (#4871)

## [1.1.2] - 2026-10-07

### Changed

- feat(mcp): add first-class artifact list tool (#4867)
- fix(workflows): remove the catalog source shown at the listed index (#4870)
- fix(bundler): resolve the active integration like the canonical reader (#4541)
- fix(workflows): an interrupted gate prompt must not approve the gate (#4529)
- [preset] Update Intake Authoring Governance preset to v0.3.7 (#4838)
- fix(workflows): state the equal-priority tie-break in 'workflow resolve' output (#4542)
- feat: add --json to preset info and extension info (#4833)
- feat(bundles): select exact bundle catalog releases (#4849)
- fix(bundler): treat an explicitly null catalog field as empty, not "None" (#4532)
- refactor(artifact): extract list operation (#4866)
- fix(bundler): report a newline-containing version constraint instead of crashing (#4538)
- feat(mcp): add first-class version tool (#4864)
- refactor(version): extract shared operation (#4863)
- feat(workflows): add workflow step submission intake (#4861)
- docs: define shared CLI and MCP command architecture (#4847)
- Add AttackTree extension to community catalog (#4859)
- Update SpecKit Companion extension to v0.24.0 (#4858)
- Automatically prioritize bundle submissions (#4856)
- Update SpecAssay preset to v0.5.6 (#4854)
- chore: release 1.1.1, begin 1.1.2.dev0 development (#4860)

## [1.1.1] - 2026-10-06

### Changed

- Update SpecAssay bundle to v0.5.6 (#4855)
- Update SpecAssay Check extension to v0.5.6 (#4853)
- chore(triage): prioritize preset submissions (#4848)
- Automatically prioritize extension submissions (#4845)
- fix(bundles): install pinned catalog releases via exact-release selection (#4753)
- feat(integrations): expose versioned catalog metadata (#4841)
- fix(workflows): init step must not replace init's own error with "SystemExit: 1" (#4530)
- feat(workflows): select exact step catalog releases (#4840)
- feat(presets): select exact catalog releases (#4823)
- fix(bundler): let 'catalog remove' delete a project source overriding a built-in (#4533)
- Update Quality Gates (Enforcement Layer) extension to v0.3.6 (#4837)
- fix(bundles): reject non-ASCII digits in SemVer identifiers (#4835)
- Updating the ad hoc project to the tenant url (#4828)
- feat(workflows): add upper, lower, split, length, and to_json expression filters (#4766)
- Revert community submission intake and outcome reporting changes (#4831)
- fix: recognize community submission types and report workflow outcomes (#4829)
- feat(mcp): add experimental version-only stdio server (#4822)
- fix: apply required agentic workflow labels (#4824)
- feat(version): print complete version information as JSON (#4821)
- chore: release 1.1.0, begin 1.1.1.dev0 development (#4820)

## [1.1.0] - 2026-10-02

### Changed

- chore(deps): bump the codeql-action group with 2 updates (#4809)
- Validate community preset submissions before opening catalog PRs (#4787)
- fix: use bounded read for workflow catalog HTTP responses (#3766)
- [extension] Update Archive Extension to v1.4.0 (#4818)
- [bug-fix] Fix non-latin-feature-names: preserve Unicode feature names (#4780)
- [extension] Add Conformidad Software Humano extension to community catalog (#4812)
- Add Software Humano preset to community catalog (#4816)
- [extension] Add Log Intake (logreduce) extension to community catalog (#4813)
- Update Quality Gates extension to v0.3.5 (#4814)
- feat(workflows): install custom step types from local dirs and archives (#4769)
- fix(integrations): stop dispatching workflow steps to SHAI (#4791)
- Add September 2026 newsletter (#4811)
- fix(workflows): split expression operators across any whitespace (#4801)
- fix(authentication): support GHE.com release asset downloads (#4807)
- feat(extensions): select exact catalog releases (#4726)
- Register extension commands and skills for generic integration (#4785)
- feat(workflows): select exact workflow catalog releases (#4788)
- fix(bundles): verify pins of independently installed components (#4789)
- Update Intake Authoring Governance to v0.3.5 (#4779)
- chore: release 1.0.13, begin 1.0.14.dev0 development (#4790)

## [1.0.13] - 2026-09-29

### Changed

- community: add Raaghu Spec Kit Azure DevOps extension to friends (#4782)
- feat(extensions): add bundled `github` extension for taskstoissues (#4488)
- fix(integrations): drop invalid --model/--output-format flags from Vibe dispatch (#4784)
- Update Superpowers Implementation Bridge extension to v1.3.0 (#4783)
- fix(workflows): evaluate parenthesised expressions (#4417)
- fix(workflows): resolve negative list indices in expressions (#4416)
- docs: explain how Spec Kit uses an agentic SDLC (#4774)
- fix(copilot): detect copilot.exe on Windows instead of assuming copilot.cmd (#4758)
- fix: keep non-ASCII text readable in merged JSON settings files (#4773)
- Added openspec extension (#4765)
- feat(integrations): add MiniMax Code (mcode) integration (#4644) (#4645)
- docs(community): add Specstride to Community Friends (#4762)
- docs: clarify feature directories may live outside the project root (#4739)
- fix(scripts): honor SPECKIT_PYTHON override for preset manifest parsing (#4445)
- chore: clarify stale issue and PR guidance (#4772)
- Update OWASP LLM Threat Model extension to v2.1.2 (#4771)
- docs: correct workflow publishing security-review claim, add catalog vetting notes (#4736)
- [preset] Update Intake Sequencing Governance preset to v0.2.6 (#4761)
- [extension] Add Test Validation extension to community catalog (#4760)
- chore: release 1.0.12, begin 1.0.13.dev0 development (#4759)

## [1.0.12] - 2026-09-25

### Changed

- fix(workflows): reject a multi-argument filter call in expressions (#3893)
- feat(auth): add Bitbucket authentication provider (#4629)
- Add Agentstandards bundle to community catalog (#4751)
- docs: consolidate design guidance and contribution guidelines (#4752)
- Add Agentstandards Task Gate preset to community catalog (#4749)
- fix(alquimia): render `/speckit-<name>` invocations for the skills-only Alquimia agent (#4137)
- [preset] Update Intake Review Governance preset to v0.2.3 (#4748)
- refactor(presets): split domain internals into private modules (#4747)
- chore(deps): bump the codeql-action group with 2 updates (#4742)
- Add Agentstandards Architecture Council extension to community catalog (#4730)
- fix(ci): make the markdownlint job lint files again (#4526) (#4584)
- Update SpecAssay community bundle to v0.5.2 (#4737)
- Update SpecAssay Check extension to v0.5.2 (#4735)
- [preset] Update SpecAssay preset to v0.5.2 (#4717)
- fix: sync integration manifest hashes after preset re-registration on upgrade (#4697)
- [extension] Update OKF Knowledge Bundle Generator to v0.9.2 (#4700)
- Update Intake Authoring Governance preset to v0.3.4 (#4716)
- fix: eliminate TOCTOU races in catalog_fetch() for file:// and bare path URLs (#3910)
- fix: add ValueError guard for timeout in _build_opencode_plugin (#3973)
- chore: release 1.0.11, begin 1.0.12.dev0 development (#4723)

## [1.0.11] - 2026-09-24

### Changed

- feat: make catalog add idempotent across all catalog families (#4505) (#4543)
- [extension] Update SpecAssay Check extension to v0.5.1 (#4703)
- Add Spec Kit Design System extension to community catalog (#4707)
- [extension] Update Applied Epistemic Engineering extension to v1.0.1 (#4699)
- fix(integrations): remove duplicate Forge dispatch override (#4714)
- fix(deps): drop platformdirs, which is never imported (#4675)
- [preset] Update SpecAssay preset to v0.5.1 (#4706)
- docs: add Japanese (日本語) README (#4560)
- fix(integrations): drop invalid --model/--output-format flags from Forge dispatch (#4667)
- fix: ensure idempotent project-relative path rewriting in CommandRegistrar (#4553)
- feat(scripts): add SPECIFY_FEATURE_NO_PERSIST env var to suppress feature.json writes (#4128) (#4129)
- Add Project Statistics Governance preset to community catalog (#4704)
- [extension] Add ThreatSpec extension to community catalog (#4701)
- fix(integrations): dispatch Forge via prompt flag only (#4668)
- [preset] Add Database Standards preset to community catalog (#4702)
- Add NIEM Information Exchanges preset to community catalog (#4698)
- docs: add Spec Kit Workflow Cockpit to community friends (#4606) (#4630)
- fix: restore community archive validation and compare submitted checksums (#4689)
- chore: refactor root command adapters (#4687)
- chore: release 1.0.10, begin 1.0.11.dev0 development (#4686)

## [1.0.10] - 2026-09-22

### Changed

- fix(workflows): stop list-literal-then-index expressions silently corrupting (#4572)
- chore: refactor self command domain (#4685)
- fix(integrations): stop frontmatter injection gluing onto a missing trailing newline (#4570)
- chore: refactor event domain layout (#4683)
- Fix #4345 (2/4): patch-bump drifted bundled extension versions and sync the catalog (#4394)
- fix(workflows): validate persisted step result shapes (#4399)
- chore: organize authentication domain (#4678)
- feat: report the OpenSSL runtime in `specify version` (#4556)
- fix(agy): enhance Antigravity CLI compatibility and execution flags (#4612)
- refactor: organize workflow CLI commands (#4673)
- docs: add star history chart (#4672)
- refactor: organize artifact CLI commands (#4671)
- fix(workflows): refuse `overlay add` that would overwrite a different overlay (#4141)
- refactor: reorganize bundle CLI commands (#4663)
- refactor: organize integration CLI commands (#4662)
- refactor: organize preset CLI commands (#4657)
- fix(integrations): declare OpencodeIntegration multi_install_safe (#4620) (#4625)
- [preset] Update Autonomous Run Governance preset to v0.4.4 (#4586)
- Add `preset update` convenience wrapper (#4599)
- chore: release 1.0.9, begin 1.0.10.dev0 development (#4658)

## [1.0.9] - 2026-09-21

### Changed

- fix(integrations): dispatch Amp via execute mode (#4581)
- feat(bundles): first-party bugfix and assess bundles with bundled workflows (#4504)
- fix(workflows): reject a non-integer or out-of-range current_step_index in RunState resume (#4325)
- fix(extensions): ignore non-mapping extension.yml `config` section (#4323)
- fix(workflows): keep an overlay's `replace` when the same overlay also inserts on that anchor (#4140)
- Refactor extension CLI command structure (#4641)
- fix(workflows): exempt bug-fix from PR-count confirmation (#4636)
- fix: allow community submission archive validation (#4622)
- fix: clarify converge assessment of completion claims (#4621)
- fix(workflows): exempt catalog automation from PR-count confirmation (#4607)
- Update Ralph Loop extension to v1.5.0 (#4593)
- [extension] Add AgentPay Pre-Pay Audit extension to community catalog (#4611)
- Update Keel Connect extension to v2.3.1 (#4632)
- chore(deps): bump the codeql-action group with 2 updates (#4623)
- Update DocGuard extension to v0.41.6 (#4633)
- fix: skip codex config.toml rewrite when there's nothing to merge (#4564)
- fix(agy): support --model, --add-dir workspace, and pre-prompt extra args (#4481)
- Remove a dead case pattern in common.sh (SC2221/SC2222) (#4605)
- fix: support SKILL.md rendering for the generic integration (#4562)
- chore: release 1.0.8, begin 1.0.9.dev0 development (#4619)

## [1.0.8] - 2026-09-17

### Changed

- [extension] Update Verify Tasks extension to v1.2.0 (#4617)
- docs: explain contract-driven development for component interfaces (#4609) (#4616)
- chore: upgrade community workflows to gh-aw v0.88.7 (#4615)
- Raise bug-fix workflow credit cap and run pytest from PATH (#4508)
- Add Applied Epistemic Engineering extension to community catalog (#4595)
- fix(extensions): reject aliases that shadow core commands (#4558)
- fix: strip `scripts:` from extension command frontmatter in command mode (#4559)
- docs: require agent, model, and settings in AI disclosure (#4512)
- docs: update release process guide (#4502)
- [extension] Update Status Report extension to v1.4.2 (#4585)
- fix: warn when feature names have an empty suffix (#4575)
- chore: upgrade bug-fix and bug-test to gh-aw v0.88.7 (#4604)
- fix(workflows): load custom steps before add (#4473)
- fix(github-http): validate release asset metadata URLs (#4438)
- Add OpenUP Governance preset to community catalog (#4596)
- Add OpenUP Governed Lifecycle extension to community catalog (#4598)
- Update Azure Cosmos DB extension to v0.2.0 (#4602)
- Update adrkit extension to v0.1.4 (#4600)
- chore: upgrade feature-assess to gh-aw v0.88.7 (#4546)
- chore: release 1.0.7, begin 1.0.8.dev0 development (#4592)

## [1.0.7] - 2026-09-15

### Changed

- fix(integrations): dispatch bob commands via `bob run` (#4492)
- Bound speckit.clarify planning deferral to implementation details (#4507)
- docs: simplify README around three processes (#4591)
- chore(deps): bump actions/deploy-pages from 5.0.0 to 5.0.1 (#4517)
- feat: add artifact-owned contribution lookup (#4550)
- feat: expose hook contributions via specify artifact (#4348)
- Update DocGuard — CDD Enforcement extension to v0.34.9 (#4545)
- [extension] Update MAQA — Multi-Agent & Quality Assurance extension to v0.3.1 (#4544)
- feat: add `specify artifact` introspection (#4305)
- fix: require explicit refresh for bundle manifest changes (#4477)
- fix(workflows): harden community submission workflows (#4510)
- [extension] Add GitHub Issue Triage extension to community catalog (#4539)
- Fix catalog-latest-url-bypass: require tag-pinned catalog download URLs (#4194)
- refactor(workflows): let the evaluator report its own leaves (#4274) (#4460)
- [preset] Add Secure Development Assurance Governance preset (#4513)
- Add Product Definition as Code (PDaC) extension to community catalog (#4514)
- feat: add JSON output to preset and extension lists (#4218)
- docs: exempt repository maintenance workflows from PR throttle (#4499)
- chore: refresh bug-assess workflow with gh-aw v0.88.7 (#4497)
- chore: release 1.0.6, begin 1.0.7.dev0 development (#4511)

## [1.0.6] - 2026-09-10

### Changed

- fix(events): cap stdin in the generated dispatcher, not just the CLI command (#4337)
- docs(core): SPECIFY_FEATURE sets the feature label, not the feature directory (#3786)
- chore: shorten stale timeline to 60 days stale, 30 days to close (#4503)
- [extension] Update Spec Kit Schedule extension to v0.7.4 (#4498)
- [preset] Update Inventory Alignment preset to v0.1.1 (#4494)
- Update Spec Inventory extension to v0.1.1 (#4496)
- docs: document contribution evidence gate and label taxonomy (#4478)
- feat(workflows): add per-step integration configuration (#4425)
- fix: preserve extension authors in generated skills (#4459)
- Add ProductShape PRODUCT workflows extension to community catalog (#4485)
- Update AgentPay x402 extension to v1.1.0 (#4482)
- Update Figma Starter extension to v1.1.0 (#4490)
- Fix #4345 (3/4): CI guard requiring version bumps on bundled extension changes (#4395)
- fix(templates): report an unreadable extensions.yml instead of skipping hooks silently (#4456)
- Add concise code review skill (#4471)
- docs(templates): clarify /constitution's Sync Impact Report is temporary, review-only material (#4431) (#4432)
- fix(bundler): re-read the step registry when rolling back a failed step refresh (#4139)
- Fix August newsletter review findings (#4444)
- docs: resolve assess clarifications by editing artifacts in place (#4402)
- chore: release 1.0.5, begin 1.0.6.dev0 development (#4479)

## [1.0.5] - 2026-09-08

### Changed

- Update OKF Knowledge Bundle Generator to v0.5.0 (#4475)
- Update BrownKit extension to v1.2.0 (#4474)
- chore(deps): bump the codeql-action group with 2 updates (#4436)
- fix(tasks): require field constraints from data-model.md in generated tasks (#4430)
- fix(workflows): reject falsy non-mapping step.yml in step add (#4321)
- fix(cline): stop unrelated prose from suppressing the hook command note (#4150)
- Add the August 2026 newsletter (#4442)
- Update Linear Integration extension to v0.8.0 (#4428)
- fix(presets): reject falsy non-mapping catalog config shapes (#4320)
- docs(workflows): sync the reference copy with the shipped workflow (#4424)
- fix(scripts): name setup-plan's feature directory key FEATURE_DIR (#4397)
- fix(workflows): require a 'steps' body on while and do-while loops (#4149)
- Add Evaluator Contract extension to community catalog (#4420)
- fix: remove unused scope input from bundled speckit workflow (#4401)
- feat(integrations): add Muse Code (muse) agent integration (#4413)
- feat(workflows): add workflow slots (#4352)
- fix(scripts): make bash branch-name sanitizing match the Python and PowerShell twins (#4286)
- allow hyphen in command ref token names (#4356)
- [extension] Add Axi Extension to community catalog (#4412)
- chore: release 1.0.4, begin 1.0.5.dev0 development (#4411)

## [1.0.4] - 2026-09-02

### Changed

- fix(scripts): stop wrap composition looping on a token in core content (#4396)
- [extension] Update Charter extension to v0.6.1 (#4409)
- fix(workflows): keep non-ASCII text readable in written overlay files (#4148)
- fix(workflows): report overlay operation keys in declaration order (#4146)
- fix: skip corrupted state.json in list_runs() instead of aborting (#3904)
- fix(rovodev): guard non-string prompt names when merging prompts.yml (#4145)
- fix: narrow bare except Exception in preset command reconciliation (#3842)
- fix(workflows): refuse a filter mixed with a comparison operator instead of silently mis-binding it (#3894)
- fix: escape Rich markup in workflow error output (#3837)
- fix: add JSON error handling to auth config loader (#3836)
- fix: use missing_ok=True in extension ZIP cleanup (#3870)
- feat(presets): let a preset declare a required extension (#4250)
- fix(bundler): reject unsupported catalog payload versions (#4090)
- fix(extensions): install bundled extension updates from the local package (#4351)
- docs: clarify autonomous PR handling (#4392)
- fix(workflows): reject malformed step config on add (#4087)
- fix(powershell): stop create-new-feature crashing on a non-Latin description (#4138)
- fix(bundler): treat an explicit-null records field as missing, not "None" (#4136)
- Add DeepSeek Harness (DSH) integration (#4336)
- chore: release 1.0.3, begin 1.0.4.dev0 development (#4391)

## [1.0.3] - 2026-09-01

### Changed

- fix(workflows): reject malformed step config on remove (#4095)
- fix(workflows): reject malformed workflow config on remove (#4096)
- fix(events): skip unreadable extension manifests (#4089)
- docs(extensions): fix private catalog FAQ command (#4373)
- [extension] Add Vurnix Honest Gate extension to community catalog (#4388)
- fix(presets): fail closed on unreadable provenance (#4092)
- docs: explain how Spec Kit dogfoods itself (#4381)
- add --require-spec to check-prerequisites (#4367)
- fix(ci): harden PyPI release tag handling (#4386)
- fix(github-http): reject malformed explicit URL ports (#4372)
- fix: scaffold extension config when installing via bundler (#4285)
- fix: reject unknown setup-plan arguments (#4371)
- feat(docker-agent): add Docker Agent integration (#4302)
- fix(workflows): reject a condition that is spliced into text, not evaluated (#4292)
- fix(bundler): pass explicit workflow_add options from bundle install (#4284)
- test(bundle): join across wrap points in the build output-path assertion (#4280)
- chore(deps): bump the codeql-action group with 2 updates (#4357)
- [extension] Update Spec Kit Figma extension to v3.1.1 (#4377)
- fix(presets): reject falsy non-mapping catalog roots (#4088)
- chore: release 1.0.2, begin 1.0.3.dev0 development (#4379)

## [1.0.2] - 2026-08-31

### Changed

- [extension] Add Jira Mirror extension to community catalog (#4376)
- [extension] Add AgentDocx SpecKit V2 extension to community catalog (#4369)
- fix(bundler): reject non-string catalog entry tag members (#4318)
- fix(auth): reject malformed URL ports before credential matching (#4362)
- fix: decode feature.json as UTF-8 in Windows PowerShell (#4359)
- fix(events): stop falling back to a fake "pwsh" argv when no launcher exists (#4340)
- Add Pre-Spec Cards extension to community catalog (#4365)
- docs(workflows): document Python init script support (#4331)
- fix(presets): validate catalog URL port, not just hostname (#4341)
- Add Verified Codebase Context preset to community catalog (#4344)
- fix(events): stop `event run` crashing on every piped stdin payload (#4326)
- Add Taco Review extension to community catalog (#4322)
- Update SpecKit Grill Me extension to v1.0.1 (#4317)
- [extension] Update BDD extension to v1.0.3 (#4299)
- Update Parallel Autonomous Run Governance preset to v0.2.6 (#4304)
- Update SpecAssay bundle to v0.4.12 (#4257)
- Update SpecAssay preset to v0.4.12 (#4256)
- Update Archive Extension to v1.3.0 (#4298)
- Update Reconcile extension to v1.2.1 (#4297)
- chore: release 1.0.1, begin 1.0.2.dev0 development (#4266)

## [1.0.1] - 2026-08-21

### Changed

- docs: flatten project history navigation (#4265)
- docs: use Spec Kit branding on documentation site (#4264)
- docs: add existing project adoption guide (#4263)
- docs: add project history page (#4262)
- docs: mark Spec Kit's first anniversary (#4260)
- docs: add workflow quickstarts (#4258)
- chore(deps): bump astral-sh/setup-uv from 9.0.0 to 10.0.1 (#4244)
- Update SpecAssay Check extension to v0.4.12 (#4254)
- fix(workflows): require a 'cases' block on switch steps (#4144)
- fix(workflows): strip the resolved value before matching switch cases (#4143)
- fix(bundler): reject non-string manifest list members (#4091)
- fix(presets): reject non-mapping catalog mutations (#4094)
- fix(workflows): stop offering a condition correction that inverts it (#4230)
- fix: use chunked read for integration and preset manifest hash (#3843)
- docs: update landing page stats for 1.0.0 (#4251)
- Add Azure Cosmos DB extension to community catalog (#4247)
- chore(deps): bump actions/checkout from 6.0.3 to 7.0.1 (#4243)
- chore(deps): bump actions/setup-node from 6.4.0 to 7.0.0 (#4242)
- chore(deps): bump the codeql-action group with 2 updates (#4241)
- chore: release 1.0.0, begin 1.0.1.dev0 development (#4246)

## [1.0.0] - 2026-08-21

### Changed

- [extension] Update Security Review extension to v2.0.0 (#4223)
- fix(presets): reject duplicate provides.templates name+type entries (#4191)
- fix(bundler): decode a downloaded (non-zip) bundle manifest as UTF-8 (#4190)
- Update Intake Sequencing Governance preset to v0.2.3 (#4235)
- Update MAQA — Multi-Agent & Quality Assurance extension to v0.1.6 (#4234)
- [bug-fix] Fix qodercli-skills-migration: migrate QodercliIntegration to SkillsIntegration (#4205)
- [preset] Add Inventory Alignment preset to community catalog (#4229)
- [extension] Add Spec Inventory extension to community catalog (#4228)
- [extension] Update Architecture Guard extension to v2.3.6 (#4224)
- Update SpecKit Companion extension to v0.20.2 (#4225)
- fix(workflows): reject a condition that has no {{ }} block (#4182)
- fix: raise feature assessment credit budget (#4222)
- [extension] Add AgentDocx extension to community catalog (#4184)
- fix(integrations): report a falsy non-mapping integration descriptor as a shape error (#4187)
- Update Autonomous Run Governance preset to v0.4.1 (#4203)
- fix(workflows): validate dispatch defaults (#4181)
- Update Atlas extension display name in community catalog (#4202)
- Add Closed Vocabulary Check preset to community catalog (#4201)
- fix(utils): narrow bare except Exception in merge_json_files (#4189)
- chore: release 0.16.5, begin 0.16.6.dev0 development (#4206)

## [0.16.5] - 2026-08-19

### Changed

- fix(powershell): stop Out-Null swallowing setup-tasks AVAILABLE_DOCS lines (#4188)
- fix: provision Spec Kit CLI and assess extension in feature-assess host setup steps (#4195)
- fix: provision uv and Python for feature-assess workflow (#4193)
- feat: add feature-assess agentic workflow that installs and runs Spec Kit (#4186)
- [extension] Update Superpowers Implementation Bridge to v1.2.0 (#4183)
- fix(init): stop specify init hanging on arrow-key pickers in agent harnesses (#4178)
- [extension] Add DUBSAR Memory extension to community catalog (#4170)
- Add AgentPay x402 extension to community catalog (#4174)
- Update Keel Discovery extension to v0.2.0 (#4172)
- fix: confine event hook script paths to the project tree (#4133)
- Clarify extension catalog trust model in docs, help, and messaging (#4177)
- Add pay-x402 community extension with correct catalog-addition timestamps (#4175)
- Add ASCII Diagram Renderer extension to community catalog (#4173)
- Update Intake Review Governance preset to v0.2.1 (#4169)
- test(presets): normalize whitespace in resolve output assertion to prevent terminal line-wrap failures (#4166)
- fix(workflows): clean up download temp file on interrupt or typer.Exit (#4134)
- fix(workflows): report a falsy non-mapping overlay manifest as a shape error (#3884)
- fix(bundler): resolve built-in step types when checking bundle component references (#3885)
- Add SpecAssay bundle to community catalog (#4125)
- chore: release 0.16.4, begin 0.16.5.dev0 development (#4124)

## [0.16.4] - 2026-08-14

### Changed

- Add SpecAssay preset to community catalog (#4123)
- Update Intake Authoring Governance preset to v0.3.1 (#4121)
- Update Superspec extension to v1.0.2 (#4120)
- fix(taskstoissues): widen task-ID regex to match IDs longer than 3 digits (#4101)
- Add Architecture Governance extension to community catalog (#4122)
- fix(workflows): validate non-string step types (#4111)
- Harden community submission workflow output allowlists (#4103)
- chore(deps): bump github/codeql-action (init + analyze) from 4.37.5 to 4.37.6 (#4114)
- Add SpecAssay Check extension to community catalog (#4113)
- fix(integrations): dispatch goose commands via `goose run` (#2416) (#3781)
- fix(powershell): stop Out-Null swallowing the AVAILABLE_DOCS status lines (#3891)
- fix: remove TOCTOU race in RunState.load (#3839)
- fix: decode the zipped manifest as UTF-8 before parsing (#3958)
- Update Agent Parity Governance preset to v0.4.2 (#4110)
- fix: log progress tracker refresh errors instead of silently swallowing (#3975)
- [extension] Add SpecJudge extension to community catalog (#4079)
- fix(bundler): read the authoritative `default_integration` field, not only its legacy aliases (#3880)
- fix(auth): treat exact host patterns literally (#4108)
- feat: add Mistral Vibe integration with Claude parity (#4075)
- [extension] Add spec-kit-atlas extension to community catalog (#4105)
- chore: release 0.16.3, begin 0.16.4.dev0 development (#4107)

## [0.16.3] - 2026-08-13

### Changed

- fix: narrow bare except Exception in VS Code settings merge (#3844)
- feat(presets): list presets in resolution/precedence order (#4086) (#4104)
- Fix: scaffold self-contained namespaced preset commands (#4076) (#4082)
- Update Cross-Platform Governance preset to v0.2.2 (#4080)
- fix(bundler): treat a blank active integration as indeterminate in FR-019 (#3886)
- Integrate Junie with dot-to-hyphen behavior and command formatting  (#4073)
- Update A11Y Governance preset to v0.4.3 (#4074)
- Fix Alquimia argument hints after folded descriptions (#4063)
- fix: use bounded read for bundle download HTTP responses (#3764)
- Update iSAQB Architecture Governance preset to v0.2.2 (#4056)
- fix(claude): make argument-hint injection fold-aware for long descriptions (#4045)
- Add SpecKit Grill Me extension to community catalog (#4052)
- Update Architecture Governance preset to v0.5.2 (#4050)
- Remove auto-assign from catalog submission workflow (#4054)
- docs: clarify example spec guidance (#4048)
- Clarify custom checklist ownership and lifecycle (#4028)
- Update Archive Extension to v1.2.2 (#4053)
- Update Security Governance preset to v0.6.2 (#4040)
- docs: clarify maintainer applies submission label during triage (#4041)
- chore: release 0.16.2, begin 0.16.3.dev0 development (#4038)

## [0.16.2] - 2026-08-10

### Changed

- Add Command Code integration to spec-kit (#4019)
- fix(workflows): strip a resolved condition before the true/false check (#3883)
- fix(workflows): guard a non-string overlay edit 'operation' (#3881)
- fix: bound response read in integration catalog fetch (#3818)
- Fix bug-test Python dependency provisioning (#4030)
- fix(bundle): escape Rich markup in bundle CLI error and status output (#4023)
- fix(presets): skip an unreadable restore source in `preset remove` (#4020)
- Add Keel Discovery extension to community catalog (#4035)
- fix: show error details in preset catalog config read failure (#3840)
- Update Reconcile Extension to v1.1.0 (#4034)
- Add Model Routing Governance preset to community catalog (#4033)
- fix: use missing_ok=True in integration JSON removal (#3846)
- fix: use missing_ok=True in extension cache clear (#3845)
- fix(extensions): reject duplicate provides.templates/scripts names (#4016)
- feat(presets): resolve constitution templates at command time (#3984)
- [bug-fix] Fix preset-wrap-drops-argument-hint: inherit argument-hint from core template (#3996)
- docs: document installing specify-cli from a custom package index (#4032)
- feat(extensions): accept provides.templates and provides.scripts in manifest (#4012)
- fix(presets): treat an unreadable core template as missing (#3961)
- chore: release 0.16.1, begin 0.16.2.dev0 development (#4014)

## [0.16.1] - 2026-08-07

### Changed

- fix(integrations): wrap a non-UTF-8 catalog response (#4011)
- fix(events): skip an unreadable command template (#3956)
- fix(bundle): wrap malformed YAML in a local .zip bundle manifest (#4013)
- chore(deps): bump github/codeql-action/analyze from 4.37.3 to 4.37.5 (#4005)
- chore(deps): bump DavidAnson/markdownlint-cli2-action (#4006)
- fix(agent-context): recurse for nested plans in Python mtime fallback (#3757)
- fix: add utf-8 encoding to extension and preset registry file I/O (#3834)
- fix(init): escape user-supplied values in `specify init` output (#3787)
- fix: bound response read in integration catalog fetch (#3812)
- fix: use missing_ok for temp file cleanup to avoid masking errors (#3803)
- fix(workflows): handle an unreadable run state in `workflow status` (#3999)
- feat(init): scaffold managed .specify/.gitignore (#4000)
- fix(scripts): stop check-prerequisites text mode crashing on a legacy stdout code page (#3890)
- fix(presets): return None for an unreadable layer in resolve_content (#3959)
- fix(extensions): start fresh on a non-UTF-8 extension registry (#3998)
- Fix init-force-preset-desync: reapply presets/extensions on init --here --force (#3995)
- fix(skills): apply the line-anchored delimiter scan to hermes and kimi (#3739)
- fix(archives): wrap the bare EOFError a truncated tar.gz raises (#3938)
- test(integrations): guard multiline/control-char SKILL.md frontmatter escaping (#3392)
- fix(scripts): stop setup-tasks text mode crashing on a legacy code page (#3892)
- chore: release 0.16.0, begin 0.16.1.dev0 development (#3992)

## [0.16.0] - 2026-08-05

### Changed

- fix: keep long frontmatter values on a single line (#3989)
- fix: skip corrupted run state files in list_runs (#3817)
- fix: skip corrupted run state files in list_runs (#3814)
- Add July 2026 newsletter (#3987)
- fix(presets): start fresh on a non-UTF-8 preset registry (#3955)
- docs: clarify agent PR review prioritization (#3985)
- fix(events): preserve a non-UTF-8 config.toml on hook install/teardown (#3963)
- fix(extensions): treat an unreadable staged backup as a conflict (#3962)
- fix(manifests): reject non-string requires.speckit_version (#3980)
- fix(extensions): reject reinstall when a kept config cannot be read (#3960)
- [extension] Update Charter extension to v0.5.1 (#3983)
- fix(events): return None for an unparseable script command (#3957)
- feat(events): context injection for opencode and JSON-envelope agent hooks (#3934)
- Add TDD Extension to community catalog (#3982)
- Update Archive Extension to v1.1.0 (#3981)
- feat(copilot): default integration to skills (#3976)
- fix(events): ignore non-UTF-8 event overrides (#3897)
- fix: cap stdin read at 1 MiB to prevent DoS (#3857)
- fix(workflows): reject mismatched run state IDs (#3899)
- chore: release 0.15.2, begin 0.15.3.dev0 development (#3953)

## [0.15.2] - 2026-08-03

### Changed

- fix(presets): restore core skills instead of deleting them on preset remove (#3929)
- fix(manifests): reject non-string metadata instead of crashing on it (#3943)
- fix: narrow bare except Exception in invoke separator resolution (#3856)
- fix(workflows): keep the init step's documented ignore_agent_tools default on an explicit null (#3889)
- fix(kimi): preserve non-UTF-8 user skills (#3895)
- fix(presets): tolerate non-UTF-8 legacy commands (#3896)
- feat: allow overriding default init integration via SPECKIT_INTEGRATION_DEFAULT (#3952)
- Add adrkit extension to community catalog (#3947)
- feat(extensions): scaffold config templates on extension add/enable (#2000)
- fix(events): skip non-UTF-8 extension manifests (#3900)
- fix(workflows): fail a gate whose on_reject is not abort/skip/retry (#3888)
- fix(presets): validate required manifest mappings (#3898)
- fix: eliminate TOCTOU race in zip packaging (#3855)
- fix(workflows): fail a fan-in step whose output is not a mapping (#3887)
- fix(workflows): refetch non-UTF-8 catalog caches (#3901)
- fix(bundler): wrap local catalog decode failures (#3902)
- Add `--extension` flag to `specify init` for opting into extensions at init time (#3914)
- fix: bound response reads in extension catalog and download (#3775)
- fix(workflows): reject a retry gate whose verdict enum forbids the reset value (#3912)
- chore: release 0.15.1, begin 0.15.2.dev0 development (#3913)

## [0.15.1] - 2026-07-31

### Changed

- fix: escape Rich markup in `workflow resolve` output (#3879)
- chore(deps): bump actions/stale from 10.4.0 to 11.0.0 (#3877)
- chore(deps): bump actions/setup-python from 6.3.0 to 7.0.0 (#3876)
- feat: support tar archives for installs (#3874)
- fix: eliminate TOCTOU race in file unlink calls (#3819)
- fix(scripts): tolerate an unusable integration.json in the Python helper (#3785)
- fix(catalogs): validate the port in the shared catalog-URL validator, like its mirrors do (#3804)
- feat(presets): add opt-in constitution-sync preset (#3873)
- fix: reject non-object workflow caches (#3860)
- Harden extension URL download cache against symlink and junction races (#3869)
- fix: escape workflow step metadata (#3863)
- [bug-fix] Fix bundle-update-force-mislead: add refresh() to DefaultPrimitiveInstaller (#3452)
- fix: use chunked read for extension manifest hash (#3841)
- fix: preserve unreadable event config files (#3861)
- fix(scripts): use a .NET Framework-safe trim in the PowerShell init-dir resolver (#3872)
- Add ContextForge MCP extension to community catalog (#3487)
- fix: normalize non-UTF-8 integration manifests (#3862)
- feat: bind gate verdict to workflow input via verdict_input (#3725)
- docs: use absolute image URLs in README for PyPI rendering (#3867)
- chore: release 0.15.0, begin 0.15.1.dev0 development (#3871)

## [0.15.0] - 2026-07-30

### Changed

- Add yolo to community workflow catalog (#3864)
- fix(workflows): guard the shell step's timeout check against OverflowError (#3865)
- Add Intent Reconciliation extension to community catalog (#3858)
- fix(workflows): validate prompt step 'timeout' like the shell step (#3847)
- fix: add utf-8 encoding to registry file open calls (#3816)
- fix: eliminate TOCTOU race in file unlink calls (#3815)
- test(workflows): name the condition-rejection tests for the real boundary (#3808)
- fix: eliminate TOCTOU race in file unlink calls (#3811)
- fix(presets): escape user-supplied catalog name/URL in add/remove output (#3806)
- fix: add missing utf-8 encoding to registry file open calls (#3810)
- [bug-fix] Fix upgrade-overwrites-copilot-skills: pass force=True to extension skill re-registration after upgrade (#3853)
- fix(integrations): don't abort uninstall when the manifest can't be deleted (#3805)
- test(extensions): update stale manifest validation message assertion (#3859)
- fix(agents): coerce a non-string description in TOML command rendering (#3799)
- fix(workflows): make security requirements sync deterministic (#3832)
- fix(cli): render the literal [suffix] in --tag help and rejection message (#3800)
- fix(integrations): preserve non-UTF-8 VS Code settings (#3833)
- fix(bundler): treat an explicit-null manifest field as missing, not the text "None" (#3798)
- feat: first-class agent-native runtime hooks for integrations (#3704)
- fix(extensions): guard the required manifest sections so one bad extension cannot break `extension list` (#3797)
- fix(presets): escape installed preset metadata in Rich output (#3826)
- fix(workflows): dispatch prompt steps via the resolved executable (#3793)
- chore: release 0.14.4, begin 0.14.5.dev0 development (#3850)

## [0.14.4] - 2026-07-29

### Changed

- fix(bundler): degrade non-UTF-8 config reads into BundlerError (#3784)
- fix(workflows): escape the step-progress line so step ids render (and `/` stops failing the run) (#3783)
- Update Agent Parity Governance preset to v0.4.1 (#3830)
- fix(integrations): reject empty --commands-dir in generic raw_options (#3714)
- fix(presets): guard non-list/non-mapping provides.templates in PresetManifest (#3712)
- fix(auth): resolve az via shutil.which so azure-cli token works on Windows (#3709)
- fix(workflows): reject falsy non-mapping workflow-catalogs.yml top level (#3707)
- fix(integrations): render hyphenated /speckit-<name> for Droid (always-slash agent) (#3688)
- [preset] Update A11Y Governance preset to v0.4.2 (#3828)
- [preset] Update Parallel Autonomous Run Governance to v0.2.4 (#3825)
- fix: correct Optional type annotation for _resolved_dir parameter (#3801)
- fix: add timeout to prompt step subprocess execution (#3768)
- fix: handle tags containing / in GitHub release asset URL resolution (#3767)
- fix(presets): escape catalog metadata in discovery output (#3773)
- Update Autonomous Run Governance preset to v0.3.3 (#3823)
- fix: use bounded read for integration catalog HTTP responses (#3763)
- docs: add Simplified Chinese translation of README (#3740)
- Update Intake Sequencing Governance preset to v0.2.2 (#3809)
- fix(workflows): reject non-string/non-boolean 'condition' in if/while/do-while steps (#3706)
- fix(bundle): escape catalog metadata in discovery output (#3774)
- fix(workflows,extensions): tolerate non-list catalog tags in search/info display (#3770)
- fix: correct nullable resolved directory annotation (#3771)
- fix(presets): tolerate non-string and non-list catalog fields in preset search/info (#3769)
- fix(integrations): escape catalog metadata in discovery output (#3772)
- Update Verify Review Ship extension to v0.4.2 (#3792)
- fix(integrations): preserve native skill invocation prefixes (#3663)
- Update Intake Review Governance preset to v0.2.0 (#3796)
- fix(constitution): stop propagating guidance into templates (#3737) (#3790)
- chore: release 0.14.3, begin 0.14.4.dev0 development (#3795)

## [0.14.3] - 2026-07-28

### Changed

- Update Intake Authoring Governance preset to v0.3.0 (#3788)
- fix(copilot): honor preset command template overrides (#3592)
- clarify: require real interrogatives, ban topic-label questions (#3745)
- feat: Add Alquimia AI integration (#2734)
- harden: secure extension and preset archive downloads (#3141)
- fix: correct Optional type annotation for context_note parameter (#3765)
- Update AGENTS.md (#2626)
- fix(extensions): tolerate non-string catalog name in display-name lookup (#3747)
- fix(presets): coerce non-string catalog tags before joining (#3743)
- fix: register extensions for the active integration only (#3459)
- fix(extensions): tolerate non-string tags in catalog search (#3746)
- fix(extensions): hyphenate command names in 'extension info' listing (#3744)
- fix(workflows): escape remaining untrusted fields in `workflow info` (#3731)
- fix(extensions): guard non-numeric catalog downloads in search/info rendering (#3710)
- fix(agent-context): apply default markers when config markers are blank (bash) (#3736)
- fix: escape Rich markup in catalog list output (#3738)
- fix(workflows): guard non-mapping 'workflow:' block in WorkflowDefinition (#3694)
- fix(bundler): reject unsupported schema_version in _merge_config (align readers) (#3711)
- Update Linear Weave extension to v1.0.1 (#3762)
- Add Intake Sequencing Governance preset to community catalog (#3761)
- Update Quality Gates (Enforcement Layer) extension to v0.3.3 (#3760)
- Update Verify Review Ship extension to v0.4.1 (#3759)
- fix(agent-context): discover nested plans in Python port mtime fallback (#3734)
- fix(extensions): make shipped scripts executable after install (#3723)
- docs(assess): clarify the pipeline works on an empty project (#3732)
- chore: release 0.14.2, begin 0.14.3.dev0 development (#3730)

## [0.14.2] - 2026-07-24

### Changed

- Update Intake Review Governance preset to v0.1.1 (#3729)
- Update Verify Review Ship extension to v0.3.0 (#3728)
- Update Architecture Guard extension to v1.13.1 (#3724)
- docs(upgrade): Claude Code files live in .claude/skills, not .claude/commands (#3708)
- fix(kilocode): install commands under .kilo/commands (#3672)
- fix(auth): normalize whitespace in auth-config env-var/id references at store time (#3691)
- fix(workflows): guard non-mapping 'inputs:' block in engine._resolve_inputs (#3696)
- Update Intake Authoring Governance preset to v0.2.0 (#3721)
- docs: clarify shell-step interpolation safety (#3719)
- [extension] Add Blueprint Index — Living Architecture Map extension to community catalog (#3718)
- fix(github-http): return None on malformed host in resolve_github_release_asset_api_url (#3715)
- fix(integrations): declare PiIntegration multi_install_safe (#3652)
- harden: remove shell parameter from run_command() (#3716)
- chore(deps): bump github/codeql-action/init from 4.37.1 to 4.37.3 (#3699)
- fix: auto-correct conflicting feature prefixes (#1829)
- chore(deps): bump actions/checkout from 6.0.3 to 7.0.1 (#3703)
- chore(deps): bump DavidAnson/markdownlint-cli2-action (#3702)
- chore(deps): bump actions/setup-node from 6.4.0 to 7.0.0 (#3701)
- chore(deps): bump astral-sh/setup-uv from 8.3.2 to 9.0.0 (#3700)
- chore: release 0.14.1, begin 0.14.2.dev0 development (#3698)

## [0.14.1] - 2026-07-23

### Changed

- Update Agent Parity Governance preset to v0.4.0 (#3697)
- fix(bundler): InstallResult.changed counts uninstalled as a change (#3692)
- [preset] Update Cross-Platform Governance preset to v0.2.1 (#3695)
- Update A11Y Governance preset to v0.4.1 (#3693)
- fix(workflows): escape step-graph brackets in `workflow info` so the type shows (#3690)
- fix(workflows): filter parser rejects trailing tokens (fullmatch, not match) (#3689)
- Update iSAQB Architecture Governance preset to v0.2.1 (#3687)
- fix(extensions): parse SKILL.md on the --- delimiter line during removal (#3634)
- fix(cli): guard lazy .hostname ValueError in extension/preset add --from (#3651)
- Update Architecture Governance preset to v0.5.1 (#3686)
- fix(bundler): reject a top-level non-mapping bundle-catalogs.yml in _merge_config (#3659)
- Update Security Governance preset to v0.6.1 (#3685)
- fix(integrations): declare OmpIntegration multi_install_safe (#3650)
- feat(git-extension): add configurable Conventional Commit support (#3390) (#3413)
- fix(extensions): hyphenate command names in the Forge post-install listing (#3669)
- fix(bundler): reject falsy non-mapping requires/provides in CatalogEntry.from_dict (#3667)
- fix(bundler): reject falsy non-list bundles/contributed_components in records (#3666)
- Update Intake Authoring Governance preset to v0.1.1 (#3678)
- docs(extensions): clarify agent-context README and add config examples (#3389)
- chore: release 0.14.0, begin 0.14.1.dev0 development (#3677)

## [0.14.0] - 2026-07-23

### Changed

- docs: add spec-kit-copilot to community friends (#3675)
- fix(integrations): recompute invoke_separator from retained parsed_options (#3664)
- fix(workflows): preserve intra-overlay order for multiple insert_after edits (#3662)
- fix(bundler): reject falsy non-mapping requires/provides in manifest from_dict (#3661)
- fix(bundler): dump_yaml writes literal UTF-8 (allow_unicode=True) (#3660)
- fix(integrations): declare kiro-cli multi-install safe (#3477)
- fix(git-extension): trim trailing whitespace before stripping commit-message quotes (#3673)
- fix(bundler): order bundle members by canonical POSIX arcname (reproducible builds) (#3658)
- fix(integrations): Cline overrides post_process_command_content (correct hook name) (#3657)
- docs(workflows): gate step docstring lists the 'retry' on_reject behaviour (#3656)
- fix: harden bounded reads and redirect validation (#3671)
- fix(packaging): bundle scripts/python into the wheel core_pack (#3665) (#3670)
- fix: bundle scripts/python in wheel so --script py works (#3665) (#3668)
- docs(workflows): init step docstring lists the 'py' script type (#3655)
- fix(integrations): declare LingmaIntegration multi_install_safe (#3654)
- fix: guard constitution command against feature execution (#3646)
- Fix duplicate step numbering in specify command (#3647)
- docs(scripts): document the 'py' script type and sh/ps migration plan (#3284) (#3653)
- harden: bound HTTP reads and enforce strict redirects (#3140)
- chore: release 0.13.4, begin 0.13.5.dev0 development (#3649)

## [0.13.4] - 2026-07-22

### Changed

- docs(concepts): document the spec-of-specs feature breakdown approach (#3648)
- fix(scripts): git-ext PowerShell emits the '# To persist' SPECIFY_FEATURE hint (parity) (#3632)
- fix(integrations): validate cached catalog shape before returning it (#3627)
- fix(bundler): reject non-list 'catalogs' in bundle-catalogs.yml with a clean error (#3623)
- fix(bundler): guard lazy .hostname ValueError in catalog add_source (#3644)
- Add Intake Authoring Governance preset to community catalog (#3643)
- feat: add Factory Droid CLI integration (#822) (#3587)
- docs(installation): document the 'py' (Python) script type (#3640)
- fix(init): show hyphenated /speckit-<name> in Next Steps for Forge projects (#3642)
- fix(extensions): render hyphenated hook invocations for Forge projects (#3641)
- fix(workflows): workflow add detects local YAML files case-insensitively (#3633)
- fix(workflows): list-literal expression ignores trailing/empty commas (#3631)
- fix(workflows): StepRegistry.add tolerates a corrupted non-dict existing entry (#3630)
- fix(bundler): reject non-mapping 'integration' in a bundle manifest (#3629)
- fix(workflows): command/prompt steps fail cleanly on a non-string integration (#3626)
- docs(core): document the 'py' (Python) --script type in the init option table (#3625)
- fix(workflows): gate prompt uses isdecimal() so a superscript digit doesn't crash (#3624)
- fix(integrations): Cline dispatches hyphenated /speckit-<cmd> invocations (#3622)
- docs(upgrade): document integration upgrade / extension update as the project-files upgrade path (#3326)
- chore: release 0.13.3, begin 0.13.4.dev0 development (#3645)

## [0.13.3] - 2026-07-22

### Changed

- fix(integrations): escape Rich markup in --integration-options error messages (#3458)
- docs: document __SPECKIT_COMMAND_ token for portable cross-command references (#3503)
- [preset] Add Parallel Autonomous Run Governance preset to community catalog (#3614)
- docs(workflows): fix stale FanOutStep docstring claiming sequential-only execution (#3639)
- [bundle] Add SicarioSpec Security & Governance Bundle to community catalog (#3636)
- [preset] Update Autonomous Run Governance preset to v0.3.2 (#3615)
- fix(workflows): validate every redirect hop when fetching workflow/step catalogs (#3637)
- Add pipeline workflow to community catalog (#3338)
- [extension] Add Linear Weave extension to community catalog (#3609)
- docs: clarify hook priority validation semantics (#3594)
- fix(workflows): reject a non-string 'integration'/'model' in command & prompt steps (#3597)
- ci: add dependency audit workflow (#3138)
- Add Intake Review Governance preset to community catalog (#3613)
- fix(workflows): reject non-list input 'enum' instead of crashing (#3601)
- chore: release 0.13.2, begin 0.13.3.dev0 development (#3617)

## [0.13.2] - 2026-07-21

### Changed

- fix(workflows): reject a non-string 'command' in command-step (#3596)
- fix(workflows): fail gate step loudly on a malformed 'options' (#3595)
- fix(extensions): re-validate catalog URL after redirects (HTTPS parity/security) (#3524)
- Add community bundle submission automation (#3553)
- fix(presets): re-validate catalog URL after redirects (HTTPS parity/security) (#3523)
- feat(scripts): port create-new-feature, setup-plan and setup-tasks to Python (#3386)
- fix(agents): parse frontmatter on the --- delimiter line, not any --- substring (#3590)
- [bug-fix] Fix reinstall-overwrites-kept-config: preserve config on plain reinstall after --keep-config (#3449)
- feat: update Bob integration to skills-based layout for Bob 2.0 (#3415)
- Update OKF Knowledge Bundle Generator to v0.3.0 (#3608)
- Add Test Coverage Drift Control extension to community catalog (#3607)
- chore: align ruff lint scope (#3139)
- feat(workflows): WorkflowResolver standalone (PR 1) (#3557)
- fix(extensions,presets): surface clean error on malformed download URL (#3577)
- chore: release 0.13.1, begin 0.13.2.dev0 development (#3610)

## [0.13.1] - 2026-07-21

### Changed

- fix(integrations): catch OverflowError on a `priority: .inf` in add/remove (#3589)
- fix(workflows): reject bool / .inf catalog priority in workflow & step catalog loaders (#3526)
- fix(catalogs): 'priority: .inf' yields a clean validation error instead of crashing (#3525)
- docs(integrations): document the 'integration list --catalog' flag (#3530)
- fix(workflows): fail fan-in loudly on a non-string wait_for entry (#3579)
- fix(workflows): fail fan-out loudly on a truthy non-mapping step template (#3537)
- fix(workflows): reject a non-string prompt in prompt-step validate() (#3582)
- fix(workflows): route 'workflow status --json' errors to stderr (#3520)
- fix(integrations): Forge dispatches hyphenated /speckit-<cmd> invocations (#3529)
- chore: release 0.13.0, begin 0.13.1.dev0 development (#3588)

## [0.13.0] - 2026-07-17

### Changed

- fix(auth): Azure DevOps az-CLI token acquisition returns None on undecodable output (#3527)
- feat(extensions): add assess idea assessment pipeline extension (#3568)
- fix(bundle): surface a clean BundlerError on a malformed bundle download URL (#3586)
- Add OKF Knowledge Bundle Generator extension to community catalog (#3585)
- Update Autonomous Run Governance preset to v0.2.2 (#3584)
- docs: update extension guide PyPI upgrade guidance (#3578)
- fix(presets): raise PresetValidationError, not raw ValueError, on malformed catalog URL (#3576)
- chore(deps): bump github/codeql-action/init from 4.36.2 to 4.37.1 (#3571)
- docs: align README hero tagline and subtitle with docs/index.md (#3581)
- chore: release 0.12.18, begin 0.12.19.dev0 development (#3583)

## [0.12.18] - 2026-07-17

### Changed

- chore(deps): bump actions/setup-dotnet from 5.4.0 to 6.0.0 (#3574)
- chore(deps): bump actions/stale from 10.3.0 to 10.4.0 (#3572)
- chore(deps): bump actions/setup-node from 6.4.0 to 7.0.0 (#3570)
- docs: weave harness/SDLC framing into landing page (#3567)
- docs: reframe SDD positioning, modernize install, and de-duplicate walkthroughs (#3565)
- docs: document extensions.yml hook configuration (#3563)
- docs: refresh landing page ecosystem stats (#3561)
- [extension] Add Dotdog extension to community catalog (#3558)
- Update DocGuard — CDD Enforcement to v0.33.0 (#3559)
- chore: release 0.12.17, begin 0.12.18.dev0 development (#3560)

## [0.12.17] - 2026-07-16

### Changed

- fix(extensions): resolve __SPECKIT_COMMAND tokens in auto-registered skills (#3544)
- fix(workflows): fail if/switch steps on non-list branch instead of crashing (#3515)
- feat(integrations): add Grok Build skills-based integration (#3535)
- fix(extensions/git): reject negative -Number in create-new-feature-branch.ps1 (#3538)
- test: cover preset constitution seeding through init CLI (#3297)
- fix(integration): preserve ai_skills on `use` for skills-mode Copilot (#3550) (#3551)
- [extension] Add Figma Starter extension to community catalog (#3547)
- [extension] Add Spec-Kit BDD extension to community catalog (#3548)
- [extension] Update Quality Gates (Enforcement Layer) extension to v0.3.2 (#3542)
- chore: release 0.12.16, begin 0.12.17.dev0 development (#3549)

## [0.12.16] - 2026-07-15

### Changed

- fix(workflows): raise a clear error, not a cryptic crash, on non-string filter args (#3522)
- feat(workflows): expose workflow source directory to steps (#3469)
- fix(workflows): fan-out max_concurrency .inf falls back to sequential, not crash (#3521)
- Update Coding Standards Drift Control extension to v0.4.0 (#3540)
- fix(presets): seed constitution from preset constitution-template (#3272) (#3276)
- docs: add PyPI as second supported install route (#3425) (#3516)
- fix(workflows): fail while/do-while steps on non-list steps instead of crashing (#3519)
- Add PatchWarden Evidence Pack extension to community catalog (#3514)
- feat(extensions): port git extension scripts to Python (#3400)
- chore: release 0.12.15, begin 0.12.16.dev0 development (#3513)

## [0.12.15] - 2026-07-14

### Changed

- Update Autonomous Run Governance preset to v0.1.4 (#3511)
- fix(workflows): raise catalog error, not raw ValueError, on a malformed catalog URL (#3484)
- fix(workflows): evaluate 'in'/'not in' safely on a non-iterable right operand (#3447) (#3468)
- fix: add trailing newline to init-options.json output (#3509)
- feat(workflows): align workflow CLI with extension command surface (#3419)
- fix(extensions): stop env-var config leaking across prefix-colliding extension IDs (#3497)
- fix(integrations): escape control characters in goose recipe YAML renderer (#3384)
- [extension] Update DocGuard — CDD Enforcement extension to v0.32.0 (#3489)
- [extension] Add Multi-Repo Branch Sync extension to community catalog (#3411)
- chore: release 0.12.14, begin 0.12.15.dev0 development (#3506)

## [0.12.14] - 2026-07-13

### Changed

- [extension] Add Spec Kit Memory extension to community catalog (#3455)
- Add Test-First Governance preset to community catalog (#3504)
- Add Autonomous Run Governance preset to community catalog (#3501)
- fix(workflows): validate command step input/options are mappings (#3262)
- fix(presets): resolve() honors manifest-declared file: for installed presets (#3351)
- fix(init): don't block on confirmation for 'init --here' without a TTY (#3236)
- [extension] Add Quality Gates (Enforcement Layer) extension to community catalog (#3431)
- fix(integrations): exit cleanly on unbalanced quote in --integration-options (#3457) (#3466)
- fix(integrations): declare kiro-cli multi-install safe (#3471) (#3485)
- fix(workflows): fail fan-in step on non-list wait_for instead of crashing (#3482)
- chore: release 0.12.13, begin 0.12.14.dev0 development (#3498)

## [0.12.13] - 2026-07-13

### Changed

- fix(workflows): fail switch step on non-mapping cases instead of crashing (#3481)
- Cleanup agent-file-template.md (#2579)
- fix: mark Kiro integration as multi-install safe (#3472)
- fix: rewrite extension-relative subdir paths in generated command bodies (#3444)
- fix(templates): point constitution sync checklist at installed command files (#3418)
- feat(workflows): make shell step timeout configurable (#3327) (#3328)
- docs: clarify that release tags keep the leading v prefix (#3463)
- fix(workflows): don't crash on membership test against a non-iterable (#3448)
- fix(workflows): if-step validate accepts falsy non-list else (#3264)
- chore: release 0.12.12, begin 0.12.13.dev0 development (#3490)

## [0.12.12] - 2026-07-13

### Changed

- fix(extensions): set-priority repairs corrupted boolean priority (#3268)
- fix(presets): set-priority repairs corrupted boolean priority (#3269)
- fix(workflows): engine loop cap ignores bool max_iterations (#3270)
- docs(bundles): document --integration on 'bundle update' (#3271)
- fix(workflows): harden catalog.py against mis-shaped registry & non-string fields (#3375)
- Add Verify Review Ship extension to community catalog (#3450)
- fix(bundle): reject file:// / local download_url — catalog URLs are HTTPS-only (#3344)
- fix(extensions): handle prefix-colliding env vars in _get_env_config (#3350)
- docs: document copilot skills mode (--skills) and markdown deprecation (#3313)
- chore: release 0.12.11, begin 0.12.12.dev0 development (#3460)

## [0.12.11] - 2026-07-10

### Changed

- fix(agent-context): discover nested plan.md in scoped layouts (#3024) (#3301)
- fix(auth): return no matches, not raw ValueError, for a malformed URL (#3437)
- fix(catalogs): raise catalog error, not raw ValueError, on a malformed URL (#3435)
- fix(bundler): raise BundlerError, not raw ValueError, on a malformed catalog URL (#3433)
- chore: add pre-commit config and fix trailing whitespace/end-of-file (#3430)
- Add EARS Requirements Syntax extension to community catalog (#3407)
- Add Spec Kit Figma extension to community catalog (#3408)
- fix(workflows): report validation errors instead of crashing on non-string workflow.yml scalars (#3421)
- fix(templates): remove self-referencing path in plan-template.md note (#3417)
- chore: release 0.12.10, begin 0.12.11.dev0 development (#3453)

## [0.12.10] - 2026-07-10

### Changed

- chore(deps): bump astral-sh/setup-uv from 8.2.0 to 8.3.2 (#3439)
- chore(deps): bump DavidAnson/markdownlint-cli2-action (#3438)
- fix(templates): correct phase numbering in plan.md (#3416)
- fix(git-ext): honor explicit -Number 0 in PowerShell branch creation (#3412)
- docs: add 'spectatui' entry to friends.md (#3362)
- test: pin interpreter probe so py-template render test passes on Windows (#3428)
- feat(workflows): make shell step timeout configurable (#3404)
- fix: find plans in nested spec directories (#3405)
- feat(templates): add py: lines to command templates' scripts frontmatter (#3403)
- chore: release 0.12.9, begin 0.12.10.dev0 development (#3426)

## [0.12.9] - 2026-07-09

### Changed

- fix(integrations): skip Windows Store python3 alias stub in resolve_python_interpreter (#3385)
- fix(integrations): escape control characters in SKILL.md frontmatter (#3399)
- fix(workflows): apply chained expression filters left-to-right (#3339)
- fix(scripts): resolve invoke_separator by parse success, not python3 availability (#3304) (#3320)
- fix(shared-infra): refresh_shared_templates preserves recovered user files (#3378)
- fix(agents): resolve skill placeholders in Goose (yaml) command output (#3374)
- fix(bundler): enforce version pin on bundled preset/extension installs (#3377)
- Update Golden Demo extension to v0.3.0 (#3394)
- test: isolate integration test home (#3144)
- chore: release 0.12.8, begin 0.12.9.dev0 development (#3410)

## [0.12.8] - 2026-07-08

### Changed

- [extension] Add LLM Wiki extension to community catalog (#3361)
- Docs: Document missing CLI flags and integrations (#3182)
- Docs: Remove Cursor from CLI check list in README (#3184)
- feat(extensions): port update-agent-context to Python (#3387)
- fix(scripts): fall through to grep/sed when python3 is a broken stub in feature.json parser (#3312)
- fix(toml): escape control characters so generated command files parse (#3341)
- fix(cli): exit cleanly on malformed IPv6 URLs in `extension`/`preset`/`workflow add` (#3369)
- fix(github-http): return None on malformed GHES port instead of raising (#3379)
- fix(integrations): guard _sha256 against unreadable managed files (#3376)
- chore: release 0.12.7, begin 0.12.8.dev0 development (#3398)

## [0.12.7] - 2026-07-07

### Changed

- fix(bundler): bundle update uninstalls components dropped by new version (#3353)
- fix(workflows): route run/resume errors to stderr under --json (#3352)
- fix(workflows): fan-in validate() rejects non-mapping output (#3349)
- fix(workflows): shell step validate() rejects non-string run (#3348)
- fix(integrations): agy honors SPECKIT_INTEGRATION_AGY_EXTRA_ARGS (#3347)
- Add Orchestration Task Context Management extension to community catalog (#3372)
- Update DocGuard — CDD Enforcement extension to v0.30.0 (#3371)
- Update Ripple extension to v1.1.0 (#3370)
- feat(integrations): generalize post-processing to all format types (#3311)
- chore: release 0.12.6, begin 0.12.7.dev0 development (#3393)

## [0.12.6] - 2026-07-07

### Changed

- fix(bundler): validate catalog URLs in `catalog add` (HTTPS-only, require host) (#3367)
- Update Ralph Loop extension to v1.2.1 (#3365)
- fix extension-local script path rewriting (#3364)
- Add Charter extension to community catalog (#3363)
- feat(scripts): add Python check-prerequisites PoC (#3302)
- test: reduce registry manifest test repetition (#3146)
- fix(integrations): hermes honors SPECKIT_INTEGRATION_HERMES_EXTRA_ARGS (#3346)
- fix(extensions): coerce non-mapping YAML config roots to {} in ConfigManager (#3345)
- fix(yaml): pin goose recipe prompt block-scalar indentation (#3343)
- chore: release 0.12.5, begin 0.12.6.dev0 development (#3381)

## [0.12.5] - 2026-07-06

### Changed

- fix(workflows): match gate reject option case-insensitively (#3335)
- fix(bundler): reject host-less catalog URLs in adapters (use hostname, not netloc) (#3333)
- fix(bundler): resolve catalog search at highest-precedence source before filtering (#3331)
- fix(workflows): compare non-numeric strings lexicographically instead of returning False (#3323)
- fix(workflows): quote-aware interpolation so a literal }} in a filter arg doesn't break multi-expression templates (#3307)
- Support namespaced git feature branch templates (#3293)
- chore(deps): bump actions/setup-dotnet from 5.3.0 to 5.4.0 (#3315)
- fix(integrations): cursor-agent honors executable/extra-args env overrides (#3265)
- docs: drop stale kimi KIMI.md->AGENTS.md migration note (#3291)
- chore: release 0.12.4, begin 0.12.5.dev0 development (#3305)

## [0.12.4] - 2026-07-02

### Changed

- feat(cli): add `py` script type & Python interpreter resolution (#3278) (#3285)
- fix: resolve GitHub release asset API URL for private repo bundle downloads (#3136)
- [extension] Add Analytics extension to community catalog (#3296)
- fix: interpolate multi-expression templates instead of returning None (#3208) (#3228)
- feat(cli): honor SPECIFY_INIT_DIR in the specify CLI project resolver (#3186)
- fix(extensions): resolve core-command dirs via _assets helpers (#3274) (#3287)
- fix: fall back to feature dir basename for empty CURRENT_BRANCH (#3026) (#3229)
- feat(bug-fix): add label-driven bug-fix agentic workflow (#3258)
- feat(workflows): add label-driven bug-test workflow (#3239) (#3257)
- chore: release 0.12.3, begin 0.12.4.dev0 development (#3295)

## [0.12.3] - 2026-07-01

### Changed

- feat(copilot): warn before skills default rollout (#3256)
- Add June 2026 newsletter (#3289)
- docs(toc): add Bundles and Authentication to the Reference nav (#3267)
- fix(integrations): add zed to discovery catalog.json (#3266)
- fix(integrations): cline hook note collapses onto instruction at EOF (#3263)
- refactor: move workflow command handlers to workflows/_commands.py (PR-8/8) (#3159)
- chore: retire Roo Code integration — extension shut down (#3167) (#3212)
- fix(bundle): allow 'catalog remove' by the same relative path used to add (#3242)
- fix(workflows): reject bool max_iterations in while/do-while validation (#3237)
- fix: allow prerelease spec-kit versions in compatibility checks (#2695)
- chore: release 0.12.2, begin 0.12.3.dev0 development (#3259)

## [0.12.2] - 2026-06-30

### Changed

- fix(scripts): portable uppercase for branch-name acronym retention (bash 3.2) (#3192)
- chore: retire Windsurf integration — absorbed into Cognition Devin (#3168) (#3213)
- [extension] Update Intake extension to v0.1.3 (#3254)
- feat(workflows): honor max_concurrency in fan-out via a bounded thread pool (#3224)
- Update Architecture Workflow extension to v1.2.2 (#3255)
- Add Repository Governance extension to community catalog (#3252)
- Update Workflow Preset to v1.3.11 (#3251)
- chore: retire iflow integration — product discontinued (#3166) (#3211)
- docs(codebuddy): fix dead install links and CodeBuddy capitalization (#3172) (#3216)
- fix: reject host-less catalog URLs in base and preset validators (#3209) (#3227)
- chore: release 0.12.1, begin 0.12.2.dev0 development (#3253)

## [0.12.1] - 2026-06-30

### Changed

- chore: align CI Python matrix with devguide lifecycle + fix bash 3.2 portability (#3244)
- fix: stop check-prerequisites --paths-only from writing feature.json (#3025) (#3190)
- docs: document integration catalog subcommands (#3206)
- fix(scripts): use ASCII [OK] marker in initialize-repo.sh (parity with PowerShell twin) (#3231)
- docs: document integration `search`/`info`/`scaffold` subcommands (#3174) (#3194)
- docs: remove Cursor from `specify check` agent list (#3178) (#3193)
- fix(goose): repoint install_url and docs to goose-docs.ai (#3171) (#3215)
- fix(scripts): route 'Plan template not found' per --json in setup-plan.ps1 (parity with bash) (#3241)
- fix(bundle): send command errors to stderr so --json stdout stays parseable (#3235)
- chore: release 0.12.0, begin 0.12.1.dev0 development (#3243)

## [0.12.0] - 2026-06-29

### Changed

- feat: make agent-context extension a full opt-in (#3097)
- docs(workflows): add the built-in 'init' step type to the Step Types table (#3234)
- fix(workflows): gate validate() must not crash on non-string options (#3233)
- fix(workflows): make pipe-filter detection quote-aware in expressions (#3232)
- fix(workflows): reject a fan-in wait_for that names an unknown step at validation (#3225)
- fix(scripts): warn when spec template is missing in create-new-feature.ps1 (parity with bash) (#3230)
- fix(scripts): count subdirectory-only dirs as non-empty in PowerShell (parity with bash) (#3137)
- fix(scripts): drop HAS_GIT from PowerShell git-extension output (parity with bash) (#3195)
- Update Product Spec Extension to v1.0.1 (#3226)
- chore: release 0.11.10, begin 0.11.11.dev0 development (#3240)

## [0.11.10] - 2026-06-29

### Changed

- fix(extensions): apply GHES auth and resolve release assets for `extension add --from` (#3217)
- fix(pi): repoint install_url to @earendil-works/pi-coding-agent (#3169) (#3214)
- fix(catalogs): reject host-less catalog URLs in base and preset validators (#3210)
- fix: update CodeBuddy install docs URL (#3187)
- fix(workflows): reject infinite number-input default instead of raising OverflowError (#3199)
- fix(scripts): emit 'Copied plan template' status in setup-plan.ps1 (parity with bash) (#3198)
- fix(workflows): make expression operator/literal parsing quote-aware (#3197)
- fix(scripts): honor explicit -Number 0 in PowerShell create-new-feature (parity with bash) (#3196)
- Add community bundle submission path (#3162)
- Docs: Document /speckit.converge command (#3181)
- chore: release 0.11.9, begin 0.11.10.dev0 development (#3189)

## [0.11.9] - 2026-06-26

### Changed

- Docs: add cline and zcode to multi-install-safe table (#3180)
- Docs: document missing flags --force and --refresh-shared-infra (#3179)
- fix(claude): stop forking /speckit-analyze to prevent long-session freezes (#3188)
- fix: derive plan path from feature.json in update-agent-context (#3069)
- fix(catalog): companion → README docs, version-pinned download URL, v0.11.0, refreshed tags (#2954)
- chore(deps): bump actions/setup-python from 6.2.0 to 6.3.0 (#3173)
- Update SicarioSpec Core preset to v0.5.1 (#3165)
- fix(extensions,presets,workflows): resolve private GHES release assets via /api/v3 (#3157)
- Update preset composition strategy reference (#3143)
- fix(scripts): keep PowerShell branch-name acronym match case-sensitive (parity with bash) (#3129)
- fix(extensions): tell agent to run mandatory hooks, not just emit the directive (#2901)
- Point sicario-core docs to preset README (#3120)
- chore: release 0.11.8, begin 0.11.9.dev0 development (#3156)

## [0.11.8] - 2026-06-24

### Changed

- docs: add SpecKit Assistant npm package to Community Friends (#3142)
- Require preset-usage README with Spec Kit CLI syntax in preset submissions (#3104)
- [extension] Update Jira Integration (Sync Engine) extension to v0.4.0 (#3152)
- Add Spec Roadmap extension to community catalog (#3153)
- feat(integration): update Kimi integration for Kimi Code CLI (#2979)
- [extension] Add Golden Demo extension to community catalog (#3151)
- docs: run /speckit.checklist after /speckit.plan in quickstart (#3108)
- fix(workflows): preserve commas inside quoted list-literal elements (#3134)
- ci: pin actions to commit SHAs and add shellcheck (#3126)
- chore: release 0.11.7, begin 0.11.8.dev0 development (#3154)

## [0.11.7] - 2026-06-24

### Changed

- feat(extensions): verify catalog archive sha256 before install (#3080)
- fix(workflows): validate requires keys and reject phantom permissions gate (#3079)
- fix(scripts): use case-sensitive match for acronym retention in PS branch names (#3130)
- feat(integrations): add omp support (#3107)
- fix: render valid TOML when a command body contains backslashes (#3135)
- harden: reject shell=True in run_command (#3132)
- docs: add monorepo guide (#3084)
- fix(scripts): send check-prerequisites.ps1 errors to stderr (#3123)
- fix: write Codex dev skills as files (#2988)
- chore: release 0.11.6, begin 0.11.7.dev0 development (#3121)

## [0.11.6] - 2026-06-23

### Changed

- [extension] Update Spec Kit Preview extension to v1.1.0 and sync Firebender agent lists (#3116)
- Add Spec Kit Discovery Extension to community catalog (#3119)
- Update Architecture Workflow extension to v1.2.1 (#3118)
- docs: clarify project-defined constitution articles (#2994)
- Add Intake extension to community catalog (#3117)
- feat: add Firebender integration (Android Studio / IntelliJ) (#3077)
- Update DocGuard — CDD Enforcement extension to v0.28.0 (#3115)
- chore: sync issue template agent lists (#3052)
- fix(shared-infra): remove stale managed scripts the core no longer ships (#3076) (#3098)
- chore: release 0.11.5, begin 0.11.6.dev0 development (#3105)

## [0.11.5] - 2026-06-22

### Changed

- fix: register enabled extensions for agent on integration use/upgrade (#2949)
- Add SicarioSpec Core preset to community catalog (#3102)
- Update Game Narrative Writing preset to v1.1.0 (#3099)
- feat: add PyPI publishing workflow and readme metadata (#2915)
- refactor: move extension command handlers to extensions/_commands.py (PR-7/8) (#3014)
- feat: add ZCode (Z.AI) integration (#3063)
- fix(agent-context): support multiple context files safely (#2969)
- Update DocGuard — CDD Enforcement extension to v0.27.0 (#3094)
- fix(presets): use _repo_root() for bundled-core source-checkout fallback (#3086) (#3091)
- chore: release 0.11.4, begin 0.11.5.dev0 development (#3092)

## [0.11.4] - 2026-06-22

### Changed

- [extension] Add Tasks to GitHub Project extension to community catalog (#3090)
- Update Linear Integration extension to v0.7.0 (#3089)
- fix: fail loudly on an unknown workflow expression filter (#3074)
- fix: anchor lib/ and lib64/ patterns to repo root in .gitignore (#3083)
- fix(build): include specify_cli.bundler.lib in built distribution (#3085)
- Harden command registration path handling (#3088)
- fix(presets): preserve argument-hint in preset SKILL.md generation (#2978)
- feat: surface gate detail in the workflow run/resume --json payload (#2965)
- feat: add `specify bundle` command (#3070)
- chore: release 0.11.3, begin 0.11.4.dev0 development (#3072)

## [0.11.3] - 2026-06-19

### Changed

- docs: strengthen agent disclosure to cover commits and per-round comments (#3071)
- fix: isolate per-extension failures so one bad extension can't drop the rest (#2951)
- fix(taskstoissues): skip tasks that already have a GitHub issue (#2992)
- feat(scripts): add SPECIFY_INIT_DIR to target a member project from the repo root (#2892)
- Update Multi-Model Review extension to v0.1.2 (#3066)
- chore(deps): bump actions/checkout from 6.0.3 to 7.0.0 (#3064)
- feat(claude): run /analyze in a forked subagent (#2511)
- fix: count worktree branches in git extension numbering (#3054)
- Add Token Economy extension to community catalog (#3049)
- chore: release 0.11.2, begin 0.11.3.dev0 development (#3059)

## [0.11.2] - 2026-06-18

### Changed

- Update Linear Integration extension to v0.6.0 (#3047)
- fix: align community submission workflows with bug-assess label trigger (#3046)
- fix(bug-assess): recompile lock so github guard repos is 'all' (#3036)
- fix(bug-assess): set min-integrity: none to allow reading external user issues (#3030)
- feat: add bug-assess agentic workflow (#3023)
- feat: add /speckit.converge command (#3001)
- fix: preserve .vscode/settings.json and script +x bit on integration upgrade (#3020)
- feat(workflows): add from_json expression filter (#2961)
- Add `init` workflow step to bootstrap projects like `specify init` (#2838)
- chore: release 0.11.1, begin 0.11.2.dev0 development (#3022)

## [0.11.1] - 2026-06-17

### Changed

- chore: ignore Copilot dogfooding scaffolding in .gitignore (#3019)
- docs: clarify Taskify specify command (#3016)
- docs: document evolving specs in existing projects (#2902)
- feat(workflows): opt-in output_format: json exposes parsed shell stdout as output.data (#2963)
- fix: non-zero exit code when a workflow run ends failed or aborted (#2959)
- fix(skills): preserve non-ASCII characters in skill frontmatter (#2917)
- fix: prevent extension self-install from deleting source dir (#2990) (#2991)
- fix: disable Rich Live transient mode on Windows to prevent PS 5.1 hang (#2938)
- Update a11y-governance preset to v0.4.0 (#2981)
- chore: release 0.11.0, begin 0.11.1.dev0 development (#3012)

## [0.11.0] - 2026-06-16

### Changed

- Add workflow step catalog — community-installable step types (#2394)
- feat(dev): add integration scaffolder (#2685)
- Add Command Density preset to community catalog (#3006)
- fix(tests): don't run PowerShell tests via WSL-interop powershell.exe (#2971)
- Add Zed integration (#2780)
- Update architecture-governance preset to v0.5.0 (#2929)
- Update Superpowers Implementation Bridge extension to v1.1.0 (#3011)
- Update isaqb-architecture-governance preset to v0.2.0 (#2984)
- Update security-governance preset to v0.6.0 (#2932)
- chore: update CITATION.cff to v0.10.2 (2026-06-11) (#2966)
- chore: release 0.10.4, begin 0.10.5.dev0 development (#3010)

## [0.10.4] - 2026-06-16

### Changed

- fix: fail loudly when a fan-out 'items' expression does not resolve to a list (#2957)
- refactor: move preset command handlers to presets/_commands.py (PR-6/8) (#2826)
- Update agent-parity-governance preset to v0.3.0 (#2982)
- Update cross-platform-governance preset to v0.2.0 (#2983)
- Add Data Model Diagram extension to community catalog (#2922)
- Add Spec Kit TLDR extension to community catalog (#3007)
- docs: add guide for handling complex features (#3004)
- Add Loop Engineering extension to community catalog (#3002)
- Update MemoryLint extension to v1.5.1 (#3000)
- chore: release 0.10.3, begin 0.10.4.dev0 development (#2999)

## [0.10.3] - 2026-06-16

### Changed

- Update Superpowers Bridge extension to v1.6.0 (#2998)
- Add Improve Extension to community catalog (#2997)
- Update Product Forge extension to v1.7.0 (#2996)
- Update Linear Integration extension to v0.5.0 (#2995)
- Update Superpowers Implementation Bridge extension to v1.0.3 (#2993)
- Update Ralph community extension to v1.1.1 (#2861)
- Update Linear Integration extension to v0.4.0 (#2942)
- Update DocGuard — CDD Enforcement to v0.26.0 (#2941)
- Add SpecKit Companion extension to community catalog (#2937)
- chore: release 0.10.2, begin 0.10.3.dev0 development (#2936)

## [0.10.2] - 2026-06-11

### Changed

- Add Research Harness extension to community catalog (#2935)
- Add Coding Standards Drift Control extension to community catalog (#2934)
- Add Spec Trace extension to community catalog (#2527)
- fix(extensions): preserve argument-hint in extension Claude SKILL.md (#2916)
- fix(presets): harden preset URL installs against unsafe redirects (#2911)
- fix: skip recovered files during refresh_managed overwrite check (#2918) (#2919)
- Update multi-model-review extension to v0.1.1 (#2900)
- feat: add category and effect as first-class fields in extension schema (#2899)
- chore(catalog): add Jira Integration (Sync Engine) extension (#2895)
- chore: release 0.10.1, begin 0.10.2.dev0 development (#2910)

## [0.10.1] - 2026-06-09

### Changed

- Update DocGuard — CDD Enforcement extension to v0.25.1 (#2909)
- Update a11y-governance preset to v0.3.0 (#2867)
- docs: document spec persistence models (#2856)
- chore(catalog): bump Linear Integration to v0.3.0 (repo renamed to spec-kit-linear-sync) (#2893)
- chore: update DocGuard extension to v0.25.0 (#2707)
- chore: remove unused open_github_url/_StripAuthOnRedirect from _github_http.py (#2883)
- fix(catalogs): validate extension and preset catalog payload shape (#2621)
- feat(integration): add status reporting (#2674)
- chore: release 0.10.0, begin 0.10.1.dev0 development (#2904)

## [0.10.0] - 2026-06-09

### Changed

- feat: make git extension opt-in and remove --no-git at v0.10.0 (#2873)
- [Preset] UpdateFiction book writing v1.9.0 - Illustration support (#2821)
- test(workflows): cover executable override fallback preflight (#2843)
- Add GitHub Copilot CLI guidance to readme (#2891)
- Update Security Review extension to v1.5.3 (#2898)
- Update Architecture Guard extension to v1.8.17 (#2897)
- feat(extensions): per-event hook lists with priority ordering (#2798)
- feat!: remove legacy --ai, --ai-commands-dir, and --ai-skills flags (0.10.0) (#2872)
- chore: release 0.9.5, begin 0.9.6.dev0 development (#2875)

## [0.9.5] - 2026-06-05

### Changed

- feat(extensions): add bundled bug triage workflow extension (#2871)
- fix: resolve GitHub release asset API URL for private repo preset and workflow downloads (#2855)
- chore(deps): bump github/gh-aw-actions from 0.77.0 to 0.78.1 (#2860)
- chore(deps): bump actions/checkout from 6.0.2 to 6.0.3 (#2859)
- chore(deps): bump astral-sh/setup-uv from 8.1.0 to 8.2.0 (#2858)
- chore(deps): bump github/codeql-action from 4.36.0 to 4.36.2 (#2857)
- fix(workflows): render gate show_file contents in the interactive prompt (#2810)
- feat: add support for rovodev (#2539)
- chore: release 0.9.4, begin 0.9.5.dev0 development (#2853)

## [0.9.4] - 2026-06-04

### Changed

- feat(workflows): add JSON output for workflow run resume and status (#2814)
- Update workflow-preset community catalog to v1.3.2 (#2841)
- fix: recover active skills registration for extensions (#2803)
- fix(cursor-agent): enable headless CLI dispatch end-to-end (-p --trust --approve-mcps --force + Windows .cmd shim resolution) (#2631)
- Update Superpowers Implementation Bridge extension to v1.0.2 (#2852)
- docs(agents): add PR review response guidance to AGENTS.md (#2850)
- Allow `specify workflow run` to execute YAML files without a project (#2825)
- feat(extensions): add --force flag to extension add for overwrite reinstall (#2530)
- chore: release 0.9.3, begin 0.9.4.dev0 development (#2836)

## [0.9.3] - 2026-06-03

### Changed

- fix: render script command hints with active agent separator (#2649)
- chore(tests): fix ruff lint violations in tests/ (#2827)
- fix(workflows): validate run_id in RunState.load before touching the … (#2813)
- feat(cli): implement specify self upgrade (#2475)
- feat(workflows): allow resume to accept updated workflow inputs (#2815)
- catalog: rename "superpowers-bridge" to "superspec" (v1.0.1) (#2772)
- fix(cli): force UTF-8 stdout/stderr on Windows to prevent UnicodeEncodeError (#2817)
- fix(plan): clarify quickstart validation guide scope (#2805)
- chore: release 0.9.2, begin 0.9.3.dev0 development (#2823)

## [0.9.2] - 2026-06-02

### Changed

- Update agent parity governance preset catalog entry (#2777)
- fix: resolve GitHub release asset API URL for private repo extension downloads (#2792)
- fix: remove unsupported mode: frontmatter from Copilot skills mode (fixes #2799) (#2819)
- refactor(integrations): co-locate integration commands in integrations/ domain dir (PR-5/8) (#2720)
- Update Product Forge extension to v1.6.0 (#2820)
- feat(workflows): add continue_on_error step field for non-halting failures (#2663)
- chore: add .editorconfig for consistent code formatting (#2366)
- fix(shared-infra): record skipped files in speckit.manifest.json (#2483)
- chore: release 0.9.1, begin 0.9.2.dev0 development (#2818)

## [0.9.1] - 2026-06-02

### Changed

- fix(cli): pin UTF-8 encoding on init-options and .extensionignore I/O (#2686)
- docs: list Hermes in supported integrations table (#2768)
- fix(copilot): resolve active spec template (#2765)
- fix: add missing agent-context extension entries to Cline _expected_files (#2797)
- Add spec-kit-linear extension to community catalog (#2795)
- feat: add native Cline integration (#2508)
- Update workflow-preset community catalog entry (#2756)
- chore: release 0.9.0, begin 0.9.1.dev0 development (#2794)
- Add RAG Azure Builder extension to community catalog (#2793)

## [0.9.0] - 2026-06-01

### Changed

- chore: recompile workflow lock files (#2774)
- Add Multi-Sites Spec Kit extension to community catalog (#2791)
- Update Product Spec Extension to v0.8.3 (#2790)
- Publish May 2026 Newsletter (#2787)
- fix: move URL install confirmation prompt before spinner (#2783) (#2784)
- Update Reqnroll BDD extension to v1.1.0 (#2775)
- Extract agent context updates into bundled agent-context extension (#2546)
- chore(deps): bump actions/setup-dotnet from 5.2.0 to 5.3.0 (#2755)
- chore: release 0.8.18, begin 0.8.19.dev0 development (#2766)

## [0.8.18] - 2026-05-29

### Changed

- Add support for SPECKIT_WORKFLOW_RUN_ID override (#2742)
- feat: support SPECKIT_INTEGRATION_<KEY>_EXECUTABLE env var (#2743)
- chore(deps): bump github/gh-aw-actions from 0.74.8 to 0.77.0 (#2754)
- chore(deps): bump github/codeql-action from 4.35.5 to 4.36.0 (#2753)
- fix: disable no-op issue reporting for catalog submission workflows (#2748)
- Add confirmation prompt for URL-based extension installs (#2745)
- fix: restrict community submission workflows to labeled event only (#2741)
- feat(integrations): support SPECIFY_<KEY>_EXTRA_ARGS env var for agent subprocess flags (#2596)
- chore: release 0.8.17, begin 0.8.18.dev0 development (#2737)

## [0.8.17] - 2026-05-28

### Changed

- docs: consolidate Community sections in README (#2736)
- Fix shared script command hints for integration separators (#2627)
- docs: update security-governance preset to v0.4.0 (#2703)
- feat(agy): enhance Google Antigravity CLI integration (#2689)
- Fix --dev extension agent symlinks (#2554)
- Share skills hook note post-processing (#2679)
- feat: add Hermes Agent integration (with review fixes) (#2651)
- Update Superpowers Implementation Bridge to v0.7.0 (#2732)
- chore: release 0.8.16, begin 0.8.17.dev0 development (#2729)

## [0.8.16] - 2026-05-27

### Changed

- docs: update landing page stats and branch naming convention (#2727)
- feat(workflows): expose {{ context.run_id }} template variable (#2664)
- fix: resolve __SPECKIT_COMMAND_*__ refs in preset skill rendering (#2717) (#2718)
- Add Workflow Preset to community catalog (#2725)
- fix: paths-only skips branch validation, setup-plan preserves existing plan (#2672)
- docs: fix broken pipx homepage URLs to point to pipx.pypa.io (#2670)
- Update Architecture Guard extension to v1.8.9 (#2723)
- Re-validate spec quality checklist after clarify updates spec (#2715)
- chore: release 0.8.15, begin 0.8.16.dev0 development (#2722)

## [0.8.15] - 2026-05-27

### Changed

- Update Fiction Book Writing preset to v1.8.1 (#2714)
- chore: update memorylint and superb to 1.4.0 (#2690)
- fix: promote post-execution hook dispatch to H2 with directive language (#2713)
- Add Token Budget extension to community catalog (#2712)
- fix: create skills directory on demand during extension/preset install (#2711)
- fix: PS 5.1 compat — replace non-ASCII chars in shipped PowerShell scripts (#2709)
- docs: update security-governance preset to v0.3.0 (#2676)
- Update README.md (#2675)
- chore: release 0.8.14, begin 0.8.15.dev0 development (#2706)

## [0.8.14] - 2026-05-26

### Changed

- Add util for windows sub-process (#2598)
- refactor: create commands/ package and move init handler (PR-4/8) (#2615)
- Add Product Spec Extension to community catalog (#2705)
- fix init-options speckit version refresh (#2647)
- chore(deps): bump github/gh-aw-actions from 0.74.8 to 0.74.9 (#2658)
- docs: add branch naming convention to AGENTS.md and CONTRIBUTING.md (#2678)
- chore(deps): bump actions/stale from 10.2.0 to 10.3.0 (#2657)
- chore(deps): bump github/codeql-action from 4.35.4 to 4.35.5 (#2656)
- chore: release 0.8.13, begin 0.8.14.dev0 development (#2669)

## [0.8.13] - 2026-05-21

### Changed

- fix: while/do-while loop condition reads stale iteration-0 step output (#2662)
- docs: fix directory hierarchy in README examples (#2639)
- fix(catalogs): reject boolean priority in extension and preset catalog readers (#2589)
- Update Agent Governance extension to v1.2.0 (#2659)
- Add agentic workflows for community catalog submissions (#2655)
- feat: add self-check tip to check output (#2574)
- fix(cli): clarify exception diagnostics (#2602)
- ci: add diff whitespace check (#2572)
- chore: release 0.8.12, begin 0.8.13.dev0 development (#2648)

## [0.8.12] - 2026-05-20

### Changed

- fix(codex): inject dot-to-hyphen hook command note in Codex skills (#2503)
- Update Squad Bridge extension to v1.3.0 (#2645)
- Update Superpowers Implementation Bridge extension to v0.5.0 (#2644)
- Add Team Assign extension to community catalog (#2642)
- refactor: migrate extension catalog stack parsing to shared base (#2576)
- Update Architecture Workflow extension to v1.1.0 (#2588)
-  fix(workflow): support integration: auto to follow project's initialized AI (#2421)
- Add Superpowers Implementation Bridge extension to community catalog (#2586)
- Add Interactive HTML Preview extension to community catalog (#2585)
- chore: release 0.8.11, begin 0.8.12.dev0 development (#2584)
- Update Agent Governance extension to v1.1.0 (#2583)

## [0.8.11] - 2026-05-15

### Changed

- refactor: extract _version.py from __init__.py (PR-3/8) (#2550)
- Add Time Machine extension to community catalog (#2580)
- fix(powershell): ensure UTF-8 templates are written without BOM (#2280)
- docs: document high-assurance spec workflow (#2518)
- docs: fix script name in directory tree examples (#2555)
- Fix preset skill description precedence (#2538)
- fix(integration): clarify multi-install guidance (#2549)
- feat: add version feature reporting (#2548)
- Add Architecture Workflow extension to community catalog (#2565)
- chore: release 0.8.10, begin 0.8.11.dev0 development (#2562)

## [0.8.10] - 2026-05-14

### Changed

- docs: streamline install section and add community overview (#2561)
- Move community extensions table from README to docs site (#2560)
- Add Agent Governance extension to community catalog (#2559)
- Add Reqnroll BDD extension to community catalog (#2545)
- fix(cli): harden extension registration and discovery workflows (#2499)
- refactor: extract _assets.py and _utils.py from __init__.py (PR-2/8) (#2543)
- fix(opencode): use commands/ directory (plural) to match OpenCode docs (#2453)
- refactor: extract _console.py from __init__.py (PR-1/8) (#2474)
- Fix constitution reference in README (#2491)
- chore: release 0.8.9, begin 0.8.10.dev0 development (#2532)

## [0.8.9] - 2026-05-12

### Changed

- docs: revamp landing page with four-pillar card layout (#2531)
- feat(extensions): update governance ecosystem extensions to latest versions (#2514)
- Add changelog extension (#2177)
- Add install directory to docfx.json file references (#2522)
- feat(catalog): add BrownKit (brownkit) community extension (#2510) (#2520)
- fix(kiro-cli): replace literal $ARGUMENTS with prose fallback (#2482)
- Preset: Add game-narrative-writing  preset to community catalog (#2454)
- docs: clarify CLI upgrade discovery (#2519)
- fix: make template metadata line breaks markdownlint-safe (#2505)
- refactor(catalogs): extract integration catalog config loading (#2497)
- test(presets): silence expected UserWarnings in self-test composition… (#2373)
- chore: release 0.8.8, begin 0.8.9.dev0 development (#2516)

## [0.8.8] - 2026-05-11

### Changed

- chore(deps): bump actions/checkout from 4.3.1 to 6.0.2 (#2486)
- feat(catalog): add Spec Kit Schedule (schedule) community extension (#2473)
- fix(integration): refresh shared infra on `integration switch` (#2375)
- Add MDE preset to community catalog (#2513)
- Add MDE extension to community catalog (#2512)
- chore: update community catalog with latest extension versions (#2490)
- chore(deps): bump actions/setup-dotnet from 4.3.1 to 5.2.0 (#2489)
- chore(deps): bump actions/github-script from 7 to 9 (#2488)
- chore(deps): bump DavidAnson/markdownlint-cli2-action (#2487)
- chore(deps): bump github/codeql-action from 4.35.3 to 4.35.4 (#2485)
- feat(catalog): add API Evolve (api-evolve) community extension (#2479)
- feat: Config-driven opt-in authentication registry with multi-platform support (#2393)
- chore: release 0.8.7, begin 0.8.8.dev0 development (#2480)

## [0.8.7] - 2026-05-07

### Changed

- feat: add agent-orchestrator to community extension catalog (#2236)
- chore: update extension versions in community catalog (#2468)
- fix(goose): Declare args parameter in generated recipes (#2402)
- feat: Add lingma support (#2348)
- docs: Add uv installation guide and inline callouts (#2465)
- Add fx-to-dotnet to community extension catalog (#2471)
- fix: default non-interactive init to copilot integration (#2414)
- fix(forge): use hyphen notation for command refs in Forge integration (#2462)
- feat(catalog): add Cost Tracker (cost) community extension (#2448)
- chore: release 0.8.6, begin 0.8.7.dev0 development (#2463)

## [0.8.6] - 2026-05-06

### Changed

- Load constitution context in `/speckit.implement` to enforce governance during implementation (#2460)
- feat: improve catalog submission templates and CODEOWNERS (#2401)
- fix: validate URL scheme in build_github_request (#2449)
- Add Architecture Guard to community catalog (#2430)
- Add multi-model-review extension to community catalog (#2446)
- Update Ralph Loop to v1.0.2 (#2435)
- Pin GitHub Actions by SHA (#2441)
- fix(workflows): require project for catalog list (#2436)
- Add agent-parity-governance to community catalog (#2382)
- chore: release 0.8.5, begin 0.8.6.dev0 development (#2447)

## [0.8.5] - 2026-05-04

### Changed

- feat(presets): add Spec2Cloud preset for Azure deployment workflow (#2413)
- update security-review and memory-md extensions to latest versions (#2445)
- fix: honor template overrides for tasks-template (#2278) (#2292)
- Add token-analyzer to community catalog (#2433)
- docs: add April 2026 newsletter (#2434)
- feat: emit init-time notice for git extension default change (#2165) (#2432)
- Update DyanGalih(Memory Hub and Security Review) community extensions (#2429)
- Support controlled multi-install for safe AI agent integrations (#2389)
- chore(integrations): clean up docs and project guard (#2428)
- chore: release 0.8.4, begin 0.8.5.dev0 development (#2431)

## [0.8.4] - 2026-05-01

### Changed

- fix(specify): correct self-referencing step number in validation flow (#2152)
- chore(deps): bump DavidAnson/markdownlint-cli2-action (#2425)
- Add security-governance to community catalog (#2386)
- Add cross-platform-governance to community catalog (#2384)
- Add architecture-governance to community catalog (#2383)
- Add a11y-governance to community catalog (#2381)
- feat(extensions): add Spec2Cloud extension for Azure deployment workflow (#2412)
- fix: migrate extension commands on integration switch (#2404)
- feat: add Squad Bridge extension to community catalog (#2417)
- chore: release 0.8.3, begin 0.8.4.dev0 development (#2418)

## [0.8.3] - 2026-04-29

### Changed

- Add Work IQ extension to community catalog (#2415)
- feat(integrations): add Devin for Terminal skills-based integration (#2364)
- fix: include --from git+... in upgrade hint to avoid PyPI squat package (#2411)
- fix: dispatch opencode commands via run (#2410)
- feat: add catalog discovery CLI commands (#2360)
- update security review extension catalog to v1.3.0 (#2374)
- chore(catalog): bump v-model extension to v0.6.0 (#2399)
- feat: add threatmodel extension to community catalog (#2369)
- Add isaqb-architecture-governance to community catalog (#2385)
- chore: release 0.8.2, begin 0.8.3.dev0 development (#2397)

## [0.8.2] - 2026-04-28

### Changed

- Add MarkItDown Document Converter extension to community catalog (#2390)
- feat: Speckit preset fiction book v1.7 - Support for RAG (Chroma DB) offline semantic search (#2367)
- fix(extensions): use explicit UTF-8 encoding when reading manifest YAML (#2370)
- catalog: add m365 community extension
- docs: replace deprecated --ai flag with --integration in all documentation (#2359)
- feat(extensions,presets): authenticate GitHub-hosted catalog and download requests with GITHUB_TOKEN/GH_TOKEN (#2331)
- Update extensify to v1.1.0 in community catalog (#2337)
- feat(init): deprecate --no-git flag, gate deprecations at v0.10.0 (#2357)
- Add Spec Orchestrator extension to community catalog (#2350)
- chore: release 0.8.1, begin 0.8.2.dev0 development (#2356)

## [0.8.1] - 2026-04-24

### Changed

- fix(plan): use .specify/feature.json to allow /speckit.plan on custom git branches (#2305) (#2349)
- feat(vibe): migrate to SkillsIntegration from the old prompts-based MarkdownIntegration (#2336)
- docs: move community presets table to docs site, add missing entries (#2341)
- docs(presets): add lean preset README and enrich catalog metadata (#2340)
- fix: resolve command references per integration type (dot vs hyphen) (#2354)
- Update product-forge to v1.5.1 in community catalog (#2352)
- chore(deps): bump astral-sh/setup-uv from 8.0.0 to 8.1.0 (#2345)
- fix: replace xargs trim with sed to handle quotes in descriptions (#2351)
- feat: register jira preset in community catalog (#2224)
- feat: Preset screenwriting (#2332)
- chore: release 0.8.0, begin 0.8.1.dev0 development (#2333)

## [0.8.0] - 2026-04-23

### Changed

- feat(presets): Composition strategies (prepend, append, wrap) for templates, commands, and scripts (#2133)
- feat(copilot): support `--integration-options="--skills"` for skills-based scaffolding (#2324)
- docs(install): add pipx as alternative installation method (#2288)
- Add Memory MD community extension (#2327)
- Update version-guard to v1.2.0 (#2321)
- fix: `--force` now overwrites shared infra files during init and upgrade (#2320)
- chore: release 0.7.5, begin 0.7.6.dev0 development (#2322)

## [0.7.5] - 2026-04-22

### Changed

- fix: resolve skill placeholders for all SKILL.md agents, not just codex/kimi (#2313)
- feat(cli): add specify self check and self upgrade stub (#2316)
- Update version-guard to v1.1.0 (#2318)
- docs: move community presets from README to docs/community (#2314)
- catalog: add wireframe extension (v0.1.1) (#2262)
- Move community walkthroughs from README to docs/community (#2312)
- docs(readme): list red-team in community-extensions table (#2311)
- feat(catalog): add red-team extension to community catalog (#2306)
- Add superpowers-bridge community extension (#2309)
- feat: implement preset wrap strategy (#2189)
- fix(agents): block directory traversal in command write paths (#2229) (#2296)
- chore: release 0.7.4, begin 0.7.5.dev0 development (#2299)

## [0.7.4] - 2026-04-21

### Changed

- fix(copilot): use --yolo to grant all permissions in non-interactive mode (#2298)
- feat: add CITATION.cff and .zenodo.json for academic citation support (#2291)
- Add spec-validate to community catalog (#2274)
- feat: register Ripple in community catalog (#2272)
- Add version-guard to community catalog (#2286)
- Add spec-reference-loader to community catalog (#2285)
- Add memory-loader to community catalog (#2284)
- fix(integrations): strip UTF-8 BOM when reading agent context files (#2283)
- Preset fiction book writing1.6 (#2270)
- fix(integrations): migrate Antigravity (agy) layout to .agents/ and deprecate --skills (#2276)
- chore: release 0.7.3, begin 0.7.4.dev0 development (#2263)

## [0.7.3] - 2026-04-17

### Changed

- fix: replace shell-based context updates with marker-based upsert (#2259)
- Add Community Friends page to docs site (#2261)
- Add Spec Scope extension to community catalog (#2172)
- docs: add Community-maintained plugin for Claude Code and GitHub Copilot CLI that installs Spec Kit skills via the plugin marketplace to README (#2250)
- fix: suppress CRLF warnings in auto-commit.ps1 (#2258)
- feat: register Blueprint in community catalog (#2252)
- preset: Update preset-fiction-book-writing to community catalog -> v1.5.0 (#2256)
- chore(deps): bump actions/upload-pages-artifact from 3 to 5 (#2251)
- fix: add reference/*.md to docfx content glob (#2248)
- chore: release 0.7.2, begin 0.7.3.dev0 development (#2247)

## [0.7.2] - 2026-04-16

### Changed

- docs: add core commands reference and simplify README CLI section (#2245)
- docs: add workflows reference, reorganize into docs/reference/, and add --version flag (#2244)
- docs: add presets reference page and rename pack_id to preset_id (#2243)
- docs: add extensions reference page and integrations FAQ (#2242)
- docs: consolidate integration documentation into docs/integrations.md (#2241)
- feat: update memorylint and superpowers-bridge versions to 1.3.0 with new download URLs (#2240)
- feat: Integration catalog — discovery, versioning, and community distribution (#2130)
- Add Catalog CI extension to community catalog (#2239)
- Added issues extension (#2194)
- chore: release 0.7.1, begin 0.7.2.dev0 development (#2235)

## [0.7.1] - 2026-04-15

### Changed

- ci: add windows-latest to test matrix (#2233)
- docs: remove deprecated --skip-tls references from local-development guide (#2231)
- fix: allow Claude to chain skills for hook execution (#2227)
- docs: merge TESTING.md into CONTRIBUTING.md, remove TESTING.md (#2228)
- Add agent-assign extension to community catalog (#2030)
- fix: unofficial PyPI warning (#1982) and legacy extension command name auto-correction (#2017) (#2027)
- feat: register architect-preview in community catalog (#2214)
- chore: deprecate --ai flag in favor of --integration on specify init (#2218)
- chore: release 0.7.0, begin 0.7.1.dev0 development (#2217)

## [0.7.0] - 2026-04-14

### Changed

- Add workflow engine with catalog system (#2158)
- docs(catalog): add claude-ask-questions to community preset catalog (#2191)
- Add SFSpeckit — Salesforce SDD Extension (#2208)
- feat(scripts): optional single-segment branch prefix for gitflow (#2202)
- chore: release 0.6.2, begin 0.6.3.dev0 development (#2205)
- Add Worktrees extension to community catalog (#2207)
- feat: Update catalog.community.json for preset-fiction-book-writing (#2199)

## [0.6.2] - 2026-04-13

### Changed

- feat: Register "What-if Analysis" community extension (#2182)
- feat: add GitHub Issues Integration to community catalog (#2188)
- feat(agents): add Goose AI agent support (#2015)
- Update ralph extension to v1.0.1 in community catalog (#2192)
- fix: skip docs deployment workflow on forks (#2171)
- chore: release 0.6.1, begin 0.6.2.dev0 development (#2162)

## [0.6.1] - 2026-04-10

### Changed

- feat: add bundled lean preset with minimal workflow commands (#2161)
- Add Brownfield Bootstrap extension to community catalog (#2145)
- Add CI Guard extension to community catalog (#2157)
- Add SpecTest extension to community catalog (#2159)
- fix: bundled extensions should not have download URLs (#2155)
- Add PR Bridge extension to community catalog (#2148)
- feat(cursor-agent): migrate from .cursor/commands to .cursor/skills (#2156)
- Add TinySpec extension to community catalog (#2147)
- chore: bump spec-kit-verify to 1.0.3 and spec-kit-review to 1.0.1 (#2146)
- Add Status Report extension to community catalog (#2123)
- chore: release 0.6.0, begin 0.6.1.dev0 development (#2144)

## [0.6.0] - 2026-04-09

### Changed

- Add Bugfix Workflow community extension to catalog and README (#2135)
- Add Worktree Isolation extension to community catalog (#2143)
- Add multi-repo-branching preset to community catalog (#2139)
- Readme clarity (#2013)
- Rewrite AGENTS.md for integration architecture (#2119)
- docs: add SpecKit Companion to Community Friends section (#2140)
- feat: add memorylint extension to community catalog (#2138)
- chore: release 0.5.1, begin 0.5.2.dev0 development (#2137)

## [0.5.1] - 2026-04-08

### Changed

- fix: pin typer>=0.24.0 and click>=8.2.1 to fix import crash (#2136)
- feat: update fleet extension to v1.1.0 (#2029)
- fix(forge): use hyphen notation in frontmatter name field (#2075)
- fix(bash): sed replacement escaping, BSD portability, dead cleanup in update-agent-context.sh (#2090)
- Add Spec Diagram community extension to catalog and README (#2129)
- feat: Git extension stage 2 — GIT_BRANCH_NAME override, --force for existing dirs, auto-install tests (#1940) (#2117)
- fix(git): surface checkout errors for existing branches (#2122)
- Add Branch Convention community extension to catalog and README (#2128)
- docs: lighten March 2026 newsletter for readability (#2127)
- fix: restore alias compatibility for community extensions (#2110) (#2125)
- Added March 2026 newsletter (#2124)
- Add Spec Refine community extension to catalog and README (#2118)
- Add explicit-task-dependencies community preset to catalog and README (#2091)
- Add toc-navigation community preset to catalog and README (#2080)
- fix: prevent ambiguous TOML closing quotes when body ends with `"` (#2113) (#2115)
- fix speckit issue for trae (#2112)
- feat: Git extension stage 1 — bundled `extensions/git` with hooks on all core commands (#1941)
- Upgraded confluence extension to v.1.1.1 (#2109)
- Update V-Model Extension Pack to v0.5.0 (#2108)
- Add canon extension and canon-core preset. (#2022)
- [stage2] fix: serialize multiline descriptions in legacy TOML renderer (#2097)
- [stage1] fix: strip YAML frontmatter from TOML integration prompts (#2096)
- Add Confluence extension (#2028)
- fix: accept 4+ digit spec numbers in tests and docs (#2094)
- fix(scripts): improve git branch creation error handling (#2089)
- Add optimize extension to community catalog (#2088)
- feat: add "VS Code Ask Questions" preset (#2086)
- Add security-review v1.1.1 to community extensions catalog (#2073)
- Add `specify integration` subcommand for post-init integration management (#2083)
- Remove template version info from CLI, fix Claude user-invocable, cleanup dead code (#2081)
- fix: add user-invocable: true to skill frontmatter (#2077)
- fix: add actions:write permission to stale workflow (#2079)
- feat: add argument-hint frontmatter to Claude Code commands (#1951) (#2059)
- Update conduct extension to v1.0.1 (#2078)
- chore(deps): bump astral-sh/setup-uv from 7.6.0 to 8.0.0 (#2072)
- chore(deps): bump actions/configure-pages from 5 to 6 (#2071)
- feat: add spec-kit-fixit extension to community catalog (#2024)
- chore: release 0.5.0, begin 0.5.1.dev0 development (#2070)
- feat: add Forgecode agent support (#2034)

## [0.5.0] - 2026-04-02

### Changed

- Introduces DEVELOPMENT.md (#2069)
- Update cc-sdd reference to cc-spex in Community Friends (#2007)
- chore: release 0.4.5, begin 0.4.6.dev0 development (#2064)

## [0.4.5] - 2026-04-02

### Changed

- Stage 6: Complete migration — remove legacy scaffold path (#1924) (#2063)
- Install Claude Code as native skills and align preset/integration flows (#2051)
- Add repoindex 0402 (#2062)
- Stage 5: Skills, Generic & Option-Driven Integrations (#1924) (#2052)
- feat(scripts): add --dry-run flag to create-new-feature (#1998)
- fix: support feature branch numbers with 4+ digits (#2040)
- Add community content disclaimers (#2058)
- docs: add community extensions website link to README and extensions docs (#2014)
- docs: remove dead Cognitive Squad and Understanding extension links and from extensions/catalog.community.json (#2057)
- Add fix-findings extension to community catalog (#2039)
- Stage 4: TOML integrations — gemini and tabnine migrated to plugin architecture (#2050)
- feat: add 5 lifecycle extensions to community catalog (#2049)
- Stage 3: Standard markdown integrations — 19 agents migrated to plugin architecture (#2038)
- chore: release 0.4.4, begin 0.4.5.dev0 development (#2048)

## [0.4.4] - 2026-04-01

### Changed

- Stage 2: Copilot integration — proof of concept with shared template primitives (#2035)
- docs: sync AGENTS.md with AGENT_CONFIG for missing agents (#2025)
- docs: ensure manual tests use local specify (#2020)
- Stage 1: Integration foundation — base classes, manifest system, and registry (#1925)
- fix: harden GitHub Actions workflows (#2021)
- chore: use PEP 440 .dev0 versions on main after releases (#2032)
- feat: add superpowers bridge extension to community catalog (#2023)
- feat: add product-forge extension to community catalog (#2012)
- feat(scripts): add --allow-existing-branch flag to create-new-feature (#1999)
- fix(scripts): add correct path for copilot-instructions.md (#1997)
- Update README.md (#1995)
- fix: prevent extension command shadowing (#1994)
- Fix Claude Code CLI detection for npm-local installs (#1978)
- fix(scripts): honor PowerShell agent and script filters (#1969)
- feat: add MAQA extension suite (7 extensions) to community catalog (#1981)
- feat: add spec-kit-onboard extension to community catalog (#1991)
- Add plan-review-gate to community catalog (#1993)
- chore(deps): bump actions/deploy-pages from 4 to 5 (#1990)
- chore(deps): bump DavidAnson/markdownlint-cli2-action from 19 to 23 (#1989)
- chore: bump version to 0.4.3 (#1986)

## [0.4.3] - 2026-03-26

### Changed

- Unify Kimi/Codex skill naming and migrate legacy dotted Kimi dirs (#1971)
- fix(ps1): replace null-conditional operator for PowerShell 5.1 compatibility (#1975)
- chore: bump version to 0.4.2 (#1973)

## [0.4.2] - 2026-03-25

### Changed

- feat: Auto-register ai-skills for extensions whenever applicable (#1840)
- docs: add manual testing guide for slash command validation (#1955)
- Add AIDE, Extensify, and Presetify to community extensions (#1961)
- docs: add community presets section to main README (#1960)
- docs: move community extensions table to main README for discoverability (#1959)
- docs(readme): consolidate Community Friends sections and fix ToC anchors (#1958)
- fix(commands): rename NFR references to success criteria in analyze and clarify (#1935)
- Add Community Friends section to README (#1956)
- docs: add Community Friends section with Spec Kit Assistant VS Code extension (#1944)

## [0.4.1] - 2026-03-24

### Changed

- Add checkpoint extension (#1947)
- fix(scripts): prioritize .specify over git for repo root detection (#1933)
- docs: add AIDE extension demo to community projects (#1943)
- fix(templates): add missing Assumptions section to spec template (#1939)

## [0.4.0] - 2026-03-23

### Changed

- fix(cli): add allow_unicode=True and encoding="utf-8" to YAML I/O (#1936)
- fix(codex): native skills fallback refresh + legacy prompt suppression (#1930)
- feat(cli): embed core pack in wheel for offline/air-gapped deployment (#1803)
- ci: increase stale workflow operations-per-run to 250 (#1922)
- docs: update publishing guide with Category and Effect columns (#1913)
- fix: Align native skills frontmatter with install_ai_skills (#1920)
- feat: add timestamp-based branch naming option for `specify init` (#1911)
- docs: add Extension Comparison Guide for community extensions (#1897)
- docs: update SUPPORT.md, fix issue templates, add preset submission template (#1910)
- Add support for Junie (#1831)
- feat: migrate Codex/agy init to native skills workflow (#1906)

## [0.3.2] - 2026-03-19

### Changed

- Add conduct extension to community catalog (#1908)
- feat(extensions): add verify-tasks extension to community catalog (#1871)
- feat(presets): add enable/disable toggle and update semantics (#1891)
- feat: add iFlow CLI support (#1875)
- feat(commands): wire before/after hook events into specify and plan templates (#1886)
- docs(catalog): add speckit-utils to community catalog (#1896)
- docs: Add Extensions & Presets section to README (#1898)
- chore: update DocGuard extension to v0.9.11 (#1899)
- Update cognitive-squad catalog entry — Triadic Model, full lifecycle (#1884)
- feat: register spec-kit-iterate extension (#1887)
- fix(scripts): add explicit positional binding to PowerShell create-new-feature params (#1885)
- fix(scripts): encode residual JSON control chars as \uXXXX instead of stripping (#1872)
- chore: update DocGuard extension to v0.9.10 (#1890)
- Feature/spec kit add pi coding agent pullrequest (#1853)
- feat: register spec-kit-learn extension (#1883)

## [0.3.1] - 2026-03-17

### Changed

- docs: add greenfield Spring Boot pirate-speak preset demo to README (#1878)
- fix(ai-skills): exclude non-speckit copilot agent markdown from skills (#1867)
- feat: add Trae IDE support as a new agent (#1817)
- feat(cli): polite deep merge for settings.json and support JSONC (#1874)
- feat(extensions,presets): add priority-based resolution ordering (#1855)
- fix(scripts): suppress stdout from git fetch in create-new-feature.sh (#1876)
- fix(scripts): harden bash scripts — escape, compat, and error handling (#1869)
- Add cognitive-squad to community extension catalog (#1870)
- docs: add Go / React brownfield walkthrough to community walkthroughs (#1868)
- chore: update DocGuard extension to v0.9.8 (#1859)
- Feature: add specify status command (#1837)
- fix(extensions): show extension ID in list output (#1843)
- feat(extensions): add Archive and Reconcile extensions to community catalog (#1844)
- feat: Add DocGuard CDD enforcement extension to community catalog (#1838)

## [0.3.0] - 2026-03-13

### Changed

- feat(presets): Pluggable preset system with catalog, resolver, and skills propagation (#1787)
- fix: match 'Last updated' timestamp with or without bold markers (#1836)
- Add specify doctor command for project health diagnostics (#1828)
- fix: harden bash scripts against shell injection and improve robustness (#1809)
- fix: clean up command templates (specify, analyze) (#1810)
- fix: migrate Qwen Code CLI from TOML to Markdown format (#1589) (#1730)
- fix(cli): deprecate explicit command support for agy (#1798) (#1808)
- Add /selftest.extension core extension to test other extensions (#1758)
- feat(extensions): Quality of life improvements for RFC-aligned catalog integration (#1776)
- Add Java brownfield walkthrough to community walkthroughs (#1820)

## [0.2.1] - 2026-03-11

### Changed

- Added February 2026 newsletter (#1812)
- feat: add Kimi Code CLI agent support (#1790)
- docs: fix broken links in quickstart guide (#1759) (#1797)
- docs: add catalog cli help documentation (#1793) (#1794)
- fix: use quiet checkout to avoid exception on git checkout (#1792)
- feat(extensions): support .extensionignore to exclude files during install (#1781)
- feat: add Codex support for extension command registration (#1767)

## [0.2.0] - 2026-03-09

### Changed

- fix: sync agent list comments with actual supported agents (#1785)
- feat(extensions): support multiple active catalogs simultaneously (#1720)
- Pavel/add tabnine cli support (#1503)
- Add Understanding extension to community catalog (#1778)
- Add ralph extension to community catalog (#1780)
- Update README with project initialization instructions (#1772)
- feat: add review extension to community catalog (#1775)
- Add fleet extension to community catalog (#1771)
- Integration of Mistral vibe support into speckit (#1725)
- fix: Remove duplicate options in specify.md (#1765)
- fix: use global branch numbering instead of per-short-name detection (#1757)
- Add Community Walkthroughs section to README (#1766)
- feat(extensions): add Jira Integration to community catalog (#1764)
- Add Azure DevOps Integration extension to community catalog (#1734)
- Fix docs: update Antigravity link and add initialization example (#1748)
- fix: wire after_tasks and after_implement hook events into command templates (#1702)
- make c ignores consistent with c++ (#1747)

## [0.1.13] - 2026-03-03

### Changed

- feat: add kiro-cli and AGENT_CONFIG consistency coverage (#1690)
- feat: add verify extension to community catalog (#1726)
- Add Retrospective Extension to community catalog README table (#1741)
- fix(scripts): add empty description validation and branch checkout error handling (#1559)
- fix: correct Copilot extension command registration (#1724)
- fix(implement): remove Makefile from C ignore patterns (#1558)
- Add sync extension to community catalog (#1728)
- fix(checklist): clarify file handling behavior for append vs create (#1556)
- fix(clarify): correct conflicting question limit from 10 to 5 (#1557)

## [0.1.12] - 2026-03-02

### Changed

- fix: use RELEASE_PAT so tag push triggers release workflow (#1736)

## [0.1.11] - 2026-03-02

### Changed

- fix: release-trigger uses release branch + PR instead of direct push to main (#1733)
- fix: Split release process to sync pyproject.toml version with git tags (#1732)

## [0.1.10] - 2026-02-27

### Changed

- fix: prepend YAML frontmatter to Cursor .mdc files (#1699)

## [0.1.9] - 2026-02-28

### Changed

- chore(deps): bump astral-sh/setup-uv from 6 to 7 (#1709)

## [0.1.8] - 2026-02-28

### Changed

- chore(deps): bump actions/setup-python from 5 to 6 (#1710)

## [0.1.7] - 2026-02-27

### Changed

- chore: Update outdated GitHub Actions versions (#1706)
- docs: Document dual-catalog system for extensions (#1689)
- Fix version command in documentation (#1685)
- Add Cleanup Extension to README (#1678)
- Add retrospective extension to community catalog (#1681)

## [0.1.6] - 2026-02-23

### Changed

- Add Cleanup Extension to catalog (#1617)
- Fix parameter ordering issues in CLI (#1669)
- Update V-Model Extension Pack to v0.4.0 (#1665)
- docs: Fix doc missing step (#1496)
- Update V-Model Extension Pack to v0.3.0 (#1661)

## [0.1.5] - 2026-02-21

### Changed

- Fix #1658: Add commands_subdir field to support non-standard agent directory structures (#1660)
- feat: add GitHub issue templates (#1655)
- Update V-Model Extension Pack to v0.2.0 in community catalog (#1656)
- Add V-Model Extension Pack to catalog (#1640)
- refactor: remove OpenAPI/GraphQL bias from templates (#1652)

## [0.1.4] - 2026-02-20

### Changed

- fix: rename Qoder AGENT_CONFIG key from 'qoder' to 'qodercli' to match actual CLI executable (#1651)

## [0.1.3] - 2026-02-20

### Changed

- Add generic agent support with customizable command directories (#1639)

## [0.1.2] - 2026-02-20

### Changed

- fix: pin click>=8.1 to prevent Python 3.14/Homebrew env isolation crash (#1648)

## [0.0.102] - 2026-02-20

### Changed

- fix: include 'src/**' path in release workflow triggers (#1646)

## [0.0.101] - 2026-02-19

### Changed

- chore(deps): bump github/codeql-action from 3 to 4 (#1635)

## [0.0.100] - 2026-02-19

### Changed

- Add pytest and Python linting (ruff) to CI (#1637)
- feat: add pull request template for better contribution guidelines (#1634)

## [0.0.99] - 2026-02-19

### Changed

- Feat/ai skills (#1632)

## [0.0.98] - 2026-02-19

### Changed

- chore(deps): bump actions/stale from 9 to 10 (#1623)
- feat: add dependabot configuration for pip and GitHub Actions updates (#1622)

## [0.0.97] - 2026-02-18

### Changed

- Remove Maintainers section from README.md (#1618)

## [0.0.96] - 2026-02-17

### Changed

- fix: typo in plan-template.md (#1446)

## [0.0.95] - 2026-02-12

### Changed

- Feat: add a new agent: Google Anti Gravity (#1220)

## [0.0.94] - 2026-02-11

### Changed

- Add stale workflow for 180-day inactive issues and PRs (#1594)

## [0.0.93] - 2026-02-10

### Changed

- Add modular extension system (#1551)

## [0.0.92] - 2026-02-10

### Changed

- Fixes #1586 - .specify.specify path error (#1588)

## [0.0.91] - 2026-02-09

### Changed

- fix: preserve constitution.md during reinitialization (#1541) (#1553)
- fix: resolve markdownlint errors across documentation (#1571)

## [0.0.90] - 2025-12-04

### Changed

- Update Markdown formatting
- Update Markdown formatting
- docs: Add existing project initialization to getting started

## [0.0.89] - 2025-12-02

### Changed

- Update scripts/bash/create-new-feature.sh
- fix(scripts): prevent octal interpretation in feature number parsing
- fix: remove unused short_name parameter from branch numbering functions
- Update scripts/powershell/create-new-feature.ps1
- Update scripts/bash/create-new-feature.sh
- fix: use global maximum for branch numbering to prevent collisions

## [0.0.88] - 2025-12-01

### Changed

- fix the incorrect task-template file path

## [0.0.87] - 2025-12-01

### Changed

- Limit width and height to 200px to match the small logo
- docs: Switch readme logo to logo_large.webp
- fix:merge
- fix
- fix
- feat:qoder agent
- docs: Enhance quickstart guide with admonitions and examples
- docs: add constitution step to quickstart guide (fixes #906)
- Update supported AI agents in README.md
- cancel:test
- test
- fix:literal bug
- fix:test
- test
- fix:qoder url
- fix:download owner
- test
- feat:support Qoder CLI

## [0.0.86] - 2025-11-26

### Changed

- feat: add bob to new update-agent-context.ps1 + consistency in comments
- feat: add support for IBM Bob IDE

## [0.0.85] - 2025-11-14

### Changed

- Unset CDPATH while getting SCRIPT_DIR

## [0.0.84] - 2025-11-14

### Changed

- docs: fix broken link and improve agent reference
- docs: reorganize upgrade documentation structure
- docs: remove related documentation section from upgrading guide
- fix: remove broken link to existing project guide
- docs: Add comprehensive upgrading guide for Spec Kit
- Refactor ESLint configuration checks in implement.md to address deprecation

## [0.0.83] - 2025-11-14

### Changed

- feat: Add OVHcloud SHAI AI Agent

## [0.0.82] - 2025-11-14

### Changed

- fix: incorrect logic to create release packages with subset AGENTS or SCRIPTS

## [0.0.81] - 2025-11-14

### Changed

- Fix tasktoissues.md to use the 'github/github-mcp-server/issue_write' tool

## [0.0.80] - 2025-11-14

### Changed

- Refactor feature script logic and update agent context scripts
- Update templates/commands/taskstoissues.md
- Update CHANGELOG.md
- Update agent configuration
- Update scripts/powershell/create-new-feature.ps1
- Update src/specify_cli/__init__.py
- Create create-release-packages.ps1
- Script changes
- Update taskstoissues.md
- Create taskstoissues.md
- Update src/specify_cli/__init__.py
- Update CONTRIBUTING.md
- Potential fix for code scanning alert no. 3: Workflow does not contain permissions
- Update src/specify_cli/__init__.py
- Update CHANGELOG.md
- Fixes #970
- Fixes #975
- Support for version command
- Exclude generated releases
- Lint fixes
- Prompt updates
- Hand offs with prompts
- Chatmodes are back in vogue
- Let's switch to proper prompts
- Update prompts
- Update with prompt
- Testing hand-offs
- Use VS Code handoffs

## [0.0.79] - 2025-10-23

### Changed

- docs: restore important note about JSON output in specify command
- fix: improve branch number detection to check all sources
- feat: check remote branches to prevent duplicate branch numbers

## [0.0.78] - 2025-10-21

### Changed

- Update CONTRIBUTING.md
- docs: add steps for testing template and command changes locally
- update specify to make "short-name" argu for create-new-feature.sh in the right position

## [0.0.77] - 2025-10-21

### Changed

- fix: include the latest changelog in the `GitHub Release`'s  body

## [0.0.76] - 2025-10-21

### Changed

- Fix update-agent-context.sh to handle files without Active Technologies/Recent Changes sections

## [0.0.75] - 2025-10-21

### Changed

- Fixed indentation.
- Added correct `install_url` for Amp agent CLI script.
- Added support for Amp code agent.

## [0.0.74] - 2025-10-21

### Changed

- feat(ci): add markdownlint-cli2 for consistent markdown formatting

## [0.0.73] - 2025-10-21

### Changed

- revert vscode auto remove extra space
- fix: correct command references in implement.md
- fix regarding copilot suggestion
- fix: correct command references in speckit.analyze.md
- Support more lang/Devops of Common Patterns by Technology
- chore: replace `bun` by `node/npm` in the `devcontainer` (as many CLI-based agents actually require a `node` runtime)
- chore: add Claude Code extension to devcontainer configuration
- chore: add installation of `codebuddy` CLI in the `devcontainer`
- chore: fix path to powershell script in vscode settings
- fix: correct `run_command` exit behavior and improve installation instructions (for `Amazon Q`) in `post-create.sh` + fix typos in `CONTRIBUTING.md`
- chore: add `specify`'s github copilot chat settings to `devcontainer`
- chore: add `devcontainer` support  to ease developer workstation setup

## [0.0.72] - 2025-10-18

### Changed

- fix: correct argument parsing in create-new-feature.sh script

## [0.0.71] - 2025-10-18

### Changed

- fix: Skip CLI checks for IDE-based agents in check command
- Change loop condition to include last argument

## [0.0.70] - 2025-10-18

### Changed

- fix: broken media files
- Update README.md
- The function parameters lack type hints. Consider adding type annotations for better code clarity and IDE support.
- - **Smart JSON Merging for VS Code Settings**: `.vscode/settings.json` is now intelligently merged instead of being overwritten during `specify init --here` or `specify init .`   - Existing settings are preserved   - New Spec Kit settings are added   - Nested objects are merged recursively   - Prevents accidental loss of custom VS Code workspace configurations
- Fix: incorrect command formatting in agent context file, refix #895

## [0.0.69] - 2025-10-15

### Changed

- Update scripts/bash/create-new-feature.sh
- Update create-new-feature.sh
- Update files
- Update files
- Create .gitattributes
- Update wording
- Update logic for arguments
- Update script logic

## [0.0.68] - 2025-10-15

### Changed

- format content as copilot suggest
- Ruby, PHP, Rust, Kotlin, C, C++

## [0.0.67] - 2025-10-15

### Changed

- Use the number prefix to find the right spec

## [0.0.66] - 2025-10-15

### Changed

- Update CodeBuddy agent name to 'CodeBuddy CLI'
- Rename CodeBuddy to CodeBuddy CLI in update script
- Update AI coding agent references in installation guide
- Rename CodeBuddy to CodeBuddy CLI in AGENTS.md
- Update README.md
- Update CodeBuddy link in README.md
- update codebuddyCli

## [0.0.65] - 2025-10-15

### Changed

- Fix: Fix incorrect command formatting in agent context file
- docs: fix heading capitalization for consistency
- Update README.md

## [0.0.64] - 2025-10-14

### Changed

- Update tasks.md
- Update README.md

## [0.0.63] - 2025-10-14

### Changed

- fix: update CODEBUDDY file path in agent context scripts
- docs(readme): add /speckit.tasks step and renumber walkthrough

## [0.0.62] - 2025-10-11

### Changed

- A few more places to update from code review
- fix: align Cursor agent naming to use 'cursor-agent' consistently

## [0.0.61] - 2025-10-10

### Changed

- Update clarify.md
- add how to upgrade specify installation

## [0.0.60] - 2025-10-10

### Changed

- Update vscode-settings.json
- Update instructions and bug fix

## [0.0.59] - 2025-10-10

### Changed

- Update __init__.py
- Consolidate Cursor naming
- Update CHANGELOG.md
- Git errors are now highlighted.
- Update __init__.py
- Refactor agent configuration
- Update src/specify_cli/__init__.py
- Update scripts/powershell/update-agent-context.ps1
- Update AGENTS.md
- Update templates/commands/implement.md
- Update templates/commands/implement.md
- Update CHANGELOG.md
- Update changelog
- Update plan.md
- Add ignore file verification step to /speckit.implement command
- Escape backslashes in TOML outputs
- update CodeBuddy to international site
- feat: support codebuddy ai
- feat: support codebuddy ai

## [0.0.58] - 2025-10-08

### Changed

- Add escaping guidelines to command templates
- Update README.md
- Update README.md

## [0.0.57] - 2025-10-06

### Changed

- Update CHANGELOG.md
- Update command reference
- Package up VS Code settings for Copilot
- Update tasks-template.md
- Update templates/tasks-template.md
- Cleanup
- Update CLI changes
- Update template and docs
- Update checklist.md
- Update templates
- Cleanup redundancies
- Update checklist.md
- Codex CLI is now fully supported
- Update specify.md
- Prompt updates
- Update prompt prefix
- Update .github/workflows/scripts/create-release-packages.sh
- Consistency updates to commands
- Update commands.
- Update logs
- Template cleanup and reorganization
- Remove Codex named args limitation warning
- Remove Codex named args limitation from README.md

## [0.0.56] - 2025-10-02

### Changed

- docs(readme): link Amazon Q slash command limitation issue
- docs: clarify Amazon Q limitation and update init docstring
- feat(agent): Added Amazon Q Developer CLI Integration

## [0.0.55] - 2025-09-30

### Changed

- Update URLs to Contributing and Support Guides in Docs
- fix: add UTF-8 encoding to file read/write operations in update-agent-context.ps1
- Update __init__.py
- Update src/specify_cli/__init__.py
- docs: fix the paths of generated files (moved under a `.specify/` folder)
- Update src/specify_cli/__init__.py
- feat: support 'specify init .' for current directory initialization
- feat: Add emacs-style up/down keys

## [0.0.54] - 2025-09-25

### Changed

- Update CONTRIBUTING.md
- Refine `plan-template.md` with improved project type detection, clarified structure decision process, and enhanced research task guidance.
- Update __init__.py

## [0.0.53] - 2025-09-24

### Changed

- Update template path for spec file creation
- Update template path for spec file creation
- docs: remove constitution_update_checklist from README

## [0.0.52] - 2025-09-22

### Changed

- Update analyze.md
- Update templates/commands/analyze.md
- Update templates/commands/clarify.md
- Update templates/commands/plan.md
- Update with extra commands
- Update with --force flag
- feat: add uv tool install instructions to README

## [0.0.51] - 2025-09-21

### Changed

- Update with Roo Code support

## [0.0.50] - 2025-09-21

### Changed

- Update generate-release-notes.sh
- Update error messages
- Auggie folder fix

## [0.0.49] - 2025-09-21

### Changed

- Update scripts/powershell/update-agent-context.ps1
- Update templates/commands/implement.md
- Cleanup the check command
- Add support for Auggie
- Update AGENTS.md
- Updates with Kilo Code support
- Update README.md
- Update templates/commands/constitution.md
- Update templates/commands/implement.md
- Update templates/commands/plan.md
- Update templates/commands/specify.md
- Update templates/commands/tasks.md
- Update README.md
- Stop splitting the warning over multiple lines
- Update templates based on #419
- docs: Update README with codex in check command

## [0.0.48] - 2025-09-21

### Changed

- Update scripts/powershell/check-prerequisites.ps1
- Update CHANGELOG.md
- Update CHANGELOG.md
- Update changelog
- Update scripts/bash/update-agent-context.sh
- Fix script config
- Update scripts/bash/common.sh
- Update scripts/powershell/update-agent-context.ps1
- Update scripts/powershell/update-agent-context.ps1
- Clarification
- Update prompts
- Update update-agent-context.ps1
- Update CONTRIBUTING.md
- Update CONTRIBUTING.md
- Update CONTRIBUTING.md
- Update CONTRIBUTING.md
- Update CONTRIBUTING.md
- Update contribution guidelines.
- Root detection logic
- Update templates/plan-template.md
- Update scripts/bash/update-agent-context.sh
- Update scripts/powershell/create-new-feature.ps1
- Simplification
- Script and template tweaks
- Update config
- Update scripts/powershell/check-prerequisites.ps1
- Update scripts/bash/check-prerequisites.sh
- Fix script path
- Script cleanup
- Update scripts/bash/check-prerequisites.sh
- Update scripts/powershell/check-prerequisites.ps1
- Update script delegation from GitHub Action
- Cleanup the setup for generated packages
- Use proper line endings
- Consolidate scripts

## [0.0.47] - 2025-09-20

### Changed

- Updating agent context files

## [0.0.46] - 2025-09-20

### Changed

- Update update-agent-context.ps1
- Update package release
- Update config
- Update __init__.py
- Update __init__.py
- Remove Codex-specific logic in the initialization script
- Update version rev
- Update __init__.py
- Enhance Codex support by auto-syncing prompt files, allowing spec generation without git, and documenting clearer /specify usage.
- Consistency tweaks
- Consistent step coloring
- Update __init__.py
- Update __init__.py
- Quick UI tweak
- Update package release
- Limit workspace command seeding to Codex init and update Codex documentation accordingly.
- Clarify Codex-specific README note with rationale for its different workflow.
- Bump to 0.0.7 and document Codex support
- Normalize Codex command templates to the scripts-based schema and auto-upgrade generated commands.
- Fix remaining merge conflict markers in __init__.py
- Add Codex CLI support with AGENTS.md and commands bootstrap

## [0.0.45] - 2025-09-19

### Changed

- Update with Windsurf support
- expose token as an argument through cli --github-token
- add github auth headers if there are GITHUB_TOKEN/GH_TOKEN set

## [0.0.44] - 2025-09-18

### Changed

- Update specify.md
- Update __init__.py

## [0.0.43] - 2025-09-18

### Changed

- Update with support for /implement

## [0.0.42] - 2025-09-18

### Changed

- Update constitution.md

## [0.0.41] - 2025-09-18

### Changed

- Update constitution.md

## [0.0.40] - 2025-09-18

### Changed

- Update constitution command

## [0.0.39] - 2025-09-18

### Changed

- Cleanup
- fix: commands format for qwen

## [0.0.38] - 2025-09-18

### Changed

- Fix template path in update-agent-context.sh
- docs: fix grammar mistakes in markdown files

## [0.0.37] - 2025-09-17

### Changed

- fix: add missing Qwen support to release workflow and agent scripts

## [0.0.36] - 2025-09-17

### Changed

- feat: Add opencode ai agent
- Fix --no-git argument resolution.

## [0.0.35] - 2025-09-17

### Changed

- chore(release): bump version to 0.0.5 and update changelog
- chore: address review feedback - remove comment and fix numbering
- feat: add Qwen Code support to Spec Kit

## [0.0.34] - 2025-09-15

### Changed

- Update template.

## [0.0.33] - 2025-09-15

### Changed

- Update scripts

## [0.0.32] - 2025-09-15

### Changed

- Update template paths

## [0.0.31] - 2025-09-15

### Changed

- Update for Cursor rules & script path
- Update Specify definition
- Update README.md
- Update with video header
- fix(docs): remove redundant white space

## [0.0.30] - 2025-09-12

### Changed

- Update update-agent-context.ps1

## [0.0.29] - 2025-09-12

### Changed

- Update create-release-packages.sh
- Update with check changes

## [0.0.28] - 2025-09-12

### Changed

- Update wording
- Update release.yml

## [0.0.27] - 2025-09-12

### Changed

- Support Cursor

## [0.0.26] - 2025-09-12

### Changed

- Saner approach to scripts

## [0.0.25] - 2025-09-12

### Changed

- Update packaging

## [0.0.24] - 2025-09-12

### Changed

- Fix package logic

## [0.0.23] - 2025-09-12

### Changed

- Update config
- Update __init__.py
- Refactor with platform-specific constraints
- Update README.md
- Update CLI reference
- Update __init__.py
- refactor: extract Claude local path to constant for maintainability
- fix: support Claude CLI installed via migrate-installer

## [0.0.22] - 2025-09-11

### Changed

- Update release.yml
- Update create-release-packages.sh
- Update create-release-packages.sh
- Update release file

## [0.0.21] - 2025-09-11

### Changed

- Consolidate script creation
- Update how Copilot prompts are created
- Update local-development.md
- Local dev guide and script updates
- Update CONTRIBUTING.md
- Enhance HTTP client initialization with optional SSL verification and bump version to 0.0.3
- Complete Gemini CLI command instructions
- Refactor HTTP client usage to utilize truststore for SSL context
- docs: Update Commands sections renaming to match implementation
- docs: Fix formatting issues in README.md for consistency
- Update docs and release

## [0.0.20] - 2025-09-08

### Changed

- Update docs/quickstart.md
- Docs setup

## [0.0.19] - 2025-09-08

### Changed

- Update README.md

## [0.0.18] - 2025-09-08

### Changed

- Update README.md

## [0.0.17] - 2025-09-08

### Changed

- Remove trailing whitespace from tasks.md template

## [0.0.16] - 2025-09-07

### Changed

- Fix release workflow to work with repository rules

## [0.0.15] - 2025-09-07

### Changed

- Use `/usr/bin/env bash` instead of `/bin/bash` for shebang

## [0.0.14] - 2025-09-04

### Changed

- fix: correct typos in spec-driven.md

## [0.0.13] - 2025-09-04

### Changed

- Fix formatting in usage instructions

## [0.0.12] - 2025-09-04

### Changed

- Fix template path in plan command documentation

## [0.0.11] - 2025-09-04

### Changed

- fix: incorrect tree structure in examples

## [0.0.10] - 2025-09-04

### Changed

- fix minor typo in Article I

## [0.0.9] - 2025-09-03

### Changed

- Update CLI commands from '/spec' to '/specify'

## [0.0.8] - 2025-09-02

### Changed

- adding executable permission to the scripts so they execute when the coding agent launches them

## [0.0.7] - 2025-09-02

### Changed

- doco(spec-driven): Fix small typo in document

## [0.0.6] - 2025-08-25

### Changed

- Update README.md

## [0.0.5] - 2025-08-25

### Changed

- Update .github/workflows/release.yml
- Fix release workflow to work with repository rules

## [0.0.4] - 2025-08-25

### Changed

- Add John Lam as contributor and release badge

## [0.0.3] - 2025-08-22

### Changed

- Update requirements

## [0.0.2] - 2025-08-22

### Changed

- Update README.md

## [0.0.1] - 2025-08-22

### Changed

- Update release.yml

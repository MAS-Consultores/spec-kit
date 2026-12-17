---
name: mas-testing-config
description: Revisa y adapta la configuración de tests automáticos de un proyecto (GitHub Actions, PHPUnit/Behat, Playwright) a las reglas del kit MAS. Úsala al crear o tocar workflows de tests, playwright.config, .nvmrc o al llevar el kit a un proyecto nuevo.
---

# mas-testing-config

Reglas fijas del kit de testing MAS (las instala `specify init --stack <stack>`):

| Regla | Valor | Dónde se mira |
|-------|-------|---------------|
| Node | `26.13.1` exacto (Active LTS "Lithium"); major `26` en rangos | `.nvmrc`, `.node-version`, `engines.node`, `volta.node`, `NODE_VERSION` y `node-version` de los workflows, `FROM node:` |
| Runner | `ubuntu-latest` en todos los jobs; nunca una versión fija como `ubuntu-22.04` | `runs-on` de `.github/workflows/*.yml` |
| Playwright | `screenshot: 'off'`, `video: 'off'`, `trace: 'off'` | cada `playwright*.config.*` y cualquier `test.use()` |
| Specs | sin `page.screenshot()` ni `toHaveScreenshot()` | `*.spec.ts` (excepción: carpeta visual aprobada de nestjs, `apps/web/e2e/visual/`) |
| Capas | unitarios → integración → e2e (e2e solo si hay specs) y regla de cero tests. Moodle: unitarios aislados → Behat/Playwright, sin PHPUnit del core; Behat sin `behat_faildump_path` ni `--dump` | `.github/workflows/tests.yml` + `.github/scripts/report.py` |
| Acciones | `actions/checkout` v7, `setup-node` v7, `cache` v6, `upload-artifact` v7, `setup-php` v2, `setup-chrome` v2, `setup-chromedriver` v3, cada una fijada al SHA completo del commit con la versión en un comentario (`uses: actions/checkout@3d3c42e… # v7.0.1`) | `uses:` de los workflows (el revisor avisa si hay un major menor; Semgrep avisa, sin bloquear, si un `uses:` usa una etiqueta movible) |

La versión exacta de Node sale de `.specify/testing/kit.json` (`node_version`). Si Node publica un LTS
nuevo, se cambia en `src/specify_cli/mas_testing.py` (`NODE_VERSION`) del Spec Kit, no a mano en cada proyecto.

## 1. Detecta el stack

1. Si existe `.specify/init-options.json`, usa `stack`. Si existe `.specify/testing/kit.json`, usa `kit`.
2. Si no, infiere:
   - `public/lib/setup.php` → Moodle 5 portal (`moodle5-portal`). `lib/setup.php` con `version.php` → Moodle clásico (`moodle3`).
   - `version.php` con `$plugin->component` en la raíz → plugin único (`moodle5-plugin`).
   - `composer.json` con `laravel/framework` → `laravel-inertia-react`.
   - `Console/cake` o `app/Console/cake` → `cakephp2-mysql`.
   - `package.json` con `@nestjs/core` y `apps/web` → `nestjs-react` (no usa este kit: tiene sus propios gates en el esqueleto de referencia).

## 2. Corre el revisor

```bash
python3 .specify/testing/check_testing_config.py            # proyecto creado con specify init
python3 .specify/testing/check_testing_config.py --quiet    # solo errores y avisos
python3 .specify/testing/check_testing_config.py --json     # para procesar el resultado
# nestjs-react: permite la carpeta de regresión visual aprobada
python3 .specify/testing/check_testing_config.py --allow-visual-dir apps/web/e2e/visual
```

En un proyecto sin `.specify/`, usa la copia del Spec Kit:
`python3 <spec-kit>/presets/mas-core/testing/tools/check_testing_config.py --root <proyecto>`.

Sale con 1 si hay algún `ERROR`. Corrige todos los `ERROR`; los `WARN` se revisan uno por uno.

## 3. Corrige

- **Node**: escribe `26.13.1` en `.nvmrc`/`.node-version`; `engines.node` `>=26`; en workflows
  `NODE_VERSION: "26.13.1"` y `node-version: ${{ env.NODE_VERSION }}` (o `node-version-file: .nvmrc`);
  imágenes `node:26-…`. No bajes de major para callar un warning de engines de una dependencia.
- **Runner**: reemplaza cada `runs-on` por `ubuntu-latest`. Si un servicio viejo no arranca en `ubuntu-latest`
  (MySQL 5.7), arregla el servicio (`--ulimit nofile=65536:65536` en `options`), no el runner.
- **Playwright**: deja los tres valores en `'off'` en `use` y borra overrides en specs. Si un test
  "necesita" una captura, cámbialo por aserciones (`toHaveText`, `toHaveCSS`, `toHaveAttribute`).
- **setup-node con caché**: solo `cache: npm` si existe el lockfile; si no, setup-node falla:
  `cache: ${{ hashFiles('e2e/package-lock.json') != '' && 'npm' || '' }}`.
- **Pasos que tragan errores**: un step con `set +e` debe terminar en `exit $STATUS` y el resumen
  (`report.py`) va con `if: always()`.
- **`find … | grep -q` con `set -o pipefail`**: usa `find … -print -quit` y comprueba la salida;
  con una carpeta inexistente o con SIGPIPE la tubería da falso negativo.
- **Permisos**: el workflow lleva `permissions: contents: read`.
- **Acciones viejas** (`WARN actions`): sube al major de la tabla. Están verificados en
  `ubuntu-latest` (runtime `node24`). `checkout@v7` no hace checkout de forks en
  `pull_request_target`/`workflow_run`; si el proyecto usa esos eventos, revísalo antes de subir.
  Un SHA fijado lleva el tag en un comentario (`@<sha> # v7.1.0`).
- **Moodle 5.3** (`MOODLE_503_STABLE`): PHP 8.3 o superior con `sodium` y `max_input_vars=5000`, y
  MySQL 8.4, MariaDB 11.4 o PostgreSQL 17. Moodle 5.3 usa PHPUnit 12, que exige que la clase
  se llame igual que el archivo. En plugins se escribe `namespace local_x;` y
  `final class foo_test extends \advanced_testcase` en `tests/foo_test.php`, nunca `local_x_foo_test`.
- **Plugin único**: Behat pasa por `.github/scripts/plugin-ci-install.sh` (`--no-init`, borra
  `behat_faildump_path` e inicializa solo Behat). No vuelvas a
  `moodle-plugin-ci install --plugin .`, que copia el core dentro de sí mismo, ni a
  `behat -- --format junit` (argumento inválido). Usa `admin/tool/behat/cli/run.php --format=junit`.
  El kit no corre `moodle-plugin-ci phpunit` ni el PHPUnit del core. No pases
  `NODE_VERSION` a `moodle-plugin-ci install`: `grunt` del core exige el Node del `.nvmrc` de Moodle.
- **Moodle 3.11 en Behat**: el paso `the url should match` no existe. Usa `I should see` o
  `"#loginbtn" "css_element" should exist`.
- **Sesión de Playwright**: el proyecto `setup` usa el mismo `devices['Desktop Chrome']` que `chromium`.
  CakePHP 2 (`Session.checkAgent`) y otras apps atan la sesión al user agent; con otro UA el
  `storageState.json` no sirve y el usuario vuelve al login.

## 4. Adapta el kit a un proyecto

Proyecto creado con `specify init --stack <stack>`: los archivos ya están en la raíz (solo los que no
existían; la lista está en `.specify/testing/kit.json`, claves `written` y `skipped_existing`). Si un
archivo se saltó porque el proyecto ya tenía uno, compara con `.specify/testing/project/<ruta>` y
fusiona a mano: no reemplaces un workflow existente entero.

`.gitignore`: el kit agrega `/reports/` (todos los kits) y `/moodle-core/` (stacks Moodle), solo las
líneas que falten y sin tocar las demás. Si el revisor avisa `falta /reports/` o `falta /moodle-core/`
(check `gitignore`), agrega esa línea al `.gitignore` de la raíz. No subas a git `reports/` ni el
Moodle clonado.

Proyecto sin Spec Kit: genera el kit renderizado en una carpeta y cópialo sin pisar nada:

```bash
python3 -m specify_cli.mas_testing render --stack moodle5-portal --out /tmp/kit
```

Luego ajusta el bloque `env` del workflow:

| Stack | Ajustar |
|-------|---------|
| Moodle (3 y 5) | `MOODLE_BRANCH`, `PHP_VERSION`, `CUSTOM_APP_DIR`, `PROJECT_BEHAT_*`, imagen MySQL de los `services`, `.github/ci-config-extra.php`, usuarios en `create-playwright-users.php` y `e2e/tests/auth.spec.ts` |
| Laravel | `PHP_VERSION`, suites `Unit`/`Feature` en `phpunit.xml`, `PORTAL_LOGIN_PATH` y selectores de `auth.spec.ts`, modelo en `create-playwright-users.php` |
| CakePHP 2 | `AllUnitTest.php` (ver `.specify/testing/examples/`), `PORTAL_LOGIN_PATH`, `PlaywrightSeedShell.php` |

Ejemplos de tests por capa: `.specify/testing/examples/`. Guía completa: `.specify/testing/README.md`
y `.specify/testing/GUIA.md`.

## 5. Cierra

1. `python3 .specify/testing/check_testing_config.py` termina en 0.
2. `cd e2e && npm install && npm run typecheck && npm run list` lista los specs sin errores.
3. Workflows válidos: `actionlint` si está disponible, o `python3 -c "import yaml,sys; yaml.safe_load(open(sys.argv[1]))" .github/workflows/tests.yml`.
4. Pega el resumen del revisor bajo "Cómo se validó" del PR.

## No hagas

- No actives screenshots, video ni trace "solo para depurar" en el repo.
- No fijes una versión de Ubuntu (`ubuntu-22.04`, `ubuntu-24.04`) salvo que un servicio lo exija: `ubuntu-latest` es la política del kit y de `main`.
- No vuelvas a Node 22 o 20 porque una guía vieja lo diga.
  La excepción es el `grunt` interno de Moodle, que usa el `.nvmrc` del core vía nvm. Las capas del kit siguen en Node 26.
- No edites `report.py` por proyecto: es del kit (`presets/mas-core/testing/shared/`).

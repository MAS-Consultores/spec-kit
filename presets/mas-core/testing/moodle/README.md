# Kit de testing para proyectos Moodle (5.x y 3.x)

> **Spec Kit MAS:** este kit lo instala `specify init --stack <stack>`. Los archivos de proyecto
> (`.github/workflows/tests.yml`, `.github/scripts/`, `e2e/`) se escriben en la raíz solo si no existen;
> la copia completa, con ejemplos, queda en `.specify/testing/`. Reglas fijas del kit: runners
> `ubuntu-latest`, Node `@@NODE_VERSION@@`, Playwright con `screenshot`, `video` y `trace` en `'off'` y Behat
> sin capturas de fallo (sin `$CFG->behat_faildump_path` ni `--dump`). El kit no corre el PHPUnit del core.
> Revisa un proyecto con `python3 .specify/testing/check_testing_config.py` o con la skill
> `mas-testing-config`. Las secciones de "copiar" siguen valiendo para instalar el kit a mano.

Base reutilizable para montar **tests unitarios aislados y end to end** (Behat y Playwright) en un proyecto Moodle 5.x que tenga plugins `local_*` y, opcionalmente, una aplicación PHP propia que viva junto al core (p. ej. `public/miportal`).

Está extraído de un proyecto real (Moodle 5.1, PHP 8.2, MySQL; el kit ya apunta a Moodle 5.3 y PHP 8.3) y generalizado: los scripts detectan solos el layout, los plugins y qué capas existen. Lo que es específico de cada proyecto está marcado con **"Adaptar"**.

---

## 1. Contenido del kit

```
moodle5-testing-kit/
├── README.md                                  ← este archivo
├── .github/
│   ├── workflows/tests.yml                    ← pipeline GitHub Actions (3 jobs + gate)
│   ├── ci-config-extra.php                    ← $CFG propios que se inyectan en el config.php de CI
│   └── scripts/
│       ├── local-plugins.sh                   ← descubre public/local/<plugin>
│       ├── moodle-env.sh                      ← localiza o clona el core; exporta MOODLE_DIR / MOODLE_PUBLIC_DIR
│       ├── moodle-cli.sh                      ← ejecuta admin/cli/* sea cual sea el layout
│       ├── plugin-ci-install.sh               ← repo de plugin único: moodle-plugin-ci, Moodle y plugin en $RUNNER_TEMP
│       ├── stage-custom-code.sh               ← copia plugins, app propia y tests/behat al Moodle de CI
│       ├── create-db.sh                       ← crea la BD vacía (MySQL por defecto; Postgres por variable)
│       ├── write-config.sh                    ← genera config.php (Behat / web)
│       ├── create-playwright-users.php        ← usuarios y datos desechables para Playwright
│       └── report.py                          ← resumen JUnit en el Step Summary; falla si no corrió ningún test
├── tests/                                     ← tests A NIVEL DE PROYECTO (no de un plugin)
│   ├── phpunit.xml                            ← suite unitaria aislada (solo tests/unit)
│   ├── bootstrap.php                          ← stub de advanced_testcase sin core
│   ├── unit/example_helper_test.php
│   └── behat/project_smoke.feature
├── plugin-template/local/ejemplo/             ← plugin mínimo con las tres capas de tests
│   ├── version.php, lang/en/local_ejemplo.php
│   ├── classes/local/service/greeting_service.php
│   └── tests/
│       ├── phpunit.xml                        ← suite aislada del plugin
│       ├── bootstrap.php
│       ├── greeting_service_test.php          ← unitario
│       └── behat/ejemplo.feature              ← e2e Behat
└── e2e/                                       ← Playwright
    ├── package.json, playwright.config.ts, .gitignore
    ├── scripts/npm-invoke.cjs
    └── tests/
        ├── auth.spec.ts                       ← genera storageState*.json (login)
        ├── helpers.ts                         ← authedTest + storageStatePath()
        └── example.spec.ts
```

---

## 2. Instalación en el proyecto destino

Copia cada carpeta a la raíz del repo del proyecto **manteniendo las rutas**:

| Del kit                         | Al proyecto                              | Obligatorio |
|---------------------------------|------------------------------------------|-------------|
| `.github/workflows/tests.yml`   | `.github/workflows/tests.yml`            | Sí (CI)     |
| `.github/scripts/*`             | `.github/scripts/`                       | Sí (CI)     |
| `.github/ci-config-extra.php`   | `.github/ci-config-extra.php`            | Solo si tu código necesita `$CFG` propios |
| `tests/`                        | `tests/`                                 | Si tienes tests a nivel de proyecto |
| `plugin-template/local/ejemplo` | `public/local/<tuplugin>/` (renombrando) | Como referencia |
| `e2e/`                          | `e2e/`                                   | Solo si usas Playwright |

Después:

1. `chmod +x .github/scripts/*.sh` (y haz commit del bit de ejecución).
2. Ajusta el bloque `env` de `tests.yml` (ver sección 6).
3. Añade a `.gitignore` de la raíz:
   ```gitignore
   /moodle-core/
   /reports/
   /e2e/node_modules/
   /e2e/test-results/
   /e2e/playwright-report/
   /e2e/storageState*.json
   ```
4. Borra los ejemplos (`example_*`, `local/ejemplo`) cuando tengas tests reales. **Regla "cero tests"**: si una capa existe pero no ejecuta ningún caso, el job falla.

### Layouts soportados

| Caso | Cómo lo detecta `moodle-env.sh` | Qué pasa |
|------|---------------------------------|----------|
| El repo **es** un Moodle 5.x completo (`public/lib/setup.php`) | `MOODLE_DIR=repo`, `MOODLE_PUBLIC_DIR=repo/public` | No clona nada; los plugins ya están en sitio |
| El repo es un Moodle sin `public/` (4.x) | `MOODLE_DIR=MOODLE_PUBLIC_DIR=repo` | Igual que arriba |
| El repo solo trae `public/local/*` (y/o app propia) | Clona `MOODLE_BRANCH` en `./moodle-core` | Copia plugins y app dentro del core clonado |
| El repo es **un solo plugin** (`version.php` con `$plugin->component`) | `MOODLE_LAYOUT=plugin` | Unitarios con `tests/phpunit.xml` de la raíz (aislado). Behat con `moodle-plugin-ci` vía `plugin-ci-install.sh`: copia el plugin a `$RUNNER_TEMP/moodle-ci/plugin-src` e instala Moodle ahí con `--no-init`, fuera del checkout (con `--plugin .` el core se copiaba dentro de sí mismo); borra `behat_faildump_path` del `config.php` e inicializa solo Behat, que corre con `admin/tool/behat/cli/run.php --format=junit`. El script quita `NODE_VERSION` del entorno de `moodle-plugin-ci install`, porque `grunt` del core exige el Node del `.nvmrc` de Moodle (5.3: 22.x), que instala con el nvm del runner. Playwright clona el core (`moodle-env.sh --with-core`) y copia el plugin a la carpeta de su tipo; si el tipo no está en `plugin_type_dir`, define `MOODLE_PLUGIN_DIR` |

---

## 3. Requisitos

### Para CI (GitHub Actions)

Todo lo instala el workflow: PHP `PHP_VERSION` (`shivammathur/setup-php`), **MySQL 8.4** (service `mysql:8.4`, usuario `root` sin clave, `utf8mb4_unicode_ci`), Composer, Chrome + chromedriver (Behat), Node @@NODE_VERSION@@ para Playwright (`actions/setup-node` v7 fijada por SHA, que ella misma corre en Node 24), locale `en_AU.UTF-8` (sin él la init de PHPUnit de Moodle aborta). El runner está fijado a `ubuntu-latest`.

> Moodle 5.3 exige MySQL ≥ 8.4, MariaDB ≥ 11.4 o PostgreSQL ≥ 17 (`public/admin/environment.xml`). Si tu core es 4.x puedes bajar la imagen a `mysql:8.0`.

### Para ejecutar en local

| Capa | Necesitas |
|------|-----------|
| Unitarios | PHP 8.3+, Composer, PHPUnit 12 (`composer install` en la raíz del Moodle lo trae vía `moodle/moodle-testing`; si tu repo no tiene `composer.json`: `composer global require phpunit/phpunit:^12`) |
| Behat | Un Moodle instalado (MySQL + `config.php`, `composer install` en la raíz del core) + `$CFG->behat_*` (sin `behat_faildump_path`), chromedriver en `:4444` y el sitio servido en `behat_wwwroot` |
| Playwright | Node @@NODE_VERSION@@ (`e2e/.nvmrc`), un Moodle accesible por HTTP(S) y un usuario con el que hacer login |

### Convenciones Moodle que hay que respetar

- Archivos de test: `*_test.php` (PHPUnit por defecto solo busca `*Test.php`; por eso el workflow pasa `--test-suffix=_test.php`).
- Una clase por archivo, mismo nombre que el archivo (PHPUnit 10+ no carga `local_ejemplo_greeting_service_test` desde `greeting_service_test.php`). En plugins, usa el namespace del componente y el nombre corto: `namespace local_ejemplo; final class greeting_service_test extends \advanced_testcase`.
- Las features Behat **solo se descubren dentro de un componente** (`<plugin>/tests/behat/*.feature`). Las de proyecto (`tests/behat`) se montan en CI en un plugin temporal (sección 5.1).
- Carpeta `tests/behat` en singular.

---

## 4. Tests unitarios (aislados, sin core)

**Qué va aquí**: lógica PHP pura (formateo, parseo, reglas de negocio, builders) que no necesita `$DB`, `$CFG` real ni generadores. Corren en segundos y no necesitan BD.

### 4.1 A nivel de proyecto

| Elemento | Ruta | Notas |
|----------|------|-------|
| Config PHPUnit | `tests/phpunit.xml` | Suite `unit` → `tests/unit/*_test.php` |
| Bootstrap | `tests/bootstrap.php` | Define `MOODLE_INTERNAL`, `PROJECT_ROOT`, `PROJECT_PUBLIC`, un stub `advanced_testcase extends PHPUnit\Framework\TestCase` y `project_tests_require('<ruta relativa a public/>')` |
| Tests | `tests/unit/<area>_test.php` | Extienden el stub de `advanced_testcase` (o `PHPUnit\Framework\TestCase`); no usan `$DB`, generadores ni `resetAfterTest()` real |

Ejecutar:

```bash
vendor/bin/phpunit -c tests/phpunit.xml
```

### 4.2 Dentro de un plugin

| Elemento | Ruta | Notas |
|----------|------|-------|
| Config | `public/local/<plugin>/tests/phpunit.xml` | `<directory suffix="_test.php">.</directory>` |
| Bootstrap | `public/local/<plugin>/tests/bootstrap.php` | Stub de `advanced_testcase` y `require_once` de las clases puras que se prueban (sin core no hay autoloader) |
| Tests | `public/local/<plugin>/tests/<cosa>_test.php` | Solo clases puras; todo `*_test.php` de `tests/` corre aislado, así que no deja ahí tests que necesiten core |

Ejecutar:

```bash
vendor/bin/phpunit -c public/local/<plugin>/tests/phpunit.xml
```

**Cómo lo ejecuta CI (job `unitarios`)**: recorre `tests/phpunit.xml` y cada `public/local/<plugin>/tests/phpunit.xml` que exista. En un repo de plugin único, la suite es `tests/phpunit.xml` de la raíz. Un plugin **sin** `phpunit.xml` propio no se ejecuta (el job lo avisa). Si el repo no trae PHPUnit, se instala global.

**Adaptar**: en `tests/bootstrap.php`, cambia `project_tests_require(...)` por tus helpers reales; en el plugin, los `require_once` de `tests/bootstrap.php`.

---

## 5. Lo que necesita Moodle (sin PHPUnit del core)

El kit **no corre el PHPUnit del core** (`advanced_testcase` con BD, `admin/tool/phpunit/cli/init.php`): ni en CI ni como paso obligatorio en local. Lo que antes iba ahí se reparte así:

| Qué | Dónde se prueba |
|-----|-----------------|
| Lógica pura (cálculos, validaciones, transformaciones, la decisión de acceso extraída a una clase que recibe lo que necesita) | Unitarios aislados (sección 4) |
| `$DB`, generadores, tareas, eventos, configuración del sitio | Behat (`the following "..." exist`, `the following config values are set as admin`, reportes de logs) o Playwright con los datos de `create-playwright-users.php` |
| Camino permitido de una capability | Behat |
| Camino denegado (`require_capability()`, `sesskey` ausente) | Playwright: entra como invitado o sin rol (o manda la acción sin `sesskey`) y comprueba la página de error (`nopermissions`, `invalidsesskey`). Behat cubre el anónimo redirigido al login |
| Upgrade de un plugin ya instalado (`db/upgrade.php`) | `check-moodle-upgrade.sh` en `check-hygiene` y en `pr-hygiene.yml` (gate estático; ningún test instala la versión anterior) |

| Elemento | Ruta | Notas |
|----------|------|-------|
| Config propia | `.github/ci-config-extra.php` | Fragmento PHP con `$CFG->...` que tu código necesite al arrancar (se inyecta antes de `lib/setup.php`) |
| Código propio | `$CUSTOM_APP_DIR` (p. ej. `public/miportal`) | Se copia a `$MOODLE_PUBLIC_DIR/<basename>` en los jobs de Behat y Playwright |

> Límite conocido: sin el PHPUnit del core no hay pruebas de la capa de datos aisladas del navegador. Un `advanced_testcase` que un proyecto quiera conservar puede correrse a mano, pero no cuenta para la cobertura del kit ni bloquea el PR.

---

## 6. Tests End to End

Hay dos herramientas; puedes usar una, las dos o ninguna (los jobs se saltan si no hay `*.feature` / `e2e/package.json`).

| | Behat | Playwright |
|-|-------|------------|
| Ideal para | Plugins que se integran en la UI estándar de Moodle (pasos de core: `I log in as`, `I navigate to`, generadores `the following "users" exist`) | Apps propias con UI a medida, flujos largos, selectores `data-testid`, pruebas contra un entorno ya desplegado |
| Datos | Los crea cada escenario con pasos `Given` | Los siembra `create-playwright-users.php` tras instalar |
| Dónde | `public/local/<plugin>/tests/behat/*.feature` y `tests/behat/*.feature` | `e2e/tests/*.spec.ts` |
| Tags | `@local_<plugin>` obligatorio; `@project` para las de `tests/behat` | — |

### 6.1 Behat

| Elemento | Ruta | Notas |
|----------|------|-------|
| Features de plugin | `public/local/<plugin>/tests/behat/<nombre>.feature` | Primera línea `@local_<plugin>`. CI las ejecuta con `--tags="@local_<plugin>"` (y reintenta por ruta si el tag falta) |
| Features de proyecto | `tests/behat/<nombre>.feature` | Primera línea igual a `PROJECT_BEHAT_TAG` (`@project`). `stage-custom-code.sh --behat` las monta en `local/<PROJECT_BEHAT_COMPONENT>/tests/behat` con un `version.php` mínimo generado al vuelo |
| Pasos propios | `public/local/<plugin>/tests/behat/behat_local_<plugin>.php` | Clase `behat_local_<plugin> extends behat_base` (solo si los pasos de core no bastan) |

Ejecutar en local:

```bash
# config.php con $CFG->behat_wwwroot, behat_prefix, behat_dataroot y behat_profiles (ver write-config.sh)
chromedriver --port=4444 --url-base=/wd/hub &
php -S 127.0.0.1:8000 -t public &              # debe coincidir con behat_wwwroot
php public/admin/tool/behat/cli/init.php
php public/admin/tool/behat/cli/run.php --profile=chrome --tags="@local_ejemplo"
php public/admin/tool/behat/cli/run.php --profile=chrome --feature=public/local/ejemplo/tests/behat/ejemplo.feature
```

**Cómo lo ejecuta CI (job `e2e`)**: MySQL → core → `stage-custom-code.sh --behat` → `write-config.sh ... --behat` (sin `behat_faildump_path`: no guarda capturas ni HTML de fallos), Chrome + chromedriver, `php -S` sirviendo `MOODLE_PUBLIC_DIR`, `behat/cli/init.php` y un `run.php` por plugin + otro para `@project`, sin `--dump`. En un repo de plugin único, `plugin-ci-install.sh` instala con `moodle-plugin-ci install --no-init`, borra el `behat_faildump_path` que trae su `config.php` e inicializa solo Behat. Depende de que `unitarios` haya pasado.

**Adaptar**: rutas y textos de `tests/behat/project_smoke.feature`; el `PROJECT_BEHAT_TAG` si no quieres `@project`.

### 6.2 Playwright

| Elemento | Ruta | Notas |
|----------|------|-------|
| Paquete | `e2e/package.json` | Única carpeta con `npm` del repo; nunca en `public/` |
| Config | `e2e/playwright.config.ts` | `baseURL = PORTAL_BASE_URL`; proyecto `setup` (login) + `chromium`; JUnit en `e2e/test-results/junit.xml` cuando `CI` está definida |
| Login | `e2e/tests/auth.spec.ts` | Hace login en `/login/index.php?saml=off` y guarda `storageState*.json`. En CI genera uno por cuenta de `ACCOUNTS`; en local uno con `PORTAL_TEST_USER` |
| Helpers | `e2e/tests/helpers.ts` | `authedTest` (usa `storageState.json`) y `storageStatePath()` |
| Specs | `e2e/tests/<pantalla>.spec.ts` | Un spec por pantalla/flujo. Usa `waitUntil: 'domcontentloaded'` y espera selectores; Moodle rara vez llega a `networkidle` |
| Usuarios/datos de CI | `.github/scripts/create-playwright-users.php` | `$accounts` (username → rol de sistema opcional) y `project_seed()` (categoría, curso, matrícula…). **Los usernames deben coincidir con `ACCOUNTS` de `auth.spec.ts`** |
| Lanzador | `e2e/scripts/npm-invoke.cjs` | Fija el cwd en `e2e/`; evita el fallo de PowerShell con rutas UNC (`\\wsl.localhost\...`) |

Variables de entorno:

| Variable | Uso |
|----------|-----|
| `PORTAL_BASE_URL` | Origen sin barra final (`https://campus.ejemplo.cl`) |
| `PORTAL_TEST_USER` / `PORTAL_TEST_PASSWORD` | Login local para `storage:login`; en CI la clave de los `pw_*` |
| `PORTAL_ADMIN_PASSWORD` | Clave de `admin` en CI |
| `PW_STORAGE_STATE` | (Opcional) ruta alternativa al `storageState.json` |
| `CI` | Activa JUnit y hace que `chromium` dependa de `setup` |

Ejecutar en local:

```bash
cd e2e
npm install
npm run playwright -- install chromium

export PORTAL_BASE_URL="https://TU-SITIO"
PORTAL_TEST_USER=usuario PORTAL_TEST_PASSWORD=clave npm run storage:login   # genera storageState.json una vez
npm test                                                                     # toda la suite
npm run playwright -- test tests/example.spec.ts                             # un spec
npm run test:headed                                                          # con navegador visible
```

Alternativa al login automático: `npm run storage:save -- "https://TU-SITIO/my/"`, inicias sesión a mano (vale SAML) y al cerrar el navegador queda `storageState.json`.

**Cómo lo ejecuta CI (job `e2e_playwright`)**: MySQL 8.4 → core → `stage-custom-code.sh` → `create-db.sh` → `write-config.sh $PORTAL_BASE_URL` → `install_database.php` → `create-playwright-users.php` → `php -S 127.0.0.1:8001 -t $MOODLE_PUBLIC_DIR` → `npm ci` + `playwright install chromium` → `CI=1 npm test`, con `screenshot`, `video` y `trace` en `'off'`. Sube `test-results/junit.xml`, `playwright-report/` (HTML sin capturas) y el log del servidor como artefacto.

**Adaptar**: `ACCOUNTS` en `auth.spec.ts` ↔ `$accounts` en `create-playwright-users.php`; `project_seed()`; las rutas de `example.spec.ts`.

---

## 7. Pipeline CI (`.github/workflows/tests.yml`)

```
unitarios ─┬─► e2e (Behat)        si hay *.feature
e2e_gate ──┴─► e2e_playwright    si hay e2e/package.json
```

### Variables a ajustar (bloque `env`)

| Variable | Default | Cuándo cambiarla |
|----------|---------|------------------|
| `MOODLE_BRANCH` | `MOODLE_503_STABLE` | Al core que use el sitio (solo importa si el repo no es un Moodle completo) |
| `PHP_VERSION` | `8.3` (Moodle 3: `7.4`) | Según el core |
| `DB_TYPE` / `DB_HOST` / `DB_NAME` / `DB_USER` / `DB_PASS` / `DB_COLLATION` | `mysqli` / `127.0.0.1` / `moodle` / `root` / `""` / `utf8mb4_unicode_ci` | Los leen `create-db.sh` y `write-config.sh`. Normalmente no hay que tocarlos: la BD es desechable y vive en el service del runner. Si tu sitio usa `utf8mb4_general_ci` y quieres igualarlo, cambia `DB_COLLATION` |
| `CUSTOM_APP_DIR` | `""` | Ruta de tu app propia no-componente, p. ej. `public/miportal` |
| `PROJECT_BEHAT_TAG` / `PROJECT_BEHAT_COMPONENT` | `@project` / `projecttests` | Si quieres otro tag o nombre para las features de `tests/behat` |
| `PORTAL_BASE_URL` | `http://127.0.0.1:8001` | Puerto del `php -S` de Playwright |
| `PORTAL_TEST_PASSWORD` / `PORTAL_ADMIN_PASSWORD` | fijos | Son credenciales de un sitio desechable de CI; no hace falta secret |
| `on.pull_request.branches` | `testing`, `master`, `main` | Las ramas que reciben PR (no hay disparador `push`) |

### Qué produce cada job

- Un JUnit por suite en `reports/` (artefacto).
- Un resumen en el **Step Summary** (`report.py`): resultado, conteos, duración, primeros 15 fallos con archivo:línea, skipped.
- `report.py` devuelve `exit != 0` si el runner falló, si falta un JUnit esperado o si **no se ejecutó ningún test** (regla "cero tests").

### Cambiar de base de datos

Por defecto todo es **MySQL 8.4** (`DB_TYPE=mysqli`). Los scripts `create-db.sh` y `write-config.sh` también aceptan `mariadb` y `pgsql`; lo que no se puede parametrizar por `env` es el bloque `services:` de cada job (YAML estático), así que para cambiar de motor hay que tocar tres cosas en `tests.yml`:

| Motor | `env` | `services:` (en los 3 jobs con BD) | `extensions:` de setup-php |
|-------|-------|-------------------------------------|----------------------------|
| MySQL 8.4 (default) | `DB_TYPE: mysqli`, `DB_USER: root`, `DB_PASS: ""` | `image: mysql:8.4` + `MYSQL_ALLOW_EMPTY_PASSWORD: "true"` | `mysqli, pdo_mysql` |
| MariaDB 10.11+ | `DB_TYPE: mariadb`, resto igual | `image: mariadb:10.11` + `MARIADB_ALLOW_EMPTY_ROOT_PASSWORD: "true"`, health-cmd `healthcheck.sh --connect` | `mysqli, pdo_mysql` |
| Postgres 15+ | `DB_TYPE: pgsql`, `DB_USER: postgres` | `image: postgres:15` + `POSTGRES_HOST_AUTH_METHOD: trust`, puerto 5432, health-cmd `pg_isready -U postgres` | `pgsql, pdo_pgsql` |

El camino de plugin único (`plugin-ci-install.sh`) le pasa el motor a `moodle-plugin-ci` en `DB` (sale de `DB_TYPE`).

---

## 8. Checklist de adaptación

- [ ] Copiar `.github/`, `tests/`, `e2e/` según la tabla de la sección 2; `chmod +x` a los `.sh`.
- [ ] Ajustar `env` de `tests.yml` (`MOODLE_BRANCH`, `CUSTOM_APP_DIR`, ramas).
- [ ] Si tu código necesita `$CFG` propios al arrancar → `.github/ci-config-extra.php`.
- [ ] Por cada plugin: `tests/phpunit.xml` + `tests/bootstrap.php` (unitarios aislados) y `tests/behat/*.feature` con `@local_<plugin>`.
- [ ] Tests a nivel de proyecto: `tests/unit`, `tests/behat` (tag `@project`).
- [ ] Playwright: sincronizar `ACCOUNTS` ↔ `$accounts`, escribir `project_seed()`, un spec por pantalla.
- [ ] Añadir las entradas de `.gitignore` de la sección 2.
- [ ] Borrar los `example_*` y `local/ejemplo` cuando haya tests reales.
- [ ] Primer push: comprobar que los 3 resúmenes aparecen en el Step Summary y que ninguno dice "no se ejecutó ningún test".

---

## 9. Problemas frecuentes

| Síntoma | Causa / solución |
|---------|------------------|
| Behat aborta por locale | Falta `en_AU.UTF-8`; el workflow lo genera (`sudo locale-gen en_AU.UTF-8`). En local: `locale -a` |
| `install_database.php`: "MySQL 8.4 required" / versión insuficiente | Moodle 5.x exige MySQL ≥ 8.4; sube la imagen del service (o baja `MOODLE_BRANCH`) |
| MySQL: error de collation / "Specified key was too long" | La BD debe ser `utf8mb4` con collation `utf8mb4_unicode_ci` o `utf8mb4_general_ci`; `create-db.sh` la crea así y `write-config.sh` pone `dboptions['dbcollation']`. En 8.x `innodb_large_prefix` ya no es necesario |
| `mysql: command not found` en el runner | `create-db.sh` usa el cliente `mysql` que trae `ubuntu-latest`; si usas otro runner instala `mysql-client` o crea la BD con `docker exec` en el service |
| Behat en local sobre la BD del proyecto: miedo a pisar datos | Usa **otro prefijo** (`b_`) en la misma base; no tocan las tablas `mdl_`. Aun así, nunca apuntes `config.php` de tests a producción |
| PHPUnit dice "No tests executed" en un plugin | Los archivos no terminan en `_test.php`, o el `phpunit.xml` aislado no lista la carpeta |
| "Test code or tested code printed unexpected output" (risky) | `beStrictAboutOutputDuringTests` está activo: el código hizo `mtrace()`/`echo`. Envuelve la llamada en `ob_start()`/`ob_end_clean()` o usa `$this->expectOutputRegex()` |
| Un test aislado falla con "Class ... not found" o `$DB` nulo | Usa algo de core (`$DB`, `get_string`, `context_system`): extrae la lógica pura a una clase propia, o prueba ese comportamiento en Behat o Playwright |
| Behat no encuentra las features de `tests/behat` | Behat solo lee features de componentes; el workflow las monta en `local_<PROJECT_BEHAT_COMPONENT>`. En local haz lo mismo o muévelas a un plugin |
| Behat: "profile chrome not found" | Falta `$CFG->behat_profiles` en `config.php` (ver `write-config.sh --behat`) y relanzar `behat/cli/init.php` |
| Playwright: timeout en `goto` | Moodle no llega a `networkidle`; usa `domcontentloaded` y espera un selector |
| Playwright: `strict mode violation` en `toBeVisible()` | El texto o heading existe más de una vez (header + sección, footer + tarjeta, `<p>` + `emptyTable` de DataTables). Acota el locator a un contenedor (`getByTestId(...).getByRole(...)`, `locator('.card .alert', { hasText })`) o usa `.first()` cuando el duplicado sea legítimo |
| Playwright: login redirige al IdP | Añade `?saml=off` al login (ya lo hace `auth.spec.ts`) o genera `storageState.json` a mano con `storage:save` |
| Playwright: tests autenticados se saltan | No existe `storageState.json`: ejecuta `npm run storage:login` |
| PowerShell: `No se permiten rutas UNC` / `EPERM mkdir C:\Windows\test-results` | Usa los scripts `npm run …` (pasan por `npm-invoke.cjs`) o una terminal WSL con ruta Linux |
| `install_database.php` no se encuentra | En Moodle 5.x está en la raíz (`MOODLE_DIR/admin/cli`), no en `public/`; usa `moodle-cli.sh` |
| El job clona el core aunque el repo ya es un Moodle | `moodle-env.sh` busca `public/lib/setup.php` o `lib/setup.php`; comprueba que el checkout los incluye |

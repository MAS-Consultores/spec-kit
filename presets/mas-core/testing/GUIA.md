# Guía de instalación y uso de los kits de testing

> **Spec Kit MAS:** este kit lo instala `specify init --stack <stack>`. Los archivos de proyecto
> (`.github/workflows/tests.yml`, `.github/scripts/`, `e2e/`) se escriben en la raíz solo si no existen;
> la copia completa, con ejemplos, queda en `.specify/testing/`. Reglas fijas del kit: runners
> `ubuntu-latest`, Node `@@NODE_VERSION@@` y Playwright con `screenshot`, `video` y `trace` en `'off'`.
> Revisa un proyecto con `python3 .specify/testing/check_testing_config.py` o con la skill
> `mas-testing-config`. Las secciones de "copiar" siguen valiendo para instalar el kit a mano.

Esta guía explica cómo copiar un kit a un proyecto, dejarlo corriendo en local y leer el resultado en GitHub Actions. El detalle de scripts, variables y casos raros sigue en el README de cada kit.

Los tres kits viven en este catálogo:

| Carpeta | Proyecto |
|---------|----------|
| `moodle/` | Moodle 5.x con plugins `local_*` y, si hace falta, una app PHP propia |
| `laravel-kit-tests/` | Laravel moderno, con o sin frontend |
| `cakephp2/` | CakePHP 2 (PHP 7.1, MySQL 5.7 sobre `ubuntu-latest`) |

La fuente de `report.py` es `shared/project/.github/scripts/report.py`. El instalador lo copia a `.github/scripts/report.py` de cada proyecto.

---

## 1. Qué problema resuelven

Cada kit es una plantilla. No es una aplicación. Se copia al repositorio del proyecto y, a partir de ahí, el pipeline y los ejemplos pasan a ser de ese proyecto.

El objetivo es el mismo en los tres stacks:

- Correr pruebas en capas, de la más barata a la más lenta.
- Fallar si el runner falló, si falta el reporte o si no se ejecutó ningún caso.
- Dejar un resumen legible en el Step Summary de GitHub, no solo un log.

---

## 2. Modelo común

### 2.1 Capas

| Capa | Qué prueba | Qué necesita | Cuándo corre |
|------|------------|--------------|--------------|
| Unitarios | Lógica aislada, sin base real ni navegador | PHP (y, en Laravel, Node solo si hay frontend o Vitest) | Siempre |
| Integración | La aplicación contra una base de datos | PHP + MySQL (o el motor que defina el stack) | Siempre en Laravel y CakePHP. **Moodle no tiene esta capa**: el kit no corre el PHPUnit del core; lo que necesita Moodle va en Behat o Playwright |
| End to end | Un navegador contra la app levantada | Node, Playwright y, en Moodle, también Behat si hay features | Solo si el repositorio trae specs o features |

El end to end espera a que las capas anteriores hayan pasado (en Moodle, solo unitarios). Si no hay specs, ese job se salta y el pipeline puede quedar verde con las otras capas.

### 2.2 Dónde vive cada pieza

En el proyecto destino, después de copiar:

| Pieza | Ruta | Para qué |
|-------|------|----------|
| Workflow | `.github/workflows/tests.yml` | Define jobs, versiones y variables |
| Scripts | `.github/scripts/` | Base de datos, arranque de la app, usuarios de prueba, resumen |
| Ejemplos | Según el stack | Primer caso de cada capa. Se borran cuando hay tests reales |
| Playwright | `e2e/` | Opcional. Es la única carpeta con `npm` de la suite de browser |

Los scripts van aparte del YAML a propósito. El workflow orquesta; la lógica repetible está en `.github/scripts/`.

### 2.3 Regla de cero tests

Si una capa existe y el job corre, tiene que ejecutar al menos un caso. Un JUnit vacío, un archivo de reporte que no se generó o un runner con error dejan el job en rojo.

Eso evita un pipeline verde que en realidad no probó nada. Los ejemplos del kit existen para que el primer push tenga al menos un caso. Cuando haya tests propios, los ejemplos se eliminan.

### 2.4 Resumen en GitHub

Al final de cada capa, `report.py` escribe en el Step Summary:

- resultado (pasó o falló)
- cuántos casos corrieron, cuántos quedaron bien, fallos, errores y skipped
- duración
- los primeros fallos, con archivo y línea cuando el reporte los trae
- avisos de tests saltados sin motivo y de tests que Playwright marca como inestables (pasaron solo en el reintento). En GitHub Actions también salen como anotaciones `::warning::`. No cambian el resultado del job

El mismo script devuelve error si el runner falló, si falta un JUnit esperado o si el conteo de casos es cero. El JUnit de PHPUnit no trae el motivo de un skip: para verlo, guarda la salida de PHPUnit con `--display-skipped` y pásala a `report.py --log`.

---

## 3. Qué kit usar

| Si el proyecto es… | Kit | Runner | PHP | Base en CI |
|--------------------|-----|--------|-----|------------|
| Moodle 5.x, plugins `local_*`, plugin único, o solo plugins más core clonado | `moodle/` | `ubuntu-latest` | 8.3 (Moodle 3: 7.4) | MySQL 8.4 (Moodle 3: 8.0) |
| Laravel (API, Breeze, Inertia, Vite) | `laravel/` | `ubuntu-latest` | 8.3 | MySQL 8.4 en integración y e2e; SQLite en memoria en unitarios |
| CakePHP 2 que se mantiene | `cakephp2/` | `ubuntu-latest` | 7.1 | MySQL 5.7 |

No se mezclan kits en un mismo repositorio. Un proyecto usa un workflow `tests.yml`.

Moodle 5.3 exige MySQL 8.4 o superior (y PHP 8.3 o superior). CakePHP 2 se queda en MySQL 5.7. En `ubuntu-latest` el service de MySQL 5.7 arranca con `--ulimit nofile=65536:65536`: sin ese límite, mysqld 5.7 hereda un `nofile` casi infinito del runtime de contenedores y se cuelga o se queda sin memoria al arrancar. Esas versiones no se suben “por actualizar” sin probar el proyecto.

---

## 4. Instalación: pasos comunes

Estos pasos valen para los tres. La sección del stack dice qué carpetas extra hay que copiar.

1. Elegir la carpeta del kit en este catálogo.
2. Copiar al repositorio del proyecto, manteniendo las rutas:
   - `.github/workflows/tests.yml` → `.github/workflows/tests.yml`
   - `.github/scripts/` → `.github/scripts/`
3. Dar permiso de ejecución a los scripts y dejar ese permiso en el commit:

   ```bash
   chmod +x .github/scripts/*.sh
   ```

   En CakePHP, también `Console/cake`.
4. Copiar `e2e/` solo si el proyecto va a tener Playwright. Si no se copia, el job de browser se salta.
5. Ajustar el bloque `env` de `tests.yml` y la lista `on.pull_request.branches`. Los valores por defecto alcanzan para un primer pipeline; lo que casi siempre cambia es la versión de PHP, las ramas y, si el login no es el del ejemplo, la ruta y el usuario de end to end.
6. Añadir al `.gitignore` de la raíz del proyecto:

   ```gitignore
   /reports/
   /e2e/node_modules/
   /e2e/test-results/
   /e2e/playwright-report/
   /e2e/storageState*.json
   ```

7. Borrar los archivos de ejemplo cuando existan tests reales. Hasta ese momento conviene dejarlos: sin ningún caso, el job falla.

Los archivos del kit usan fin de línea LF. Hace falta para que los `.sh` corran en el runner de Ubuntu. Cada kit trae un `.gitattributes` que fuerza LF; conviene copiarlo también si el repositorio destino no tiene uno.

---

## 5. Instalación por stack

### 5.1 Moodle

Copiar, además de `.github/`:

| Del kit | Al proyecto | Cuándo |
|---------|-------------|--------|
| `.github/ci-config-extra.php` | `.github/ci-config-extra.php` | Solo si el código necesita `$CFG` propios al arrancar |
| `tests/` | `tests/` | Tests de proyecto, fuera de un plugin |
| `plugin-template/local/ejemplo/` | `public/local/<plugin>/` | Como molde. Renombrar componente, clases y tag Behat |
| `e2e/` | `e2e/` | Si hay pantallas propias que no cubre Behat |

Añadir también al `.gitignore`:

```gitignore
/moodle-core/
```

El workflow detecta solo el layout:

| Cómo es el repositorio | Qué hace CI |
|------------------------|-------------|
| Ya es un Moodle (`public/lib/setup.php`, o `lib/setup.php` en 3.x/4.x) | No clona el core. Los plugins ya están en su sitio |
| Es un plugin único (`version.php` con `$plugin->component`) | Unitarios con `tests/phpunit.xml` de la raíz (aislado). Behat con `moodle-plugin-ci` (`plugin-ci-install.sh` con `--no-init`, todo en `$RUNNER_TEMP` fuera del checkout, sin `behat_faildump_path`); Playwright clona el core y copia el plugin a la carpeta de su tipo. Con Moodle 5.3 (PHPUnit 12) cada clase de test se llama igual que su archivo: usa `namespace local_x;` y `final class foo_test` |
| Solo trae `public/local/*` o una app propia | Clona `MOODLE_BRANCH` en `moodle-core` y copia ahí plugins y app |
| Es un único plugin, sin `public/local` | Usa `moodle-plugin-ci` solo para Behat |

Variables que suelen cambiar en `env`:

| Variable | Default | Cuándo tocarla |
|----------|---------|----------------|
| `MOODLE_BRANCH` | `MOODLE_503_STABLE` | Si el repo no es un Moodle completo y el core es otra rama |
| `PHP_VERSION` | `8.3` (Moodle 3: `7.4`) | Según el core |
| `CUSTOM_APP_DIR` | vacío | Ruta de una app que no es componente, por ejemplo `public/miportal` |
| `PROJECT_BEHAT_TAG` | `@project` | Si las features de `tests/behat` usan otro tag |
| `on.pull_request.branches` | `testing`, `master`, `main` | Las ramas que reciben PR (no hay disparador `push`) |

`DB_*`, `PORTAL_BASE_URL` y las claves `PORTAL_*` apuntan a un sitio desechable que el propio job instala. No son secretos del campus real.

Convenciones que Moodle exige y el kit ya respeta:

- Los archivos de test terminan en `_test.php`, no en `Test.php`.
- Una clase por archivo, con el mismo nombre que el archivo (PHPUnit 10+ lo exige). En un plugin, usa el namespace del componente: `namespace local_ejemplo; final class greeting_service_test`.
- Behat solo descubre features dentro de un componente (`<plugin>/tests/behat/`). Las de `tests/behat` las monta CI en un plugin temporal.
- La carpeta es `tests/behat`, en singular.

### 5.2 Laravel

Copiar, además de `.github/`:

| Del kit | Al proyecto | Cuándo |
|---------|-------------|--------|
| `tests/Unit/ExampleHelperTest.php` | `tests/Unit/` | Primer caso, o referencia para reemplazar |
| `tests/Feature/ExampleHealthTest.php` | `tests/Feature/` | Igual, para la capa HTTP |
| `examples/phpunit.suites.xml` | fusionar en `phpunit.xml` | Obligatorio: las suites tienen que llamarse `Unit` y `Feature` |
| `e2e/` | `e2e/` | Si hay flujos de navegador |

El `phpunit.xml` del proyecto (o `phpunit.xml.dist`) necesita estas suites, con esos nombres exactos:

```xml
<testsuite name="Unit">
    <directory>tests/Unit</directory>
</testsuite>
<testsuite name="Feature">
    <directory>tests/Feature</directory>
</testsuite>
```

Sin ese nombre, el job dice `Testsuite Unit not found` o la suite corre vacía y `report.py` lo marca como fallo.

Variables que suelen cambiar:

| Variable | Default | Cuándo tocarla |
|----------|---------|----------------|
| `PHP_VERSION` | `8.3` | Según `composer.json` |
| `NODE_VERSION` | `@@NODE_VERSION@@` | Fijo en el kit MAS: el mismo valor en `e2e/.nvmrc` y `engines` |
| `APP_NAME` / `VITE_APP_NAME` | `Laravel` | El nombre real, si los tests o Vite lo leen |
| `PORTAL_LOGIN_PATH` | `/login` | Si el login no es el de Breeze |
| `PORTAL_TEST_EMAIL` / `PORTAL_TEST_PASSWORD` | usuario fijo de CI | Tienen que coincidir con `create-playwright-users.php` |
| `on.pull_request.branches` | `testing`, `master`, `main` | Las ramas que reciben PR (no hay disparador `push`) |

`APP_KEY` del workflow es una clave fija de testing. Sirve para CI. No es la clave de producción.

El frontend es opcional. Si no hay `package.json`, los jobs no corren `npm install`. Si hay `package.json` pero no hay script `build`, integración y end to end no intentan compilar assets. Vitest solo corre si existe `vitest.config.ts`, `vitest.config.js` o `vitest.config.mts`.

### 5.3 CakePHP 2

Copiar, además de `.github/`:

| Del kit | Al proyecto | Cuándo |
|---------|-------------|--------|
| `examples/AllUnitTest.php` | `app/Test/Case/AllUnitTest.php` | Obligatorio. Sin este archivo el job de unitarios falla |
| `examples/Unit/ExampleHelperTest.php` | `app/Test/Case/Unit/` | Primer caso. La suite solo mira esa carpeta |
| `examples/PlaywrightSeedShell.php` | `app/Console/Command/PlaywrightSeedShell.php` | Si el end to end entra con un usuario |
| `e2e/` | `e2e/` | Si hay flujos de navegador |

`AllUnitTest` arma la suite con todo lo que haya en `app/Test/Case/Unit/`. Integración sigue siendo `AllTests` (fixtures y base real), que el proyecto Cake ya trae o debe traer.

Variables que suelen cambiar:

| Variable | Default | Cuándo tocarla |
|----------|---------|----------------|
| `PHP_VERSION` | `7.1` | Dejarlo salvo que el proyecto ya esté probado en otra 7.x |
| `DB_NAME` | `cakephp_test` | Si la app espera otro nombre |
| `PORTAL_LOGIN_PATH` | `/users/login` | La ruta real del formulario |
| `PORTAL_TEST_USER` / `PORTAL_TEST_PASSWORD` | usuario fijo de CI | Tienen que coincidir con el seed |
| `on.pull_request.branches` | `testing`, `master`, `main` | Las ramas que reciben PR (no hay disparador `push`) |

El usuario de Playwright conviene crearlo con el shell de Cake, no con un `INSERT` a mano. El shell pasa por el hashing y el `beforeSave` de la app. `create-playwright-users.php` llama a `PlaywrightSeed` si el shell está copiado. El `INSERT` con `md5` que usa como respaldo casi nunca coincide con la autenticación real.

Si el end to end necesita tablas antes del seed, en el job `e2e` de `tests.yml` se descomenta la línea de schema (viene indicada junto a `schema create`).

---

## 6. Uso en local

CI instala PHP, base y navegador solo. En la máquina hacen falta las herramientas de la capa que se quiera correr. No hace falta levantar las tres para probar un cambio chico: unitarios alcanza para lógica pura.

### 6.1 Unitarios e integración (en Moodle, solo unitarios)

**Moodle — unitarios** (sin core ni base):

```bash
vendor/bin/phpunit -c tests/phpunit.xml
vendor/bin/phpunit -c public/local/<plugin>/tests/phpunit.xml
```

Si el repositorio no tiene `composer.json`, PHPUnit se instala aparte (`composer global require "phpunit/phpunit:$PHPUNIT_CONSTRAINT"`: `^12` en Moodle 5.3, que pide PHP 8.3 o superior; `^9.6` en Moodle 3).

**Moodle — sin integración**: el kit no corre el PHPUnit del core (`admin/tool/phpunit/cli/init.php`). Lo que necesita `$DB`, capabilities o eventos se prueba en Behat (sección 6.3) o Playwright.

**Laravel:**

```bash
php artisan test --testsuite=Unit
php artisan test --testsuite=Feature
```

Unitarios usan SQLite en memoria cuando se lanzan como en CI (`DB_CONNECTION=sqlite` y `DB_DATABASE=:memory:`). Feature tests necesitan MySQL, migraciones y, si la vista usa Vite, el build (`npm run build`) o `withoutVite()` en el test.

**CakePHP 2:**

```bash
./Console/cake test app AllUnit
./Console/cake test app AllTests
```

`AllUnit` no usa MySQL. `AllTests` sí: hace falta el `database.php` de pruebas (en CI lo escribe `write-database-config.sh`).

### 6.2 Playwright

La forma de lanzarlo es la misma en los tres kits. Lo que cambia es cómo se levanta la aplicación y con qué usuario.

Desde `e2e/`:

```bash
cd e2e
npm install
npm run playwright -- install chromium
```

Dejar la app arriba en la URL que se va a usar y generar la sesión una vez:

```bash
export PORTAL_BASE_URL="http://127.0.0.1:8000"
PORTAL_TEST_USER=usuario PORTAL_TEST_PASSWORD=clave npm run storage:login
npm test
```

En Laravel el usuario es un email: `PORTAL_TEST_EMAIL` y `PORTAL_TEST_PASSWORD`. En Moodle y CakePHP es `PORTAL_TEST_USER`.

Comandos útiles, todos dentro de `e2e/`:

| Comando | Qué hace |
|---------|----------|
| `npm test` | Corre la suite |
| `npm run test:headed` | Igual, con el navegador visible |
| `npm run playwright -- test tests/example.spec.ts` | Un solo spec |
| `npm run storage:login` | Entra con el usuario de entorno y guarda `storageState.json` |
| `npm run storage:save -- "http://127.0.0.1:8000/"` | Abre el navegador para iniciar sesión a mano (también vale si hay SAML) y guarda la sesión al cerrarlo |

Hay que usar `npm run …`, no llamar a Playwright suelto desde PowerShell si la ruta es UNC (`\\wsl.localhost\...`). Esos scripts fijan el directorio en `e2e/` y evitan que los resultados terminen en `C:\Windows`.

Cómo levantar la app para que Playwright tenga a quién hablarle:

| Stack | Arranque local | URL por defecto del kit |
|-------|----------------|-------------------------|
| Moodle | El sitio ya instalado, o `php -S 127.0.0.1:8001 -t public` | `http://127.0.0.1:8001` |
| Laravel | `php artisan serve` | `http://127.0.0.1:8000` |
| CakePHP 2 | `php -S 127.0.0.1:8000 -t app/webroot` | `http://127.0.0.1:8000` |

Antes del login automático, el usuario tiene que existir. En CI lo crea el script del kit. En local:

| Stack | Cómo crear el usuario |
|-------|------------------------|
| Moodle | El mismo `.github/scripts/create-playwright-users.php` contra el sitio local, o un usuario que ya exista. Los usernames del script tienen que coincidir con `ACCOUNTS` en `e2e/tests/auth.spec.ts` |
| Laravel | `.github/scripts/create-playwright-users.php` después de `migrate`. Si el modelo no es `App\Models\User`, se adapta ese archivo |
| CakePHP 2 | `./Console/cake PlaywrightSeed` después de copiar el shell |

Los specs de ejemplo (`example.spec.ts`, `auth.spec.ts`) se reemplazan por una spec por pantalla. El login queda en `auth.spec.ts`; el resto usa la sesión guardada (`authedTest` en `helpers.ts`).

En CI, el proyecto `chromium` espera a que `setup` termine el login. En local, si ya existe `storageState.json`, se puede correr directo. Si no existe, los tests autenticados se saltan: hay que lanzar `npm run storage:login` antes.

### 6.3 Behat (solo Moodle)

Behat cubre pantallas que ya hablan el idioma de Moodle (`I log in as`, navegación del core, generadores). Playwright cubre la UI propia. Se puede usar uno, los dos o ninguno.

En local, con ChromeDriver y el sitio sirviendo la misma URL que `behat_wwwroot`:

```bash
chromedriver --port=4444 --url-base=/wd/hub
php -S 127.0.0.1:8000 -t public
php public/admin/tool/behat/cli/init.php
php public/admin/tool/behat/cli/run.php --profile=chrome --tags="@local_ejemplo"
```

Cada feature de plugin empieza con `@local_<plugin>`. Las de proyecto, con `@project` (o el valor de `PROJECT_BEHAT_TAG`). `config.php` necesita `$CFG->behat_wwwroot`, `behat_prefix`, `behat_dataroot` y `behat_profiles`. Esos valores están armados en `write-config.sh` para CI; en local se copian al `config.php` de desarrollo.

---

## 7. Qué hace el pipeline

El archivo es `.github/workflows/tests.yml`. Corre en pull request hacia `testing`, `master` y `main`, y cuando alguien lo dispara a mano. No corre en push.

Junto a él, `specify init` (con una integración distinta de `none`) deja activos en `.github/workflows/` los gates de MAS con el mismo disparador: `pr-hygiene.yml`, `security.yml` y `conventional-commits.yml`. Este último valida que el título del PR y cada commit sigan Conventional Commits; el hook local `commit-msg` (`.specify/templates/githooks/commit-msg`) sigue valiendo para atraparlo antes del push.

Orden:

1. **Unitarios** y **integración** corren en paralelo (Moodle: solo unitarios).
2. Un job corto mira si hay features (Moodle) o specs de Playwright.
3. **End to end** corre solo si ese job encontró algo, y solo si las capas anteriores pasaron.

En Moodle hay dos jobs de browser: Behat (`e2e`) y Playwright (`e2e_playwright`). En Laravel y CakePHP hay uno solo, Playwright (`e2e`).

Cada job con base levanta MySQL como service, crea una base vacía y no reutiliza datos de nadie. Moodle además instala el sitio con `install_database.php`. Laravel corre `php artisan migrate`. CakePHP escribe `database.php` y, si se descomentó, crea el schema.

Al terminar, el job sube artefactos: `reports/`, y en Playwright también `test-results/junit.xml`, `playwright-report/` y el log del servidor. Ningún job guarda capturas ni video: Playwright tiene `screenshot`, `video` y `trace` en `'off'`, y Behat corre sin `$CFG->behat_faildump_path` ni `--dump`. Sirven cuando el resumen no alcanza para ver el fallo.

### 7.1 Qué mirar en el primer push

En la pestaña del workflow, el Step Summary de cada job debería mostrar el bloque `Tests — <stack> / <capa>`.

Comprobar:

- Unitarios e integración aparecen siempre (en Moodle, unitarios).
- End to end aparece solo si se copió `e2e/` (y, en Moodle, Behat solo si hay `*.feature`).
- Ningún resumen dice que no se ejecutó ningún test.
- Un fallo de prueba deja el job rojo y lista el caso. Un fallo de arranque (base, `config.php`, bootstrap) también deja el job rojo, aunque no haya casos en el JUnit.

---

## 8. Qué adaptar en el proyecto

Lo común, en este orden:

1. Ramas de `on.pull_request.branches`.
2. Versión de PHP (y de Node, si hay frontend).
3. Ruta de login y usuario de end to end, sincronizados con el script que siembra ese usuario.
4. Selectores de `e2e/tests/auth.spec.ts` si el formulario no es el del ejemplo (Breeze en Laravel, `/users/login` en Cake, login de Moodle con `?saml=off`).
5. Borrar `example_*` cuando cada capa tenga casos propios.

Por stack, lo que no viene resuelto:

| Stack | Adaptar |
|-------|---------|
| Moodle | `MOODLE_BRANCH` y `CUSTOM_APP_DIR` si aplica. `$CFG` extra en `ci-config-extra.php`. `project_seed()` y la lista `$accounts` de Playwright. Tag `@local_<plugin>` en cada feature. Textos del smoke de `tests/behat` |
| Laravel | Suites `Unit` y `Feature` en `phpunit.xml`. Modelo de usuario dentro de `create-playwright-users.php` si no es `App\Models\User`. Selectores si el login no es Breeze |
| CakePHP 2 | `AllUnitTest.php` en `app/Test/Case/`. Casos en `Test/Case/Unit/`. `PlaywrightSeedShell` y, si hace falta, el comando de schema en el job e2e. Selectores del formulario de login |

Las claves `Playwright123!` y `Admin123!` son de un sitio que el job crea y destruye. No hay que guardarlas como secretos ni reutilizarlas en un entorno real.

---

## 9. Problemas frecuentes

Estos aparecen en más de un stack.

| Qué se ve | Qué hacer |
|-----------|-----------|
| El resumen dice que no se ejecutó ningún test | La suite está vacía, el nombre no coincide (`Unit`, `Feature`, `AllUnit`) o el archivo de test no sigue la convención del stack |
| PowerShell: rutas UNC o resultados en `C:\Windows` | Correr con `npm run …` dentro de `e2e/` |
| El job de Playwright no arranca y se queja del cache de npm | Falta `e2e/package-lock.json`. El workflow igual puede instalar con `npm install`. El cache solo se activa si ese lockfile existe |
| Login de end to end hace timeout | La app no está en `PORTAL_BASE_URL`, la ruta no es `PORTAL_LOGIN_PATH`, o el usuario no se sembró |
| Tests autenticados se saltan en local | No está `e2e/storageState.json`. Correr `npm run storage:login` |
| Un script `.sh` falla con `\r` o `pipefail` | El archivo se guardó con fin de línea Windows. Volver a dejarlo en LF |

### Moodle

| Qué se ve | Qué hacer |
|-----------|-----------|
| `install_database.php` pide MySQL 8.4 | La imagen del service tiene que ser `mysql:8.4` en Moodle 5.x, o bajar `MOODLE_BRANCH` si el core es anterior |
| La init de Behat aborta por locale | Falta `en_AU.UTF-8`. En CI el workflow lo genera. En local, revisar `locale -a` |
| PHPUnit: `No tests executed` en un plugin | El archivo no termina en `_test.php` o el `phpunit.xml` aislado no lista la carpeta |
| Behat no ve `tests/behat` | Esas features tienen que vivir en un componente. CI las monta solo; en local hay que hacer lo mismo o moverlas a un plugin |
| El login de Playwright se va al IdP | `auth.spec.ts` ya entra por `/login/index.php?saml=off`. Si no alcanza, generar la sesión a mano con `storage:save` |
| Playwright: `strict mode violation` | El texto está repetido en la página. Acotar el locator a un contenedor |

### Laravel

| Qué se ve | Qué hacer |
|-----------|-----------|
| `Testsuite Unit not found` | Fusionar `examples/phpunit.suites.xml` en el `phpunit.xml` del proyecto |
| Feature falla por assets de Vite | El job de integración hace `npm run build` si el script existe. En un test concreto se puede usar `withoutVite()` |
| `App\Models\User` no existe | Adaptar `create-playwright-users.php` al modelo real |

### CakePHP 2

| Qué se ve | Qué hacer |
|-----------|-----------|
| Falta `AllUnitTest` | Copiar `examples/AllUnitTest.php` a `app/Test/Case/` |
| Cero tests en unitarios | No hay nada en `app/Test/Case/Unit/` |
| MySQL 5.7 no arranca | Revisa que el service tenga `--ulimit nofile=65536:65536` en `options` (el kit ya lo trae) |
| El login falla después del seed | Usar `PlaywrightSeedShell`. El `INSERT` con `md5` no respeta el hash de Cake |
| `Console/cake` no aparece | El layout no es el estándar. Revisar qué detecta `cake-env.sh` |
| `ext-mcrypt` en Composer | El workflow ya instala con `--ignore-platform-req=ext-mcrypt` |

---

## 10. Checklist del primer pipeline

- [ ] Copiar `.github/workflows/tests.yml` y `.github/scripts/`.
- [ ] `chmod +x .github/scripts/*.sh` (y `Console/cake` en CakePHP 2).
- [ ] Copiar ejemplos de la capa que corresponda y, en Laravel, las suites `Unit` y `Feature`.
- [ ] Copiar `e2e/` solo si va a haber Playwright.
- [ ] Ajustar ramas, PHP y, si aplica, login y usuario de end to end.
- [ ] Completar `.gitignore` (`reports/`, salidas de Playwright y, en Moodle, `moodle-core/`).
- [ ] Correr en local la capa que se haya tocado.
- [ ] Primer push: Step Summary de unitarios e integración (Moodle: unitarios), sin la frase de cero tests.
- [ ] Si hay browser: el job de end to end corre y el resumen cuenta casos. Si no hay specs, ese job figura como saltado y el resto puede quedar verde.
- [ ] Cuando haya tests reales, borrar los `example_*` (y `local/ejemplo` en Moodle).

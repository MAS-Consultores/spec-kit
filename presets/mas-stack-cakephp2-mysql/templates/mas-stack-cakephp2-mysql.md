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

`specify init` (any integration except `none`) installs
`.github/workflows/conventional-commits.yml` from
`.specify/templates/ci/conventional-commits.yml`. It runs on pull requests to
`testing`, `master` and `main` (opened, edited, synchronize, reopened), has
`permissions: contents: read` and checks the pull request title and every
commit from the merge base to HEAD with `check-commit-msg.sh`. A later
`specify init` refreshes it only when you did not edit it.

## Higiene y código limpio

Incluye la base mas-core (principios XII y XIII). Legacy: PHPMD y jscpd informan sobre el diff, con baseline. phpcs bloquea hallazgos en líneas agregadas (`check-static.sh`, `.specify/templates/phpcs.xml`: convenciones de CakePHP 2, tabs, llaves K&R, `_` en miembros protegidos, más las reglas de PSR-12 compatibles). También bloquean datos versionados, `Auth->allow()` nuevo sin justificación, permisos por ID de usuario y archivos basura. `check-base-branch` exige `master` desde `testing` o `hotfix/*`. Más de 300 líneas sin tests informan y piden Validación manual.

## APIs nativas y código limpio

Aplica los principios VII, VIII y XIII de la constitución. El plan registra lo elegido en la tabla **Design & Code Quality**.

- Texto y slugs: `Inflector::slug($texto, '-')` (usa el mapa de transliteración de CakePHP) y `CakeText`. No se escribe un mapa propio con `strtr`.
- Textos visibles: `__()` / `__d()` en vistas, flash y mensajes de `$validate`. Nada de "Hola" ni "Usuario o clave incorrectos" en duro.
- Acceso: cada controlador declara lo público con `$this->Auth->allow()` en su propio `beforeFilter`. `AppController` no pregunta por `$this->name` de una subclase.
- Configuración en un solo lugar: el hasher de contraseñas se define una vez (el mismo para `AuthComponent` y para `User::beforeSave`).
- Validación en el modelo: limpieza en `beforeValidate` y reglas en `$validate`, cada una con su mensaje. Un username con UTF-8 inválido tiene su propia regla ("codificación inválida"), no termina en "El usuario es obligatorio".
- Código muerto: un método de `app/Lib` que solo usan los tests (por ejemplo `TextUtil::slug`) se borra o lo usa un controlador, modelo o vista en el mismo PR. La lógica de presentación va en un Helper o en la vista, no en una utilidad.
- Comentarios del código de producción: explican el porqué. Nada de historial de bugs, "FR-xxx" ni "lo cubre tal test"; eso va al commit, al changelog o a la spec. Los tests sí nombran el `FR-xxx` que cubren (es el mapeo de requisitos que pide XIII), pero tampoco llevan historial.

## Controles de seguridad nativos

Aplica el principio I de la constitución. El plan llena la tabla **Security Controls** con una fila por punto de entrada y una por control base (1 a 9), cada una con su test del camino denegado o `N/A` con la razón. La deuda de seguridad del código existente (salt en el repo, `debug` 2, sin CSRF) va además en "Inherited problems left untouched" con categoría `security`, salvo que la spec la corrija.

1. **Acceso, denegado por defecto**: `AuthComponent` va en `AppController::$components` con `'authorize' => array('Controller')` e `isAuthorized()`. No hay `allow()` global: cada controlador declara lo público con `$this->Auth->allow('login')` en su `beforeFilter()`. Test: `testAction()` sin sesión redirige al login, y un usuario sin permiso queda denegado.
2. **CSRF y métodos seguros**: `SecurityComponent` va en `$components` con `csrfCheck` activo, y `FormHelper` genera los tokens. El logout y todo cambio de estado se aceptan solo por POST con `$this->request->allowMethod('post')` o `$this->Security->requirePost('logout')`, y la vista usa `$this->Form->postLink()`. Ningún controlador apaga `csrfCheck` o `validatePost`, descarga `Security` ni usa `unlockedActions`; Semgrep lo bloquea, y la única excepción es un endpoint de máquina con su propia auth, con `nosemgrep` y la razón en el plan. Test: el POST sin token termina en el blackhole (400) y el GET a `logout` se rechaza.
3. **Validación de entrada**: las reglas van en `$validate` del modelo, cada una con su mensaje `__()`, y la limpieza en `beforeValidate()`. El esquema MySQL usa `utf8mb4` (Schema o migración versionada) y `database.php` usa `'encoding' => 'utf8mb4'`, para que lo que la validación acepta se pueda guardar.
4. **Escape de salida**: `h()` en cada valor dinámico de vistas, elements, layouts y correos. `Sanitize` está deprecado y no sirve como escape de salida.
5. **Secretos y flags**: `Security.salt`, `Security.cipherSeed` (`getenv('CAKE_SECURITY_SALT')`, `getenv('CAKE_CIPHER_SEED')`, los nombres que genera `cake-env.sh` en CI) y las credenciales de `database.php` se leen con `getenv()`, y la app falla si faltan. `core.php` no trae valores reales. `debug` sale del entorno (`Configure::write('debug', (int)getenv('CAKE_DEBUG'))`) y vale 0 por defecto. Con `debug` 0 el `Pages/home.ctp` del starter da 404: no se reruta `/` por eso (cambia el reverse routing de los redirects); el health check de `serve-app.sh` acepta cualquier HTTP < 500, y `CAKE_HEALTH_PATH` apunta a otra ruta si hace falta.
6. **Cookies de sesión**: `Configure::write('Session', ...)` con `session.cookie_secure` en 1 (fuera del desarrollo local con HTTP) y `session.cookie_httponly` en 1. `SameSite=Lax` va en `session.cookie_samesite` desde PHP 7.3; en PHP 7.1 va en `session.cookie_path` como `/; samesite=Lax`. Con HTTPS, `Session.cookie` usa el prefijo `__Host-`. `AuthComponent::login()` renueva la sesión. Test: el `Set-Cookie` del login lleva esos flags.
7. **Throttling del login**: un contador por usuario e IP en `Cache` con TTL (en un Component o en `UsersController::login`). Al pasar el límite, la respuesta es la misma de un login fallido. Test: el intento N+1 se rechaza aunque la clave sea correcta.
8. **Sin fuga de errores**: `debug` 0 en producción, así que `ErrorHandler` muestra la página genérica. Nada de `pr()`, `debug()` ni `var_dump` en el código de producción.
9. **Registro de seguridad**: `CakeLog::write('security', ...)` en el login fallido, en el throttle, en el `blackHoleCallback` del `SecurityComponent` y en las denegaciones de `isAuthorized()`, sin la contraseña.

**Gate automático (SAST y secretos).** `.specify/scripts/bash/check-security.sh` (o `powershell/check-security.ps1`) corre Semgrep con `.specify/semgrep/mas-security-cake.yml`, `mas-hygiene.yml` y los paquetes p/php, p/owasp-top-ten, más gitleaks; CI lo corre en `.github/workflows/security.yml`. Bloquea un hallazgo ERROR/HIGH o un secreto nuevo en el diff del PR (`--base <merge-base>`); el escaneo completo está en modo `report (stack legado: el escaneo completo informa; el diff del PR bloquea)`. Reglas del stack: `Auth->allow()` nuevo, `query()` concatenado, eco sin `h()` en `.ctp`, `Security.salt`/`cipherSeed` literales, `debug` > 0 literal, logout sin POST, `AppController` sin `SecurityComponent`, `csrfCheck`/`validatePost` en `false`, `Security` descargado y `unlockedActions`. Un falso positivo se marca en la línea con `// nosemgrep: <regla> -- motivo` (o `gitleaks:allow`) y se justifica en el PR; no se borra la regla. Excepción conocida: el aviso `tainted-filename` (registro p/php) en `app/webroot/index.php:92` es código del framework (el front controller de CakePHP 2 para el servidor embebido de PHP compara `$_SERVER['PHP_SELF']` con un archivo bajo `WWW_ROOT`); queda como WARNING, sin `nosemgrep`, porque ese archivo no se edita.

## Testing automático

`specify init --stack cakephp2-mysql` instala el kit de `mas-core/testing`: `.github/workflows/tests.yml`, `.github/scripts/` y `e2e/` (solo los archivos que no existían). La copia completa, los ejemplos y `kit.json` quedan en `.specify/testing/`. Capas: unitarios con `AllUnit` (CakeTestCase) → integración con MySQL 5.7 (`AllIntegration` si existe) → Playwright si hay specs en `e2e/`. MySQL 5.7 corre en `ubuntu-latest` con `--ulimit nofile=65536:65536`. Reglas: Node 26.13.1, runners `ubuntu-latest`, Playwright sin screenshots, video ni trace, y cero tests en una capa obligatoria = rojo. Revisa con `python3 .specify/testing/check_testing_config.py` o la skill `mas-testing-config`.

Reglas de tests del principio V para este stack (legacy, sin reescribir módulos fuera de la spec):

- Cada criterio de aceptación tiene al menos un test automatizado. Si el código tocado no se puede aislar, la spec lo justifica y la sección "Validación manual" del PR describe los pasos. Lógica de modelos, componentes y helpers va en `app/Test/Case/Unit/` (`AllUnit`). Lo que necesita MySQL va en integración con fixtures de CakePHP (`$fixtures`). Playwright cubre solo los flujos críticos.
- Los datos de prueba salen de fixtures versionados y de `PlaywrightSeedShell` para el e2e. No se copian datos de producción.
- Cada acción nueva en `Auth->allow()` o regla de `isAuthorized()` tiene un test que verifica el acceso denegado y el permitido.
- Un bug corregido lleva primero un test que lo reproduce, cuando el código tocado lo permite.
- `markTestSkipped()` lleva el motivo y no cuenta como cobertura. Un test que pasa solo con el reintento de Playwright es inestable: se corrige o se reemplaza.

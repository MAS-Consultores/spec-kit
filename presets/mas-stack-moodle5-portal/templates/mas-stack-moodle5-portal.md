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

`specify init` (any integration except `none`) installs
`.github/workflows/conventional-commits.yml` from
`.specify/templates/ci/conventional-commits.yml`. It runs on pull requests to
`testing`, `master` and `main` (opened, edited, synchronize, reopened), has
`permissions: contents: read` and checks the pull request title and every
commit from the merge base to HEAD with `check-commit-msg.sh`. A later
`specify init` refreshes it only when you did not edit it.

## Higiene y código limpio

Incluye la base mas-core. El core de Moodle en `public/` se excluye del presupuesto. Los plugins propios usan `moodle-plugin-ci`; phpcs bloquea hallazgos en líneas agregadas de los plugins propios (`check-static.sh`, `.specify/templates/phpcs.xml`: `moodle-extra` más los agregados MAS). Un upgrade de core no se mezcla con cambios funcionales. PHPMD y jscpd bloquean solo líneas nuevas.

## APIs nativas y código limpio

Aplica los principios VII, VIII y XIII de la constitución. El plan registra lo elegido en la tabla **Design & Code Quality**.

- Texto y slugs: `core_text::specialtoascii()`, `core_text::strtolower()` y `clean_param($valor, PARAM_ALPHANUMEXT)`. No se escribe un mapa propio de transliteración (`slugify("São")` daba `s-o`).
- Textos visibles: `get_string('clave', 'local_x', $a)` con placeholder, en `lang/en/` y en el idioma del producto. Nada de `'Hola'` en duro, tampoco en una clase "pura".
- Acceso: capability en `db/access.php` sin el arquetipo `guest` y `require_capability()` en el contexto que corresponde, después de `require_login()` (sin autologin de invitado). No se arma la regla a mano con `isguestuser()` + `redirect()`.
- Tests del camino denegado. El kit no corre el PHPUnit del core, y Behat no puede probar bien una denegación por `require_capability()`: el usuario sin permiso (por ejemplo el invitado, cuando la capability no tiene el arquetipo `guest`) ya no se redirige al login, ve la página de excepción de Moodle y el paso de Behat falla. Por eso:
  - la denegación se cubre con un spec de Playwright que entra como invitado o con un usuario sin el rol y comprueba la página de error (estado y texto de `nopermissions`, el mensaje de `required_capability_exception`), no una redirección;
  - si la decisión de acceso tiene lógica propia además de la capability, esa lógica vive en una clase pura con su test unitario aislado;
  - Behat queda para el anónimo redirigido al login y para los caminos permitidos. No se borra la cobertura en navegador del camino denegado, y el plan dice qué spec la cubre.
- No se agrega un parámetro como `$preventredirect` a la API de producción para los tests.
\1 Una tabla o campo nuevo en `db/install.xml` de un plugin que ya existe lleva su paso en `db/upgrade.php` (`xmldb_<plugin>_upgrade()`, `$dbman->create_table()` y `upgrade_plugin_savepoint()` con la versión nueva de `version.php`): `install.xml` solo vale para instalaciones nuevas. Lo revisa `check-moodle-upgrade`. Una clase de `classes/local/` que solo usan los tests (por ejemplo una consulta `stats`) es código muerto: se borra o la usa una página, tarea o web service en el mismo PR.
- Errores: UTF-8 inválido se detecta con `mb_check_encoding()` (o `clean_param(..., PARAM_TEXT)` si limpiar es lo correcto) y tiene su propio resultado. No se esconde con `preg_replace(...) ?? ''`.
- Comentarios del código de producción: explican el porqué. Nada de "Bug corregido (FR-xxx)", "en v1…" ni "la usan Behat y Playwright"; eso va al commit, al changelog o a la spec. Los tests sí nombran el `FR-xxx` que cubren (es el mapeo de requisitos que pide XIII), pero tampoco llevan historial.
- Moodle 5: la hora se toma de `\core\di::get(\core\clock::class)` cuando el código depende del tiempo, para poder fijarla en los tests sin parámetros extra.

## Controles de seguridad nativos

Aplica el principio I de la constitución. El plan llena la tabla **Security Controls** con una fila por punto de entrada y una por control base (1 a 9), cada una con su test del camino denegado o `N/A` con la razón. La deuda de seguridad que se deja va también en "Inherited problems left untouched" con categoría `security`.

1. **Acceso, denegado por defecto**: cada página, script AJAX, función externa, tarea y CLI llama a `require_login()` (con `require_login(null, false)` para no aceptar el invitado automático) y luego a `require_capability('local_x:cap', $context)` en el contexto correcto. Las funciones externas usan `self::validate_context()` y `require_capability()` dentro de `execute()`. La capability se declara en `db/access.php` sin el arquetipo `guest`. Solo es pública la página que el plan lista como pública. Test: Playwright con el invitado o un usuario sin rol en la página de error (`nopermissions`), y Behat para el anónimo redirigido al login.
2. **CSRF y métodos seguros**: los formularios usan `moodleform`, que agrega y valida `sesskey`. Una acción fuera de un formulario se ejecuta solo con `data_submitted()` y `require_sesskey()` (o `confirm_sesskey()`), y su botón o enlace lleva `sesskey()`. Ningún cambio de estado corre por GET sin `sesskey`. El logout es del core. Test: Playwright manda la acción sin `sesskey` (`page.request`) y comprueba el error `invalidsesskey` y que el dato no cambió.
3. **Validación de entrada**: `required_param()` y `optional_param()` con el `PARAM_*` más estricto que sirva (`PARAM_RAW` necesita una razón en el plan), `clean_param()`, `validation()` del `moodleform` y `execute_parameters()` en las funciones externas. Cada rechazo tiene su `get_string()`.
4. **Escape de salida**: `s()` para texto plano, `format_string()` y `format_text()` con el contexto, `html_writer` y `$OUTPUT`. En Mustache se usa `{{ }}`; `{{{ }}}` solo con HTML ya pasado por `format_text()`.
5. **Secretos y flags**: credenciales y claves viven en el `config.php` del sitio o en settings del plugin (`admin_setting_configpasswordunmask`), nunca en el repositorio del plugin. El plugin no fuerza `$CFG->debug` ni `$CFG->debugdisplay`.
6. **Cookies de sesión**: las emite el core. La fila nombra la configuración del sitio (`$CFG->cookiesecure` en producción con HTTPS y `$CFG->cookiehttponly`); solo el desarrollo local con HTTP puede tenerla apagada. Si el plugin crea cookies propias, llevan `secure` en producción, `httponly` y `samesite`.
7. **Throttling del login (obligatorio)**: el login es del core, pero la fila nunca queda `N/A`. El bloqueo del core se activa con `lockoutthreshold` (más `lockoutwindow` y `lockoutduration`) en `config.php` del sitio o en la configuración de administración, y el plan dice dónde y con qué valores. El plugin lo hace visible con un chequeo de la Check API (`<plugin>_security_checks()` en `lib.php`) que falla cuando `lockoutthreshold` es 0. Test: Behat con `the following config values are set as admin:` (`lockoutthreshold` 3), tres logins con clave mala y un cuarto con la clave correcta que tampoco entra, más un escenario del administrador en el reporte de chequeos de seguridad (`report/security`) que muestra el chequeo en error con el valor en 0. Un endpoint propio que valide credenciales o tokens necesita además su propio límite y su test.
8. **Sin fuga de errores**: errores con `moodle_exception` y una clave de idioma. `debugging()` es para desarrollo (`DEBUG_DEVELOPER`) y no muestra datos sensibles. Producción con `debugdisplay` en 0. Nada de `var_dump`, `print_r` ni `die($e->getMessage())`.
9. **Registro de seguridad**: las acciones administrativas y los cambios de permisos o datos emiten un evento propio (`\local_x\event\...`, que extiende `\core\event\base`). Los logins fallidos y las denegaciones los registra el core. Test: Behat hace la acción y el administrador ve el evento en los logs del sitio (`report/log`).
10. **Portal multi-institución**: cada capability se revisa en el contexto de la institución, categoría o cohorte activa, nunca asumiendo un contexto global de administrador. Reportes y exportaciones filtran por ese contexto antes de cada lote. Test: un usuario de otra institución queda denegado.

**Gate automático (SAST y secretos).** `.specify/scripts/bash/check-security.sh` (o `powershell/check-security.ps1`) corre Semgrep con `.specify/semgrep/mas-security-moodle.yml`, `mas-hygiene.yml` y los paquetes p/php, p/owasp-top-ten, más gitleaks; CI lo corre en `.github/workflows/security.yml`. Bloquea un hallazgo ERROR/HIGH o un secreto nuevo en el diff del PR (`--base <merge-base>`); el escaneo completo está en modo `block`. Reglas del stack: página con `config.php` sin `require_login`, sin `require_capability`/`has_capability`, `$_GET`/`$_POST`/`$_REQUEST`/`$_COOKIE`, `PARAM_RAW` (aviso), eco de variable sin `s()`/`format_string()`, SQL de `$DB` concatenado, cambio de estado sin `require_sesskey()`, `debug` forzado. Un falso positivo se marca en la línea con `// nosemgrep: <regla> -- motivo` (o `gitleaks:allow`) y se justifica en el PR; no se borra la regla.

## Testing automático

`specify init --stack moodle5-portal` instala el kit de `mas-core/testing`: `.github/workflows/tests.yml`, `.github/scripts/` y `e2e/` (solo los archivos que no existían). La copia completa, los ejemplos y `kit.json` quedan en `.specify/testing/`. Capas: unitarios sin Moodle (PHPUnit aislado) → Behat de Moodle (`moodle-plugin-ci` en un repo de plugin único, MOODLE_503_STABLE, PHP 8.3, MySQL 8.4) → Playwright contra `php -S`. El kit no corre el PHPUnit del core (`advanced_testcase`). Detecta `public/` (Moodle 5.1+), Moodle clásico o solo plugins `local_*`; la app propia va en `CUSTOM_APP_DIR`. Reglas: Node 26.13.1, runners `ubuntu-latest`, Playwright sin screenshots, video ni trace, Behat sin capturas de fallo (sin `$CFG->behat_faildump_path` ni `--dump`), y cero tests en una capa obligatoria = rojo. Revisa con `python3 .specify/testing/check_testing_config.py` o la skill `mas-testing-config`.

Reglas de tests del principio V para este stack:

- Cada criterio de aceptación tiene al menos un test. La lógica pura (cálculos, validaciones, transformaciones) va en unitarios sin Moodle (`tests/unit/` y `public/local/<plugin>/tests/` con su `phpunit.xml`). Lo que usa la API, la base de datos o las capabilities de Moodle se prueba en Behat (caminos permitidos y flujos críticos) o en Playwright (caminos denegados, UI propia y flujos que Behat no cubre); el kit no corre el PHPUnit del core.
- Los datos de prueba se crean con los pasos `the following "..." exist` de Behat (usan los generadores de Moodle y los del plugin en `tests/generator/`) o con `create-playwright-users.php` para Playwright. No se usan usuarios, cursos ni correos reales, ni se depende de IDs fijos.
- Cada `require_capability()`, `require_login()` o regla de visibilidad nueva tiene un test con un rol permitido y otro sin permiso. Las funciones externas (web services) nuevas tienen un test que valida parámetros y estructura de retorno (Playwright con `page.request` a `lib/ajax/service.php`, o un unitario aislado de la clase que arma la respuesta).
- Cálculos de calificaciones, fechas o plazos se prueban con casos límite: redondeo, cambio de período y zona horaria del usuario.
- `markTestSkipped()` o un escenario Behat sin pasos llevan el motivo y no cuentan como cobertura. Un test que pasa solo con el reintento de Playwright es inestable: se corrige o se reemplaza.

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

`specify init` (any integration except `none`) installs
`.github/workflows/conventional-commits.yml` from
`.specify/templates/ci/conventional-commits.yml`. It runs on pull requests to
`testing`, `master` and `main` (opened, edited, synchronize, reopened), has
`permissions: contents: read` and checks the pull request title and every
commit from the merge base to HEAD with `check-commit-msg.sh`. A later
`specify init` refreshes it only when you did not edit it.

## Higiene y código limpio

Incluye la base mas-core. Larastan nivel 6 bloquea (`phpstan.neon.dist`, `check-static.sh`); `phpstan-baseline.neon` solo lista código heredado y solo puede achicarse: el código nuevo se corrige, no se agrega a la baseline. `tsc --noEmit` sobre `tsconfig.json` también bloquea. El back mide PHPMD y jscpd. El front mide ESLint con sonarjs y jscpd (`eslint.clean.config.mjs`) solo sobre archivos tocados. El config importa `eslint-plugin-sonarjs` y usa el formato `unix`, que se resuelven desde el proyecto: agrega `npm install -D eslint-plugin-sonarjs@3.0.1 eslint-formatter-unix@9.0.1` (el CI de higiene los instala sin guardar). Si ESLint no puede cargar el config o el plugin, el gate falla; no cuenta como 0 hallazgos. Más de 300 líneas sin tests en `tests/` o Vitest bloquean. `storage/app/` no se versiona.

## APIs nativas y código limpio

Aplica los principios VII, VIII y XIII de la constitución. El plan registra lo elegido en la tabla **Design & Code Quality**.

- Texto y slugs: `Str::slug()`, `Str::ascii()`, `Str::squish()` y `Str::of()`. No se escribe un mapa propio de transliteración.
- Textos visibles: `__()` / `trans()` con archivos en `lang/`, y los mensajes de validación en `lang/<locale>/validation.php` o en `messages()` del FormRequest.
- Acceso: Policies, Gates y el middleware `can:`; la validación de entrada en un FormRequest. El controlador no repite esas reglas.
- Una sola fuente por regla de negocio. La solución preferida y por defecto es calcular una vez en PHP y pasar el resultado como prop de Inertia (en `HandleInertiaRequests::share()` o en la respuesta del controlador); el componente React solo lo muestra. Si el front ya tiene una copia (por ejemplo `use-initials.tsx` frente a `DisplayName`), se borra y se reemplaza por la prop en el mismo PR. Mantener dos implementaciones solo se acepta cuando el valor depende de algo que solo existe en el navegador, y el plan lo justifica.
- Código muerto: una clase de `app/` que solo usan los tests (grep sobre `app routes resources config bootstrap`) se borra o la usa una ruta, un controlador o un job en el mismo PR.
- Errores: no se convierte el `false` de `preg_split` o el `null` de `preg_replace` en un valor válido con `?: []` o `?? ''` sin decidirlo. UTF-8 inválido se valida antes (`mb_check_encoding`) y tiene su propio mensaje.
- Comentarios del código de producción: explican el porqué. Nada de "v1 trataba…", "FR-xxx" ni "lo usa Playwright"; eso va al commit, al changelog o a la spec. Los tests sí nombran el `FR-xxx` que cubren (es el mapeo de requisitos que pide XIII), pero tampoco llevan historial.

## Controles de seguridad nativos

Aplica el principio I de la constitución. El plan llena la tabla **Security Controls** con una fila por punto de entrada y una por control base (1 a 9), cada una con su test del camino denegado o `N/A` con la razón. La deuda de seguridad que se deja (también la del starter kit) va además en "Inherited problems left untouched" con categoría `security`.

1. **Acceso, denegado por defecto**: `bootstrap/app.php` agrega `auth` a todo el grupo `web` (`$middleware->web(append: [..., 'auth'])`), así que una ruta nueva nace privada aunque nadie se acuerde de un grupo. Cada ruta pública (login, registro, recuperación de clave, verificación por enlace firmado, landing) se abre con `->withoutMiddleware('auth')` y el motivo en la misma línea: `// public: <motivo>`; las de invitado llevan además `middleware('guest')`. Un grupo entero se abre igual: `Route::middleware('guest')->withoutMiddleware('auth')->group(...) // public: ...`. El healthcheck `/up` de `withRouting(health:)` queda fuera del grupo `web` y no necesita marca. El plan lista cada ruta pública en la tabla Security Controls. Cada acción autoriza con una Policy o un Gate (`$this->authorize()`, `Gate::authorize()` o el middleware `can:`). Test: el invitado recibe `assertRedirect(route('login'))` y el usuario sin permiso, `assertForbidden()`.
2. **CSRF y métodos seguros**: el middleware CSRF del grupo `web` (`ValidateCsrfToken` / `VerifyCsrfToken`) queda activo, sin excepciones nuevas en `except`. Inertia y axios envían `X-XSRF-TOKEN`. El logout y todo cambio de estado usan `Route::post/put/patch/delete`. Test: el POST sin token responde 419 (en un test que no desactiva el middleware) y el GET a `/logout` responde 405.
3. **Validación de entrada**: cada escritura tipa un `FormRequest` con `rules()` y `authorize()`, y los modelos tienen `$fillable` explícito. Cada regla rechazada tiene su mensaje con `__()`.
4. **Escape de salida**: Blade con `{{ }}` (`{!! !!}` solo con HTML saneado y su razón en el plan), React sin `dangerouslySetInnerHTML`. Las props de Inertia exponen solo los campos que la página necesita, no el modelo `User` entero.
5. **Secretos y flags**: `env()` se lee solo en `config/*.php`. `APP_KEY`, las claves y las contraseñas viven en `.env`, que no se versiona; `.env.example` lleva placeholders. `APP_DEBUG` es `false` por defecto (`env('APP_DEBUG', false)`).
6. **Cookies de sesión**: en `config/session.php`, `secure` sale de `env('SESSION_SECURE_COOKIE', true)` (es `false` solo en `.env` local con HTTP), `http_only` es `true` y `same_site` es `lax`. Con HTTPS, `path` es `/` y `domain` es `null`, y `SESSION_COOKIE` usa el prefijo `__Host-`. En el login se llama a `session()->regenerate()` y en el logout a `invalidate()` y `regenerateToken()`. Test: el `Set-Cookie` del login lleva `secure`, `httponly` y `samesite=lax`.
7. **Throttling del login**: `RateLimiter::for('login', ...)` por email e IP, o el `ensureIsNotRateLimited()` del `LoginRequest` del starter kit, más `throttle:` en el reset de contraseña. Test: el intento que pasa el límite se rechaza con el mensaje de throttle o un 429.
8. **Sin fuga de errores**: `APP_DEBUG=false` en producción, y el manejo de excepciones de `bootstrap/app.php` no devuelve trazas. Telescope, Horizon y Pulse quedan detrás de autorización. Test: con `config(['app.debug' => false])`, la respuesta 500 no trae traza ni SQL.
9. **Registro de seguridad**: un listener de `Illuminate\Auth\Events\Failed` y `Lockout`, y las denegaciones registradas con `Log::warning()`, con usuario, acción y ruta, sin la contraseña ni el token.

**Gate automático (SAST y secretos).** `.specify/scripts/bash/check-security.sh` (o `powershell/check-security.ps1`) corre Semgrep con `.specify/semgrep/mas-security-laravel.yml`, `mas-hygiene.yml` y los paquetes p/php, p/typescript, p/react, p/owasp-top-ten, más gitleaks; CI lo corre en `.github/workflows/security.yml`. Bloquea un hallazgo ERROR/HIGH o un secreto nuevo en el diff del PR (`--base <merge-base>`); el escaneo completo está en modo `block`. Reglas del stack: `whereRaw`/`selectRaw`/`DB::` con concatenación, `{!! !!}` en Blade, `env()` fuera de `config/`, `create($request->all())`, modelo sin `$fillable` o con `$guarded = []`, `bootstrap/app.php` sin `auth` global en el grupo `web`, `withoutMiddleware('auth')` sin `// public: <motivo>` en la línea (y un aviso que lista cada ruta pública para revisión). Un falso positivo se marca en la línea con `// nosemgrep: <regla> -- motivo` (o `gitleaks:allow`) y se justifica en el PR; no se borra la regla.

## Testing automático

`specify init --stack laravel-inertia-react` instala el kit de `mas-core/testing`: `.github/workflows/tests.yml`, `.github/scripts/` y `e2e/` (solo los archivos que no existían). La copia completa, los ejemplos y `kit.json` quedan en `.specify/testing/`. Capas: PHPUnit `Unit` → `Feature` con MySQL 8.4 → Vitest si existe → Playwright si hay specs en `e2e/` (sesión `file`, no `array`). Reglas: Node 26.13.1, runners `ubuntu-latest`, Playwright sin screenshots, video ni trace, y cero tests en una capa obligatoria = rojo. Revisa con `python3 .specify/testing/check_testing_config.py` o la skill `mas-testing-config`.

Reglas de tests del principio V para este stack:

- Cada criterio de aceptación tiene al menos un test. Reglas de negocio, servicios y validaciones van en `tests/Unit`. Rutas, controladores, políticas y base de datos van en `tests/Feature` con `RefreshDatabase` sobre MySQL real. Componentes React con lógica van en Vitest. Playwright cubre solo los flujos críticos.
- Los datos de prueba salen de factories y seeders versionados. No se usan datos reales de usuarios ni IDs fijos.
- Cada Policy, Gate o middleware de autorización nuevo tiene un test `Feature` que espera 403 (o redirect a login) para un usuario sin permiso y éxito para uno con permiso. Cada FormRequest nuevo tiene un test con una entrada inválida.
- Los cálculos con dinero, fechas o plazos se prueban con casos límite: redondeo, cambio de período y zona horaria.
- `markTestSkipped()` lleva el motivo y no cuenta como cobertura. Un test que pasa solo con el reintento de Playwright es inestable: se corrige o se reemplaza.

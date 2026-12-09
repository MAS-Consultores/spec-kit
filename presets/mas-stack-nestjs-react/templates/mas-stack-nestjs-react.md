# MAS Stack Scaffold: NestJS + React (API + SPA)

This document defines the mandatory structure and checklist for NestJS + React
monorepo projects. The stack produces a decoupled architecture with `apps/api`
(NestJS + Prisma + PostgreSQL) and `apps/web` (React + Vite + TypeScript)
communicating over HTTP.

## Getting Started

Initialize a new project with the NestJS + React stack. You MUST specify the
`--integration` flag — without it, your coding tool is not configured.

### Cursor

```bash
specify init . --stack nestjs-react --integration cursor-agent
```

- **Key**: `cursor-agent` (not `cursor`)
- **Skills location**: `.cursor/skills/speckit-*/SKILL.md` (not `.cursor/commands`)
- **Invocation**: `/speckit-specify`, `/speckit-plan`, `/speckit-tasks`, etc.
- Run commands from Cursor's chat panel, not the terminal.

### Codex CLI

```bash
specify init . --stack nestjs-react --integration codex
```

- **Key**: `codex`
- **Skills location**: `.agents/skills/speckit-*/SKILL.md`
- **Invocation**: `$speckit-specify`, `$speckit-plan`, `$speckit-tasks`, etc.
  (dollar prefix)
- Run commands from Codex's chat interface.

### Claude Code

```bash
specify init . --stack nestjs-react --integration claude
```

- **Key**: `claude`
- **Skills location**: `.claude/skills/speckit-*/SKILL.md`
- **Invocation**: `/speckit-specify`, `/speckit-plan`, `/speckit-tasks`, etc.
- Run commands from Claude Code's chat panel.

## Architecture Overview

- **`apps/api`**: NestJS backend with Prisma ORM, PostgreSQL database, REST API
  with OpenAPI documentation
- **`apps/web`**: React SPA built with Vite, consuming typed API clients
  generated from OpenAPI
- **`packages/contracts`**: Shared Zod schemas and types; the single source of
  truth for validation and the only coupling between `apps/api` and `apps/web`
- **`packages/ui`**: Shared Tailwind CSS + shadcn/ui primitives consumed by
  `apps/web`

## Key Differences from Laravel + Inertia + React

This stack is a **decoupled API + SPA** architecture, not a server-rendered
monolith. The API and frontend are independent applications with explicit HTTP
contracts, enabling independent deployment and scaling.

## Mandatory Structure Checklist

The following structure MUST be present for a valid `nestjs-react` project:

### Monorepo Root (Required)

- [ ] `pnpm-workspace.yaml` with `packages: [apps/*, packages/*]` and an explicit `allowBuilds` map: `true` for `prisma`, `@prisma/engines`, `argon2`, `esbuild`, `@swc/core`, and `msw`; `false` for `@scarf/scarf`. pnpm 12 fails when an install script is omitted. Add new packages by hand (`true` only if the script is required). `pnpm approve-builds --all` writes `false`; do not use it as the source of truth.
- [ ] Supply chain in `pnpm-workspace.yaml`: `minimumReleaseAge: 10080`, `trustPolicy: no-downgrade` and `blockExoticSubdeps: true` (Semgrep `pnpm-*` rules stay quiet). An exact version that `trustPolicy` rejects goes in `trustPolicyExclude` with a comment naming who checked the publisher and when; never turn the policy off.
- [ ] Copy `package.json` and `pnpm-lock.yaml` from `.specify/reference/`. Do not run `npm view` to pick versions. TypeScript stays the lockfile pin (typescript-eslint peer exception).
- [ ] `pnpm-lock.yaml` committed (NOT `package-lock.json` or `yarn.lock`)
- [ ] Root `package.json` with:
  - `packageManager: 'pnpm@X.Y.Z'` (exact pnpm pin)
  - `engines: { node: '>=<Active LTS major>' }` (example as of 2026-11-13: `>=26`; the major comes from the index, not from memory)
  - `scripts.verify` (chains all offline checks)
- [ ] `.nvmrc` is mandatory and contains the exact Active LTS version (example as of 2026-11-13: `26.13.1`, codename Lithium). Node 22 is Maintenance, not Active.
- [ ] Node version resolved only from `https://nodejs.org/dist/index.json`: first entry whose `lts` is not `false` (the file is newest-first; that entry is the highest Active LTS semver). Never Current, odd, or alpha/beta/rc, and never a version from memory or from nodejs.org prose pages. Same major in `@types/node`, CI, Docker (`node:<major>-alpine@sha256:<digest>`), and the README.
- [ ] One-liner (prints exact version, then major): `curl -s https://nodejs.org/dist/index.json | node -e 'let s="";process.stdin.on("data",c=>s+=c);process.stdin.on("end",()=>{const hit=JSON.parse(s).find(e=>e.lts!==false);if(!hit){console.error("no Active LTS");process.exit(1)}const exact=hit.version.replace(/^v/,"");console.log(exact);console.log(exact.split(".")[0])})'`
- [ ] Corepack is not bundled on Node 25+ (the `node-v26.13.1` tarball has no `bin/corepack`; Node 24 still does). Enable pnpm with `npm i -g corepack@latest && corepack enable`, or install the exact `pnpm@X.Y.Z` globally.
- [ ] Prisma 7.x stable `engines.node` includes the Active LTS major (`>=24.0` on 7.10.1). The CLI warning for majors above 24 is expected and must not fail the build. Do not install Prisma 8 prereleases.
- [ ] `tsconfig.base.json` (shared TypeScript config)
- [ ] Flat `eslint.config.js` (not `.eslintrc.cjs`) with `eslint-plugin-boundaries`: `apps/api` and `apps/web` never import each other; `apps/api` does not import `@demo/ui`; `packages/contracts` imports no app. Shared types and schemas live in `packages/contracts`. `madge` still detects cycles
- [ ] Controllers and MCP tools do not import `PrismaClient`, `@prisma/client`, the generated client, or `PrismaService`. Queries go through the domain service
- [ ] Nest `ConfigModule` with Zod validation in `apps/api/src/config`. `process.env` and `requiredEnv` are read only there (plus `prisma.config.ts`, `prisma/database-url.ts`, scripts, and e2e configs, including `vite.config.ts` for `API_PROXY_TARGET`). The lint message says to add the variable to the config module and `.env.example`
- [ ] No `useEffect` in product code. Allowed only in `apps/web/src/shared/hooks/**`. Server state goes through TanStack Query
- [ ] No `eslint-disable` without a justification or ticket after `--`. No `@ts-ignore` or `@ts-expect-error` without a description. Disabling `no-explicit-any` is forbidden outright
- [ ] `.swcrc` with `legacyDecorator: true` and `decoratorMetadata: true`
- [ ] `apps/api/nest-cli.json` with `compilerOptions.builder: "swc"` and `compilerOptions.typeCheck: true`
- [ ] API scripts: `dev` is `nest start --watch`; `build` is `nest build`; `start:e2e` is `nest build && node dist/main.js`; `openapi:generate` builds with SWC and sets `OPENAPI_GENERATE=1` before importing compiled `main`. Never `tsx src/main.ts` for the Nest process (`tsx` is only for `prisma.seed`)

### apps/api (Required)

- [ ] `package.json` with `"type": "module"` (NestJS 12 ESM)
- [ ] `src/main.ts` — NestJS bootstrap with:
  - Global prefix `/api` with health exclude
  - Swagger setup at `/docs`
  - Helmet, CORS, cookie-parser
  - `app.enableShutdownHooks()`
- [ ] `src/app.module.ts` — Root module importing all feature modules
- [ ] `src/modules/` — Domain modules (one per bounded context)
- [ ] `src/common/` — Infrastructure modules:
  - `PrismaModule` (exports `ExtendedPrismaClient`)
  - `ConfigModule` (Zod env validation)
  - `AuthModule` (`@nestjs/passport` + `@nestjs/jwt`)
  - `AuthzModule` (custom `@Can()` + `PermissionsGuard`)
  - `AuditModule` (append-only logging)
  - `ClsModule` (`nestjs-cls` for context)
  - `I18nModule` (`nestjs-i18n`)
  - `HealthModule` (`@nestjs/terminus`)
- [ ] `prisma/schema/` with one Prisma 7.10.1 file per domain (`base.prisma` holds the generator only):
  - `generator client { provider = "prisma-client" output = "../src/generated/prisma" moduleFormat = "esm" importFileExtension = "js" }`
  - `datasource db { provider = "postgresql" }` (no url; use prisma.config.ts)
  - Models in English, PascalCase, singular. Physical tables in English, snake_case, plural via `@@map` (`users`, `refresh_tokens`, `audit_logs`). Physical columns in snake_case via `@map`. No Spanglish and no persisted enum codes in Spanish (the UI translates). A field that must match an external source 1:1 may keep that name on the model; its column stays snake_case and the exception is commented
- [ ] No example domain. The reference ships health, generic auth infrastructure, Prisma, an empty web shell, `packages/ui`, and `packages/contracts`. It does not ship a notes or widgets module, a demonstration screen, a demonstration seed, or an `example.com` account. Domain code comes from a Spec Kit feature. `scripts/check-no-example-slice.mjs` fails if an example slice or `example.com` account reappears
- [ ] `apps/api/prisma.config.ts` (package root, not `prisma/prisma.config.ts`) with `schema: 'prisma/schema'` and `migrations.path` of `prisma/migrations`, both absolute via `import.meta.dirname`
- [ ] `tsconfig.json` includes src and tests (editor + ESLint `projectService`); `tsconfig.build.json` includes only `src` for `nest build` (`rootDir: src` → `dist/generated/prisma/client.js`)
- [ ] Seed script: `node --import tsx prisma/seed.ts` (`tsx` dependency). Do not use `node --experimental-strip-types` for the seed. `pnpm db:setup` migrates then seeds. If `SEED_DATABASE_URL` is unset, both commands use `DATABASE_URL` only when the host is `127.0.0.1`, `localhost`, or `::1`. A remote host is refused. If `SEED_DATABASE_URL` is set, it must differ from `DATABASE_URL` (CI and e2e). The seed is not a production deploy
- [ ] `scripts/lint-migrations.mjs` runs inside `pnpm lint`, with negative fixtures under `apps/api/prisma/migration-lint-fixtures/`. Copy `.github/workflows/upgrade-on-data.yml` from this reference into the project so pull requests migrate the base, seed, then `prisma migrate deploy`
- [ ] Test DB reset: `prisma migrate deploy` + `TRUNCATE`, never `prisma migrate reset`
- [ ] `prisma/migrations/` — Migration files (run `prisma migrate deploy` pre-deploy)
- [ ] `src/generated/prisma/` — Generated Prisma client (gitignored, SWC compiles to dist)
- [ ] `vitest.config.ts` (Vitest for NestJS 12 ESM)
- [ ] `.env.example` at the repo root (copied by `specify init` from the reference) documenting every variable the app reads (`DATABASE_URL`, `SEED_DATABASE_URL`, JWT secrets, `PORT`, `API_PROXY_TARGET`, `CORS_ORIGIN`, `TRUST_PROXY`, and any later `process.env` name). Placeholders only. `scripts/check-env-example.mjs` fails when a read name is missing
- [ ] Authentication security rules for any auth feature, each with tests (mark not applicable only with a reason):
  - [ ] One-time passwords and tokens are single-use: atomic consume on first success, invalidated by a later successful login or password change
  - [ ] Recovery and login do not reveal account existence or why a login was rejected (same status, body, and similar latency; every rejection path pays the Argon2 cost, with a fixed dummy Argon2id hash — same parameters as real hashes — on every 401 that does not verify a real hash; hashing, writes, and email do not change the response)
  - [ ] Lockout and rate-limit counters update in one transaction (per-key lock or atomic upsert). Never read-then-write or count-then-insert. Reject inside the transaction, purge expired rows there, and add a concurrency test
  - [ ] Client IP comes from `request.ip`; `X-Forwarded-For` only via an explicit validated `TRUST_PROXY` (`loopback` or a hop count, never `true`)
  - [ ] A restricted or must-change-password session has no business scopes; guards allow only change-password, logout, and me; refresh does not reissue scopes
  - [ ] SMTP that carries secrets uses TLS (`secure` or `requireTLS`); plaintext only for a loopback dev mail catcher
  - [ ] Password change and session revocation reject access tokens and refresh tokens issued before `passwordChangedAt` or an older token version; refresh checks before issuing
  - [ ] Guard bypasses compare the parsed path only (`mas/no-url-includes-in-guards`); never `originalUrl.includes` or `url.includes`
  - [ ] File uploads use `multipart/form-data` with `FileInterceptor` / `FilesInterceptor` / `FileFieldsInterceptor` / `AnyFilesInterceptor`, `limits.fileSize`, and a type check (`fileFilter` or `ParseFilePipe` with `FileTypeValidator` or a magic-byte validator). The real type comes from `file-type` (magic bytes), not `originalname` or `mimetype` alone. Images accept only PNG and JPG via `file-type`. `sharp` calls `.rotate()`, strips metadata, center-crops (`fit: 'cover'`, `position: 'centre'`), and writes avatar 128 and 512, banner 1600x500, and cover 1280x720 as JPEG or WebP at quality 80. The original is not sent to the browser. A test checks dimensions, orientation, and removed EXIF (`apps/api/src/images/normalize-image.spec.ts`). Video is limited by weight (for example 100 MB via `limits.fileSize`) and by `file-type`; duration is not checked on the server and `ffprobe` / `fluent-ffmpeg` are not used. JSON base64 is only allowed at ≤ 1 MiB (`@MaxLength(1048576)` or `z.string().max(1048576)`) with `// eslint-disable-next-line mas/no-base64-file-upload -- <motivo>`. Rules: `mas/multipart-upload-limits`, `mas/no-base64-file-upload`, `mas/base64-upload-max-length`, `mas/no-client-file-type-trust`
  - [ ] Clean code: F1, F3, G5, G30, G36, N7, C5, T5 cited in analyze; G23 is only a suggestion; services inject Clock and IdGenerator; diff coverage is at least 80%; a component with logic has a Testing Library test; `pnpm lint` stays green including the ratchet and gitleaks is on the PR
  - [ ] `apps/api/src/main.ts` calls `helmet()`. Auth, recovery, AI, and upload routes use `@Throttle` or `SensitiveThrottle`. API logs go through `nestjs-pino` (`no-console` is error). `process.env` stays in `apps/api/src/config` (`mas/no-process-env`, `mas/no-raw-process-env`). Email templates are `.mjml` compiled with `mjml2html` at `validationLevel: 'strict'` and interpolated with escaped Handlebars `{{ }}`. `pnpm lint` runs `scripts/check-mjml.mjs`
  - [ ] Standard formats use `.specify/presets/mas-stack-nestjs-react/templates/approved-libraries.md` (copied by `specify init --stack nestjs-react`): `exceljs` for xlsx, `csv-parse` for CSV, Playwright `page.pdf()` / `pdf-lib` / `unpdf` for PDF. The npm package `xlsx` is forbidden. ZIP and XML have no approved library until the plan consults or justifies one. Rule: `mas/no-handrolled-format-parsers`
  - [ ] Transversal capabilities use the skeleton guides in `.specify/presets/mas-stack-nestjs-react/templates/common-modules/`: `tabular-import.md` (parse → normalize → validate → reconcile → apply in batches, `exceljs` and `csv-parse`), `file-upload.md` (multipart, `file-type`, `sharp`), and `mail.md` (MJML + Handlebars). `plan.md` has a **Reutilización** section. Controllers only delegate (`mas/thin-controllers`). dependency-cruiser forbids foreign module internals, cycles, and Prisma imports from controllers (`pnpm lint`)

### apps/web (Required)

- [ ] `package.json` with `"type": "module"`
- [ ] `src/main.tsx` — React entry point with providers
- [ ] `src/routes/` — TanStack Router file-based routes
- [ ] `src/features/` — Feature modules (one per domain)
- [ ] `src/shared/` — App shell and layout only
- [ ] `vite.config.ts` with TanStack Router plugin
- [ ] `vitest.config.ts` for component tests
- [ ] `e2e/` — Playwright E2E tests
- [ ] `vite.config.ts` proxies `/api` for dev and preview to `API_PROXY_TARGET`. Playwright uses the web origin and calls `/api` through the proxy
- [ ] `playwright.config.ts` with `screenshot: 'off'`, `video: 'off'`, and
  `trace: 'off'` (no screenshots in tests: no `page.screenshot()`, no
  `toHaveScreenshot()`)
- [ ] AI agents MUST NOT take, generate, or save ad hoc screenshots during
  `/speckit.implement`, demos, or pilots—not with Playwright, not with a
  browser, and not with scripts. Visual review is performed by a human
  (revisión visual humana). Playwright + axe-core gates, including computed
  Tailwind style verification, remain mandatory and MUST run without
  screenshots (`screenshot: 'off'`; no `toHaveScreenshot()`; no
  `page.screenshot()`)
- [ ] `tailwind.config.ts`

### packages/contracts (Required)

- [ ] `src/` — Shared Zod schemas
- [ ] `src/pagination.schema.ts` — Standard pagination
- [ ] `src/rfc9457.schema.ts` — RFC 9457 error schema
- [ ] `src/index.ts` — Barrel export
- [ ] `package.json` with a real build and `exports` pointing at compiled `.js` (not `.ts`). Specifiers inside the package use `.js`. `dev`, `start:e2e`, and `openapi:generate` build this package before the API process starts

### packages/ui (Required)

- [ ] Source-only package: `exports` map `./components/*` → `./src/components/*.tsx` (no `dist` build)
- [ ] `components.json` aliases use the workspace package name (not the npm package `cn`)
- [ ] Direct dependency `radix-ui`; `cn` imported from the local utils module
- [ ] `apps/web/src/index.css` has `@theme inline`, `@import "tw-animate-css"`, `@import "shadcn/tailwind.css"`, and `@source` for `packages/ui/src`
- [ ] `--destructive` meets WCAG 2.1 AA; sonner does not use `richColors`
- [ ] `apps/web/src/routeTree.gen.ts` is committed (excluded from ESLint only, not from git)

### scripts/ (Required)

- [ ] `scripts/permissions-sync.ts` — `pnpm permissions:sync`
- [ ] `scripts/openapi-generate.ts` — `pnpm openapi:generate`
- [ ] `scripts/check-casl.ts` — copy `templates/check-casl.ts` from this preset (TypeScript AST, not regex) and wire it into `pnpm verify` with `openapi:generate` and `api-client:generate`
- [ ] `pnpm verify` and quickstart commands use `pnpm --filter` with the `name` from each `package.json` (for example `@demo/api`), not the directory name alone
- [ ] `pnpm dev` at the repo root loads `.env` and starts `@demo/api` and `@demo/web` together. `quickstart.md` documents that command
- [ ] Commits and the pull request title follow Conventional Commits 1.0.0. `pnpm install` sets `core.hooksPath` to `.githooks` when this skeleton is the git root (`commit-msg` runs `pnpm exec commitlint --edit`). Copy is not required for that hook. The skeleton workflow `.github/workflows/commits.yml` has job `commits` and `permissions: contents: read`
- [ ] For a project that does not use the skeleton hook, `specify init` still does not change `.git`: copy `.specify/templates/githooks/commit-msg` to `.githooks/commit-msg`, `chmod +x`, and `git config core.hooksPath .githooks`. Copy `.specify/templates/ci/conventional-commits.yml` to `.github/workflows/conventional-commits.yml` only when the skeleton `commits` job is not already present
- [ ] **Eventos de bitácora**: `spec.md` lists one event per state-changing story, `plan.md` says where it is recorded, and `tasks.md` has an implementation task and a test per event. Handlers use `@Audit('event.key')` from `packages/contracts/src/audit/index.ts` or `@NoAudit('motivo')`. `pnpm lint` runs `mas/require-audit-on-mutations`
- [ ] When a feature ports an HTML prototype, follow **Prototype fidelity** in the constitution: `prototype-tokens.json`, brand manifest, self-hosted fonts, the prototype icon library via `apps/web/ui.icons.json` and `apps/web/src/icons/index.ts` (no CDN, no second library), literal motion, shell design, `pnpm lint` as the primary icon and color gate, and `pnpm test:fidelity` (computed color, hover, active, `data-icon`, axe contrast; no screenshots)

### docker/ (Recommended)

- [ ] `Dockerfile` — Multi-stage, non-root user
- [ ] `docker-compose.yml` — Local PostgreSQL + Mailpit

## Higiene y código limpio

Incluye la base mas-core sin reemplazar los gates existentes. La plantilla de PR, el denylist de basura y CODEOWNERS de auth, throttle, casl y uploads se agregan al reference. El título del PR no usa la exención `Merge `. El presupuesto de líneas del PR excluye lockfile, openapi, snapshots y código generado.

## APIs nativas y código limpio

Aplica los principios VII, VIII y XIII de la constitución. El plan registra lo elegido en la tabla **Design & Code Quality**.

- Validación en el borde: el body se valida en el controlador (pipe con el esquema de `packages/contracts`, o `safeParse`) y un fallo responde 400/401 controlado. `schema.parse()` dentro del servicio deja escapar un `ZodError` como 500.
- Configuración en un solo lugar: TTL, nombres y paths de cookies y URLs salen de `apps/api/src/config` (`@nestjs/config`), no de literales repetidos (`REFRESH_TTL_MS` y `"7d"` a la vez).
- Textos visibles del front: `t()` de `react-i18next` con claves en los JSON de locale. Nada de copy en duro en componentes.
- Dependencias: se inyectan por su interfaz o token (`Clock`, `IdGenerator`), no por la clase concreta; el repositorio no hace `new Date()` por su cuenta.
- Código muerto: una export que solo usan los tests (por ejemplo un helper de `http.ts` que solo llama `test/api.e2e.ts`) o una clase sin consumidor (`JwtStrategy`) se borra o se usa en el mismo PR. Knip lo marca en CI.
- CASL es un componente obligatorio del stack, no código muerto: `PermissionsGuard` decide `@Can()` con la ability de `createAppAbility` (`ability.cannot(...)` responde 403), nunca con un chequeo ad hoc como `scopes.includes(...)`. `auth.ability.ts`, `@casl/ability` y `@casl/prisma` se quedan aunque ninguna feature tenga todavía reglas por recurso; quitarlos exige cambiar la regla del stack, no una limpieza de código muerto (constitución XIII).
- Errores: un `catch` que se traga un error de infraestructura y devuelve un valor por defecto no pasa; se registra y responde con un error controlado.
- Comentarios del código de producción: en inglés como el resto del código y explican el porqué. Nada de "Bug corregido (specs/... FR-001)"; eso va al commit, al changelog o a la spec. Los tests sí nombran el `FR-xxx` que cubren (es el mapeo de requisitos que pide XIII), pero tampoco llevan historial.

## Controles de seguridad nativos

Aplica el principio I de la constitución. El plan llena la tabla **Security Controls** con una fila por punto de entrada y una por control base (1 a 9), cada una con su test del camino denegado o `N/A` con la razón. La deuda de seguridad que se deja va además en "Inherited problems left untouched" con categoría `security`. Los detalles de auth y MCP están en `.specify/memory/security-guidelines.md` y en la constitution del stack.

1. **Acceso, denegado por defecto**: guards globales con `APP_GUARD`: `JwtAuthGuard`, que extiende `AuthGuard('jwt')` de `@nestjs/passport` con `JwtStrategy` (componente obligatorio del stack, no es código muerto) y exige sesión salvo con `@Public()`, y después `PermissionsGuard`, que decide cada `@Can()` con la ability de CASL. Cada handler lleva exactamente uno de `@Public()`, `@Authenticated()` o `@Can()`, y `scripts/check-casl.ts` lo verifica. Las excepciones se marcan con metadata de ruta, no con una regex sobre la URL. Test: supertest responde 401 sin sesión y 403 cuando CASL niega.
2. **CSRF y métodos seguros**: double-submit firmado con `csrf-csrf` (componente obligatorio del stack; un guard CSRF hecho a mano no lo reemplaza): `CsrfGuard` llama a `validateRequest`, el token va atado al claim `csrf` del access token y se firma con `CSRF_SECRET`. Además rechaza `Sec-Fetch-Site: cross-site` y, cuando `CORS_ORIGIN` está definido, un `Origin` fuera de la lista, en toda mutación con cookie. Ese chequeo de origen corre antes del atajo de `@Public()`, así que también cubre el login (login CSRF: un formulario de otro sitio no puede plantar una sesión); un handler público solo se salta el token, porque todavía no hay sesión. `@SkipCsrf()` solo para clientes Bearer, como MCP. Ninguna mutación usa `@Get()`, y el logout es `@Post()`. Test: la mutación sin token o con un `Origin` ajeno responde 403, y un `POST /auth/login` con `Sec-Fetch-Site: cross-site` también responde 403 sin emitir cookies.
3. **Validación de entrada**: un pipe Zod con el esquema de `@demo/contracts` en cada body, query y param (el stack usa solo Zod, NO class-validator). Los esquemas son estrictos (`.strict()`, límites de largo), y cada rechazo es un 400 con la causa.
4. **Escape de salida**: React escapa por defecto, y no se usa `dangerouslySetInnerHTML`. La API responde con DTOs de salida, no con el modelo de Prisma completo.
5. **Secretos y flags**: `ConfigModule` valida el entorno con Zod, y los secretos no tienen fallback en el código. `.env.example` lista cada nombre con placeholder, y `scripts/check-env-example.mjs` lo verifica.
6. **Cookies de sesión**: un solo lugar emite las cookies (`SessionCookies` en `modules/auth/session-cookies.service.ts`), con `httpOnly: true`, `sameSite: 'lax'`, `secure` en `true` y el prefijo `__Host-` (`path: '/'`, sin `domain`) en producción, las tres: `__Host-access_token`, `__Host-refresh_token` y `__Host-csrf_token`. Con `__Host-` un subdominio hermano no puede plantar ni sombrear la cookie con un `Domain`. Solo `AuthService.refresh` lee la cookie de refresh. Al emitir y al limpiar se expira la cookie vieja `__Secure-refresh_token` en `/api/v1/auth` (`refresh_token` en HTTP local). Solo el desarrollo local con HTTP los apaga con `COOKIE_SECURE=false`. El refresh rota y el logout revoca la familia. Test: el `Set-Cookie` del login en modo producción lleva `Secure`, `HttpOnly`, `SameSite=Lax` y el nombre `__Host-` (`session-cookies.service.spec.ts` y `test/api.e2e.ts`).
7. **Throttling del login**: `@nestjs/throttler` en `/auth/login` y en el reset, con storage compartido, más bloqueo por cuenta con el contador dentro de una transacción. El login lleva `SensitiveThrottle("credentials")`: además del límite global (`LOGIN_THROTTLE_LIMIT`), el throttler `credentials` aplica `LOGIN_IP_THROTTLE_LIMIT` por IP (10/min por defecto) solo en esas rutas. El bloqueo por cuenta cuenta los fallos en `rate_limit_buckets` (clave `login-account:<sha256 del email normalizado>`) en la misma transacción con `pg_advisory_xact_lock`, y lo refleja en `users.failed_login_count` / `users.locked_until`: `LOGIN_LOCKOUT_THRESHOLD` fallos (5) dentro de `LOGIN_LOCKOUT_WINDOW_SECONDS` (900) bloquean la cuenta `LOGIN_LOCKOUT_COOLDOWN_SECONDS` (900); un login correcto reinicia el contador. Un email inexistente se cuenta y se bloquea igual, y la cuenta bloqueada responde el mismo 401 tras pagar Argon2, así que la respuesta no revela si la cuenta existe. Test: el intento que pasa el límite responde 429, y el sexto intento tras 5 fallos responde 401 aunque la contraseña sea correcta.
8. **Sin fuga de errores**: el filtro global `AllExceptionsFilter` (`apps/api/src/modules/errors`) responde todo error como `{ code, message, requestId }` (también en el header `X-Request-Id`), registra el error completo con ese `requestId` y nunca devuelve stack, mensajes de Prisma ni rutas; `helmet()` activo y `NODE_ENV=production`. Test: un error interno y un error de Prisma responden con el cuerpo genérico.
9. **Registro de seguridad**: `AuditModule` registra el login fallido, el 403, el 429 y los cambios administrativos, y el logger redacta tokens y cookies.

MFA (TOTP) para roles administrativos es opcional: si el proyecto lo activa, lo prueba; si no, el plan lo deja escrito.

**Gate automático (SAST y secretos).** `.specify/scripts/bash/check-security.sh` (o `powershell/check-security.ps1`) corre Semgrep con `.specify/semgrep/mas-security-nest.yml`, `mas-hygiene.yml` y los paquetes p/typescript, p/react, p/owasp-top-ten, más gitleaks; CI lo corre en `.github/workflows/security.yml` del esqueleto de referencia (gitleaks en `gitleaks.yml`). Bloquea un hallazgo ERROR/HIGH o un secreto nuevo en el diff del PR (`--base <merge-base>`); el escaneo completo está en modo `block`. Reglas del stack: handler sin `@Public()`, `@Authenticated()` ni `@Can()`, `res.cookie` sin `secure`/`httpOnly`, `dangerouslySetInnerHTML`, `stack` del error en la respuesta, `eval`. Un falso positivo se marca en la línea con `// nosemgrep: <regla> -- motivo` (o `gitleaks:allow`) y se justifica en el PR; no se borra la regla.

## Testing automático

Este stack no usa el kit `mas-core/testing`: sus gates viven en el esqueleto de referencia (`reference/.github/workflows/`). Siguen las mismas reglas: Node 26.13.1 (`.nvmrc`), runners `ubuntu-latest` y Playwright con `screenshot`, `video` y `trace` en `'off'`. Revisa con la skill `mas-testing-config` y `check_testing_config.py --allow-visual-dir apps/web/e2e/visual`.

El principio V de mas-core aplica completo. Los mínimos más estrictos de este stack (un e2e por endpoint REST y por herramienta MCP, un spec de Playwright con axe por historia, un unitario por servicio, guard y política CASL, y cero tests saltados) están en "Real Tests and Hard Gates" de la constitución del stack y prevalecen sobre los mínimos generales.

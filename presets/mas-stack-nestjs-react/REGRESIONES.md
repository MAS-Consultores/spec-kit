# Catálogo de regresiones — `nestjs-react`

Los chequeos de esta tabla se ejecutan. Una búsqueda de texto en la constitution no cuenta como cobertura. «Pendiente» significa que el historial no alcanza para un chequeo ejecutable o que el comportamiento no está en el esqueleto.

## Fidelidad de maquetas

| ID | Descripción | Chequeo |
| --- | --- | --- |
| D9-01 | el logo del prototipo se reemplazó por texto y nadie lo vio porque el e2e solo miraba roles y textos | el job `reference` corre `pnpm test:fidelity` sobre `fixtures/fidelity`: el caso que coincide sale 0; el caso negativo (logo en un `span`, padding 12px, riel 200px) sale distinto de 0 y el mensaje nombra `es texto`, `padding` y `width` |
| D9-02 | se portaron solo tokens de marca y quedaron grises, radios o paddings por defecto del esqueleto | el mismo caso negativo exige `app-header padding 12px vs prototipo 16px` |
| D9-03 | el menú se armó con estilos del esqueleto, sin riel, anchos ni gradiente | el mismo caso negativo exige el ancho del riel (`200px` vs `240px`) |

## Demo 8 (huecos de esta iteración)

| ID | Descripción | Commit | Chequeo |
| --- | --- | --- | --- |
| D8-01 | specify, clarify, plan y tasks commitean con `git add -A` y `git commit` en bash y PowerShell; en un repo nacido vacío `finish-feature` deja `main` con el commit de specify como raíz y primer padre del merge | `d1c8800c` | `test_specify_and_clarify_skills_commit` y `test_specify_commit_is_main_root_after_finish` en `tests/test_mas_nestjs_demo8.py`, job `smoke`. El mensaje es Conventional Commits (`docs(spec): specify ...`); lo cubre D22 |
| D8-02 | la constitution, el contexto de stack y el catálogo piden `McpModule.forRoot` con `decorators`, igual que el esqueleto; ningún artefacto generado nombra la variante async de ese registro | `d1c8800c` | `test_mcp_registration_uses_for_root` en `tests/test_mas_nestjs_demo8.py`, job `smoke` |

## Demo 7 (huecos de esta iteración)

| ID | Descripción | Commit | Chequeo |
| --- | --- | --- | --- |
| D7-01 | en un repo nacido vacío, `finish-feature` deja `main` en el commit raíz y crea un merge `--no-ff`; si `main` ya existe, lo conserva; un árbol sucio sale 1 | `64fd9ade` | `tests/test_mas_nestjs_demo7.py` y los pasos de CI «Finish feature on Bash» (Ubuntu y macOS) y «Finish feature on PowerShell» (Windows) |

## Demo 6 (huecos de esta iteración)

| ID | Descripción | Commit | Chequeo |
| --- | --- | --- | --- |
| D6-01 | `check-casl.ts` acepta `@Authenticated()` en handlers HTTP; una tool MCP sin `@Can` sigue fallando; un handler sin `@Can`, `@Public` ni `@Authenticated` falla | `cbf536d6` | `tests/test_mas_nestjs_demo6.py` y `pnpm casl` del job `reference` |
| D6-02 | `.env.example` lista las variables que la app lee y `specify init` lo copia | `19d2064d` | `tests/test_mas_nestjs_demo6.py` y `node scripts/check-env-example.mjs` |
| D6-03 | Vite hace proxy de `/api` en dev y preview; Playwright llama a la API por el origen de la web | `d8d05593` | `node scripts/check-dev-proxy.mjs` y `pnpm test:e2e:web` (health vía el origen web) en ambos tramos del job `reference` |
| D6-04 | los puertos de `.e2e-ports.json` se reutilizan solo si están libres o los dos servidores responden | `5b56f0e0` | `node --experimental-strip-types apps/web/e2e/ports.ts --self-test` y Playwright dos veces seguidas |

## Demo 5 (huecos de esta iteración)

| ID | Descripción | Commit | Chequeo |
| --- | --- | --- | --- |
| D5-01 | `truncate-e2e.mjs` trunca las tablas de la app leídas de `information_schema`, sin nombres fijos, y omite `_prisma_migrations` | `bf51460a` | el e2e de API del job `reference` ejecuta el script |
| D5-02 | logout y `me` usan `@Authenticated()`; el esqueleto no trae slice, seed ni cuentas de demostración | `dd35cd62` | `node scripts/check-no-example-slice.mjs` |
| D5-03 | la rama se lee con `git symbolic-ref --short HEAD` en bash y PowerShell | `15c5e53b` | `tests/test_mas_nestjs_demo5.py` (repo sin commits) y el paso de CI en bash y PowerShell, que exige salida 128 de `rev-parse --abbrev-ref` |
| D5-04 | `db:migrate` usa `DATABASE_URL`; un string vacío no cae a `SEED_DATABASE_URL`; si `SEED_DATABASE_URL` está definida debe ser distinta | `c969f542` | `tests/test_mas_nestjs_demo5.py` y `prisma migrate deploy` de las dos bases en el job `reference`. El fallback de loopback cuando el seed no está definido es D12-09 |
| D5-05 | `/speckit.tasks` copia versiones del lockfile del esqueleto y no pide `npm view` | `9576bfc4` | `tests/test_mas_nestjs_demo5.py` lee el skill, la plantilla de tasks y el checklist |

## Demo 4 (huecos de esta iteración)

| ID | Descripción | Commit | Chequeo |
| --- | --- | --- | --- |
| D4-01 | `create-new-feature` deja HEAD en la rama aunque el repo no tenga commits | `7e3a0f2b` | `tests/test_mas_nestjs_gaps.py` (repo vacío y con commit, bash) y el paso de CI «Spec Kit scripts without an LLM» |
| D4-02 | `setup-tasks` escribe `tasks.md` | `7e3a0f2b` | el mismo pytest y el mismo paso de CI |
| D4-03 | `ensure-feature-branch` sale 1 en `main`/`master` y 0 en la rama de feature; los skills lo invocan | `7e3a0f2b` | pytest de bash; paso de CI en bash y PowerShell |
| D4-04 | `prisma.config.ts` usa `datasource.url` y `migrations.seed` | `37f9f929` | `prisma migrate deploy` en el job `reference` y `scripts/compile-preset-snippets.mjs` |
| D4-05 | peers de pnpm 12 van en `pnpm-workspace.yaml` | `37f9f929` | `pnpm install --frozen-lockfile` del job `reference` (el install falla si el mapa no está donde pnpm 12 lo lee) |
| D4-06 | aprobar skills de paquetes con `pnpm approve <pkg>`, no `--all`; conservar `minimumReleaseAgeExclude` | `37f9f929` | el mismo install; el yaml versionado ya trae `permissions` y `minimumReleaseAgeExclude` |
| D4-07 | el seed de e2e usa `SEED_DATABASE_URL` y no la base de `DATABASE_URL` | `37f9f929` | `scripts/ensure-postgres.sh` (exit 1 si son iguales) y `pnpm db:seed` dos veces en CI |
| D4-08 | shadcn no interactivo, sin `src/src` ni `from "cn"` | `37f9f929` | `node scripts/check-shadcn.mjs` dentro de `pnpm verify` |
| D4-09 | el `JwtAuthGuard` global no intercepta MCP; scope insuficiente es error MCP | `37f9f929` | `pnpm test:e2e:mcp` (401 Bearer y 403 `insufficient_scope`) y el unit del guard |
| D4-10 | CASL sin `PureAbility` | `37f9f929` | `tsc` del esqueleto y compilación del snippet |
| D4-11 | `QueryClient` desde `@tanstack/query-core` y `stockFeatures` desde `@tanstack/table-core` | `37f9f929` | `tsc` de `apps/web` y compilación del snippet |
| D4-12 | el checker CASL acepta `permissions.ts` | `7e3a0f2b` | `test_check_casl_accepts_permissions_ts` y `pnpm casl` sobre `permissions.ts` del esqueleto |
| D4-13 | Corepack en Node ≥ 25 sin escribir en `/usr` | `da9e6989` | el job `reference` hace `npm config set prefix ~/.local` antes de Corepack |
| D4-14 | analyze no hace commit; specify/clarify en un repo vacío commitean en la rama | `7e3a0f2b` | el script deja HEAD en la rama (D4-01); el skill lo exige. No hay un commit real de analyze en CI porque esa fase no tiene script |

## Demo 2 y demo 3 reconstruidas del historial

El commit `e2ce8252` agrupó los huecos 2–27 de la demo 2 sin enumerarlos uno a uno. Los commits posteriores cierran la demo 3. Donde el único chequeo histórico es una aserción de texto, queda pendiente.

| ID | Descripción | Commit | Chequeo |
| --- | --- | --- | --- |
| D2-01 | `specify init --force` explica qué sobrescribe y no toca `.git` | `81445860` | `test_init_force_explains_git_merge` ejecuta init y lee stdout |
| D2-05 | checker CASL por AST | `384bc74d` | `test_check_casl_tool_shapes` ejecuta el script con Node |
| D2-13 | Tailwind 4 `@source` para `packages/ui` | `460004ab` | Playwright del job `reference` exige fondo no transparente en el botón |
| D2-14 | prohibido reescribir imports compilados; Prisma ESM | `6348a8d7` | `nest build` del job `reference` arranca sin un script `fix-imports` |
| D2-15 | el agente no toma capturas | `edc8da64` | Playwright con `screenshot`/`video`/`trace` en `'off'`; el spec no llama a `page.screenshot` |
| D3-01 | Node es el Active LTS de `index.json` | `e6c1dd69` | el workflow resuelve `index.json` y no tiene una versión fija de Node |
| D3-02 | rama de feature determinista | `799acd05` | D4-01 y D4-03 |
| D3-03 | el warning de Prisma en Node 26 no rompe el install | `3374f355` | `pnpm install` del job `reference` termina 0 con ese warning |
| D3-04 | `allowBuilds` explícito | `72f0916d` | el install de CI construye `prisma`, `argon2` y `@swc/core` |
| D3-05 | Nest corre con SWC y `ThrottlerGuard` va por DI | `b1a3af57` | `pnpm build` y el e2e de 429 |
| D3-06 | cliente MCP declarado y `shadcn add` no interactivo | `67f2ac8b` | `@modelcontextprotocol/client` está en el lockfile; D4-08 |
| D3-07 | no pedir `/speckit.constitution` después del init | `bee9aa95` | `test_init_layouts_omit_constitution_step` y `test_upstream_followups_still_list_constitution_when_no_stack` en `tests/test_mas_nestjs_scenarios.py`, job `smoke` |
| D3-08 | mínimos de tests de API, MCP, Playwright y unit | `72aa784b` | el job `reference` los ejecuta |
| D3-09 | escenarios de gates | `36537e24` | `tests/test_mas_nestjs_scenarios.py` en el job `smoke` |
| D3-10 | init sin stack falla antes del panel | `4f812998` | `test_missing_stack_still_fails_before_writing` en `tests/test_mas_nestjs_scenarios.py`, job `smoke` (sale 1 y no escribe el proyecto) |
| D3-11 | Corepack en el runner de Windows | `ba142825` | el job `smoke` de `windows-latest` instala Corepack |
| D3-12 | ruta nativa en Windows y TypeScript 5.9.3 para check-casl | `e8f3b605` | job `smoke` de Windows; el paquete `@demo/casl-check` depende de `typescript@5.9.3` |

Pendientes de la demo 2 que solo quedaron como frases en `stack-context.md` (locale es-CL del plan, `escapeLike`, `getZodError`, `onUnhandledFrame`, `richColors`, `getAnimations`): el esqueleto cubre es-CL, contraste y axe. El resto no tiene un fallo ejecutable propio y sigue pendiente.

## Modularidad estricta

| ID | Descripción | Chequeo |
| --- | --- | --- |
| D10-01 | un dominio no puede importar archivos internos de otro; solo `index.ts` | `apps/api/lint-fixtures/modules/billing/billing.service.ts` (`mas/public-module-api`) dentro de `pnpm lint` |
| D10-02 | Prisma solo en `*.repository.ts` y en el módulo Prisma; `@Global()` solo en config | `service-imports-prisma.ts` (`mas/prisma-only-in-repositories`) y `global-module.ts` (`mas/no-global-module`) |
| D10-03 | archivos de más de 300 líneas o funciones de más de 60 | `long-file.ts` (`max-lines`) y `long-function.ts` (`max-lines-per-function`) |
| D10-04 | `let` o `new Map` en el top-level de una app | `module-state.ts` (`mas/no-module-state`). El rate limit del esqueleto persiste en `rate_limit_buckets` |
| D10-05 | ciclos de módulos | `lint-fixtures/cycle` falla `import-x/no-cycle` y dependency-cruiser `no-circular` |
| D10-06 | el router no importa una feature en estático; el shell no hace `fetch` | `apps/web/lint-fixtures/app-router.tsx` (`mas/lazy-feature-routes`) y `shell/logout.tsx` (`mas/fetch-in-feature-data`) |
| D10-07 | cada módulo y cada feature tienen `index.ts` y el nombre permitido | `modules/orphan/orphan.module.ts` (`mas/module-layout`) |
| D10-08 | un repositorio no toca modelos de otro dominio; el contrato se importa por su index | `billing.repository.ts` (`mas/own-models-only`) e `imports-contract-internal.ts` (`mas/contracts-public-index`) |
| D10-09 | el esquema Prisma es un archivo por dominio y el generador no deja dominios de ejemplo | `node scripts/check-prisma-layout.mjs` en `pnpm verify`, y `node scripts/check-gen-fitness.mjs` al final del job `reference` (genera `alpha` y `beta`, lint, typecheck, test, build, diff acotado, y los borra) |

## Auth del esqueleto

| ID | Descripción | Chequeo |
| --- | --- | --- |
| D11-01 | los contadores de rate limit no pueden hacer count-then-insert; una transacción con `pg_advisory_xact_lock` incrementa, rechaza dentro y purga filas vencidas | `test/throttle.e2e.ts` (20 hits concurrentes, hits 1..20, 15 bloqueados, la fila vencida no sobrevive) en `pnpm test:e2e:api` del job `reference` |
| D11-02 | el login de una cuenta ausente verifica un hash Argon2 ficticio fijo | `auth.service.spec.ts` exige `argon2.verify` con `DUMMY_PASSWORD_HASH` y con el hash real, dentro de `pnpm test` |
| D11-03 | un refresh emitido antes de `password_changed_at` no emite otra sesión | `auth.service.spec.ts` (Unauthorized y `createRefresh` no se llama) |
| D11-04 | un bypass de guard compara el path; una query que contiene `/mcp` no salta la autenticación | `jwt-auth.guard.spec.ts` y el fixture `mcp-bypass.guard.ts` (`mas/no-url-includes-in-guards`) dentro de `pnpm lint` |
| D11-05 | `minimatch` anterior a 11.0.1 no puede quedar en el lockfile | `pnpm audit --audit-level=high` del job `reference` queda en cero; el override `minimatch@<11.0.1` está en `pnpm-workspace.yaml` |
| D11-06 | cada rechazo de login paga el coste Argon2; un 401 que no verifica un hash real verifica antes el Argon2id ficticio fijo (mismos parámetros) | `auth.service.spec.ts` cubre cuenta ausente, contraseña incorrecta, inactiva y bloqueada, dentro de `pnpm test` |
| D11-07 | `BearerVerifier` se instancia dentro del módulo dinámico de MCP y no ve `JwtService` aunque un módulo global reexporte `AuthModule`; la API no arranca (`UnknownDependenciesException`) | `McpModule.forRoot` lleva `imports: [AuthModule]`; el job `skeleton-boot` arranca `node dist/main.js` con `MCP_ENABLED=true` y exige HTTP 200 en `/api/v1/health` |
| D11-08 | con el esquema en `prisma/schema/`, `prisma migrate deploy` imprime `No migration found in prisma/migrations` y sale 0 si `migrations.path` no es absoluto | `apps/api/prisma.config.ts` fija `schema` y `migrations.path` con `import.meta.dirname`; el job `skeleton-boot` falla si la salida contiene `No migration found` |
| D11-09 | `pnpm lint` con el cliente Prisma sin generar reporta cientos de errores de módulo ausente | `pnpm lint` ejecuta `scripts/ensure-prisma-client.mjs` (`prisma generate`) antes de ESLint; el job `skeleton-boot` corre `pnpm lint` tras generate |
| D11-10 | el CI de humo no levantaba la API como proceso ni trataba `No migration found` como fallo, así que un Postgres limpio y el DI de MCP pasaban | el job `skeleton-boot` (Postgres 16) hace generate, `migrate deploy`, seed, arranque real con healthcheck, `pnpm test:e2e:api` y Playwright |
| D11-11 | cambiar el idioma en admin no dejaba fila en la bitácora ni aparecía en Actividad; un handler `@Post`/`@Put`/`@Patch`/`@Delete` sin `@Audit('clave')` del catálogo (o `@NoAudit('motivo')`) no registra actor, persona afectada, tipo, resultado ni timestamp | `apps/api/lint-fixtures/missing-audit.controller.ts` y `unknown-audit.controller.ts` (`mas/require-audit-on-mutations`) dentro de `pnpm lint`; `audit.spec.ts` exige `auth.login` en `activityTypeFilter` y que `language.changed` lance `undeclared audit event` |

## Lint determinista del esqueleto

`pnpm verify` ejecuta `pnpm lint` (el esqueleto en verde) y `pnpm lint:fixtures` (cada fixture tiene que fallar con el mensaje de la corrección). El job `reference` corre `pnpm verify`.

| ID | Descripción | Chequeo |
| --- | --- | --- |
| L2-01 | `apps/api` no importa `apps/web` ni `@demo/ui`; la web no importa la API; `packages/contracts` no importa apps. Los tipos compartidos van a `packages/contracts`. Madge sigue cubriendo ciclos | `apps/api/lint-fixtures/imports-web.ts` (`boundaries/dependencies`) dentro de `pnpm lint:fixtures` |
| L2-02 | un controller o una tool MCP no toca Prisma; la consulta va al servicio de dominio | `apps/api/lint-fixtures/uses-prisma.controller.ts` (`mas/no-prisma-at-edge`) |
| L2-03 | `process.env` y `requiredEnv` solo en `apps/api/src/config` (ConfigModule + Zod), más `prisma.config.ts`, `prisma/database-url.ts`, scripts y configs de e2e (incluido `vite.config.ts`) | `apps/api/lint-fixtures/reads-env.service.ts` (`mas/no-process-env`). El mensaje pide agregar la variable al módulo de config y a `.env.example` |
| L2-04 | `useEffect` solo en `apps/web/src/shared/hooks/**`. El estado de servidor va por TanStack Query | `apps/web/lint-fixtures/route-effect.tsx` (`mas/no-use-effect`). El hook `useWindowEvent` del esqueleto sigue en verde |
| L2-05 | `@ts-ignore` y `@ts-expect-error` exigen descripción (`@typescript-eslint/ban-ts-comment`) | `apps/api/lint-fixtures/bare-ts-ignore.ts` |
| L2-06 | `eslint-disable` exige justificación o ticket (`@eslint-community/eslint-plugin-eslint-comments` `require-description`). Desactivar `no-explicit-any` sigue prohibido aunque haya descripción | `apps/api/lint-fixtures/disable-without-reason.ts` y `disable-explicit-any.ts` |
| L2-07 | un `*.guard.ts` no llama a `originalUrl.includes` ni a `url.includes` | `apps/api/lint-fixtures/mcp-bypass.guard.ts` (`mas/no-url-includes-in-guards`) |

## Subida de archivos

| ID | Descripción | Chequeo |
| --- | --- | --- |
| D13-01 | un DTO transporta el archivo en base64 (`@IsBase64`, `fileContent`) sin tope, o con `@MaxLength` por encima de 1 MiB (`1_048_576`); un servicio hace `Buffer.from(fileContent, "base64")` | `base64-upload.dto.ts` falla `mas/no-base64-file-upload` y `mas/base64-upload-max-length`; `base64-upload-too-big.dto.ts` falla el tope; `base64-buffer.service.ts` falla el `Buffer.from`. Antes de registrar las reglas, el mismo ESLint de fixtures no emitía esos `ruleId`. Con las reglas, `pnpm lint:fixtures` exige el fallo y deja pasar el caso válido: `@MaxLength(1024)` más `eslint-disable-next-line mas/no-base64-file-upload -- motivo`. Un `refreshBase64Url` y `Buffer.from(secret, "base64")` no se marcan |
| D13-02 | `FileInterceptor` / `FilesInterceptor` no declaran `limits.fileSize`, o `AnyFilesInterceptor` limita el tamaño pero el endpoint solo usa `MaxFileSizeValidator` | `upload-no-limit.controller.ts` y `upload-no-type.controller.ts` (`mas/multipart-upload-limits`) dentro de `pnpm lint`. El caso válido ( `limits.fileSize` y `FileTypeValidator`, o `fileFilter`) no dispara la regla. Sin la regla esos fixtures no producían `mas/multipart-upload-limits` |
| D13-03 | un parser casero de un formato estándar: import o `require` de `xlsx` / `xlsx/*`, `inflateRaw` de `node:zlib`, una regex sobre `<sheetData` / `<row` / `<c` / `sheet1.xml`, o un CSV de archivo partido con `.split(',')` / `.split(';')` | `import-xlsx.service.ts`, `zlib-inflate.service.ts`, `sheet-xml.service.ts` y `csv-split.service.ts` (`mas/no-handrolled-format-parsers`) dentro de `pnpm lint:fixtures`. Con la regla en `off` el mismo ESLint no emite ese `ruleId`; con `error` sí. Pasan el lector en streaming de `exceljs`, `csv-parse`, `gzipSync`, un `header.split(',')` y la supresión `eslint-disable-next-line mas/no-handrolled-format-parsers -- motivo`. `scripts/check-prerelease.mjs` rechaza el paquete `xlsx` en un `package.json` o en el lockfile |
| D13-04 | un PDF escrito a mano (`%PDF-`, `obj` / `endobj`, `xref`, `trailer`, `startxref`) en vez de Playwright `page.pdf()`, `pdf-lib` o `unpdf` | `pdf-handrolled.service.ts` (`mas/no-handrolled-format-parsers`, mensaje `pdf-lib`). Con la regla en `off` no emite el `ruleId`; con `error` sí. Los casos válidos importan `pdf-lib`, llaman a `extractText` de `unpdf` y a `page.pdf()` sin disparar la regla |

## Librerías de producto

`pnpm lint:fixtures` enciende cada regla en su severidad y, en un segundo pase, la deja en `off`. En `off` el `ruleId` no aparece. El esqueleto no trae un demo de dashboard ni de subida: axe por ruta, el PDF de impresión, el EXIF y el video viven en la feature. El CI del preset sí compila MJML (`scripts/check-mjml.mjs` dentro de `pnpm lint`).

| ID | Descripción | Chequeo |
| --- | --- | --- |
| D14-01 | un `replace` borra tags HTML | `regex-sanitize.service.ts` (`mas/no-regex-html-sanitize`, error, mensaje `DOMPurify`). En `off` no emite el `ruleId`. Un `replace(/-/g, "")` no se marca |
| D14-02 | `dangerouslySetInnerHTML` recibe HTML crudo | `dangerous-html.tsx` (`mas/no-dangerous-html-unsanitized`, error). En `off` no emite. `DOMPurify.sanitize` no se marca |
| D14-03 | el correo arma `<html` / `<table` / `<body` a mano, o interpola con `{{{` | `email/handmade-mail.ts` y `email/triple-stash.ts` (`mas/no-handmade-email-html`, error, mensaje `mjml2html` o `{{{`). En `off` no emiten. Pasa `mjml2html(..., { validationLevel: "strict" })` y un `{{{` con `eslint-disable` justificado. No se usa react-email |
| D14-04 | `setInterval` o un `setTimeout` de 1000 ms o más en la API | `timer-schedule.service.ts` (`mas/no-timer-scheduling`, warn, mensaje `approved-libraries.md`, sin recomendar BullMQ). En `off` no emite. Un `setTimeout` de 50 ms no se marca. Colas y cron siguen pendientes (BullMQ+Redis o pg-boss); `@nestjs/schedule`, `node-cron` y `agenda` no están en `no-restricted-imports` |
| D14-05 | un gráfico calcula un `<svg>` o llama a `getContext('2d')` | `charts/handmade-chart.tsx` (`mas/no-handmade-charts`, warn, mensaje `Recharts`). En `off` no emite. Un `<path d="M2 2h4v4H2z">` de ícono no se marca |
| D14-06 | `getTime() + 86400000` o `setDate(getDate() + 1)` | `date-math.service.ts` (`mas/no-manual-date-math`, warn, mensaje `date-fns`). En `off` no emite. `addDays` no se marca |
| D14-07 | el tipo del archivo se decide por `originalname` o `mimetype` | `trust-mimetype.controller.ts` (`mas/no-client-file-type-trust`, error, mensaje `file-type`). En `off` no emite. No dispara `mas/multipart-upload-limits`. Con `fileTypeFromBuffer` el MIME puede quedar. El video no pide duración ni ffprobe: peso (`limits.fileSize`) y `file-type` |
| D14-08 | `fetch` a `/v1/chat/completions` | `llm-fetch.service.ts` (`mas/no-direct-llm-fetch`, error). En `off` no emite. Un import del SDK `ai` no se marca |
| D14-09 | `VITE_OPENAI_API_KEY` en `apps/web` | `vite-secret.ts` (`mas/no-secret-in-client`, error). En `off` no emite. `VITE_API_ORIGIN` no se marca |
| D14-10 | `process.env` fuera del módulo de config | `reads-env.service.ts` también falla `mas/no-raw-process-env` (error, mensaje `.env.example`). En `off` no emite ese `ruleId`. La lista blanca sigue siendo `apps/api/src/config`, Prisma, scripts y e2e |
| D14-11 | `console.log` en la API | `console-log.service.ts` (`no-console`, error). En `off` no emite. Un logger al estilo `nestjs-pino` no se marca |
| D14-12 | el login no tiene `@Throttle` ni `SensitiveThrottle` | `login-no-throttle.controller.ts` (`mas/require-throttle-sensitive`, error). En `off` no emite. El esqueleto marca login, refresh, logout y me con `SensitiveThrottle` para no pisar `LOGIN_THROTTLE_LIMIT` |
| D14-13 | `main.ts` no llama a `helmet()` | `api-main.ts` (`mas/require-helmet`, error). En `off` no emite. `apps/api/src/main.ts` del esqueleto sí llama a `helmet()` |
| D14-14 | un formulario guarda el error del campo en `useState` | `form-errors.tsx` (`mas/no-manual-form-errors`, error, mensaje `react-hook-form`). En `off` no emite. `useForm` no se marca |
| D14-15 | `canvas-confetti` sin `prefers-reduced-motion` | `confetti.tsx` (`mas/reduced-motion-animations`, error). En `off` no emite. El caso con `matchMedia` no se marca |
| D14-16 | imports de `moment`, `dayjs`, `chart.js`, `react-chartjs-2`, `echarts`, `socket.io` y `ws`, incluidas subrutas | `banned-imports.ts` (`no-restricted-imports`, error, al menos 13 hallazgos). En `off` no emite. `echarts` con supresión justificada no se marca. No se prohíbe `@nestjs/schedule`, `node-cron` ni `agenda` |
| D14-17 | la plantilla MJML del preset no compila en strict, o la rota sí compila | `scripts/check-mjml.mjs` dentro de `pnpm lint`: `fixtures/email/welcome.mjml` sale HTML; `fixtures/email/broken.mjml` falla con `validationLevel: 'strict'` |
| D14-18 | una imagen de entrada no es PNG o JPG, o la variante no aplica la orientación, no quita el EXIF o no mide el tamaño fijo | `apps/api/src/images/normalize-image.spec.ts` en `pnpm test`: un JPEG con orientación EXIF 6 (rojo a la izquierda, azul a la derecha) se acepta, un WebP se rechaza, y la variante avatar 128 sale en 128×128, sin `orientation` ni `exif`, con los mismos píxeles que `.rotate().resize({ fit: 'cover', position: 'centre' }).jpeg({ quality: 80 })`. El original no se devuelve |

## Modularidad verificable

| ID | Qué no puede volver | Dónde se prueba |
| --- | --- | --- |
| D15-01 | un módulo importa internals de otro (solo el `index` público) | `apps/api/lint-fixtures/depcruise/bad-internal` falla dependency-cruiser `no-foreign-module-internals` dentro de `pnpm lint`. `depcruise/valid` (import del `index.ts`, Prisma solo en el repositorio) pasa |
| D15-02 | un ciclo de módulos | `apps/api/lint-fixtures/depcruise/bad-cycle` falla `no-circular`. El grafo `depcruise/valid` no tiene ciclo |
| D15-03 | un controller importa Prisma (`@prisma/client` o `PrismaService`) | `apps/api/lint-fixtures/depcruise/bad-controller` falla `no-controller-prisma`. En `depcruise/valid` el controller importa el service y el repositorio importa `prisma.service` |
| D15-04 | un controller importa o inyecta un repositorio, hace un bucle, un condicional de negocio o un cálculo | `thin-repository.controller.ts`, `thin-loop.controller.ts`, `thin-branch.controller.ts`, `thin-math.controller.ts` y `thin-prisma.controller.ts` fallan `mas/thin-controllers` dentro de `pnpm lint:fixtures`. Con la regla en `off` no emiten ese `ruleId`. Pasa un controller que delega al service y solo hace `if (!body) throw` |

## Código limpio y contratos

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| L3-01 | un texto visible (excepción HTTP o toast) no pasa por i18n | `apps/api/lint-fixtures/hardcoded-message.controller.ts` (`mas/no-hardcoded-user-message`) en `pnpm lint` |
| L3-02 | un formateador fija `'es-CL'` en vez del locale activo | `apps/web/lint-fixtures/fixed-locale.ts` (`mas/no-fixed-locale`) |
| L3-03 | `response.json() as T` no valida el contrato | `apps/web/lint-fixtures/cast-fetch.ts` (`mas/no-cast-fetch-response`) |
| L3-04 | un schema Zod de escritura no termina en `.strict()` | `apps/api/lint-fixtures/loose-write.ts` (`mas/zod-strict-writes`) |
| L3-05 | un `catch` no relanza ni registra; un `catch` que solo relanza el mismo valor tampoco vale | `swallowed-catch.ts` (`mas/no-swallowed-catch`) y `useless-catch.ts` (`no-useless-catch`, ya activa en `eslint:recommended`) |
| L3-06 | el `index.ts` de un módulo exporta el repositorio | `apps/api/lint-fixtures/modules/ledger/index.ts` (`mas/barrel-exports-only-public`) |
| L3-07 | un ciclo entre `*.spec.ts` no lo veía el grafo | `apps/api/lint-fixtures/spec-cycle/` (`no-circular`) dentro de `pnpm lint`; `depcruise apps packages` incluye specs y e2e |
| L3-08 | un tipo de `packages/contracts` se vuelve a declarar en una app | `scripts/check-duplicate-contract-types.mjs` y el fixture rojo `scripts/fixtures/duplicate-types` |
| L3-09 | un export, archivo o dependencia muerta entra al esqueleto | `knip` dentro de `pnpm lint` (job `reference` y `skeleton-boot`) |

## Migraciones seguras sobre datos existentes

`pnpm lint` corre `scripts/lint-migrations.mjs` (las migraciones del esqueleto, sin base de datos) y `scripts/check-migration-fixtures.mjs` (cada fixture negativo sale distinto de 0 con su código). El job `skeleton-boot` aplica el script sobre Postgres.

| ID | Descripción | Chequeo |
| --- | --- | --- |
| D12-01 | `ADD COLUMN ... NOT NULL` sin `DEFAULT` sobre una tabla que ya existe | fixture `add-not-null` (`not-null-add`) dentro de `pnpm lint` |
| D12-02 | `UPDATE` asigna NULL antes de quitar `NOT NULL` (el caso P3018 / 23502) | fixture `null-into-not-null` y `node scripts/upgrade-on-data.mjs --prove-reject` en `skeleton-boot` |
| D12-03 | `SET NOT NULL` sin un `UPDATE` previo que asigne un valor no nulo | fixture `set-not-null` (`not-null-set`) |
| D12-04 | `DROP COLUMN` o `DROP TABLE` sin `-- mas:allow-destructive <motivo>` | fixtures `drop-column` y `drop-table` (`destructive`) |
| D12-05 | renombre de columna sin esa marca | fixture `rename-column` (`destructive`) |
| D12-06 | índice único nuevo sobre una tabla que ya estaba en una migración anterior | fixture `unique-existing` (`unique-on-existing`) |
| D12-07 | se edita el SQL de una migración que ya está en la rama base | fixture `edited` (`edited-migration`). El lint real compara con `origin/master`, `origin/main` o `MIGRATION_BASE_REF` |
| D12-08 | el caso seguro pasa: `DEFAULT`, backfill y luego `SET NOT NULL`, y `DROP COLUMN` con la marca | fixture `pass` (el script exige cero hallazgos) |
| D12-09 | sin `SEED_DATABASE_URL`, `db:seed` usa `DATABASE_URL` solo en `127.0.0.1`, `localhost` o `::1`; un host remoto se niega; con la variable definida sigue siendo distinta | `test_migration_url_ignores_blank_and_seed` en `tests/test_mas_nestjs_demo5.py` |
| D12-10 | el deploy de un PR no asume una base vacía: migraciones de la base, seed, luego `migrate deploy` | `skeleton-boot` ejecuta `upgrade-on-data.mjs --split-last`. Los proyectos copian `.github/workflows/upgrade-on-data.yml` del esqueleto |
| D12-11 | el texto del admin quedó blanco: `.rail-link[aria-current=page]` y el hover usaban `--sidebar-accent-foreground`, heredada del tema oscuro, y el chequeo leía la variable en `:root` en vez del color computado | `e2e/fidelity.ts --self-test` exige que prototipo y caso negativo compartan `--sidebar-accent-foreground: #ffffff` en `:root` mientras el enlace del prototipo fija `#123456`. El job `reference` corre `pnpm test:fidelity`: el caso que coincide sale 0 y registra el color computado; el caso negativo sale distinto de 0, nombra `hover color` y `axe color-contrast`. Leer `:root` no habría fallado |
| D12-12 | la maqueta usa Font Awesome (`fa-solid fa-gauge`) y la implementación importó otra librería | el mismo caso negativo nombra `icon lucide:gauge vs prototipo fontawesome:fa-solid fa-gauge`. `pnpm lint` falla `mas/icon-library` en `icons/wrong-library.tsx` (react-icons) y en `icons/direct-library.tsx` (lucide-react fuera del módulo central). El módulo `apps/web/src/icons/index.ts` sí puede importar la librería de `ui.icons.json` |
| D12-13 | `useApplyLocale` llamaba a `i18n.changeLanguage` durante el render y en cada pasada volvía a imponer el idioma del navegador sobre la cookie: loop infinito y selector pegado | `pnpm lint` falla `mas/no-i18n-mutation-in-render` en `apps/web/lint-fixtures/i18n/change-in-render.tsx` (mensaje `during render`) y en `effect-without-guard.tsx` (mensaje `needs a guard`). El caso válido (handler y efecto con `if (i18n.language !== next)`) no dispara la regla. `apps/web/src/i18n/locale.spec.ts` exige preferencia, luego cookie, luego navegador, luego el default, y que el navegador no pise la cookie |
| D12-14 | el menú de administración no cambiaba de idioma: `t()` al cargar el módulo, o un array de navegación con el texto ya resuelto | `pnpm lint` falla `mas/no-module-translation` en `i18n/module-t.ts` (`module scope`) y en `i18n/nav-literal.ts` (`labelKey`). El caso válido guarda `labelKey` y llama a `t()` dentro del componente. `mas/no-literal-copy` falla `i18n/jsx-literal.tsx` (`locales/*.json`) en texto JSX y en `aria-label` |
| D12-15 | las cards de configuración no seguían la maqueta (faltaba `panel-card`, `section-label`, `h5`, texto muted, `hr.my-4`, fila con label, badge, ayuda y switch; el mapa no pedía borde, radio, sombra, padding, tipografía ni color computado) | `node scripts/check-settings-card.mjs` dentro de `pnpm lint`: `missing-hr` sale distinto de 0 y nombra `<hr`; `map-gap` nombra `box-shadow`; `literal-color` nombra `literal color`; `pass` sale 0 |

## Clean code y quality gates (v1.4.3-mas.3)

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D16-01 | una función con más de 3 parámetros (F1). Un constructor NestJS con 5 dependencias no cuenta | `too-many-params.ts` (`mas/max-callable-params`, mensaje `F1`) dentro de `pnpm lint:fixtures`. Con la regla en `off` no emite el `ruleId`. El caso válido es el constructor de `AuthService` |
| D16-02 | código comentado (C5) o un número mágico distinto de -1, 0, 1 y de un código HTTP (G25) | `commented-code.ts` (`mas/no-commented-code`, warn, mensaje `C5`) y `magic-number.ts` (`no-magic-numbers`, error). En `off` no emiten. `0`, `1` y `-1` no se marcan. Los tests tienen la regla apagada |
| D16-03 | dos funciones iguales, o un clon por encima del trinquete de jscpd (G5) | `identical-functions.ts` (`sonarjs/no-identical-functions`). En `off` no emite. `check-quality-baseline.mjs --self-test` exige clones con el umbral bajo y cero clones con el umbral alto |
| D16-04 | un service llama a `Date.now()`, `new Date()` sin argumento, `Math.random()` o `new HttpClient()` | `hidden-deps.service.ts` (`mas/no-hidden-service-deps`, mensaje `Clock`). En `off` no emite. El esqueleto inyecta `SystemClock` y `SystemIdGenerator`. `modules/platform` es el único lugar que llama a `Date.now()` |
| D16-05 | una línea nueva trae un warning de adopción y el árbol viejo no | `scripts/check-diff-quality.mjs --self-test`: el warning en la línea agregada falla; el mismo warning fuera del diff pasa; otra regla no entra |
| D16-06 | el trinquete deja subir un warning, un hallazgo de knip o un clon | `check-quality-baseline.mjs --self-test` falla si el conteo sube y pasa si queda igual o baja. `pnpm lint` compara `quality-baseline.json`. Los clones de jscpd que tocan un archivo sin seguimiento no cuentan: `check-gen-fitness` genera dos dominios iguales antes de `git add` y no debe subir el trinquete |
| D16-07 | el diff cubre menos del 75 % de líneas o ramas nuevas (sin contar arranque, config ni contratos). Con el umbral en 0 el mismo lcov pasa | `scripts/check-diff-coverage.mjs --self-test` |
| D16-08 | un componente con 3 o más condicionales no tiene `*.test.tsx` | `check-component-tests.mjs --self-test`: umbral 99 (apagado) acepta el panel; umbral 3 lo rechaza; el directorio `covered` pasa |
| D16-09 | un secreto de ejemplo no se detecta, o se detecta con la regla apagada | `check-gitleaks-fixture.mjs` (mensaje `generic-api-key`). El job de CI corre gitleaks 8.24.3 sobre el esqueleto con `.gitleaks.toml` |
| D16-10 | `/speckit.converge` no existía y el loop no estaba escrito para el agente que corrige bugs | el preset registra `commands/speckit.converge.md` y `docs/quality-loop.md`. El skill cita la licencia MIT en `NOTICE` |
| D16-11 | Playwright carga `choosePorts` en paralelo y cada worker se queda con un puerto distinto; el e2e web recibe `ERR_CONNECTION_REFUSED` | `apps/web/e2e/ports.ts --self-test`: dos llamadas en paralelo con `isLocked: false` divergen; con el candado (`mkdir` de `${file}.lock`) devuelven el mismo par |
| D16-12 | `check-gen-fitness` genera alpha y beta, dos copias del mismo andamio, y el trinquete de jscpd sube | `check-gen-fitness` corre `pnpm lint -- --skip-jscpd-ratchet`. `check-quality-baseline.mjs --self-test` exige que un clon real (conteo 0 → clones encontrados) falle el trinquete y que el mismo conteo no falle cuando el flag está presente |
| D16-13 | `--skip-jscpd-ratchet` queda activo en `pnpm verify` o en el `lint` del CI | `check-quality-baseline.mjs --self-test` lee `package.json`: `verify` y `lint` no contienen el flag; el script de fitness sí lo pasa. Sin argumentos, `skipsJscpd` es falso |

## Preset al sincronizar un producto (v1.4.3-mas.3.1)

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D17-01 | el diff de calidad comparaba contra `HEAD` y ESLint arrancaba con `overrideConfigFile: true`, así que un checkout limpio de CI no veía el PR ni las reglas del proyecto | `tests/test_mas_nestjs_d17.py`: `--print-base` imprime el merge-base de `GITHUB_BASE_REF`. El script no usa `overrideConfigFile`. `.github/workflows/diff-quality.yml` hace `fetch-depth: 0` |
| D17-02 | sin `--lcov` y `--diff` el gate de cobertura salía 0, y `pnpm lint` solo corría el self-test | el mismo test: el script sin flags sale distinto de 0; `pnpm verify` contiene `--gate` y `pnpm lint` solo `--self-test` |
| D17-03 | el gate de componentes exigía `apps/web/src/shell` | `check-component-tests.mjs --self-test` imprime `no-shell ok` (fixture sin esa carpeta, y `quality-gates.json` que apunta a `panels`) |
| D17-04 | el self-test del trinquete leía `scripts/check-gen-fitness.mjs` | `check-quality-baseline.mjs --self-test` acepta un temporal llamado `check-module-fitness.mjs` vía `jscpdSkipScripts` |
| D17-05 | dependency-cruiser no resolvía `exports`, y knip no tenía ignores de producto | `.dependency-cruiser.cjs` tiene `enhancedResolveOptions`. `knip.product.json` existe y `run-knip.mjs` lo fusiona |
| D17-06 | `mas/no-hidden-service-deps` estaba en error y rompía `Date.now()` / `new Date()` ya presentes | `eslint.config.js` lo deja en `warn`. `ADOPTION_RULES` lo incluye. El self-test de `check-diff-quality.mjs` falla si esa regla aparece en una línea nueva |
| D17-07 | el esqueleto no traía `AGENTS.md`, o un puntero nombraba un archivo que no existe | `scripts/check-agents-md.mjs --self-test`: falta un archivo, falla; un link a `no-such.md` falla; un `{{placeholder}}` y un archivo real pasan. `pnpm verify` corre el chequeo sobre los cuatro archivos |

## Gates de la v1.4.3-mas.4

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D18-01 | la mutación corría el árbol entero o no tenía umbral | `scripts/check-mutation.mjs --self-test`: un archivo fuera de nómina, permisos y auth no entra; `auth.service.ts` sí; sin `threshold` el gate sale distinto de 0; `quality-gates.json` del esqueleto solo nombra módulos que existen (`auth`) |
| D18-02 | un `index.ts` nuevo o tocado cambiaba exports sin snapshot ni motivo | `scripts/check-public-api.mjs --self-test`: sin snapshot es error; con diff y sin `JUSTIFICATION.md` es error; con el motivo pasa. Lo que no está en el diff solo avisa |
| D18-03 | un archivo nuevo pasaba de 300 líneas, o faltaba el tope del bundle | `scripts/check-size-budget.mjs --self-test`: lo viejo avisa; lo nuevo en el diff es error. `.size-limit.json` nombra `web initial` |
| D18-04 | la respuesta traía un campo que el contrato no nombra | `scripts/check-api-contract.mjs --self-test`: el campo extra es error; un campo viejo ausente avisa |
| D18-05 | el CI no corría audit ni Semgrep | `.github/workflows/security.yml` contiene `pnpm audit` y `semgrep` |
| D18-06 | la misma regla quedaba activa en ESLint y en oxlint, o al apagarla bajaba el trinquete | `scripts/check-oxlint-split.mjs --self-test` imprime `counts-equal`. El plugin va al final. El trinquete y el diff definen `HARNESS_ESLINT_FULL`. Un `oxlint-disable` solo es `hueco` |
| D18-07 | verify no dejaba rastro del gate | `scripts/harness-telemetry.mjs --self-test` escribe una línea JSON sin secretos. El artefacto `harness-telemetry` lo sube el smoke del kit (`.github/workflows/nestjs-react-smoke.yml`), no el esqueleto |
| D18-08 | una feature no tenía ningún E2E `@critical` | `scripts/check-critical-e2e.mjs --self-test`. El job `e2e-critical` es bloqueante. La protección de ramas la configura Manuel |
| D18-09 | un test fuera de la fidelidad visual tomaba una captura | `scripts/check-visual-policy.mjs --self-test`. El job `visual` tiene `timeout-minutes: 2` y bloquea: en CI entró en 25 s |

## Gate de mutación (v1.4.3-mas.4.1)

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D19-01 | en CI, con el árbol limpio, el diff contra el working tree salía vacío y el gate se saltaba; además faltaba `@stryker-mutator/vitest-runner` | `tests/test_mas_nestjs_d19.py`: en un repo con dos commits el archivo entra al plan y no se imprime «sin diff». `scripts/check-mutation.mjs --self-test` cae a `origin/HEAD` (no a `testing`) y resuelve el runner 10.1.1 cuando `node_modules` está instalado |
| D19-02 | `.gitleaks.toml` solo traía allowlist y `--config` en gitleaks 8.24 reemplazaba las reglas por defecto, así que un `aws_secret_access_key` falso pasaba | `tests/test_mas_nestjs_d19.py`: gitleaks 8.24.3 sobre un commit con un access key y un `aws_secret_access_key` de 40 caracteres que no son los de la documentación. Con el toml de la base sale 0 (`no leaks found`); con el de HEAD sale distinto de 0 (`leaks found: 2`). Si el binario no está, solo un runner que no es Linux hace skip |
| D19-03 | `check-public-api` usaba `git diff HEAD`, y un export ya commiteado sin `JUSTIFICATION.md` solo avisaba | el mismo test, con el árbol limpio: el script sale distinto de 0 y nombra «sin justificación» |
| D19-04 | el tope de líneas y el presupuesto de módulo usaban `git diff HEAD`; un archivo nuevo ya commiteado no era error y un módulo por encima de 4000 líneas solo avisaba | el mismo test, con el diff commiteado y el árbol limpio: hay error por `new.ts` y por el módulo `auth` |
| D19-05 | un archivo nuevo de `apps/api/src` ausente del lcov dejaba el ratio de cobertura en 1 | el mismo test: el diff commiteado de `apps/api/src/miss.ts`, con un lcov que no lo nombra, deja `ok` en falso y `lineTotal` ≥ 1 |
| D19-06 | el gate de tamaño solo comprobaba que existiera `.size-limit.json` y un `apps/web/dist/assets/index.js` de 800 kB pasaba, mientras `size-limit` salía 1 | el mismo test: con `dist` presente, `check-size-budget.mjs` ejecuta size-limit 14.3.0 y sale distinto de 0. El job que hace `pnpm build` vuelve a correr el gate |
| D19-07 | en el proyecto generado el CI corría el gate antes de que existiera `apps/web/dist` y, sin ese directorio, salía 0 | el mismo test: con `CI=true` y sin `dist` el gate sale distinto de 0. El YAML de `.github/workflows/diff-quality.yml` tiene un paso `pnpm build` y, después, `check-size-budget.mjs` |
| D19-08 | `pnpm verify` corría Stryker (`check-mutation.mjs --run`) y un proyecto real tardaba 23 minutos | `tests/test_mas_nestjs_d19.py`: el YAML de `diff-quality.yml` declara el job `mutation`, corre `check-mutation.mjs --run` sin `continue-on-error` y el workflow es `pull_request` (el fallo del job falla el check). El script `verify` de `package.json` ya no contiene `--run`. Falla en `9b597375` y en `381b9c49`; pasa en HEAD |
| D19-09 | un `git diff` fallido o un repo sin base salía 0 con «sin archivos mutables»; los workflows del esqueleto no declaraban `permissions`; el incremental de Stryker 10.1.1 reutiliza resultados si no hay cobertura perTest y la clave de caché no cambia con el código | `tests/test_mas_nestjs_d19.py`: un git que falla solo en `diff` sale 1 e imprime el stderr; un único commit sin base sale 1 y no imprime «sin archivos mutables». `diffNames` ya no devuelve `[]` si git falla. Cada workflow de `reference/.github/workflows` tiene `permissions.contents: read`. La clave de `actions/cache` incluye `apps/api/src/**/*.ts`. Un reporte sin `coveredBy` en mutantes Killed hace que el script descarte el incremental y, si la segunda corrida sigue sin cobertura, salga 1. Falla en `1c0b7f24`; pasa en HEAD |
| D19-10 | un archivo mutable con solo mutantes `Ignored` o `NoCoverage` dejaba el score en NaN y Stryker salía 0; `coveredBy: []` contaba como cobertura | `tests/test_mas_nestjs_d19.py`: si no hay mutantes puntuados el score no es finito y `check-mutation.mjs --run` sale 1. Un `Killed` con `coveredBy` vacío no pasa `perTestCoverageOk`. Un score 50 con Stryker en 0 sale 1 porque está por debajo de 80. `gitDiffFailureText` incluye `error.message` (ENOBUFS). Falla en `a4ea5c5b`; pasa en HEAD |

## Conventional Commits (v1.4.4-mas.2)

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D22-01 | ningún stack exigía Conventional Commits 1.0.0 en la constitución | `tests/test_mas_conventional_commits.py`: tras `specify init --stack` de los seis stacks, `constitution.md` tiene el principio XI y la URL `https://www.conventionalcommits.org/en/v1.0.0/`. Falla en `fd079188`; pasa en esta rama |
| D22-02 | specify, clarify, plan y tasks commiteaban `speckit.<fase>` | el mismo archivo: el asunto Conventional Commits de cada skill se commitea con `git commit -F` y no queda `-m "speckit.` |
| D22-03 | no había validador ni plantilla de CI | el mismo archivo: existen `check-commit-msg.sh`, `check-commit-msg.ps1` y `.specify/templates/ci/conventional-commits.yml` con `permissions: contents: read` |
| D22-04 | un mensaje inválido podía commitearse | el mismo archivo: bash y PowerShell aceptan `feat: x`, `fix(api)!: x`, un pie `BREAKING CHANGE:`, `Merge 001-x` y `Revert "..."`; rechazan `speckit.specify`, `[Spec Kit] Add specification`, `Feat: x`, un tipo desconocido y una descripción vacía |
| D22-05 | no había hook `commit-msg` | el mismo archivo, en un repo temporal con `core.hooksPath .githooks`: un commit inválido sale distinto de 0 y uno válido sale 0 |
| D22-06 | el esqueleto nestjs-react no tenía commitlint ni un job de commits | el mismo archivo: pins exactos `@commitlint/cli` y `@commitlint/config-conventional` `21.2.4`, `commitlint.config.mjs`, `.githooks/commit-msg`, job `commits` con `permissions: contents: read`, y `commitlint --edit` sale distinto de 0 con un mensaje inválido |
| D22-07 | la extensión git, instalada con `--stack`, dejaba `commit_style: fixed` y un mensaje inicial `[Spec Kit]` | el mismo archivo: `commit_style: conventional` e `init_commit_message: "chore: initial commit"` |
| D22-08 | `.specify/memory/` no repetía la regla en cada stack | el mismo archivo: `stack-context.md` de los seis stacks incluye la URL de Conventional Commits 1.0.0 |
| D22-09 | `integration switch --refresh-shared-infra` no reescribía `check-commit-msg.sh` ni `.ps1`, así que un stub editado sobrevivía | el mismo archivo: tras init con stack, el manifiesto compartido registra el validador y el refresh deja los mismos bytes que el init |
| D22-10 | con `.specify/extensions` como enlace, init con `--extension git` salía 0 y dejaba `commit_style: fixed` | el mismo archivo: ese init deja `commit_style: conventional` y `init_commit_message: "chore: initial commit"`; otro `FileHelperError` sigue propagándose |

## Higiene y código limpio (v1.4.4-mas.3)

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D23-01 | la constitución no tenía los principios XII y XIII | `tests/test_mas_hygiene.py`: tras init, `constitution.md` está en 1.2.0, nombra ambos principios y dice «recomendado; aplica criterio» |
| D23-02 | no había plantilla de PR ni job `pr-hygiene` | el mismo archivo: `.github/pull_request_template.md` es una plantilla recomendada con las cinco secciones. La plantilla de CI tiene `contents: read`, el evento `edited` y no llama a `check-commit-msg` |
| D23-03 | el cuerpo no distinguía aviso de evidencia | el mismo archivo: sin otro hallazgo, un cuerpo incompleto sale 0 con `INFORMA`. Con `--evidence` (cambio grande sin tests, auth, upgrade o revert) faltan **Cómo se validó** o **Riesgos/rollback** y sale distinto de 0. `pr-hygiene.yml` pasa `--evidence` en esos casos |
| D23-04 | el ajuste de cuerpo no debía cambiar Conventional Commits | el mismo archivo: `check-commit-msg.sh` sigue aceptando `Merge 001-x` y `conventional-commits.yml` no usa `--title`. Un título `Update` solo informa |
| D23-05 | la lista genérica (`fix`, `cambios`, `update`) bloqueaba o no avisaba | el mismo archivo: `feat: update` y `feat(api): Update` salen 0 con `INFORMA`. `fix: add login form` sale 0 sin aviso. `Update` sigue distinto de 0 porque no es Conventional Commits |
| D23-06 | `.DS_Store`, logs y certificados se podían agregar | el mismo archivo: `check-junk-files` sale 1; un fixture `.pem` no |
| D23-07 | el presupuesto de líneas contaba vendor y no distinguía aviso de bloqueo | el mismo archivo: `vendor/` no suma; 1600 líneas propias imprimen `AVISO` y salen 0 en h4_mode warn y block (el tamaño nunca bloquea, J18); un segundo spec sí bloquea, salvo `pr-grande-justificado` (`test_d23_07b_second_spec_still_blocks`) |
| D23-08 | más de 300 líneas sin tests no se medían | el mismo archivo: harness sale 1; legacy sale 0 con `INFORMA` |
| D23-09 | un feature podía ir directo a master | el mismo archivo: `feature` hacia `master` sale 1; `testing` y `hotfix/login` salen 0 |
| D23-10 | `dd(` y `console.log` en líneas nuevas no se veían | el mismo archivo: el diff con debug sale 1 |
| D23-11 | un diff vacío no informaba | el mismo archivo: numstat vacío sale 0 con `INFORMA` |
| D23-12 | no había Semgrep MAS ni `security.yml` con baseline | el mismo archivo: las reglas `mas-user-id-permission` y `mas-cake-auth-allow` existen y el workflow usa `--baseline-commit` |
| D23-13 | `hygiene.yml` no cambiaba por stack | el mismo archivo: cake ignora `webroot/files/`, moodle3 ignora `public_html/lib/`, nest usa `main` y `clean_code_mode: block` |
| D23-14 | no había hook `pre-commit` de basura | el mismo archivo: el hook generado llama a `check-junk-files.sh` |
| D23-15 | no había skill PHP de código limpio | el mismo archivo: los cinco stacks PHP tienen `skills/clean-code-php/SKILL.md` y el skill TypeScript de nest no cambia de hash |
| D23-16 | el código limpio bloqueaba legacy o ignoraba el baseline | el mismo archivo: modo `info` sale 0; modo `block` sale 1 solo si el hallazgo no está en el baseline |
| D23-17 | PHP no tenía ruleset PHPMD ni el front de laravel sonarjs | el mismo archivo: `phpmd.xml` trae CyclomaticComplexity y el eslint de laravel trae `sonarjs/cognitive-complexity` |
| D23-18 | un entrypoint Moodle nuevo no exigía login | el mismo archivo: un PHP sin `require_login` sale 1; con la llamada sale 0 |
| D23-19 | nestjs-react no tenía plantilla de PR, denylist ni CODEOWNERS | el mismo archivo: el reference tiene la plantilla, `.DS_Store` en `.gitignore` y CODEOWNERS de `auth`. `check-commits.mjs` no gana un rechazo nuevo de `Merge ` |
| D23-20 | `stack-context.md` no repetía XII ni XIII | el mismo archivo: los seis contextos nombran el principio XIII y `check-hygiene.sh` |
| D23-21 | PHPMD, jscpd y ESLint no se ejecutaban | el mismo archivo: con `phpmd` y `jscpd` en el PATH, un hallazgo en una línea nueva sale 1 si `clean_code_mode` es `block` y 0 con `INFORMA` si es `info`. El config de laravel importa `eslint-plugin-sonarjs` y `pr-hygiene.yml` instala phpmd y jscpd |
| D23-22 | el CODEOWNERS de nestjs-react se pisaba | el mismo archivo: tras init, `.github/CODEOWNERS` conserva `modules/auth/`, throttle, casl y uploads, y suma las rutas comunes. El del reference sigue igual |
| D23-23 | los comentarios de la plantilla contaban como contenido | el mismo archivo: la plantilla sin rellenar con `--evidence` sale 1 por **Cómo se validó** y **Riesgos/rollback** |
| D23-24 | `@author` activaba la evidencia de auth | el mismo archivo: `check-pr-evidence.sh` no imprime `evidence` ante `@author` y sí ante `src/auth/login.php`. El workflow ya no usa `grep auth\|` |
| D23-25 | el tamaño del PR por líneas bloqueaba (antes: 1.500 no bloqueaban) | el mismo archivo (`test_d23_25_size_never_blocks`): los seis `hygiene.yml` no traen `own_code_block`, la constitución dice que el tamaño solo avisa sobre 800 líneas, y 1.600 líneas propias salen 0 con `AVISO` |
| D23-26 | `hygiene.yml` no era YAML | el mismo archivo: `yaml.safe_load` lee los seis archivos y los globs van entre comillas |
| D23-27 | gitleaks leía todo el historial | el mismo archivo: `security.yml` pasa `--log-opts` con `base..HEAD` y, en push, `PUSH_BEFORE..PUSH_AFTER` (sin disparador `push` desde 1.4.5+mas.7: ver D28-22) |
| D23-10 | el test aceptaba el exit 127 | el mismo archivo: `check-debug-leftovers` sale exactamente 1 y el mensaje contiene `MAS-DEBUG` y `dd(` |
| D23-29 | `install_hygiene_assets` leía fuera de FileHelper | el mismo archivo: `mas.py` usa `files.iterdir` y `files.read_text` para semgrep y `gitignore-base` |
| D23-21 | en Windows `bash` era el stub de WSL | el mismo archivo: sin bash de MSYS se usa el `.ps1` gemelo o se salta con el mismo motivo que `requires_bash` |
| D23-30 | eslint 9.39.1 con sonarjs 3.0.5 lanzaba FunctionType | el mismo archivo y el job de lint: el pin es eslint 9.39.1 con eslint-plugin-sonarjs 3.0.1; un archivo complejo sale 1 con un hallazgo sonarjs y uno simple sale 0 |
| D23-24 | un título `upgrade` no pedía evidencia | el mismo archivo: `chore: upgrade PHP 8.3` imprime `evidence` |
| D23-27 | en push gitleaks hacía fetch de una base vacía | el mismo archivo: el fetch de `GITHUB_BASE_REF` solo corre en pull_request; en push el rango era `before..GITHUB_SHA` y, si before era todo ceros, solo `GITHUB_SHA` (sin disparador `push` desde 1.4.5+mas.7: ver D28-22) |
| D24-01 | `check-debug-leftovers` marcaba el propio script y `REGRESIONES.md` | `tests/test_mas_hygiene.py`: un diff con `dd(` o `console.log` en el script de higiene, en `*.md` o bajo `.specify/` sale 0. En `src/App.php` sale 1. `debug_leftovers_exclude` omite la ruta listada y el workflow pasa `--config` |
| D24-02 | `specify init` agregaba `.specify/` al `.gitignore` de la raíz | el mismo archivo: un `.gitignore` previo conserva `node_modules/`, `vendor/` y la línea `.specify/` que ya estaba. Un init nuevo no escribe esa línea |
| D24-03 | `specify preset update` sin `--priority` dejaba la prioridad en 10 | el mismo archivo: un preset instalado con prioridad 5 sigue en 5 tras `preset update`. Con `--priority 10` pasa a 10 |
| D24-04 | las copias de la plantilla de PR y de los workflows en `.github/` sumaban al tope de líneas | el mismo archivo: los seis `hygiene.yml` excluyen `.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE/`, `commits.yml`, `pr-hygiene.yml` y `security.yml`. 4 000 líneas en esos archivos salen 0; 1 600 en `src/App.php` salen 1 |
| D24-05 | PowerShell no omitía una ruta que termina en `/.specify` | el mismo archivo: bash y `pwsh` dan el mismo exit en `nested/.specify`, `.specify`, `.specify/x` y `src/.specify/y` (0) y en `src/feature.specify.ts` y `src/app.ts` (1). Sin `pwsh` se salta solo la mitad PowerShell |

## Reinstalación, composición y PR (v1.4.5-mas.2)

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D25-01 | `specify init` no interactivo sin `--integration` elegía Copilot aunque el proyecto ya tenía cursor-agent | `tests/test_mas_v145_mas2.py`: un segundo `init --here --force --stack nestjs-react` deja `integration` en `cursor-agent` y no crea `copilot.manifest.json`. Un proyecto vacío sigue en Copilot. Dos integraciones sin default salen distinto de 0 y nombran ambas |
| D25-02 | `preset update` de mas-core y mas-stack-nestjs-react, ambos en prioridad 5, borraba los `.composed` del stack salvo analyze y dejaba la skill de Cursor en la plantilla base | el mismo archivo: tras los dos updates, `.composed` conserva implement, plan, specify, tasks y analyze; implement incluye el gate NestJS y la skill de Cursor también. `list_by_priority` pone el stack antes que core |
| D25-03 | `specify init --force` ponía `debug_leftovers_exclude` en `[]` y pisaba el resto de `hygiene.yml` | el mismo archivo: tras reinstalar, siguen `src/legacy.ts`, `h4_mode: warn`, `local/scratch/` y `team_note`, y `own_code_block` sigue en 1500 |
| D25-04 | `/speckit.implement` prohibía abrir el PR y init no instalaba la regla | el mismo archivo: `speckit.implement.md` de mas-core y del stack nest recomienda el PR con la plantilla y ya no dice `Do not push, do not open a pull request`. La constitución está en 1.2.1. Init con cursor-agent escribe `.cursor/rules/pr.mdc`; init con copilot escribe la sección `mas-pr-rule` en `AGENTS.md` |
| D25-05 | al cambiar de stack, `merge_hygiene_yml` conservaba entrypoint, rama, modo y globs del stack anterior | el mismo archivo: nestjs-react y luego `init --force --stack cakephp2-mysql` deja `entrypoint_kind: cake`, `production_branch: master`, `clean_code_mode: info` y `*Test.php`, sin `*.spec.ts`. `debug_leftovers_exclude` del usuario sigue |
| D25-06 | una carpeta `.github/` contaba como Copilot, y la ambigüedad cortaba también el modo interactivo | el mismo archivo: con cursor-agent y `.github/` el reinit no interactivo sigue en cursor-agent. Un repo que solo tiene `.github/workflows` dice `defaulting to 'copilot'`. Con dos manifiestos y TTY, `select_with_arrows` elige y sale 0 |
| D25-07 | un `hygiene.yml` de mas.1 o mas.4, sin `stack:`, se trataba como cambio de stack y perdía `h4_mode` y `size_excludes` | el mismo archivo: sin `stack:` y con `init-options` en nestjs-react, el reinit del mismo stack conserva `h4_mode: warn`, `local/scratch/` y `debug_leftovers_exclude`. Si `init-options` dice moodle3, `h4_mode` vuelve a block, se pierde `local/scratch/` y el exclude del usuario sigue |

## Alcance 5 (v1.4.5-mas.3)

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D26-01 | `no-magic-numbers` estaba en warn y no bloqueaba `lint:fast` | `tests/test_mas_v145_mas3.py`: `.oxlintrc.json` trae error con -1, 0, 1 y 404, `lint:fast` termina en `oxlint --deny-warnings`, `max-lines` 300 y `complexity` 10. `oxlint-ownership.mjs` declara la regla en error |
| D26-02 | el jsonl no tenía conteos por regla y por archivo, y no había `docs/metrics/harness.md` ni `pnpm metrics` | el mismo archivo: `lintFindings` cuenta `max-lines` en `pay.ts` y `renderHarness` escribe Archivos y Semanas. `pnpm metrics` es `harness-metrics.mjs`. El esqueleto incluye la plantilla `docs/metrics/harness.md` y no trae `runs.jsonl` |
| D26-03 | no había evals del harness en CI | el mismo archivo: `node scripts/run-evals.mjs` sale 0. El workflow `nestjs-react-d18.yml` lo ejecuta |
| D26-04 | no existían `pnpm gen module` ni `pnpm gen page` | el mismo archivo: `renderPage` incluye `useTranslation` y `t("title")` y no tiene dígitos. El script `gen` despacha `module` y `page` |
| D26-05 | si `pnpm audit` fallaba no corría Semgrep, y si oxlint fallaba no corría madge | el mismo archivo: `security.yml` y `lint-gates.yml` tienen `if: always()` y un paso final. `run-independent-gates.mjs --self-test` sale 0 |
| D26-06 | `check-mutation` ignoraba `mutation.exclude` | el mismo archivo: un `**/*.repository.ts` no entra al plan y el service sí |
| D26-07 | la cobertura contaba `.specify/reference` | el mismo archivo: un diff bajo `.specify/reference/apps/api/src` deja `lineTotal` en 0 |
| D26-08 | `specify preset list` con la misma prioridad ordenaba `mas-core` antes que el stack | el mismo archivo: la salida lista `mas-stack-nestjs-react` antes que `mas-core`. `list_by_priority` coincide |
| D26-09 | la telemetría leía `process.env.CI` y `check-env-example`, que también recorría `scripts/`, lo exigía en `.env.example` | el mismo archivo: `check-env-example.mjs --self-test` falla si `PORT` falta en la app, ignora `process.env.CI` en `scripts/` y rechaza un nombre armado por partes en `apps/`. La telemetría usa `process.env.CI` y `process.env.SPEC_FEATURE` literales |
| D26-10 | `docs/metrics/runs.jsonl` no debe versionarse en las ramas de trabajo ni en main o master; el historial va a la rama `metrics` | el mismo archivo: `.gitignore` excluye `docs/metrics/runs.jsonl` y `.specify/telemetry/runs.jsonl`. `pnpm metrics` lee `origin/metrics`. El esqueleto ya no trae un workflow que publique en `metrics` (se quitó `harness-weekly.yml` en 1.4.5+mas.7; ver «Guardar las métricas»); `scripts/merge-week-metrics.mjs` queda para retomarlo |
| D26-11 | un diff podía agregar un disable, un test saltado, un umbral más bajo, un ignore nuevo o un `process.env` armado por partes | el mismo archivo: `check-gate-gaming.mjs --self-test` falla en los cinco fixtures y pasa en la versión justificada. `lint-gates.yml` lo corre con `if: always()`. `AGENTS.md` prohíbe esquivar un gate |
| D26-12 | la API no tenía logs JSON, request id, ocultamiento ni audit, y la web no tenía fixture de consola | el mismo archivo: `logging.spec.ts` exige JSON, `X-Request-Id`, cada campo oculto y los cinco eventos de audit. El fixture de la web está en `check-lint-fixtures.mjs`. `.env.example` tiene `LOG_LEVEL`. No hay paquete de trazas |
| D26-13 | no había archivo de log, o quedaba prendido sin pedirlo | el mismo archivo: sin `LOG_FILE` no aparece `pino-roll` ni un archivo; con `LOG_FILE` el JSON oculta `password`. `.env.example` documenta `LOG_FILE` y `LOG_FILE_RETENTION_DAYS`. `.gitignore` y `.dockerignore` ignoran `logs/` |
| D26-14 | el spec de logging usaba `@example.com` y knip veía `pino-pretty` y exports sin uso | el mismo archivo: `check-no-example-slice.mjs` sale 0 y el spec usa `person@infra.test`. `pino-pretty` se resuelve con `require.resolve`. `rollOptions` e `isSensitiveKey` no se exportan |
| D26-15 | `no-magic-numbers` era warning y `Number("14")` esquivaba el gate | el mismo archivo: `.oxlintrc.json` trae `error`, `lint:fast` termina en `oxlint --deny-warnings` y `DEFAULT_LOG_FILE_RETENTION_DAYS` es 14. `check-gate-gaming.mjs --self-test` falla el fixture `f-wrapped` y pasa justificado |
| D26-16 | un criterio de aceptación podía quedar sin test, o un test citar un id inexistente | el mismo archivo: `check-spec-traceability.mjs --self-test` falla los fixtures `missing` y `unknown` y pasa `ok`. La plantilla de spec numera `AC-01`. `lint-gates.yml` corre el check con `if: always()` |
| D26-17 | una dependencia nueva podía no existir, tener menos de 30 días o traer otra licencia | el mismo archivo: `check-new-deps.mjs --self-test` falla joven, ausente, registro caído y licencia fuera de `deps.allowedLicenses`, y pasa con MIT viejo o con `## Excepciones de gates`. Sin red |

## Seguridad de revisión (v1.4.5-mas.4)

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D27-01 | el asunto del commit se interpolaba en un comando de shell | `tests/test_mas_v145_mas4.py`: los skills de fase e implement escriben `.git/COMMIT_MSG` y usan `git commit -F`; `auto-commit.sh` y `release-trigger.yml` no meten `${{ }}` ni el mensaje dentro de `git commit -m` |
| D27-02 | publish-metrics descargaba el artefacto de cualquier run | el mismo archivo: `nestjs-react-metrics.yml` (el de este repositorio; el esqueleto ya no trae `harness-weekly.yml`) limita `workflow_run` a su workflow de CI, `main`, `push`, `success` y el mismo repositorio, descargan solo `github.event.workflow_run.id`, y `acceptTelemetry` rechaza tamaño, esquema y caracteres de control antes de publicar. El job solo tiene `actions: read` y `contents: write` |
| D27-03 | `check-new-deps.mjs` aceptaba una caché commiteada del registro, también si un symlink externo resolvía dentro del worktree | el mismo archivo: `readExternalCache` ignora una ruta dentro del worktree, `cacheDirIsExternal` usa `realpathSync` en la raíz y en la caché si existe, `trackedRegistryCache` falla si `node_modules/.cache/npm-registry/` está en git, `.gitignore` la ignora y `lint-gates.yml` restaura `actions/cache` con `hashFiles('pnpm-lock.yaml')`. `test_d27_09_symlink_cache_inside_the_worktree_is_rejected` |
| D27-04 | la licencia se leía de `dist-tags.latest` y no de la versión pineada, y una versión con `/` o `..` podía pedir `latest` | el mismo archivo: `versionRegistryUrl` codifica cada segmento con `encodeURIComponent`, solo arma la URL si la versión es semver estricto, el `version` del registro tiene que ser el del lock y la integridad del lock se compara con `dist.integrity`. Sin integridad no aprueba. El test comprueba el host con `new URL(url).hostname`, no con una subcadena |
| D27-05 | `writes redacted JSON when a path is set` leía el archivo antes de que pino terminara de escribirlo y `JSON.parse` veía una línea vacía | `apps/api/src/logging/pino-options.ts`: `writeRolledLog` espera `logger.flush` y el evento `finish` del stream antes de resolver. Lo cubre `logging.spec.ts` en el job `reference`. El PR no tocó ese spec; el fallo era la carrera |
| D27-06 | `node-ipc@9.1.1/../latest` pedía la licencia de `latest` | `tests/test_mas_v145_mas4.py`: `isStrictSemver` rechaza esa versión, `versionRegistryUrl` devuelve null y `review` no la aprueba aunque el registro diga MIT |
| D27-07 | el registro podía devolver otra versión que la pineada | el mismo archivo: `review` falla si `publishedVersion` no es la del lock |
| D27-08 | un pin sin integridad quedaba aprobado | el mismo archivo: `review` falla si el pin no trae `integrity` |
| D27-09 | un symlink fuera del repo que apuntaba adentro pasaba como caché externa | el mismo archivo: `cacheDirIsExternal` resuelve el symlink con `realpathSync` y lo trata como interno |
| D27-10 | el job `reference` (142673138835 en `dd60d0d` y 142677179335 en `e404257`) salía 1 después del caso negativo de fidelity | esas líneas son el caso negativo de `fixtures/fidelity/mismatch`, que el workflow exige. El exit 1 era `pnpm audit --audit-level=high` por `cross-spawn` `GHSA-ghv9-86vm-4v8m`. `pnpm-workspace.yaml` fija `cross-spawn` en `7.1.2` (Node `>=8`, no exige más que 26.13.1) y el lockfile se regeneró. `pnpm audit --audit-level=high` sale 0 |
| D27-11 | una caché externa sin `publishedVersion` hacía que `review` devolviera `[]` | `readExternalCache` exige `publishedVersion` string igual a la versión pineada. `review` trata un `publishedVersion` ausente como fallo. La clave de `actions/cache` termina en `REGISTRY_CACHE_SCHEMA` (`schema-2`) |
| D27-12 | `publishedVersion` numérico se saltaba la comparación | el mismo archivo: si no es string, `review` no aprueba y la caché se descarta |
| D27-13 | `integrityMismatch: false` guardado en la caché ocultaba otra integridad | la caché no se cree ese booleano: `publishedIntegrity` se compara con la integridad del lock al leer y otra vez en `review` |
| D27-14 | una integridad distinta a la del lock podía acompañar `integrityMismatch: false` | `cachedRecordIsValid` exige que `integrity` y `publishedIntegrity` sean la del lock. Si no, `readExternalCache` devuelve null y `review` no aprueba |

## Minutos de CI (v1.4.5-mas.5)

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D28-01 | ningún workflow cancelaba la corrida anterior, o un workflow que publica también cancelaba | `tests/test_mas_v145_mas5.py`: cada YAML del esqueleto trae `cancel-in-progress: true` (desde 1.4.5+mas.7 ya no hay en el esqueleto un workflow que publique, así que no queda excepción) |
| D28-02 | `integration` y `upgrade-datos` corrían aunque `verify` fallara, y `ci.yml` repetía `pnpm audit` | el mismo archivo: `ci.yml` declara `needs: [verify]` en esos dos jobs y no contiene `pnpm audit`. `security.yml` sí lo contiene |
| D28-03 | cuatro jobs de lint y los gates baratos pedían cada uno su install | el mismo archivo: `lint-gates.yml` tiene un solo job y, en ese orden, gitleaks, commits, pr-hygiene, oxlint y madge. `gitleaks.yml` y `commits.yml` no se disparan en `pull_request` |
| D28-05 | un cambio de docs disparaba verify completo, no había caché de pnpm y el push a la rama de integración repetía el PR | el mismo archivo: `verify` clasifica `specs/`, `docs/`, `.md` y `.mdx`, `setup-node` usa `cache: pnpm`, y el push corría solo `post-merge` (el job se quitó en 1.4.5+mas.7: ver D28-22) |
| D28-06 | `visual.yml` era obligatorio en el pull request y podía capturar pantallas | el mismo archivo: el trigger es solo `workflow_dispatch` (antes de 1.4.5+mas.7 también `schedule`; ver D28-22), sin `pull_request`, y el archivo no menciona `screenshot` |
| D28-10 | cada job de `ci.yml` volvía a instalar y a construir | el mismo archivo: `prepare` publica `ci-workspace` y los jobs que lo necesitan lo bajan. Hay un solo `pnpm install`. La caché de build usa el hash de `pnpm-lock.yaml` y Node 26.13.1 |
| D28-11 | cada pull request corría la suite entera, sin shards ni caché de Vitest o Playwright | el mismo archivo: `ci-test-plan.mjs` elige `--changed origin/<github.base_ref>` y cae a la suite completa si falta un test, si la base es `main`/`master`, en `workflow_dispatch` (en push y en el cron hasta 1.4.5+mas.7; ver D28-22). `verify`, `integration` y `e2e-critical` agregan los shards. La cobertura del diff reutiliza el lcov afectado y no acepta un archivo vacío |
| D28-04 | Stryker corría e instalaba aunque el diff no tuviera código mutable, o el umbral bajaba | `tests/test_mas_v145_mas5.py`: el job `mutation` tiene `needs: [diff-quality]`, el install y `--run` dependen de `--has-mutable`, y `thresholds.break` sigue en `plan.threshold` con `--incremental` |
| D28-08 | mutation, diff-quality y los e2e que no son critical corrían también en un pull request borrador | el mismo archivo: esos jobs tienen `github.event.pull_request.draft == false`. El trigger incluye `ready_for_review`. verify, lint-gates, security y e2e-critical no usan ese `if` |
| D28-09 | el flujo de agentes no era el mismo en la constitución, `AGENTS.md` y `ci-minutes.mdc`, o faltaban `lint:fast`, `typecheck` o el ignore de basura | el mismo archivo: la sección `## Flujo de agentes` tiene los ocho puntos, la excepción de agentes en la nube y es idéntica en los tres archivos. `package.json` define `lint:fast` y `typecheck`. `.gitignore` trae `*:Zone.Identifier`, `.env*` con `!.env.example`, `dist` y `build`. `preset update` repone la regla |
| D28-12 | `@nestjs/cli` arrastraba `minimatch` 11.0.5, dentro de GHSA-cf2h-pxjq-68xw | el mismo archivo: el override `minimatch@>=11.0.0 <11.0.7` fija `11.0.7` y el lockfile no resuelve `11.0.0`–`11.0.6` |
| D28-13 | la caché de `dist` se restauraba después de `pnpm build` y la clave no incluía las fuentes | el mismo archivo: `Caché de builds` va antes de `Build`, y la clave incluye el lockfile, `apps/**/*.ts`, `packages/**/*.ts` y Node 26.13.1 |
| D28-14 | si `verify` fallaba, `integration` quedaba verde porque los shards estaban skipped | el mismo archivo: el agregador solo acepta shards skipped en un borrador o en un diff de docs con `verify` en verde |
| D28-15 | `unit` ejecutaba `node_modules` de Node 26.13.1 sin fijar esa versión | el mismo archivo: el job `unit` usa `actions/setup-node` con `.nvmrc` |
| D28-16 | los shards de cobertura subían el mismo `lcov.info` y uno pisaba al otro | el mismo archivo: cada shard publica `lcov-${{ matrix.shard }}` y el agregador concatena todos los `lcov.info` |

## Mejoras J18 (benchmark de kits, v1.4.5-mas.7)

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| J18-01 | el tamaño del PR por líneas bloqueaba; ahora solo avisa sobre 800 | `tests/test_mas_hygiene.py` (`test_d23_07_size_budget`, `test_d23_25_size_never_blocks`) |
| J18-02 | Moodle corría PHPUnit del core y Behat guardaba capturas de fallos | `tests/test_mas_testing_kit.py`: `test_moodle_kit_runs_no_core_phpunit`, `test_moodle_behat_saves_no_screenshots`, `test_checker_flags_behat_failure_dumps` |
| J18-03 | un `install.xml` cambiado sin paso en `db/upgrade.php` no se veía (K12) | `tests/test_mas_upgrade_and_shared_files.py` (`check-moodle-upgrade`, sh y ps1) |
| J18-04 | Cake con `csrfCheck`/`validatePost` en `false`, `Security` descargado o `unlockedActions` pasaba el gate (K2) | `tests/test_mas_security_gate.py::test_d29_17_cake_rules_catch_csrf_turned_off` y `tests/fixtures/semgrep/cake_csrf_*.php` |
| J18-05 | el escaneo completo bloqueaba por código heredado que el PR no toca (K4, K5) | `test_d29_16_full_scan_never_blocks_on_inherited_code` (`--changed`, `.specify/security-baseline.txt`) y `test_d29_18_moodle_rules_exclude_classes_when_the_plugin_is_the_repo_root` |
| J18-06 | `tsc` bloqueaba por errores del starter en archivos fuera del cambio (K3); phpcs 4 con exit 3 se leía como "no midió" (K10) | `tests/test_mas_static_gates.py`: `test_d31_05b_*`, `test_d31_02b_*` |
| J18-07 | un `@Public()` nuevo no aparecía en ningún gate (K1) | `test_d29_19_nest_public_endpoint_is_listed_as_a_warning` (WARNING, no bloquea) |
| J18-08 | el esqueleto no traía el job e2e con Postgres limpio, API real y Playwright que pide la constitución; `e2e-critical` solo juntaba `e2e/critical/` (B5) | `tests/test_mas_nestjs_j18.py`: `.github/workflows/e2e.yml` (`e2e-full`) y `playwright.critical.config.ts` con `testDir: "./e2e"` y `grep: /@critical/` |
| J18-12 | `test:e2e` del API listaba solo `api.e2e.ts` y `throttle.e2e.ts`, así que el e2e de una feature no corría (B6) | `tests/test_mas_nestjs_j18.py::test_j18_api_e2e_collects_feature_specs`: `vitest run --config vitest.e2e.ts --exclude test/mcp.e2e.ts` (el include es `test/**/*.e2e.ts`; MCP tiene su script) |
| J18-09 | `upgrade-on-data.mjs` listaba la carpeta de migraciones y no su contenido, así que la base no recibía migraciones (B3) | `tests/test_mas_nestjs_j18.py::test_j18_upgrade_on_data_lists_base_migrations` |
| J18-10 | el health check de Cake exigía 2xx en `/` y con `debug` 0 el home da 404 (K11) | `tests/test_mas_testing_kit.py::test_cake_serve_app_accepts_a_404_home` |
| J18-11 | nada avisaba cuando un PR tocaba archivos compartidos del starter | `tests/test_mas_upgrade_and_shared_files.py` (`check-shared-files`, solo aviso) |

## Ramas de feature (v1.4.5-mas.7)

Afecta a los seis stacks. El diagnóstico hablaba de D27-01..03; esos ids ya documentan la release mas.4, así que estos casos usan el siguiente id libre.

| ID | Qué se rompió | Dónde se prueba |
| --- | --- | --- |
| D28-17 | al volver a la base, la numeración solo miraba `specs/` y repetía `001` | `tests/test_mas_branch_sprawl.py`: `test_d28_17_number_counts_unmerged_feature_branches` y el gemelo de Python. El número también cuenta ramas `NNN-*` locales y remotas |
| D28-18 | un re-run de `/speckit.specify` en la rama de la feature hacía `git checkout -b` otra vez | el mismo archivo: `test_d28_18_rerun_on_the_feature_branch_reuses_it` con `--reuse-current`. PowerShell usa `-ReuseCurrent` |
| D28-19 | `finish-feature` inventaba `main` en el primer commit cuando la base era `testing`, `master` o `develop` | el mismo archivo: `test_d28_19_finish_feature_does_not_invent_main_on_a_testing_repo` (bash y, si hay `pwsh`, PowerShell) |
| D28-20 | el hook `before_specify` de la extensión git creaba una segunda rama además de la de MAS | el mismo archivo: `test_d28_20_git_extension_branch_is_not_duplicated`. `speckit.specify.md` prohíbe volver a correr `create-new-feature-branch` y `--reuse-current` se queda en la rama `NNN-*` aunque `specs/` todavía no exista |

## Guardar las métricas (v1.4.5-mas.7)

| ID | Qué cambió | Dónde se prueba |
| --- | --- | --- |
| D28-21 | se quitó `harness-weekly.yml` del esqueleto: el historial del arnés en la rama `metrics` no se publica por ahora (Simón lo retomará). Se conservan `scripts/merge-week-metrics.mjs` (con su `--self-test` y `acceptTelemetry`), `scripts/harness-telemetry.mjs` y el artefacto `harness-telemetry` que sube el smoke del kit (`nestjs-react-smoke.yml`; el `lint-gates.yml` del esqueleto no sube ese artefacto) | `tests/test_mas_v145_mas7.py::test_harness_weekly_is_gone_but_the_metrics_pieces_stay`. Los tests de `mas3`, `mas4`, `mas5` y `ci_summary` ya no exigen ese workflow |

## Los workflows solo corren en PR a testing, master y main (v1.4.5-mas.7)

| ID | Qué cambió | Dónde se prueba |
| --- | --- | --- |
| D28-22 | los workflows que el kit instala corrían también en `push` (a `main`, `testing`, `develop`, `master` o a cualquier rama) y en `schedule` (CI nocturno y `visual.yml`). Ahora `pull_request` queda filtrado a `branches: [testing, master, main]` y se quitan `push` y `schedule`; `workflow_dispatch` se conserva donde estaba. `ci.yml` pierde el job `post-merge`, la rama de `prepare` para eventos que no son PR y los `if` por `push`/`schedule`. `gitleaks.yml` (antes solo push a `main`) y `visual.yml` (antes solo `schedule`) quedan solo manuales. `commits.yml` y `upgrade-on-data.yml` siguen solo manuales, sin `pull_request` hasta que Simón decida. `security.yml` del núcleo pierde la rama `PUSH_BEFORE`. Los `tests.yml` de cakephp2, laravel y moodle corren en PR a esas ramas y a mano. `AGENTS.md`, `ci-minutes.mdc`, la constitución, `docs/mas/security-gate.md` y las guías de testing lo dicen | `tests/test_mas_v145_mas7.py::test_d28_22_workflows_run_only_on_pull_requests_to_testing_master_main`. Ajustados: `test_d28_05_docs_skip_and_pnpm_is_cached`, `test_d28_06_visual_is_not_a_pull_request_check`, `test_d28_11_affected_tests_shards_and_caches` y `test_d29_15_full_scan_mode_per_stack_and_manual_dispatch_runs_it` |

## Conventional Commits activo en todos los stacks (v1.4.5-mas.7)

| ID | Qué cambió | Dónde se prueba |
| --- | --- | --- |
| D28-23 | en los stacks PHP `conventional-commits.yml` quedaba solo como plantilla en `.specify/templates/ci/` y ningún PR validaba los commits. Ahora `specify init` (integración distinta de `none`) lo instala en `.github/workflows/conventional-commits.yml` con `pull_request` a `testing`, `master` y `main`, lo refresca solo si no fue editado, y la plantilla cae a `.specify/presets/mas-core/scripts/bash` en proyectos `--script ps`. nestjs-react no lo recibe porque `lint-gates.yml` ya corre commitlint sobre el título y cada commit del PR. El hook `commit-msg` sigue igual | `tests/test_mas_v145_mas7.py`: `test_d28_23_conventional_commits_is_an_active_pr_workflow_in_every_php_stack`, `test_d28_23_ps_projects_resolve_the_bash_validator_from_the_preset`, `test_d28_23_nestjs_keeps_commitlint_in_lint_gates_without_a_duplicate`, `test_d28_23_modified_workflow_is_kept_and_unmodified_one_refreshed`, `test_d28_23_integration_none_installs_no_workflow` y `test_d28_23_hygiene_excludes_the_kit_workflow` |

## Seguridad del esqueleto de auth (Agentic Security Review, v1.4.5-mas.7)

| ID | Qué cambió | Dónde se prueba |
| --- | --- | --- |
| D28-24 | login CSRF: `CsrfGuard` devolvía `true` para todo handler `@Public()` antes de mirar el origen, así que un formulario de otro sitio podía hacer `POST /auth/login` y plantar una sesión con la cuenta del atacante. Ahora en métodos no seguros corre `crossSite()` (rechaza `Sec-Fetch-Site: cross-site` y, con `CORS_ORIGIN` definido, un `Origin` ajeno) antes del atajo público; un handler `@Public()` solo se salta `csrfValid()`, porque todavía no hay sesión. `@SkipCsrf()` sigue siendo la exención Bearer (MCP). Mismo origen o sin header sigue pasando | `csrf.guard.spec.ts` (cross-site y `Origin` ajeno en `@Public()` dan 403; same-origin, `none` y sin header pasan); `test/api.e2e.ts` («rejects a cross-site login without setting session cookies»); `tests/test_mas_v145_mas7.py::test_d28_24_csrf_guard_checks_the_origin_before_the_public_shortcut` |
| D28-25 | el login aceptaba intentos sin límite por cuenta: solo había el throttler global por IP con `LOGIN_THROTTLE_LIMIT` (1000/min) y `isLocked` nunca se llenaba. Ahora cada fallo suma en `rate_limit_buckets` con la clave `login-account:<sha256 del email normalizado>` en la misma transacción (`pg_advisory_xact_lock` + upsert) que refleja el contador en `users.failed_login_count` / `users.locked_until` (migración `20261209000000_login_lockout`). `LOGIN_LOCKOUT_THRESHOLD` fallos (5) en `LOGIN_LOCKOUT_WINDOW_SECONDS` (900) bloquean `LOGIN_LOCKOUT_COOLDOWN_SECONDS` (900); un login correcto reinicia. Un email inexistente se cuenta y bloquea igual, Argon2 corre siempre y la cuenta bloqueada responde el mismo 401. El login lleva `SensitiveThrottle("credentials")`: el throttler `credentials` (`skipIf` lee la metadata) aplica `LOGIN_IP_THROTTLE_LIMIT` (10/min) por IP solo en esas rutas. El componente `nest-throttler` de `components.yml` ya no se cumple solo con el paquete: exige `failed_login_count` en el schema, `LOGIN_LOCKOUT_THRESHOLD` en el código y las dos variables en `.env.example`. Los workflows de e2e suben `LOGIN_IP_THROTTLE_LIMIT` a 1000 igual que `LOGIN_THROTTLE_LIMIT` | `auth-lockout.service.spec.ts`, `auth.repository.spec.ts`, `auth.controller.spec.ts`, `sensitive.decorators.spec.ts`, `env.spec.ts`; `test/api.e2e.ts` («locks an account after 5 failed logins»), `test/throttle.e2e.ts` («limits POST /auth/login per IP»); `tests/test_mas_v145_mas7.py::test_d28_25_login_has_an_account_lockout_and_its_own_ip_limit` y `::test_d28_25_nest_throttler_requires_account_lockout` |
| D28-26 | la cookie de refresh salía como `__Secure-refresh_token` con `Path=/api/v1/auth`: sin `__Host-`, un subdominio hermano podía plantar o sombrear una cookie con `Domain`. Ahora es `__Host-refresh_token` con `Path=/` y sin `Domain` (en HTTP local `refresh_token`, también en `/`), y solo `AuthService.refresh` la lee. Al emitir y al limpiar se expira la cookie vieja en `/api/v1/auth` (`__Secure-refresh_token`, o `refresh_token` en HTTP), para que un navegador que la guardaba no la mande primero. Control 6 del stack, la constitución, `security_controls`, `components.yml` y `docs/mas/components.md` lo dicen | `session-cookies.service.spec.ts`; `test/api.e2e.ts` (`__Host-` y `Path=/` en las tres cookies, la vieja expirada); `tests/test_mas_security_controls.py::test_d28_07_nest_reference_uses_csrf_csrf_passport_and_secure_cookies`; `tests/test_mas_v145_mas7.py::test_d28_26_refresh_cookie_is_host_prefixed_at_root_path` |
| D28-27 | el job `Lint & dependency audit` del PR #35 fallaba en cinco pasos: `ruff` (`kit_refresh` sin importar en la anotación de `install_mas_stack_presets` y `MAS_STACKS` sin usar en `test_mas_static_gates.py`), la guardia de migración a `FileHelper` (E/S directa nueva en `__init__.py` y en los instaladores del kit), `git diff --check` (línea en blanco al final de `tests/test_mas_nestjs_j18.py`) y `markdownlint` (MD038 en `clean-code-gate.md` y MD037 en `components.md` por `__Host-…` sin comillas). `__init__.py` ya no toca el disco (usa `replace_reference_skeleton`, `snapshot_root_files` y `mark_changed_root_files` de `kit_refresh.py`), los cuatro instaladores del kit quedan listados en `LOW_LEVEL_BOUNDARY_ALLOWLIST` y documentados en `design/file-helper.md`, y el nombre de las cookies va entre comillas en `components.yml`. | `tests/test_mas_v145_mas7.py::test_d28_27_*` |
| D28-28 | `scripts/check-shadcn.mjs` recorría todo el proyecto, incluido `.specify/components.json` (el registro de componentes obligatorios del kit, sin `aliases`), y fallaba con `aliases must point at @demo/ui` en el smoke `reference`, que instala el kit con `specify init` antes de `pnpm verify`. Ahora `.specify` (metadatos del kit) se salta. | `tests/test_mas_v145_mas7.py::test_d28_28_*` |
| D28-29 | el job `e2e-critical` de `nestjs-react-d18.yml` arrancaba Playwright sin Postgres ni cliente Prisma: `playwright.critical.config.ts` levanta la API real (`nest build`), que fallaba con errores de tipos al faltar `src/generated/prisma`, y el seed necesita la base e2e. Ahora el job tiene el servicio `postgres:16`, las variables de CI y el paso `generate, migrate deploy, seed`, igual que los shards de `e2e-critical.yml` del esqueleto. | `tests/test_mas_v145_mas7.py::test_d28_29_*` |
| D28-30 | `Test Python` en `windows-latest`: 56 tests fallaban. En el runner, `bash` de `CreateProcess` es el lanzador de WSL de `System32` (sin distribución), así que los tests de los scripts `.sh` del kit, que no llevaban `requires_bash`, recibían su mensaje en UTF-16; los escenarios `ps` con herramientas falsas escritas en bash no pueden correr en PowerShell de Windows; y `report.py` y `check_testing_config.py` imprimían con cp1252 (`UnicodeEncodeError` con `→`, o bytes que la prueba no decodificaba como UTF-8). Los tests que ejecutan bash usan `requires_bash`, los `ps` con herramientas falsas se saltan en Windows con su motivo (corren en Linux y macOS) y los dos scripts fuerzan stdout y stderr a UTF-8. | `tests/test_mas_v145_mas7.py::test_d28_30_*` |
| D28-31 | los scripts del esqueleto (`check-shadcn`, `check-colors`, `check-i18n`, `check-lint-fixtures`, `check-duplicate-contract-fixtures`, `check-settings-card`, `check-skips`, `check-prerelease`, `check-mjml`, `run-knip`, `generate-openapi`), `eslint.config.js`, `vite.config.ts` y los e2e armaban rutas con `new URL(..., import.meta.url).pathname`, que deja `%20` en vez de espacios (`ENOENT` en un proyecto bajo una ruta con espacios) y en Windows da `/C:/...` (`C:\C:\...`). Ahora usan `fileURLToPath` de `node:url`. | `tests/test_mas_v145_mas7.py::test_d28_31_*` |

## Audit high del esqueleto (2027-01)

| ID | Causa | Dónde se prueba |
| --- | --- | --- |
| D28-32 | avisos high publicados después del 17-dic-2026: `mysql2` 3.24.4 (`GHSA-f763-mv98-7rv9`), `parse5` 7.3.0 (`GHSA-wp8c-jm64-5g84`), `domutils` 2.8.0 y 3.2.2 (`GHSA-42h4-gpjh-8xhf`, `GHSA-67qx-9g9r-35qr`) y `js-yaml` 4.3.2 (`GHSA-2xrw-5p2q-h55j`). `pnpm audit --audit-level=high` del job `reference` salía 1. Overrides acotados en `pnpm-workspace.yaml` fijan 3.25.0, 8.1.1, 4.1.0 y 4.3.3 | `tests/test_mas_nestjs_audit.py::test_d28_32_lockfile_resolves_patched_high_audit_packages` lee el lockfile y exige esas versiones mínimas; falla en `11ac2114` (`main`) y pasa en esta rama. El job `reference` sigue corriendo `pnpm audit --audit-level=high` |
| D28-33 | el override `domutils@<=4.0.2` → `4.1.0` cerraba el audit y rompía selectores: `cheerio@1.0.0`/`1.2.0`, `juice@11.1.1` y `css-select@5.2.2`/`6.0.0` usan `domutils` como adapter y `4.1.0` ya no exporta `isTag` (`TypeError: adapter.isTag is not a function`). No hay parche dentro de 2.x ni 3.x, y las últimas publicadas de esos consumidores siguen pidiendo esas majors. `check-mjml` solo compilaba `welcome.mjml` y no lo veía. El parche local de `domutils@4.1.0` reexporta `isTag`, `isCDATA`, `isText`, `isComment`, `isDocument` y `hasChildren` desde `domhandler` | `scripts/check-html-select.mjs` corre en `pnpm lint` del esqueleto: selectores de cheerio, inline de juice y `css-select`. `tests/test_mas_nestjs_audit.py::test_d28_33_html_selectors_run_against_the_installed_lockfile` exige el script, el parche y, si hay `node_modules`, que el script salga 0. Falla en `68df3dfb` y pasa en esta rama |

## Versiones probadas

`specify init --stack nestjs-react` copia `pnpm-lock.yaml` y los `package.json` del esqueleto a `.specify/reference/`. Lo comprueba `test_reference_lockfile_is_what_init_installs`. El job `reference` hace `pnpm install --frozen-lockfile` sobre esa copia. Renovate solo actualiza el esqueleto (`renovate.json`); ese PR tiene que pasar este workflow. Así se cumple «última estable» sin resolver versiones en cada proyecto.

## Pre-mortem

| Riesgo | Qué haría fallar la demo | Chequeo |
| --- | --- | --- |
| PM-01 | Postgres recién instalado, sin cluster o sin `postgresql.conf` | `scripts/ensure-postgres.sh` sale 1 y dice cómo correr `initdb`. El job `reference` lo ejecuta contra postgres:16 |
| PM-02 | Corepack sin permiso de escritura en `/usr` | el job `reference` usa `npm config set prefix ~/.local`. El README del esqueleto documenta Linux, macOS, Windows y nvm |
| PM-03 | PATH de nvm vacío | el README indica `source "$NVM_DIR/nvm.sh"` antes de `pnpm` |
| PM-04 | Playwright sin navegadores | `scripts/ensure-playwright.mjs` sale 1 con el comando `pnpm exec playwright install chromium`. El job lo corre después de instalar solo chromium |
| PM-05 | puertos 3000, 4173 o 5432 ocupados | Playwright reserva un puerto libre. La base se elige con las URLs, no asumiendo que 5432 esté libre para la app |
| PM-06 | flujo de scripts sin LLM en un repo vacío | paso de CI en bash (Ubuntu y macOS) y PowerShell (Windows): init, create-new-feature, setup-plan, setup-tasks, ensure-feature-branch en la rama y en `main`, y `finish-feature` (repo nacido vacío, `main` con commits, árbol sucio) |
| PM-07 | migración desde cero, seed dos veces, URLs distintas, truncado | job `reference`: `migrate deploy` de las dos bases, `pnpm db:seed` dos veces, `scripts/truncate-e2e.mjs` en el global setup y en el e2e de API |
| PM-14 | el esqueleto no incluye un slice de ejemplo | el job de referencia ejecuta `node scripts/check-no-example-slice.mjs` y falla si reaparece un módulo o una cuenta de demostración |
| PM-08 | cookies HttpOnly, CSRF rotado en logout, refresh, 429 aislado, MCP con guard JWT | `pnpm test:e2e:api`, `test/throttle.e2e.ts` (instancia propia con límite 2) y `pnpm test:e2e:mcp` |
| PM-09 | es-CL, axe, `routeTree.gen` antes del typecheck, paths `@demo/ui` | `pnpm --filter @demo/web test`, Playwright + axe, `pnpm routes:gen` al inicio de `typecheck` |
| PM-10 | drift de OpenAPI o del api-client, i18n, eslint strict, madge, CASL, tests skipped | `pnpm verify` |
| PM-11 | una dependencia directa prerelease o un lockfile que no instala congelado | `pnpm install --frozen-lockfile` y `node scripts/check-prerelease.mjs`. El checker mira los `package.json` del esqueleto. Rangos transitivos que pnpm anota (`@emnapi/*` beta, `@visx/*` alpha) no son dependencias directas y no rompen el install. `auditConfig.ignoreGhsas` omite `GHSA-fc5q-39xc-vjpf`: picomatch 4.0.7 es la última estable y el aviso no tiene versión parcheada; entra por shadcn y fast-glob |
| PM-12 | warnings de engines o peers rompen el install | están documentados en el README del esqueleto; el install de CI no usa `--strict-peer-dependencies` y el warning de Prisma en Node 26 no es un fallo |
| PM-13 | un snippet de la constitution o de un skill no compila (el caso de `prisma.config.ts`) | `scripts/compile-preset-snippets.mjs` contra los `node_modules` del esqueleto |

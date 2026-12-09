# Kit de testing para Laravel (+ React / Inertia opcional)

> **Spec Kit MAS:** este kit lo instala `specify init --stack <stack>`. Los archivos de proyecto
> (`.github/workflows/tests.yml`, `.github/scripts/`, `e2e/`) se escriben en la raíz solo si no existen;
> la copia completa, con ejemplos, queda en `.specify/testing/`. Reglas fijas del kit: runners
> `ubuntu-latest`, Node `@@NODE_VERSION@@` y Playwright con `screenshot`, `video` y `trace` en `'off'`.
> Revisa un proyecto con `python3 .specify/testing/check_testing_config.py` o con la skill
> `mas-testing-config`. Las secciones de "copiar" siguen valiendo para instalar el kit a mano.

Base reutilizable para **unitarios, integración (Feature) y Playwright** en un proyecto Laravel moderno. Misma filosofía que el kit Moodle: scripts fuera del YAML, regla “cero tests”, Step Summary y e2e que levanta la app de verdad.

---

## 1. Contenido del kit

```
laravel-kit-tests/
├── README.md
├── .gitattributes
├── .github/
│   ├── workflows/tests.yml
│   └── scripts/
│       ├── report.py                 ← resumen JUnit (falla si 0 tests)
│       ├── wait-mysql.sh
│       ├── create-db.sh
│       ├── serve-app.sh              ← php artisan serve en CI
│       ├── create-playwright-users.php
│       └── has-e2e.sh
├── examples/phpunit.suites.xml       ← testsuites Unit / Feature
├── tests/
│   ├── Unit/ExampleHelperTest.php
│   └── Feature/ExampleHealthTest.php
└── e2e/                              ← Playwright
    ├── package.json, playwright.config.ts
    └── tests/auth.spec.ts, helpers.ts, example.spec.ts
```

---

## 2. Instalación en el proyecto destino

| Del kit | Al proyecto | Obligatorio |
|---------|-------------|-------------|
| `.github/workflows/tests.yml` | `.github/workflows/tests.yml` | Sí |
| `.github/scripts/*` | `.github/scripts/` | Sí |
| `tests/Unit/*` / `tests/Feature/*` | `tests/...` | Como referencia / primer caso |
| `examples/phpunit.suites.xml` | fusionar en `phpunit.xml` | Sí (nombres `Unit` y `Feature`) |
| `e2e/` | `e2e/` | Solo si usás Playwright |

Después:

1. `chmod +x .github/scripts/*.sh` (y commit del bit de ejecución).
2. Ajustá `env` de `tests.yml` (`PHP_VERSION`, `APP_NAME`, ramas, credenciales e2e).
3. `.gitignore` en la raíz:
   ```gitignore
   /reports/
   /e2e/node_modules/
   /e2e/test-results/
   /e2e/playwright-report/
   /e2e/storageState*.json
   ```
4. Borra los `Example*` cuando tengas tests reales. **Regla cero tests**: si una capa corre pero no ejecuta casos, el job falla.

---

## 3. Capas

| Job | Qué corre | Requisitos |
|-----|-----------|------------|
| **unitarios** | `php artisan test --testsuite=Unit` (SQLite `:memory:`) + Vitest si hay `vitest.config.*` | Suite `Unit` no vacía. Vitest y `npm install` son opcionales (solo si hay `package.json`) |
| **integracion** | MySQL + `migrate` + `npm run build` si existe el script + `--testsuite=Feature` | Suite `Feature` no vacía. Sin frontend, el build se omite |
| **e2e** | migrate + seed usuario + `artisan serve` + Playwright | Solo si hay `*.spec.ts/js` en `e2e/` o `tests/e2e/` |

```
unitarios ─┐
integracion┼─► e2e (si hay specs)
e2e_gate ──┘
```

---

## 4. Variables a ajustar (`env` del workflow)

| Variable | Default | Cuándo cambiarla |
|----------|---------|------------------|
| `PHP_VERSION` | `8.3` | Según el proyecto |
| `NODE_VERSION` | `@@NODE_VERSION@@` | Fijo en el kit MAS (mismo valor que `e2e/.nvmrc`) |
| `APP_KEY` | dummy fijo | Cualquier key válida base64 para testing |
| `DB_*` | MySQL root sin clave | Normalmente no; BD desechable del service |
| `PORTAL_BASE_URL` | `http://127.0.0.1:8000` | Debe coincidir con `APP_URL` y `serve-app.sh` |
| `PORTAL_LOGIN_PATH` | `/login` | Ruta real de login (Breeze/Fortify/custom) |
| `PORTAL_TEST_EMAIL` / `PORTAL_TEST_PASSWORD` | fijos de CI | Sincronizar con `create-playwright-users.php` |
| `on.pull_request.branches` | testing, master, main | Las ramas que reciben PR (no hay disparador `push`) |

---

## 5. Playwright

```bash
cd e2e
npm install
npm run playwright -- install chromium

export PORTAL_BASE_URL="http://127.0.0.1:8000"
# En otra terminal: php artisan serve
PORTAL_TEST_EMAIL=... PORTAL_TEST_PASSWORD=... npm run storage:login
npm test
```

**Adaptar**: selectores de `auth.spec.ts` si no usás Breeze; `project_seed` no aplica — el seed es `create-playwright-users.php` (modelo `User`).

---

## 6. Checklist

- [ ] Copiar `.github/`, `e2e/`, ejemplos de `tests/` según la tabla.
- [ ] `phpunit.xml` con testsuites `Unit` y `Feature`.
- [ ] `chmod +x .github/scripts/*.sh`.
- [ ] Ajustar `env` y ramas.
- [ ] Sincronizar email/password e2e ↔ `create-playwright-users.php`.
- [ ] `.gitignore` de reports / Playwright.
- [ ] Primer push: Step Summary con las 3 capas (e2e solo si hay specs).

---

## 7. Problemas frecuentes

| Síntoma | Causa / solución |
|---------|------------------|
| `Testsuite Unit not found` | Falta el testsuite en `phpunit.xml` (ver `examples/phpunit.suites.xml`) |
| report.py: “no se ejecutó ningún test” | Suite vacía o mal nombrada; agregá un caso real |
| Vitest no corre | No hay `vitest.config.*` — es opcional; no bloquea si PHP Unit pasó |
| Feature falla por assets | El job ya hace `npm run build`; si usás `@vite` en tests, mirá `withoutVite()` |
| E2E timeout en login | Ruta/selectores distintos a Breeze; ajustá `PORTAL_LOGIN_PATH` y `auth.spec.ts` |
| `App\Models\User` no existe | Adaptá `create-playwright-users.php` a tu modelo |
| PowerShell UNC / `C:\Windows\test-results` | Usá `npm run …` dentro de `e2e/` (pasa por `npm-invoke.cjs`) |

# Kit de testing para CakePHP 2 (legacy)

> **Spec Kit MAS:** este kit lo instala `specify init --stack <stack>`. Los archivos de proyecto
> (`.github/workflows/tests.yml`, `.github/scripts/`, `e2e/`) se escriben en la raíz solo si no existen;
> la copia completa, con ejemplos, queda en `.specify/testing/`. Reglas fijas del kit: runners
> `ubuntu-latest`, Node `@@NODE_VERSION@@` y Playwright con `screenshot`, `video` y `trace` en `'off'`.
> Revisa un proyecto con `python3 .specify/testing/check_testing_config.py` o con la skill
> `mas-testing-config`. Las secciones de "copiar" siguen valiendo para instalar el kit a mano.

Base reutilizable para **unitarios (AllUnit), integración (AllTests) y Playwright** en proyectos CakePHP 2 que no van a desaparecer. Misma barra que Moodle/Laravel: scripts fuera del YAML, regla “cero tests”, Step Summary y e2e que levanta la app con `php -S`.

El kit respeta el legado: PHP 7.1, MySQL 5.7, `Console/cake`, fixtures. Corre en `ubuntu-latest`.

---

## 1. Contenido del kit

```
cakephp2/
├── README.md
├── .gitattributes
├── .github/
│   ├── workflows/tests.yml
│   └── scripts/
│       ├── report.py
│       ├── cake-env.sh              ← detecta Console/cake + webroot
│       ├── wait-mysql.sh / create-db.sh
│       ├── write-database-config.sh
│       ├── serve-app.sh
│       ├── create-playwright-users.php
│       ├── find-allunit.sh
│       └── has-e2e.sh
├── examples/
│   ├── AllUnitTest.php
│   ├── Unit/ExampleHelperTest.php
│   └── PlaywrightSeedShell.php      ← seed e2e con hashing de Cake
└── e2e/                             ← Playwright
```

---

## 2. Instalación en el proyecto destino

| Del kit | Al proyecto | Obligatorio |
|---------|-------------|-------------|
| `.github/workflows/tests.yml` | `.github/workflows/tests.yml` | Sí |
| `.github/scripts/*` | `.github/scripts/` | Sí |
| `examples/AllUnitTest.php` | `app/Test/Case/AllUnitTest.php` | Sí (unitarios) |
| `examples/Unit/*` | `app/Test/Case/Unit/` | Primer caso / referencia |
| `examples/PlaywrightSeedShell.php` | `app/Console/Command/PlaywrightSeedShell.php` | Si usás e2e autenticado |
| `e2e/` | `e2e/` | Solo si usás Playwright |

Después:

1. `chmod +x .github/scripts/*.sh` y `Console/cake`.
2. Ajustá `env` (`DB_NAME`, PHP, ramas, login e2e).
3. `.gitignore`:
   ```gitignore
   /reports/
   /e2e/node_modules/
   /e2e/test-results/
   /e2e/playwright-report/
   /e2e/storageState*.json
   ```
4. **Ya no** se pone verde el job unitarios si falta `AllUnitTest` — hay que copiar el ejemplo.

---

## 3. Capas

| Job | Qué corre | Notas |
|-----|-----------|--------|
| **unitarios** | `cake test app AllUnit` | Sin MySQL. Falla si no hay AllUnit o 0 casos |
| **integracion** | MySQL 5.7 + `database.php` CI + `AllTests` | Fixtures / DB real |
| **e2e** | migrate/schema propio + seed + `php -S` + Playwright | Solo si hay `e2e/*.spec.*` |

```
unitarios ─┐
integracion┼─► e2e (si hay specs)
e2e_gate ──┘
```

---

## 4. Variables (`env`)

| Variable | Default | Notas |
|----------|---------|--------|
| `PHP_VERSION` | `7.1` | Fijado al legado; no subir sin probar |
| `DB_NAME` / `DB_USER` / `DB_PASS` | `cakephp_test` / `root` / `root` | Alineado al service MySQL 5.7 |
| `PORTAL_BASE_URL` | `http://127.0.0.1:8000` | `serve-app.sh` |
| `CAKE_HEALTH_PATH` | `/` | `serve-app.sh` da el servidor por arriba con cualquier HTTP < 500. Con `debug` 0 el home del starter responde 404 y sirve igual; no hace falta rerutear `/` |
| `PORTAL_LOGIN_PATH` | `/users/login` | Ruta real de login |
| `PORTAL_TEST_USER` / `PORTAL_TEST_PASSWORD` | fijos CI | Sincronizar con PlaywrightSeedShell |

---

## 5. Playwright y usuarios

Preferí el shell de Cake (hashing/`beforeSave` correctos):

```bash
cp examples/PlaywrightSeedShell.php app/Console/Command/
./Console/cake PlaywrightSeed
```

`create-playwright-users.php` lo invoca si existe; si no, intenta un INSERT mysqli con md5 (casi seguro incorrecto para tu auth — solo puente).

```bash
cd e2e && npm install && npm run playwright -- install chromium
# app arriba: php -S 127.0.0.1:8000 -t app/webroot
PORTAL_TEST_USER=... PORTAL_TEST_PASSWORD=... npm run storage:login
npm test
```

En CI, si necesitás schema antes del seed, descomentá `"$CAKE_BIN" schema create --yes` (o tu comando de migraciones) en el job e2e.

---

## 6. Checklist

- [ ] Copiar `.github/` y ejemplos AllUnit + Unit.
- [ ] `chmod +x` scripts y `Console/cake`.
- [ ] Ajustar `DB_*` / ramas / login.
- [ ] Para e2e: `PlaywrightSeedShell` + schema + `e2e/`.
- [ ] Primer push: Step Summary sin “no se ejecutó ningún test”.

---

## 7. Problemas frecuentes

| Síntoma | Causa / solución |
|---------|------------------|
| Falta AllUnitTest | Copiar `examples/AllUnitTest.php` |
| 0 tests en unitarios | Falta algo en `Test/Case/Unit/` |
| `ext-mcrypt` | El workflow ya usa `--ignore-platform-req=ext-mcrypt` |
| MySQL 5.7 no arranca en runners nuevos | El service lleva `--ulimit nofile=65536:65536`; sin eso mysqld 5.7 se cuelga en `ubuntu-latest` |
| Login e2e falla tras seed mysqli | Usá `PlaywrightSeedShell` (hash Cake) |
| `Console/cake` not found | Layout raro; revisá `cake-env.sh` |
| Auth form distinto | Adaptá selectores en `e2e/tests/auth.spec.ts` |

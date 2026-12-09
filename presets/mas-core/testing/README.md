# Kit de testing MAS

Tests automáticos por stack que instala `specify init --stack <stack>`. Se basan en los kits de
"testing automático" (Moodle 5 como referencia) y están generalizados con marcadores del tipo `@@` + NOMBRE + `@@`
que `src/specify_cli/mas_testing.py` reemplaza por stack.

## Reglas comunes

| Regla | Valor |
|-------|-------|
| Node | `@@NODE_VERSION@@` exacto (`NODE_VERSION` en el workflow, `e2e/.nvmrc`, `engines.node >=@@NODE_MAJOR@@`) |
| Runner | `@@GITHUB_RUNNER@@` en todos los jobs |
| Playwright | `@playwright/test ^@@PLAYWRIGHT_VERSION@@`; `screenshot`, `video` y `trace` en `'off'`; sin `page.screenshot()` ni `toHaveScreenshot()` |
| Artefactos | solo `junit.xml`, salida de texto y `playwright-report/` |
| Cero tests | una capa obligatoria sin tests deja el job en rojo (`report.py`) |

## Stacks

| Stack | Kit | Capas | Base de datos |
|-------|-----|-------|---------------|
| `moodle5-portal` | `moodle/` | unitarios (PHPUnit aislado) → Behat y Playwright, sin PHPUnit del core | MySQL 8.4 |
| `moodle5-plugin` | `moodle/` | igual; repo de un solo plugin (`MOODLE_LAYOUT=plugin`) | MySQL 8.4 |
| `moodle3` | `moodle/` | igual, con `MOODLE_311_STABLE` y PHP 7.4 | MySQL 8.0 |
| `laravel-inertia-react` | `laravel/` | PHPUnit `Unit` → `Feature` → Vitest → Playwright | MySQL 8.4 |
| `cakephp2-mysql` | `cakephp2/` | `AllUnit` → integración → Playwright | MySQL 5.7 (`--ulimit nofile=65536:65536`) |
| `nestjs-react` | — | gates propios del esqueleto de referencia | — |

## Estructura

```
testing/
  shared/project/     report.py y el paquete e2e/ de Playwright (común a todos los kits)
  <kit>/project/      workflow tests.yml, scripts de CI y specs e2e del kit (pisan a shared)
  <kit>/examples/     tests de ejemplo por capa (no se copian a la raíz)
  <kit>/README.md     guía del kit
  tools/check_testing_config.py   revisor de reglas (solo biblioteca estándar)
  GUIA.md             guía larga original de los kits
```

## Qué hace `specify init --stack <stack>`

1. Renderiza `shared/project` + `<kit>/project` con los valores del stack.
2. Copia todo a `.specify/testing/` (`project/`, `examples/`, guías, revisor y `kit.json`).
3. Si la integración no es `none`, escribe en la raíz del proyecto los archivos de `project/`
   **que no existan**. Nunca reemplaza un archivo existente; `kit.json` lista `written` y
   `skipped_existing`.
4. `nestjs-react` solo recibe el revisor y `kit.json`.

Proyecto sin Spec Kit: `python3 -m specify_cli.mas_testing render --stack <stack> --out <carpeta>`.

## Revisar la configuración

```bash
python3 .specify/testing/check_testing_config.py           # 0 = sin errores
python3 .specify/testing/check_testing_config.py --json
```

La skill `mas-testing-config` (`.specify/presets/mas-core/skills/mas-testing-config/SKILL.md`)
explica cómo corregir cada hallazgo y cómo adaptar el kit a otro proyecto.

## Cambiar versiones

Las versiones viven en `src/specify_cli/mas_testing.py` (`NODE_VERSION`, `GITHUB_RUNNER`,
`PLAYWRIGHT_VERSION`, `TYPESCRIPT_VERSION` y `TESTING_KITS`). Cámbialas ahí, no en los proyectos.

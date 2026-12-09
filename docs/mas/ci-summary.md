# Resumen de cada check de CI (`ci-summary.sh`)

Cada workflow que el kit instala escribe, al terminar, un resumen en la pestaña **Summary** del run
(`$GITHUB_STEP_SUMMARY`), en español:

1. un encabezado con el nombre del check;
2. **Qué revisa** y **Por qué importa**, en una o dos frases pensadas para quien llega al proyecto sin conocer el check;
3. una tabla con el estado de cada paso o gate (✅ pasó, ❌ falló, ⏭️ no se ejecutó, 🚫 cancelado) y, si falló,
   el motivo breve (las últimas líneas de lo que imprimió el gate);
4. una sección **Cómo arreglarlo** con una pista por cada paso que falló.

Los jobs de pruebas (`tests.yml`) ya traen su propio informe por capa (`report.py`); ahí el resumen solo agrega la
presentación (`intro`) encima.

## Una sola pieza compartida

`.specify/scripts/bash/ci-summary.sh` (en proyectos `--script ps` el workflow cae a
`.specify/presets/mas-core/scripts/bash/ci-summary.sh`). No hay lógica duplicada en los workflows.

```bash
# Gate: ejecuta el comando, deja pasar su salida, anota la fila y devuelve el código del comando.
bash .specify/scripts/bash/ci-summary.sh gate "$RUNNER_TEMP/ci-gates.tsv" "Etiqueta" "Cómo arreglarlo" -- <comando...>

# Resumen: una fila por --paso (outcome = steps.<id>.outcome); las filas de gates con la misma etiqueta
# aportan el motivo del fallo, y los gates sin fila propia (varios gates dentro de un paso) van primero.
bash .specify/scripts/bash/ci-summary.sh report --titulo T --que "Qué revisa" --porque "Por qué importa" \
  --gates "$RUNNER_TEMP/ci-gates.tsv" --paso "Etiqueta::${{ steps.x.outcome }}::Cómo arreglarlo"

# --anexo <archivo.md> pega ese markdown tras la tabla (mutation: tabla por área y mutantes que sobrevivieron).
# Una etiqueta que empieza con ~ es preparación (instalar, generar...): solo aparece si falla o se omite.

# Solo la presentación (jobs de pruebas)
bash .specify/scripts/bash/ci-summary.sh intro --titulo T --que ... --porque ...
```

## Reglas que cumple cada workflow

- El paso `Resumen del check` va al final del job con `if: always()`: aparece también cuando el job falla.
- Usa `steps.<id>.outcome`, que no se ve afectado por `continue-on-error`.
- **Nunca cambia el resultado del job**: empieza con `set +e`, termina con `exit 0` y `report` siempre sale 0.
  Los workflows del kit no usan `continue-on-error` (hay tests que lo prohíben en los gates).
- `gate` devuelve el código del comando que envuelve, así que un gate envuelto falla igual que sin el wrapper.
- En `pr-hygiene` y `conventional-commits` todos los gates corren aunque uno falle (`gate ... || failed=1`) y el paso
  termina con `exit "${failed}"`: el resumen lista de una vez todo lo que hay que corregir.
- El markdown también se imprime en el log, dentro del grupo plegado `Resumen del check (markdown)`, para poder
  leerlo con `gh run view <id> --log`.

- **Menciones**: todo `@palabra` que no esté dentro de un code span se escribe entre backticks (`` `@critical` ``)
  para que GitHub no lo trate como mención a un usuario. Lo hace `ci-summary.sh` en todo lo que escribe; un correo no cambia.
- **Sin texto repetido**: las filas de preparación (`~`) no se muestran cuando pasan, y `mutation` tiene un solo resumen:
  intro corta, tabla por área (mutantes, eliminados, sobrevivientes, timeout, sin cobertura, score vs. umbral) y los
  10 principales mutantes que sobrevivieron. `check-mutation.mjs` escribe ese detalle en
  `apps/api/reports/mutation/resumen.md` y el job sube `mutation.html`/`mutation.json` como artefacto `mutation-report`.

Tests: `tests/test_mas_ci_summary.py`.

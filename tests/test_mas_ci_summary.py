"""JAR-23: every CI workflow the kit ships writes a Spanish job summary (what it checks, why, status table)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from tests.conftest import requires_bash

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "presets/mas-core/scripts/bash/ci-summary.sh"
WORKFLOW_GLOBS = (
    "presets/mas-core/templates/ci/*.yml",
    "presets/mas-core/testing/*/project/.github/workflows/tests.yml",
    "presets/mas-stack-nestjs-react/reference/.github/workflows/*.yml",
)
# Jobs that only decide whether other jobs run still get their own summary, so every job is covered.
WORKFLOWS = sorted(p for pattern in WORKFLOW_GLOBS for p in REPO.glob(pattern))
# Git Bash needs a writable TMPDIR (its /tmp is not writable without admin rights); empty on Linux/macOS.
_WIN_TMP = {"TMPDIR": os.environ["TEMP"]} if sys.platform == "win32" and "TEMP" in os.environ else {}
STEP_REF = re.compile(r"steps\.([A-Za-z0-9_-]+)\.outcome")


def _run(*args: str, summary: Path | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin", **_WIN_TMP}
    if summary is not None:
        env["GITHUB_STEP_SUMMARY"] = str(summary)
    return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, env=env, cwd=cwd, check=False)


def test_d33_01_script_is_mirrored_in_scripts_bash() -> None:
    assert (REPO / "scripts/bash/ci-summary.sh").read_text(encoding="utf-8") == SCRIPT.read_text(encoding="utf-8")


@requires_bash
def test_d33_02_report_renders_status_table_and_how_to_fix(tmp_path: Path) -> None:
    summary = tmp_path / "summary.md"
    gates = tmp_path / "gates.tsv"
    ok = _run("gate", str(gates), "Cuerpo del PR", "Completa la plantilla", "--", "bash", "-c", "echo 'AVISO: falta la sección de riesgos'", summary=summary)
    assert ok.returncode == 0
    bad = _run("gate", str(gates), "Depuración olvidada", "Quita los var_dump", "--", "bash", "-c", "echo 'MAS-DEBUG var_dump( en app/x.php' >&2; exit 3", summary=summary)
    assert bad.returncode == 3, "gate devuelve el código del comando"
    assert "MAS-DEBUG" in bad.stdout, "la salida del comando se deja pasar"
    done = _run(
        "report", "--titulo", "🧹 PR hygiene", "--que", "Revisa el diff.", "--porque", "Evita deuda.",
        "--gates", str(gates),
        "--paso", "Análisis estático::skipped::Corrige phpcs",
        "--paso", "Instalación::failure::Revisa composer.lock",
        "--paso", "Compilación::success::",
        summary=summary,
    )
    assert done.returncode == 0
    text = summary.read_text(encoding="utf-8")
    assert text.startswith("## 🧹 PR hygiene")
    assert "**Qué revisa:** Revisa el diff." in text
    assert "**Por qué importa:** Evita deuda." in text
    assert "el check falló (2 de 5 pasos con error)" in text
    assert "| ✅ | Cuerpo del PR | AVISO: falta la sección de riesgos |" in text
    assert "| ❌ | Depuración olvidada | MAS-DEBUG var_dump( en app/x.php |" in text
    assert "| ⏭️ | Análisis estático |" in text
    assert "| ❌ | Instalación | El paso falló; revisa su log en este job. |" in text
    assert "| ✅ | Compilación |" in text
    assert "- **Depuración olvidada**: Quita los var_dump" in text
    assert "- **Instalación**: Revisa composer.lock" in text


@requires_bash
def test_d33_03_report_never_fails_and_passes_when_all_steps_pass(tmp_path: Path) -> None:
    summary = tmp_path / "summary.md"
    done = _run("report", "--titulo", "T", "--paso", "Uno::success::", "--paso", "Dos::success::", summary=summary)
    assert done.returncode == 0
    text = summary.read_text(encoding="utf-8")
    assert "✅ Resultado: el check pasó" in text
    assert "Cómo arreglarlo" not in text
    cancelled = _run("report", "--titulo", "T", "--paso", "Uno::cancelled::", summary=summary)
    assert cancelled.returncode == 0
    assert "🚫" in summary.read_text(encoding="utf-8")


@requires_bash
def test_d33_04_cells_escape_pipes_and_newlines(tmp_path: Path) -> None:
    summary = tmp_path / "summary.md"
    gates = tmp_path / "gates.tsv"
    _run("gate", str(gates), "Gate | raro", "Hint", "--", "bash", "-c", "printf 'a | b\\nsegunda\\n' >&2; exit 1", summary=summary)
    _run("report", "--titulo", "T", "--gates", str(gates), summary=summary)
    text = summary.read_text(encoding="utf-8")
    assert "| ❌ | Gate \\| raro | a \\| b segunda |" in text


@requires_bash
def test_d33_05_intro_only_writes_presentation(tmp_path: Path) -> None:
    summary = tmp_path / "summary.md"
    assert _run("intro", "--titulo", "🧪 Unitarios", "--que", "Corre PHPUnit.", "--porque", "Red barata.", summary=summary).returncode == 0
    text = summary.read_text(encoding="utf-8")
    assert "## 🧪 Unitarios" in text and "**Qué revisa:** Corre PHPUnit." in text and "| Estado |" not in text


@requires_bash
def test_d33_06_without_step_summary_the_report_goes_to_stdout() -> None:
    done = _run("report", "--titulo", "Solo stdout", "--paso", "Uno::success::")
    assert done.returncode == 0 and "## Solo stdout" in done.stdout


def _jobs(path: Path) -> dict[str, dict]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    return loaded["jobs"]


def test_d33_07_every_workflow_was_found() -> None:
    names = {p.name for p in WORKFLOWS}
    assert {
        "pr-hygiene.yml", "security.yml", "conventional-commits.yml", "tests.yml", "commits.yml", "diff-quality.yml",
        "e2e.yml", "e2e-critical.yml", "visual.yml", "gitleaks.yml", "upgrade-on-data.yml",
    } <= names
    assert len([p for p in WORKFLOWS if p.name == "tests.yml"]) == 3


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=lambda p: f"{p.parent.parent.parent.name}-{p.name}" if p.name == "tests.yml" else p.name)
def test_d33_08_every_job_has_a_safe_summary_step(workflow: Path) -> None:
    for job_id, job in _jobs(workflow).items():
        steps = job["steps"]
        summaries = [s for s in steps if re.search(r'bash "\$\{s\}" (report|intro) ', s.get("run", ""))]
        assert summaries, f"{workflow.name}:{job_id} sin resumen"
        for step in summaries:
            assert step.get("if") == "always()", f"{workflow.name}:{job_id} el resumen debe correr siempre"
            assert "continue-on-error" not in step, "los gates del kit no admiten continue-on-error"
            assert step["run"].lstrip().startswith("set +e") and step["run"].rstrip().endswith("exit 0"), f"{workflow.name}:{job_id} el resumen nunca debe cambiar el resultado"
            run = step["run"]
            assert "--titulo" in run and "--que" in run and "--porque" in run
            # Cae a la copia del preset cuando init se corrió con --script ps.
            assert ".specify/presets/mas-core/scripts/bash/ci-summary.sh" in run
        reports = [s for s in summaries if " report " in s["run"]]
        if reports:
            assert steps[-1] is reports[-1], f"{workflow.name}:{job_id} el resumen va al final del job"
        wraps_gates = any("ci-gates.tsv" in str(s.get("run", "")) and " gate " in str(s.get("run", "")) for s in steps)
        if wraps_gates and reports:
            assert all('--gates "${RUNNER_TEMP}/ci-gates.tsv"' in r["run"] for r in reports), f"{workflow.name}:{job_id} usa gates y el resumen no los lee"
        ids = {s["id"] for s in steps if "id" in s}
        for step in reports:
            refs = STEP_REF.findall(step["run"])
            assert refs or "--gates" in step["run"], f"{workflow.name}:{job_id} el resumen no usa steps.<id>.outcome"
            for ref in refs:
                assert ref in ids, f"{workflow.name}:{job_id} usa steps.{ref} que no existe"


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=lambda p: f"{p.parent.parent.parent.name}-{p.name}" if p.name == "tests.yml" else p.name)
def test_d33_09_summary_texts_are_shell_safe_spanish(workflow: Path) -> None:
    for job in _jobs(workflow).values():
        for step in job["steps"]:
            run = step.get("run", "")
            if not re.search(r'bash "\$\{s\}" (report|intro) ', run):
                continue
            for flag in ("--que", "--porque"):
                value = re.search(rf'{flag} "([^"]*)"', run)
                assert value, flag
                assert len(value.group(1)) > 40
                assert "`" not in value.group(1) and "$" not in value.group(1)


def test_d33_10_pr_hygiene_records_every_gate_and_exits_with_the_total() -> None:
    text = (REPO / "presets/mas-core/templates/ci/pr-hygiene.yml").read_text(encoding="utf-8")
    for script in (
        "check-pr-body", "check-pr-size", "check-junk-files", "check-tests-in-diff", "check-base-branch",
        "check-debug-leftovers", "check-clean-diff", "check-moodle-entrypoints", "check-moodle-upgrade", "check-shared-files",
    ):
        assert re.search(rf'gate "[^"]+" "[^"]+" -- bash \.specify/scripts/bash/{script}\.sh .*\|\| failed=1', text), script
    assert 'exit "${failed}"' in text
    assert '--gates "${RUNNER_TEMP}/ci-gates.tsv"' in text
    assert "steps.static.outcome" in text


@requires_bash
def test_d33_11_pr_hygiene_gate_block_runs_all_gates_and_keeps_failing(tmp_path: Path) -> None:
    """The `gate ... || failed=1` pattern runs every gate, lists them all and still fails the step."""
    summary = tmp_path / "summary.md"
    gates = tmp_path / "gates.tsv"
    script = f'''
set -euo pipefail
gate() {{ bash "{SCRIPT}" gate "{gates}" "$@"; }}
failed=0
gate "Uno" "arregla uno" -- bash -c 'echo uno >&2; exit 1' || failed=1
gate "Dos" "arregla dos" -- bash -c 'echo ok' || failed=1
gate "Tres" "arregla tres" -- bash -c 'echo tres >&2; exit 1' || failed=1
exit "${{failed}}"
'''
    done = subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=False,
                          env={"PATH": "/usr/bin:/bin", "GITHUB_STEP_SUMMARY": str(summary), **_WIN_TMP})
    assert done.returncode == 1
    _run("report", "--titulo", "T", "--gates", str(gates), summary=summary)
    text = summary.read_text(encoding="utf-8")
    assert "| ❌ | Uno | uno |" in text and "| ✅ | Dos |" in text and "| ❌ | Tres | tres |" in text


@requires_bash
def test_d33_12_step_row_takes_the_reason_from_the_gate_with_the_same_label(tmp_path: Path) -> None:
    summary = tmp_path / "summary.md"
    gates = tmp_path / "gates.tsv"
    _run("gate", str(gates), "Cobertura", "hint del gate", "--", "bash", "-c", "echo 'cobertura 40 por ciento, faltan tests' >&2; exit 1", summary=summary)
    _run("gate", str(gates), "Solo gate", "arregla esto", "--", "bash", "-c", "exit 1", summary=summary)
    _run(
        "report", "--titulo", "T", "--gates", str(gates),
        "--paso", "Instalación::success::",
        "--paso", "Cobertura::failure::Agrega tests",
        "--paso", "Compilación::skipped::Corrige el build",
        summary=summary,
    )
    text = summary.read_text(encoding="utf-8")
    rows = [line for line in text.splitlines() if line.startswith("| ")]
    # El gate sin fila propia va primero; las filas de pasos conservan el orden del workflow.
    assert rows[1].startswith("| ❌ | Solo gate |")
    assert rows[2] == "| ✅ | Instalación | Sin problemas. |"
    assert rows[3] == "| ❌ | Cobertura | cobertura 40 por ciento, faltan tests |"
    assert rows[4].startswith("| ⏭️ | Compilación |")
    assert "- **Cobertura**: Agrega tests" in text, "el cómo arreglarlo viene del paso, no del gate"


@requires_bash
def test_d33_13_conventional_commits_lists_every_bad_message(tmp_path: Path) -> None:
    """Runs the real validation step of the template in a scratch repo: all messages are checked and the step still fails."""
    workflow = yaml.safe_load((REPO / "presets/mas-core/templates/ci/conventional-commits.yml").read_text(encoding="utf-8"))
    step = next(s for s in workflow["jobs"]["commits"]["steps"] if s.get("id") == "msgs")
    repo = tmp_path / "repo"
    (repo / ".specify/scripts/bash").mkdir(parents=True)
    for name in ("ci-summary.sh", "check-commit-msg.sh", "hygiene-lib.sh"):
        source = REPO / "scripts/bash" / name
        if source.exists():
            (repo / ".specify/scripts/bash" / name).write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=repo, check=True, capture_output=True, text=True)  # noqa: E731
    git("init", "-q", "-b", "main")
    git("commit", "-q", "--allow-empty", "-m", "chore: base")
    git("remote", "add", "origin", str(repo))
    git("fetch", "-q", "origin", "main")
    git("checkout", "-q", "-b", "feat/x")
    git("commit", "-q", "--allow-empty", "-m", "Add stuff")
    git("commit", "-q", "--allow-empty", "-m", "feat(x): mensaje correcto")
    summary = tmp_path / "summary.md"
    runner = tmp_path / "runner"
    runner.mkdir()
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin", **_WIN_TMP, "HOME": str(tmp_path), "GITHUB_BASE_REF": "main", "PR_TITLE": "Update things",
           "RUNNER_TEMP": str(runner), "GITHUB_STEP_SUMMARY": str(summary)}
    done = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", step["run"]], cwd=repo, env=env, capture_output=True, text=True, check=False)
    assert done.returncode == 1, done.stdout + done.stderr
    report = subprocess.run(["bash", str(SCRIPT), "report", "--titulo", "T", "--gates", str(runner / "ci-gates.tsv")], env=env, capture_output=True, text=True, check=False)
    assert report.returncode == 0
    text = summary.read_text(encoding="utf-8")
    assert "| ❌ | Título del PR |" in text
    assert re.search(r"\| ❌ \| Commit [0-9a-f]{7}: Add stuff \|", text)
    assert re.search(r"\| ✅ \| Commit [0-9a-f]{7}: feat\(x\): mensaje correcto \|", text)


@requires_bash
def test_d33_14_mentions_are_escaped_outside_code_spans(tmp_path: Path) -> None:
    """t61u: a bare @critical mentions a GitHub user; every text the script writes wraps it in backticks."""
    summary = tmp_path / "summary.md"
    gates = tmp_path / "gates.tsv"
    _run("gate", str(gates), "Specs @critical", "Agrega un spec @critical", "--", "bash", "-c", "echo 'falta @critical en e2e' >&2; exit 1", summary=summary)
    _run(
        "report", "--titulo", "e2e-critical", "--que", "Corre los specs @critical y avisa a @org/equipo.", "--porque", "Ya está `@listo` y a@b.com no cambia.",
        "--gates", str(gates), "--paso", "Specs @critical::failure::Etiqueta con @critical",
        summary=summary,
    )
    text = summary.read_text(encoding="utf-8")
    assert "Corre los specs `@critical` y avisa a `@org/equipo`." in text
    assert "Ya está `@listo` y a@b.com no cambia." in text
    assert "| ❌ | Specs `@critical` |" in text
    assert "Etiqueta con `@critical`" in text
    assert not re.search(r"(?<![`\w])@\w", text), text


@requires_bash
def test_d33_15_preparation_rows_only_show_when_they_do_not_pass(tmp_path: Path) -> None:
    summary = tmp_path / "summary.md"
    _run("report", "--titulo", "T", "--paso", "~Instalación::success::x", "--paso", "Pruebas::success::", summary=summary)
    text = summary.read_text(encoding="utf-8")
    assert "Instalación" not in text and "| ✅ | Pruebas |" in text and "(0 de" not in text
    _run("report", "--titulo", "T", "--paso", "~Instalación::failure::Revisa el lockfile", "--paso", "Pruebas::skipped::", summary=summary)
    text = summary.read_text(encoding="utf-8")
    assert "| ❌ | Instalación |" in text and "~" not in text and "- **Instalación**: Revisa el lockfile" in text


@requires_bash
def test_d33_16_annex_goes_after_the_table_and_before_the_fixes(tmp_path: Path) -> None:
    summary = tmp_path / "summary.md"
    annex = tmp_path / "anexo.md"
    annex.write_text("### Detalle propio\n\nfila extra\n", encoding="utf-8")
    _run("report", "--titulo", "T", "--paso", "Mutation::failure::Refuerza el test", "--anexo", str(annex), summary=summary)
    text = summary.read_text(encoding="utf-8")
    assert text.index("| ❌ | Mutation |") < text.index("### Detalle propio") < text.index("### Cómo arreglarlo")
    _run("report", "--titulo", "T", "--paso", "Mutation::success::", "--anexo", str(tmp_path / "no-existe.md"), summary=summary)


def test_d33_17_mutation_summary_is_one_table_per_area_plus_top_survivors(tmp_path: Path) -> None:
    node = subprocess.run(["node", "--version"], capture_output=True, text=True, check=False)
    if node.returncode != 0:
        pytest.skip("node no está instalado")
    script = REPO / "presets/mas-stack-nestjs-react/reference/scripts/check-mutation.mjs"
    probe = tmp_path / "probe.mjs"
    probe.write_text(
        f'''import {{ renderMutationSummary }} from {script.as_uri()!r};
const src = "export function a(x) {{\\n  return x > 0 && x < 10;\\n}}\\n";
const at = (line) => ({{ start: {{ line, column: 10 }}, end: {{ line, column: 15 }} }});
const survivors = Array.from({{ length: 12 }}, (_, i) => ({{ status: "Survived", mutatorName: "ConditionalExpression", replacement: "true", location: at(2) , id: i }}));
const report = {{ files: {{
  "src/modules/auth/auth.service.ts": {{ source: src, mutants: [{{ status: "Killed", mutatorName: "X", replacement: "y", location: at(2) }}, {{ status: "Timeout" }}, {{ status: "NoCoverage" }}, ...survivors] }},
  "src/other.ts": {{ source: src, mutants: [{{ status: "Killed" }}] }},
}} }};
console.log(renderMutationSummary(report, {{ mutation: {{ threshold: 80, paths: {{ auth: "apps/api/src/modules/auth" }} }} }}));
''',
        encoding="utf-8",
    )
    done = subprocess.run(["node", str(probe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert done.returncode == 0, done.stderr
    out = done.stdout
    assert "| Área | Mutantes | Eliminados | Sobrevivientes | Timeout | Sin cobertura | Score | Umbral |" in out
    assert "| auth | 15 | 1 | 12 | 1 | 1 | 7.1 % ❌ | 80 % |" in out
    assert "| otros | 1 | 1 | 0 | 0 | 0 | 100.0 % ✅ | 80 % |" in out
    assert "(10 de 12)" in out and "Faltan 2 más." in out
    assert out.count("| ConditionalExpression |") == 10, "lista limitada a 10"
    assert "`x > 0` → `true`" in out
    assert "artefacto `mutation-report`" in out


def test_d33_18_mutation_job_uploads_the_report_and_embeds_the_annex() -> None:
    jobs = _jobs(REPO / "presets/mas-stack-nestjs-react/reference/.github/workflows/diff-quality.yml")
    steps = jobs["mutation"]["steps"]
    upload = next(s for s in steps if str(s.get("uses", "")).startswith("actions/upload-artifact@"))
    assert upload["with"]["name"] == "mutation-report" and upload["if"] == "always()"
    report = steps[-1]["run"]
    assert "--anexo apps/api/reports/mutation/resumen.md" in report
    assert steps.index(upload) < len(steps) - 1


@requires_bash
def test_d33_19_runner_noise_is_not_shown_as_the_failure_reason(tmp_path: Path) -> None:
    summary = tmp_path / "summary.md"
    gates = tmp_path / "gates.tsv"
    noisy = (
        "echo '   Tests  102 passed (102)'; echo '   Import  94 modules were evaluated 235 times · 3.76s total, 58% of tracked time'; "
        "echo '   Duration  4.1s'; echo ' ✓ src/a.spec.ts (2 tests) 8ms'; echo ' × src/b.spec.ts (1 test) 4ms'; echo 'cobertura del diff por debajo del 75% (líneas 0/7)' >&2; exit 1"
    )
    _run("gate", str(gates), "Cobertura", "Agrega tests", "--", "bash", "-c", noisy, summary=summary)
    _run("report", "--titulo", "T", "--gates", str(gates), summary=summary)
    text = summary.read_text(encoding="utf-8")
    assert "cobertura del diff por debajo del 75%" in text
    assert "102 passed" not in text and "tracked time" not in text and "Duration" not in text and "spec.ts" not in text


def test_d33_20_vitest_does_not_write_its_own_report_into_the_job_summary(tmp_path: Path) -> None:
    """t64u: Stryker runs vitest once per mutant, and its github-actions reporter appended hundreds of blocks."""
    ref = REPO / "presets/mas-stack-nestjs-react/reference"
    node = subprocess.run(["node", "--version"], capture_output=True, text=True, check=False)
    if node.returncode == 0:
        probe = tmp_path / "probe.mjs"
        probe.write_text(
            f'import {{ envWithoutStepSummary }} from {(ref / "scripts/check-mutation.mjs").as_uri()!r};\n'
            'const env = envWithoutStepSummary({ GITHUB_STEP_SUMMARY: "/tmp/x", PATH: "p" });\n'
            'console.log(JSON.stringify(env));\n',
            encoding="utf-8",
        )
        done = subprocess.run(["node", str(probe)], capture_output=True, text=True, encoding="utf-8", check=False)
        assert done.returncode == 0, done.stderr
        assert json.loads(done.stdout) == {"PATH": "p"}
    mutation = (ref / "scripts/check-mutation.mjs").read_text(encoding="utf-8")
    assert "env: envWithoutStepSummary()" in mutation
    coverage = (ref / "scripts/check-diff-coverage.mjs").read_text(encoding="utf-8")
    assert "GITHUB_STEP_SUMMARY: _summary" in coverage and "stdio: \"inherit\", env" in coverage
    steps = _jobs(ref / ".github/workflows/e2e.yml")
    for job in steps.values():
        for step in job["steps"]:
            if step.get("id") in {"apie2e", "mcp"}:
                assert step["env"]["GITHUB_STEP_SUMMARY"] == "/dev/null"

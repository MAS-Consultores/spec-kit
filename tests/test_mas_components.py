"""D30: one registry of mandatory components per stack; every copy is derived or checked."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner
from tests.conftest import requires_bash

from specify_cli import app
from specify_cli.mas import MAS_STACKS, get_mas_stack, render_hygiene_yml
from specify_cli.mas_components import (
    SECURITY_CONTROLS,
    glob_to_regex,
    load_stack_components,
    render_components_doc,
    render_components_json,
)

REPO = Path(__file__).resolve().parents[1]
PRESETS = REPO / "presets"
CORE = PRESETS / "mas-core"
STACKS = tuple(MAS_STACKS)
BASH = CORE / "scripts" / "bash" / "check-components.sh"
PS1 = CORE / "scripts" / "powershell" / "check-components.ps1"
PWSH = shutil.which("pwsh")
NEST_REFERENCE = PRESETS / "mas-stack-nestjs-react" / "reference"
FLAVORS = [pytest.param("sh", marks=requires_bash), pytest.param("ps", marks=pytest.mark.skipif(PWSH is None, reason="pwsh no está"))]


def _registry(stack: str):
    return load_stack_components(stack, PRESETS)


def _anchor_text(stack: str, doc: dict) -> str:
    if "file" in doc:
        return (REPO / doc["file"]).read_text(encoding="utf-8")
    return "\n".join(getattr(get_mas_stack(stack), doc["stack_field"]))


def test_d30_01_every_stack_has_a_valid_registry() -> None:
    for stack in STACKS:
        registry = _registry(stack)
        assert registry.stack == stack
        assert len(registry.components) >= 10, stack
        ids = [c["id"] for c in registry.components]
        assert len(ids) == len(set(ids)), stack
        assert registry.applies_when, stack


def test_d30_02_every_prose_copy_keeps_its_anchor() -> None:
    """Stack templates, constitution append, docs and MasStack fields must say what the registry says."""
    missing = []
    for stack in STACKS:
        for comp in _registry(stack).components:
            for doc in comp.get("docs") or []:
                if doc["contains"] not in _anchor_text(stack, doc):
                    missing.append(f"{stack}:{comp['id']}: {doc.get('file') or doc.get('stack_field')}: {doc['contains']}")
    assert missing == []


def test_d30_03_gate_config_matches_mas_py_and_hygiene_yml() -> None:
    for stack_id in STACKS:
        registry = _registry(stack_id)
        stack = get_mas_stack(stack_id)
        config = yaml.safe_load(render_hygiene_yml(stack))
        gate = registry.gate_config
        assert tuple(gate["semgrep_rules"]) == stack.semgrep_rules, stack_id
        assert tuple(gate["semgrep_packs"]) == stack.semgrep_packs == tuple(config["semgrep_packs"]), stack_id
        assert gate["security_full_mode"] == stack.security_full_mode == config["security_full_mode"], stack_id
        assert tuple(gate["clean_langs"]) == stack.clean_langs == tuple(config["clean_langs"]), stack_id
        # Legacy stacks report both the full scan and missing components; the rest block.
        assert registry.mode == stack.security_full_mode, stack_id


def _semgrep_rule_ids() -> set[str]:
    ids: set[str] = set()
    for path in [*(CORE / "semgrep").glob("*.yml"), NEST_REFERENCE / ".semgrep.yml"]:
        for rule in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("rules", []):
            ids.add(rule["id"])
    return ids


def test_d30_04_proof_points_at_real_rules_and_tests() -> None:
    rules = _semgrep_rule_ids()
    bad = []
    for stack in STACKS:
        installed = {"mas-hygiene.yml", *get_mas_stack(stack).semgrep_rules}
        for comp in _registry(stack).components:
            proof = comp["proof"]
            for rule in proof.get("semgrep_rules") or []:
                if rule not in rules:
                    bad.append(f"{stack}:{comp['id']}: unknown Semgrep rule {rule}")
            for node in proof.get("kit_tests") or []:
                file, _, name = node.partition("::")
                text = (REPO / file).read_text(encoding="utf-8") if (REPO / file).is_file() else ""
                if f"def {name}(" not in text:
                    bad.append(f"{stack}:{comp['id']}: missing kit test {node}")
            for ev in comp.get("evidence") or []:
                body = ev.get("file")
                for path in [body] if isinstance(body, str) else (body or []):
                    if path.startswith(".specify/semgrep/") and Path(path).name not in installed:
                        bad.append(f"{stack}:{comp['id']}: {path} is not installed for this stack")
    assert bad == []


def test_d30_05_every_principle_i_control_is_covered() -> None:
    for stack in STACKS:
        covered = {c for comp in _registry(stack).components if comp.get("required", True) for c in comp.get("controls") or []}
        expected = set(range(1, 10)) | ({10} if stack == "moodle5-portal" else set())
        assert expected <= covered, (stack, sorted(expected - covered))
        assert covered <= set(SECURITY_CONTROLS), stack


def test_d30_06_components_doc_is_generated() -> None:
    expected = render_components_doc(PRESETS, STACKS)
    actual = (REPO / "docs" / "mas" / "components.md").read_text(encoding="utf-8")
    assert actual == expected, (
        "docs/mas/components.md drifted; regenerate with: PYTHONPATH=src python -c "
        "\"from pathlib import Path; from specify_cli.mas import MAS_STACKS; "
        "from specify_cli.mas_components import render_components_doc; "
        "Path('docs/mas/components.md').write_text(render_components_doc(Path('presets'), tuple(MAS_STACKS)), encoding='utf-8')\""
    )


@requires_bash
def test_d30_07_init_installs_registry_section_and_check(tmp_path: Path) -> None:
    for stack in STACKS:
        project = tmp_path / stack
        result = CliRunner().invoke(
            app,
            ["init", str(project), "--integration", "codex", "--stack", stack, "--ignore-agent-tools",
             "--script", "sh", "--skip-external-skills", "--non-interactive"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0, result.output
        installed = (project / ".specify" / "components.json").read_text(encoding="utf-8")
        assert installed == render_components_json(_registry(stack)), stack
        stack_md = (project / ".specify" / "memory" / "stack.md").read_text(encoding="utf-8")
        section = stack_md.split("# Mandatory Components", 1)[1]
        for comp in _registry(stack).components:
            assert f"| `{comp['id']}` |" in section, (stack, comp["id"])
        assert (project / ".specify" / "presets" / f"mas-stack-{stack}" / "components.yml").is_file()
        run = subprocess.run(["bash", str(project / ".specify/scripts/bash/check-components.sh"), "--root", str(project)],
                             capture_output=True, text=True, check=False)
        assert run.returncode == 0, run.stdout + run.stderr
        assert "PENDIENTE: el proyecto aun no tiene codigo de aplicacion" in run.stdout, stack


def test_d30_07b_security_workflows_run_the_check() -> None:
    for workflow in (CORE / "templates" / "ci" / "security.yml", NEST_REFERENCE / ".github" / "workflows" / "security.yml"):
        text = workflow.read_text(encoding="utf-8")
        assert 'bash "${MAS_SCRIPTS}/check-components.sh"' in text, workflow
    assert (REPO / "scripts" / "bash" / "check-components.sh").read_bytes() == BASH.read_bytes()
    assert (REPO / "scripts" / "powershell" / "check-components.ps1").read_bytes() == PS1.read_bytes()
    assert not re.search(r"[^\x00-\x7f]", PS1.read_text(encoding="utf-8")), "ps1 must stay ASCII for Windows PowerShell 5.1"


def _nest_project(tmp_path: Path) -> Path:
    project = tmp_path / "nest"
    shutil.copytree(NEST_REFERENCE, project, ignore=shutil.ignore_patterns("node_modules"))
    (project / ".specify" / "semgrep").mkdir(parents=True)
    shutil.copy(CORE / "semgrep" / "mas-security-nest.yml", project / ".specify" / "semgrep")
    # specify init copies the clean-code ESLint config to the project root.
    shutil.copy(PRESETS / "mas-stack-nestjs-react" / "templates" / "eslint.clean.config.mjs", project)
    (project / ".specify" / "components.json").write_text(render_components_json(_registry("nestjs-react")), encoding="utf-8")
    return project


def _run(flavor: str, project: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    if flavor == "sh":
        cmd = ["bash", str(BASH), "--root", str(project), *extra]
    else:
        mapped = [{"--report-only": "-ReportOnly", "--debt": "-Debt", "--registry": "-Registry"}.get(a, a) for a in extra]
        cmd = [PWSH, "-NoProfile", "-File", str(PS1), "-Root", str(project), *mapped]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


@pytest.mark.parametrize("flavor", FLAVORS)
def test_d30_08_nest_reference_has_every_component(tmp_path: Path, flavor: str) -> None:
    """The skeleton the kit ships satisfies its own registry: 0 missing in block mode."""
    project = _nest_project(tmp_path)
    run = _run(flavor, project)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "0 falta(n)" in run.stdout and "FALTA" not in run.stdout, run.stdout
    required = [c for c in _registry("nestjs-react").components if c.get("required", True)]
    assert run.stdout.count("\nOK       ") + run.stdout.startswith("OK       ") == len(required)


def test_d30_09_nest_pnpm_supply_chain_policy() -> None:
    workspace = yaml.safe_load((NEST_REFERENCE / "pnpm-workspace.yaml").read_text(encoding="utf-8"))
    assert workspace["minimumReleaseAge"] == 10080
    assert workspace["trustPolicy"] == "no-downgrade"
    assert workspace["blockExoticSubdeps"] is True
    lock = (NEST_REFERENCE / "pnpm-lock.yaml").read_text(encoding="utf-8")
    for entry in workspace.get("trustPolicyExclude", []):
        assert re.fullmatch(r"@?[\w./-]+@\d+\.\d+\.\d+", entry), entry  # exact versions only
        assert f"\n  {entry}:" in lock, f"{entry} is not in the lockfile; drop the exclusion"


FIXTURE_REGISTRY = {
    "schema_version": 1,
    "stack": "fixture",
    "mode": "block",
    "applies_when": [glob_to_regex("app/**/*.php")],
    "applies_when_globs": ["app/**/*.php"],
    "skip_dirs": ["node_modules", "vendor", ".specify/presets"],
    "components": [
        {"id": "has-file", "name": "A file", "category": "quality", "controls": [], "required": True, "tool": "t", "proof": "p",
         "applies_when": [], "evidence": [{"kind": "file", "paths": ["app/a.php"], "path_regex": [glob_to_regex("app/a.php")]}]},
        {"id": "has-text", "name": "A pattern", "category": "security", "controls": [7], "required": True, "tool": "t", "proof": "p",
         "applies_when": [], "evidence": [{"kind": "contains", "paths": ["app/**/*.php"], "path_regex": [glob_to_regex("app/**/*.php")], "pattern": "(?i)throttl"}]},
        {"id": "no-bad", "name": "No bad call", "category": "security", "controls": [2], "required": True, "tool": "t", "proof": "p",
         "applies_when": [], "evidence": [{"kind": "not_contains", "paths": ["app/**/*.php"], "path_regex": [glob_to_regex("app/**/*.php")], "pattern": "csrf_off\\("}]},
        {"id": "has-dep", "name": "A package", "category": "quality", "controls": [], "required": True, "tool": "t", "proof": "p",
         "applies_when": [], "evidence": [{"kind": "package", "paths": ["package.json"], "path_regex": [glob_to_regex("package.json")], "name": "zod"},
                                          {"kind": "no_package", "paths": ["package.json"], "path_regex": [glob_to_regex("package.json")], "name": "class-validator"}]},
        {"id": "review-only", "name": "Reviewed", "category": "security", "controls": [4], "required": True, "tool": "t", "proof": "p",
         "applies_when": [], "evidence": []},
        {"id": "optional", "name": "Optional", "category": "quality", "controls": [], "required": False, "tool": "t", "proof": "p",
         "applies_when": [], "evidence": []},
    ],
}


def _fixture(tmp_path: Path, *, complete: bool, mode: str = "block") -> Path:
    project = tmp_path / "p"
    (project / "app" / "Lib").mkdir(parents=True)
    (project / ".specify").mkdir()
    (project / "node_modules" / "x").mkdir(parents=True)
    (project / "node_modules" / "x" / "a.php").write_text("throttle", encoding="utf-8")  # skipped dir
    (project / "app" / "a.php").write_text("<?php\n", encoding="utf-8")
    (project / "app" / "Lib" / "Login.php").write_text("<?php // Throttle\n" if complete else "<?php csrf_off();\n", encoding="utf-8")
    deps = {"dependencies": {"zod": "4"}} if complete else {"dependencies": {"class-validator": "1"}}
    (project / "package.json").write_text(json.dumps(deps), encoding="utf-8")
    registry = dict(FIXTURE_REGISTRY, mode=mode)
    (project / ".specify" / "components.json").write_text(json.dumps(registry), encoding="utf-8")
    return project


@pytest.mark.parametrize("flavor", FLAVORS)
def test_d30_10_check_passes_fails_and_lists_debt(tmp_path: Path, flavor: str) -> None:
    ok = _run(flavor, _fixture(tmp_path / "ok", complete=True))
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "COMPONENTS (block): 4 ok, 0 falta(n), 0 deuda, 1 revision, 1 opcional(es), 0 pendiente(s)." in ok.stdout

    project = _fixture(tmp_path / "bad", complete=False)
    bad = _run(flavor, project)
    assert bad.returncode == 1, bad.stdout
    for comp in ("has-text", "no-bad", "has-dep"):
        assert f"FALTA    {comp}:" in bad.stdout, bad.stdout
    assert "app/Lib/Login.php contiene /csrf_off\\(/" in bad.stdout
    assert "package.json declara class-validator" in bad.stdout

    (project / ".specify" / "components-debt.yml").write_text(
        "# id: motivo\nhas-text: \"S7 en el plan\"\nno-bad: S2\nhas-dep: dep\nghost: nada\n", encoding="utf-8")
    debt = _run(flavor, project)
    assert debt.returncode == 0, debt.stdout
    assert "DEUDA    has-text: A pattern: S7 en el plan" in debt.stdout
    assert "AVISO deuda para un componente que no existe: ghost" in debt.stdout
    assert "3 deuda" in debt.stdout

    report = _run(flavor, _fixture(tmp_path / "rep", complete=False, mode="report"))
    assert report.returncode == 0 and "COMPONENTS (report): 1 ok, 3 falta(n)" in report.stdout, report.stdout
    only = _run(flavor, _fixture(tmp_path / "ro", complete=False), "--report-only")
    assert only.returncode == 0 and "COMPONENTS (report)" in only.stdout


@pytest.mark.parametrize("flavor", FLAVORS)
def test_d30_11_pending_and_old_kit_are_not_failures(tmp_path: Path, flavor: str) -> None:
    project = _fixture(tmp_path, complete=False)
    shutil.rmtree(project / "app")
    pending = _run(flavor, project)
    assert pending.returncode == 0, pending.stdout
    assert "PENDIENTE: el proyecto aun no tiene codigo de aplicacion (app/**/*.php); 6 componente(s) sin verificar" in pending.stdout
    (project / ".specify" / "components.json").unlink()
    old = _run(flavor, project)
    assert old.returncode == 0 and "INFORMA: no hay" in old.stdout, old.stdout


@requires_bash
@pytest.mark.skipif(PWSH is None, reason="pwsh no está")
def test_d30_12_sh_and_ps1_print_the_same_report(tmp_path: Path) -> None:
    project = _fixture(tmp_path, complete=False)
    (project / ".specify" / "components-debt.yml").write_text("no-bad: S2\n", encoding="utf-8")
    assert _run("sh", project).stdout == _run("ps", project).stdout
    nest = _nest_project(tmp_path / "n")
    assert _run("sh", nest).stdout == _run("ps", nest).stdout


def test_d30_13_glob_to_regex() -> None:
    rx = re.compile(glob_to_regex("**/db/access.php"))
    assert rx.search("db/access.php") and rx.search("public/local/x/db/access.php")
    assert not rx.search("db/access.php.bak")
    single = re.compile(glob_to_regex("app/*.php"))
    assert single.search("app/a.php") and not single.search("app/Lib/a.php")
    deep = re.compile(glob_to_regex("app/**/*.php"))
    assert deep.search("app/a.php") and deep.search("app/Lib/x/a.php")


def test_d30_14_security_checklist_mechanisms_live_in_the_registry() -> None:
    """The mechanisms test_mas_security_controls pins per stack are all named in that stack's registry."""
    from tests.test_mas_security_controls import STACK_MECHANISMS

    for stack, mechanisms in STACK_MECHANISMS.items():
        registry = json.dumps([
            {k: comp.get(k) for k in ("tool", "name", "docs", "why")} for comp in _registry(stack).components
        ], ensure_ascii=False)
        missing = [m for m in mechanisms if m not in registry and json.dumps(m)[1:-1] not in registry]
        assert missing == [], (stack, missing)

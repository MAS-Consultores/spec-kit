"""D27: kit 1.4.4+mas.5 — init refreshes an existing project, gate and template fixes."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from specify_cli import app
from specify_cli.kit_refresh import constitution_version
from tests.conftest import HAS_BASH

REPO = Path(__file__).resolve().parents[1]
BASH = REPO / "presets/mas-core/scripts/bash"
PS = REPO / "presets/mas-core/scripts/powershell"
KIT_CONSTITUTION = "1.9.0"


def _init(project: Path, stack: str, *, here: bool = False) -> str:
    args = ["init"]
    args += ["--here", "--force"] if here else [str(project)]
    args += [
        "--integration", "codex", "--stack", stack, "--ignore-agent-tools",
        "--script", "sh", "--skip-external-skills", "--non-interactive",
    ]
    cwd = os.getcwd()
    try:
        if here:
            os.chdir(project)
        result = CliRunner().invoke(app, args, catch_exceptions=False, env={"COLUMNS": "200"})
    finally:
        os.chdir(cwd)
    assert result.exit_code == 0, result.output
    return result.output


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _tool(bindir: Path, name: str, body: str) -> None:
    tool = bindir / name
    tool.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    tool.chmod(0o755)


def _only_bin_path(monkeypatch: pytest.MonkeyPatch, bindir: Path) -> None:
    keep = [str(bindir)]
    node = shutil.which("node")
    if node:
        keep.append(str(Path(node).parent))
    keep.extend(["/usr/bin", "/bin"])
    monkeypatch.setenv("PATH", os.pathsep.join(keep))


def _pwsh(script: str, *args: str) -> subprocess.CompletedProcess[str] | None:
    shell = shutil.which("pwsh")
    if shell is None:
        return None
    return subprocess.run(
        [shell, "-NoProfile", "-File", str(PS / script), *args],
        capture_output=True, text=True, check=False,
    )


def _make_old_kit(project: Path) -> None:
    """Make a fresh install look like an older kit: stale preset file, 1.5.0 constitution."""
    script = project / ".specify/presets/mas-core/scripts/bash/check-moodle-entrypoints.sh"
    script.write_text("#!/usr/bin/env bash\n# old kit\n", encoding="utf-8")
    memory = project / ".specify/memory/constitution.md"
    old = memory.read_text(encoding="utf-8").replace(f"**Version**: {KIT_CONSTITUTION}", "**Version**: 1.5.0")
    memory.write_bytes(old.encode("utf-8"))  # bytes: keep LF on Windows so the sha256 below matches
    import hashlib

    provenance = project / ".specify/memory/.constitution-template.json"
    data = json.loads(provenance.read_text(encoding="utf-8"))
    data["sha256"] = hashlib.sha256(old.encode("utf-8")).hexdigest()
    provenance.write_bytes((json.dumps(data, indent=2) + "\n").encode("utf-8"))


# ------------------------------------------------------------ init refresh


def test_d27_01_reinit_refreshes_presets_and_unmodified_constitution(tmp_path: Path) -> None:
    project = tmp_path / "cake"
    _init(project, "cakephp2-mysql")
    _write(project / "specs/001-x/spec.md", "# mine\n")
    _write(project / "app/Controller/AppController.php", "<?php // mine\n")
    _make_old_kit(project)

    output = _init(project, "cakephp2-mysql", here=True)

    memory = project / ".specify/memory/constitution.md"
    assert constitution_version(memory.read_bytes()) == KIT_CONSTITUTION
    bundled = (REPO / "presets/mas-core/scripts/bash/check-moodle-entrypoints.sh").read_bytes()
    assert (project / ".specify/presets/mas-core/scripts/bash/check-moodle-entrypoints.sh").read_bytes() == bundled
    assert "Kit refresh" in output
    assert f"updated 1.5.0 → {KIT_CONSTITUTION}" in output
    assert ".specify/presets/mas-core" in output
    assert "Project ready." in output
    assert (project / "specs/001-x/spec.md").read_text(encoding="utf-8") == "# mine\n"
    assert (project / "app/Controller/AppController.php").read_text(encoding="utf-8") == "<?php // mine\n"


def test_d27_02_amended_constitution_is_kept_and_init_does_not_claim_ready(tmp_path: Path) -> None:
    project = tmp_path / "m5"
    _init(project, "moodle5-plugin")
    _make_old_kit(project)
    memory = project / ".specify/memory/constitution.md"
    amended = memory.read_text(encoding="utf-8").replace("# [PROJECT_NAME] Constitution", "# Mi plugin Constitution")
    memory.write_text(amended, encoding="utf-8")

    output = _init(project, "moodle5-plugin", here=True)

    assert memory.read_text(encoding="utf-8") == amended
    side = project / f".specify/memory/constitution.kit-{KIT_CONSTITUTION}.md"
    assert side.is_file()
    assert constitution_version(side.read_bytes()) == KIT_CONSTITUTION
    assert "NOT up to date" in output
    assert "Project ready." not in output
    # Merged and versioned: kept without a warning.
    memory.write_text(amended.replace("**Version**: 1.5.0", f"**Version**: {KIT_CONSTITUTION}"), encoding="utf-8")
    again = _init(project, "moodle5-plugin", here=True)
    assert "Project ready." in again
    assert "Mi plugin" in memory.read_text(encoding="utf-8")


def test_d27_03_rerun_on_current_project_reports_already_current(tmp_path: Path) -> None:
    project = tmp_path / "lara"
    _init(project, "laravel-inertia-react")
    output = _init(project, "laravel-inertia-react", here=True)
    assert f"up to date ({KIT_CONSTITUTION})" in output
    assert "Already current" in output
    assert "Project ready." in output


def test_d27_04_testing_kit_root_files_three_way(tmp_path: Path) -> None:
    project = tmp_path / "lara"
    _init(project, "laravel-inertia-react")
    manifest = json.loads((project / ".specify/testing/kit.json").read_text(encoding="utf-8"))
    files = [rel for rel in manifest["project_files"] if (project / rel).is_file()]
    assert len(files) >= 2
    untouched, edited = files[0], files[1]
    kit_untouched = (project / untouched).read_bytes()
    # Previous kit copy == root file: the project never changed it.
    for rel in (untouched, edited):
        (project / ".specify/testing/project" / rel).write_bytes(b"old kit\n")
    (project / untouched).write_bytes(b"old kit\n")
    (project / edited).write_bytes(b"project change\n")

    output = _init(project, "laravel-inertia-react", here=True)

    assert (project / untouched).read_bytes() == kit_untouched
    assert (project / edited).read_bytes() == b"project change\n"
    assert untouched in output and edited in output


def test_d27_05_nest_skeleton_tooling_refreshed_app_code_untouched(tmp_path: Path) -> None:
    project = tmp_path / "nest"
    _init(project, "nestjs-react")
    ref = project / ".specify/reference"
    tooling = "eslint/modularity.js"
    edited = "knip.json"
    app_file = next(p for p in sorted((ref / "apps/api/src").rglob("*.ts")))
    app_rel = app_file.relative_to(ref).as_posix()
    for rel in (tooling, edited, app_rel):
        (ref / rel).write_text("// old kit\n", encoding="utf-8")
        _write(project / rel, "// old kit\n")
    (project / edited).write_text('{"mine": true}\n', encoding="utf-8")

    output = _init(project, "nestjs-react", here=True)

    bundled = REPO / "presets/mas-stack-nestjs-react/reference"
    assert (project / tooling).read_bytes() == (bundled / tooling).read_bytes()
    assert (project / edited).read_text(encoding="utf-8") == '{"mine": true}\n'
    assert (project / app_rel).read_text(encoding="utf-8") == "// old kit\n"
    assert "eslint/modularity.js (unmodified kit copy)" in output
    assert "knip.json" in output


# ------------------------------------------------------- moodle entrypoints


def _entrypoint_fixture(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "plugin"
    guard = "<?php\ndefined('MOODLE_INTERNAL') || die();\n"
    files = {
        "classes/local/greeter.php": guard + "class greeter {}\n",
        "db/access.php": guard + "$capabilities = [];\n",
        "lang/es/local_x.php": guard + "$string['x'] = 'x';\n",
        "tests/greeter_test.php": guard + "class greeter_test {}\n",
        "version.php": guard + "$plugin->version = 1;\n",
        ".github/scripts/helper.php": "<?php\necho 1;\n",
        "cli/run.php": "<?php\ndefine('CLI_SCRIPT', true);\nrequire(__DIR__ . '/../config.php');\n",
        "index.php": "<?php\nrequire(__DIR__ . '/../../config.php');\nrequire_login();\n",
    }
    for rel, text in files.items():
        _write(root / rel, text)
    names = _write(tmp_path / "names.txt", "\n".join(files) + "\n")
    return root, names


@pytest.mark.skipif(not HAS_BASH, reason="bash required")
def test_d27_06_moodle_entrypoints_single_plugin_repo(tmp_path: Path) -> None:
    root, names = _entrypoint_fixture(tmp_path)
    ok = subprocess.run(
        ["bash", str(BASH / "check-moodle-entrypoints.sh"), "--names", str(names), "--root", str(root)],
        capture_output=True, text=True, check=False,
    )
    assert ok.returncode == 0, ok.stderr
    ps = _pwsh("check-moodle-entrypoints.ps1", "-Names", str(names), "-Root", str(root))
    if ps is not None:
        assert ps.returncode == 0, ps.stderr
    # True positives stay: a page that loads config.php, a guarded file that also
    # loads config.php, and an unguarded script, all without require_login.
    _write(root / "view.php", "<?php\nrequire(__DIR__ . '/../../config.php');\necho 1;\n")
    _write(root / "mixed.php", "<?php\ndefined('MOODLE_INTERNAL') || die();\nrequire_once(__DIR__ . '/config.php');\n")
    _write(root / "local/x/page.php", "<?php\necho 1;\n")
    bad_names = _write(tmp_path / "bad.txt", "view.php\nmixed.php\nlocal/x/page.php\n")
    bad = subprocess.run(
        ["bash", str(BASH / "check-moodle-entrypoints.sh"), "--names", str(bad_names), "--root", str(root)],
        capture_output=True, text=True, check=False,
    )
    assert bad.returncode == 1
    for rel in ("view.php", "mixed.php", "local/x/page.php"):
        assert rel in bad.stderr
    ps = _pwsh("check-moodle-entrypoints.ps1", "-Names", str(bad_names), "-Root", str(root))
    if ps is not None:
        assert ps.returncode == 1
        assert ps.stderr.count("entrypoint sin require_login") == 3


def test_d27_07_entrypoints_scripts_mirrored() -> None:
    for kind, name in (("bash", "check-moodle-entrypoints.sh"), ("powershell", "check-moodle-entrypoints.ps1"),
                       ("bash", "check-clean-diff.sh"), ("powershell", "check-clean-diff.ps1")):
        assert (REPO / "scripts" / kind / name).read_bytes() == (REPO / "presets/mas-core/scripts" / kind / name).read_bytes()


# ------------------------------------------------------------- FR-xxx rule


def test_d27_08_fr_rule_matches_constitution_xiii() -> None:
    for template in ("templates/tasks-template.md", "presets/mas-core/templates/tasks-template.md"):
        text = (REPO / template).read_text(encoding="utf-8")
        assert "comments in the diff" not in text, template
        assert '"used by tests" comments in production code (REQUIRED - Constitution XIII)' in text, template
        assert "Tests keep their `FR-xxx` references" in text, template
    implement = (REPO / "presets/mas-core/commands/speckit.implement.md").read_text(encoding="utf-8")
    assert "Behat/Playwright\" in production code" in implement
    assert "Tests may name the `FR-xxx` they cover" in implement
    tasks = (REPO / "presets/mas-core/commands/speckit.tasks.md").read_text(encoding="utf-8")
    assert "tests keep their `FR-xxx` references" in tasks
    constitution = (REPO / "presets/mas-core/templates/constitution-template.md").read_text(encoding="utf-8")
    assert "requirement mapping goes to the spec, the plan, and the tests" in constitution
    for stack in ("cakephp2-mysql", "laravel-inertia-react", "moodle3", "moodle5-plugin", "moodle5-portal", "nestjs-react"):
        text = (REPO / f"presets/mas-stack-{stack}/templates/mas-stack-{stack}.md").read_text(encoding="utf-8")
        assert "Comentarios del código de producción" in text, stack
        assert "Los tests sí nombran el `FR-xxx`" in text, stack


# ------------------------------------------------------------ clean gate


def _run_gate(tmp_path: Path, config: Path, names: Path, diff: Path | None = None, env: dict | None = None):
    args = ["bash", str(BASH / "check-clean-diff.sh"), "--config", str(config), "--names", str(names), "--root", str(tmp_path)]
    if diff is not None:
        args += ["--diff", str(diff)]
    return subprocess.run(args, capture_output=True, text=True, check=False, env={**os.environ, **(env or {})})


@pytest.mark.skipif(os.name == "nt" or not HAS_BASH, reason="POSIX fake tools")
def test_d27_09_ctp_views_go_to_phpmd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "phpmd.args"
    _tool(bindir, "phpmd", f'echo "$@" > "{log}"\necho "$1:2      ShortVariable  Avoid variables with short names like $q."\nexit 2\n')
    _tool(bindir, "jscpd", "exit 0\n")
    _only_bin_path(monkeypatch, bindir)
    _write(tmp_path / "app/View/Users/login.ctp", "<h1>x</h1>\n<?php $q = 1; ?>\n")
    config = _write(tmp_path / "hygiene.yml", 'clean_code_mode: info\nclean_langs:\n  - "php"\n')
    names = _write(tmp_path / "names.txt", "app/View/Users/login.ctp\n")
    diff = _write(tmp_path / "diff.txt", "+++ b/app/View/Users/login.ctp\n@@ -0,0 +1,2 @@\n+<h1>x</h1>\n+<?php $q = 1; ?>\n")
    result = _run_gate(tmp_path, config, names, diff)
    assert result.returncode == 0, result.stderr
    assert "app/View/Users/login.ctp:2 ShortVariable" in result.stderr
    args = log.read_text(encoding="utf-8")
    assert "login.ctp" in args and "--suffixes php,ctp" in args


@pytest.mark.skipif(os.name == "nt" or not HAS_BASH or shutil.which("node") is None, reason="bash and node")
def test_d27_10_eslint_file_without_config_block_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bindir = tmp_path / "bin"
    bindir.mkdir()
    _tool(
        bindir, "eslint",
        'for last; do :; done\n'
        'printf \'[{"filePath":"%s","messages":[{"ruleId":null,"severity":1,"message":"File ignored because no matching configuration was supplied."}]}]\\n\' "$last"\n'
        "exit 0\n",
    )
    _tool(bindir, "jscpd", "exit 0\n")
    _only_bin_path(monkeypatch, bindir)
    _write(tmp_path / "e2e/tests/a.spec.ts", "export {};\n")
    _write(tmp_path / "eslint.clean.config.mjs", "export default [];\n")
    config = _write(tmp_path / "hygiene.yml", 'clean_code_mode: block\nclean_langs:\n  - "js"\n')
    names = _write(tmp_path / "names.txt", "e2e/tests/a.spec.ts\n")
    result = _run_gate(tmp_path, config, names)
    assert result.returncode == 0, result.stderr
    assert "AVISO: eslint no mide e2e/tests/a.spec.ts" in result.stderr


@pytest.mark.skipif(os.name == "nt" or not HAS_BASH or shutil.which("node") is None, reason="bash and node")
def test_d27_11_clean_prerequisites_build_or_fail(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bindir = tmp_path / "bin"
    bindir.mkdir()
    _tool(bindir, "eslint", 'for last; do :; done\nprintf \'[{"filePath":"%s","messages":[]}]\\n\' "$last"\nexit 0\n')
    _tool(bindir, "jscpd", "exit 0\n")
    _only_bin_path(monkeypatch, bindir)
    _write(tmp_path / "apps/api/src/a.ts", "export const a = 1;\n")
    _write(tmp_path / "eslint.clean.config.mjs", "export default [];\n")
    names = _write(tmp_path / "names.txt", "apps/api/src/a.ts\n")
    good = _write(
        tmp_path / "good.yml",
        'clean_code_mode: block\nclean_langs:\n  - "ts"\nclean_prerequisites:\n'
        '  - "gen/client.d.ts => mkdir -p gen && touch gen/client.d.ts"\n',
    )
    no_build = _run_gate(tmp_path, good, names, env={"MAS_CLEAN_NO_BUILD": "1"})
    assert no_build.returncode == 1
    assert "falta gen/client.d.ts" in no_build.stderr and "no-unsafe" in no_build.stderr
    built = _run_gate(tmp_path, good, names)
    assert built.returncode == 0, built.stderr
    assert (tmp_path / "gen/client.d.ts").is_file()
    bad = _write(
        tmp_path / "bad.yml",
        'clean_code_mode: info\nclean_langs:\n  - "ts"\nclean_prerequisites:\n  - "dist/index.d.ts => exit 3"\n',
    )
    failed = _run_gate(tmp_path, bad, names)
    assert failed.returncode == 1
    assert "no se pudo generar dist/index.d.ts" in failed.stderr
    ps = _pwsh("check-clean-diff.ps1", "-Config", str(bad), "-Names", str(names), "-Root", str(tmp_path))
    if ps is not None:
        assert ps.returncode == 1
        assert "no se pudo generar dist/index.d.ts" in ps.stderr


def test_d27_12_nest_hygiene_lists_prerequisites_and_ci_runs_gate() -> None:
    from specify_cli.mas import MAS_STACKS, render_hygiene_yml

    nest = yaml.safe_load(render_hygiene_yml(MAS_STACKS["nestjs-react"]))
    assert any(item.startswith("apps/api/src/generated/prisma => ") for item in nest["clean_prerequisites"])
    assert any("@demo/contracts build" in item for item in nest["clean_prerequisites"])
    assert "clean_prerequisites" not in render_hygiene_yml(MAS_STACKS["cakephp2-mysql"])
    # The clean-code gate on the diff runs in lint-gates (pr-hygiene step), after the shared install.
    workflow = yaml.safe_load(
        (REPO / "presets/mas-stack-nestjs-react/reference/.github/workflows/lint-gates.yml").read_text(encoding="utf-8")
    )
    steps = workflow["jobs"]["lint-gates"]["steps"]
    names = [step.get("name") for step in steps]
    gate = steps[names.index("pr-hygiene")]
    assert "check-clean-diff.sh --config .specify/hygiene.yml" in gate["run"]
    assert "DATABASE_URL" in gate["env"]
    assert names.index("Install") < names.index("pr-hygiene")


@pytest.mark.skipif(shutil.which("node") is None, reason="node required")
def test_d27_13_diff_coverage_ignores_kit_reference() -> None:
    script = REPO / "presets/mas-stack-nestjs-react/reference/scripts/check-diff-coverage.mjs"
    assert "isKitReference" in script.read_text(encoding="utf-8")
    result = subprocess.run(["node", str(script), "--self-test"], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="node required")
def test_d27_13b_diff_coverage_threshold_75_and_bootstrap_excluded() -> None:
    """B11: the diff gate asks 75% and does not measure bootstrap, config or contracts."""
    script = REPO / "presets/mas-stack-nestjs-react/reference/scripts/check-diff-coverage.mjs"
    source = script.read_text(encoding="utf-8")
    assert "const DEFAULT_THRESHOLD = 0.75;" in source
    assert "por debajo del 75%" in source
    probe = (
        "import { coverageRatio, isCoverageExcluded } from " + json.dumps(script.as_uri()) + ";\n"
        "const lcov = 'SF:apps/api/src/svc.ts\\nDA:1,1\\nDA:2,1\\nDA:3,1\\nDA:4,0\\nend_of_record\\n';\n"
        "const diff = (f) => `diff --git a/${f} b/${f}\\n--- a/${f}\\n+++ b/${f}\\n@@ -0,0 +1,4 @@\\n+a\\n+b\\n+c\\n+d\\n`;\n"
        "const out = {\n"
        "  at75: coverageRatio(lcov, diff('apps/api/src/svc.ts'), 0.75).ok,\n"
        "  at80: coverageRatio(lcov, diff('apps/api/src/svc.ts'), 0.8).ok,\n"
        "  excluded: ['apps/api/src/main.ts','apps/api/src/bootstrap.ts','apps/api/src/config/env.ts','packages/contracts/src/auth/index.ts','apps/web/vite.config.ts'].map(isCoverageExcluded),\n"
        "  product: isCoverageExcluded('apps/api/src/modules/auth/auth.service.ts'),\n"
        "};\n"
        "console.log(JSON.stringify(out));\n"
    )
    result = subprocess.run(["node", "--input-type=module", "-e", probe], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)
    assert out["at75"] is True and out["at80"] is False
    assert out["excluded"] == [True] * 5
    assert out["product"] is False


def test_d27_13c_nest_clean_gate_ignores_root_commitlint_config() -> None:
    """B14: the clean-code gate runs typed ESLint; commitlint.config.mjs is outside every tsconfig."""
    text = (REPO / "presets/mas-stack-nestjs-react/reference/eslint.config.js").read_text(encoding="utf-8")
    ignores = text[text.index("ignores: [\n      \"**/routeTree.gen.ts\""):]
    assert '"commitlint.config.mjs"' in ignores


def test_d27_14_laravel_eslint_covers_e2e() -> None:
    text = (REPO / "presets/mas-stack-laravel-inertia-react/templates/eslint.clean.config.mjs").read_text(encoding="utf-8")
    assert 'const E2E = "e2e/**/*.{js,cjs,mjs,ts}";' in text
    assert "files: [FRONT, E2E]" in text
    assert '"e2e/**/*.spec.ts"' in text

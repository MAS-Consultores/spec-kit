"""D31: static analysis gates (phpcs, Larastan, tsc), the --script ps fallback, and the Nest error filter."""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from specify_cli import app
from specify_cli.mas import get_mas_stack, render_hygiene_yml
from tests.conftest import requires_bash

REPO = Path(__file__).resolve().parents[1]
PRESETS = REPO / "presets"
CORE = PRESETS / "mas-core"
BASH = CORE / "scripts" / "bash" / "check-static.sh"
PS1 = CORE / "scripts" / "powershell" / "check-static.ps1"
PWSH = shutil.which("pwsh")
# The fake tools are POSIX shell scripts: Windows PowerShell cannot run an extensionless script
# ("%1 is not a valid Win32 application", "Cannot run a document in the middle of a pipeline").
# The same scenarios run for the PowerShell script on Linux and macOS.
_WIN_NO_POSIX_TOOLS = pytest.mark.skipif(
    sys.platform == "win32", reason="fake tools are POSIX shell scripts that PowerShell cannot run on Windows"
)
FLAVORS = [pytest.param("sh", marks=requires_bash), pytest.param("ps", marks=pytest.mark.skipif(PWSH is None, reason="pwsh no está"))]
# Scenarios whose fake tools (phpcs, phpstan, tsc) are shell scripts.
FAKE_TOOL_FLAVORS = [
    pytest.param("sh", marks=requires_bash),
    pytest.param("ps", marks=[pytest.mark.skipif(PWSH is None, reason="pwsh no está"), _WIN_NO_POSIX_TOOLS]),
]
NEST_REFERENCE = PRESETS / "mas-stack-nestjs-react" / "reference"
EXPECTED_GATES = {
    "cakephp2-mysql": ("phpcs",),
    "moodle3": ("phpcs",),
    "moodle5-plugin": ("phpcs",),
    "moodle5-portal": ("phpcs",),
    "laravel-inertia-react": ("larastan", "tsc"),
    "nestjs-react": (),
}


def _write_tool(project: Path, where: str, name: str, body: str) -> None:
    tool = project / where / name
    tool.parent.mkdir(parents=True, exist_ok=True)
    tool.write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8", newline="\n")
    tool.chmod(tool.stat().st_mode | stat.S_IEXEC)


def _project(tmp_path: Path, stack: str) -> Path:
    project = tmp_path / stack
    (project / ".specify" / "templates").mkdir(parents=True)
    (project / ".specify" / "hygiene.yml").write_text(render_hygiene_yml(get_mas_stack(stack)), encoding="utf-8", newline="\n")
    return project


def _run(flavor: str, project: Path, *extra: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    if flavor == "sh":
        cmd = ["bash", str(BASH), "--root", str(project), *extra]
    else:
        names = {"--names": "-Names", "--diff": "-Diff", "--config": "-Config", "--only": "-Only"}
        cmd = [PWSH, "-NoProfile", "-File", str(PS1), "-Root", str(project), *[names.get(a, a) for a in extra]]
    full_env = {**os.environ, "PATH": "/usr/bin:/bin", **(env or {})}
    return subprocess.run(cmd, capture_output=True, text=True, check=False, env=full_env)


def _diff_adding(path: str, first: int, lines: list[str], new_file: bool = False) -> str:
    head = f"--- {'/dev/null' if new_file else 'a/' + path}\n+++ b/{path}\n"
    hunk = f"@@ -{0 if new_file else first} +{first},{len(lines)} @@\n"
    return head + hunk + "".join(f"+{line}\n" for line in lines)


# --- configuration ---------------------------------------------------------


@requires_bash
def test_d31_01_hygiene_yml_lists_static_gates_per_stack(tmp_path: Path) -> None:
    for stack, gates in EXPECTED_GATES.items():
        assert get_mas_stack(stack).static_gates == gates, stack
        text = render_hygiene_yml(get_mas_stack(stack))
        assert tuple(yaml.safe_load(text)["static_gates"]) == gates, stack
        if not gates:
            assert "static_gates: []" in text, stack
    assert 'tsc_projects:\n  - "tsconfig.json"' in render_hygiene_yml(get_mas_stack("laravel-inertia-react"))
    project = _project(tmp_path, "nestjs-react")
    run = _run("sh", project)
    assert run.returncode == 0 and "static_gates vacio" in run.stdout


# --- phpcs -----------------------------------------------------------------

FAKE_PHPCS = r"""
for arg in "$@"; do
  case "$arg" in
    *.php) printf '%s:3:1: error - Line indented incorrectly (Generic.WhiteSpace.ScopeIndent.Incorrect)\n' "$arg"
           printf '%s:9:1: warning - Line exceeds 120 characters (Generic.Files.LineLength.TooLong)\n' "$arg" ;;
  esac
done
exit 2
"""


@pytest.mark.parametrize("flavor", FAKE_TOOL_FLAVORS)
def test_d31_02_phpcs_counts_only_added_lines(tmp_path: Path, flavor: str) -> None:
    project = _project(tmp_path, "cakephp2-mysql")
    (project / ".specify" / "templates" / "phpcs.xml").write_text("<ruleset name='x'/>", encoding="utf-8", newline="\n")
    _write_tool(project, "vendor/bin", "phpcs", FAKE_PHPCS)
    (project / "app" / "Lib").mkdir(parents=True)
    for name in ("Old.php", "New.php"):
        (project / "app" / "Lib" / name).write_text("<?php\n" * 12, encoding="utf-8", newline="\n")
    (project / "app" / "View").mkdir()
    (project / "app" / "View" / "index.ctp").write_text("<?php echo 1; ?>\n", encoding="utf-8", newline="\n")
    names = tmp_path / "names"
    names.write_text("app/Lib/Old.php\napp/Lib/New.php\napp/View/index.ctp\nREADME.md\n", encoding="utf-8", newline="\n")
    diff = tmp_path / "diff"
    diff.write_text(_diff_adding("app/Lib/New.php", 3, ["\tbad();"]) + _diff_adding("app/Lib/Old.php", 5, ["ok();"]), encoding="utf-8", newline="\n")
    run = _run(flavor, project, "--names", str(names), "--diff", str(diff))
    assert run.returncode == 1, run.stdout + run.stderr
    assert "phpcs: app/Lib/New.php:3:" in run.stderr
    assert "Old.php" not in run.stderr and ":9:" not in run.stderr
    assert "STATIC: phpcs 1 hallazgo(s)." in run.stdout
    # Inherited lines only: clean.
    diff.write_text(_diff_adding("app/Lib/Old.php", 5, ["ok();"]), encoding="utf-8", newline="\n")
    run = _run(flavor, project, "--names", str(names), "--diff", str(diff))
    assert run.returncode == 0 and "STATIC: phpcs ok." in run.stdout, run.stdout + run.stderr
    # Without --diff every finding counts (full-project audit).
    run = _run(flavor, project, "--names", str(names))
    assert run.returncode == 1 and "phpcs 4 hallazgo(s)" in run.stdout
    # A project override wins over the kit ruleset.
    _write_tool(project, "vendor/bin", "phpcs", 'case "$*" in *phpcs.xml.dist*) exit 0;; esac; echo "ERROR: wrong ruleset"; exit 3\n')
    (project / "phpcs.xml.dist").write_text("<ruleset name='y'/>", encoding="utf-8", newline="\n")
    run = _run(flavor, project, "--names", str(names), "--diff", str(diff))
    assert run.returncode == 0, run.stdout + run.stderr


@pytest.mark.parametrize("flavor", FAKE_TOOL_FLAVORS)
def test_d31_02b_phpcs4_exit_3_counts_findings(tmp_path: Path, flavor: str) -> None:
    """K10: phpcs 4 exits 3 when a file has fixable and non-fixable findings; that is findings, not a crash."""
    project = _project(tmp_path, "moodle5-plugin")
    (project / ".specify" / "templates" / "phpcs.xml").write_text("<ruleset name='x'/>", encoding="utf-8", newline="\n")
    _write_tool(project, "vendor/bin", "phpcs", FAKE_PHPCS.replace("exit 2", "exit 3"))
    (project / "classes").mkdir(parents=True)
    (project / "classes" / "a.php").write_text("<?php\n" * 12, encoding="utf-8", newline="\n")
    names = tmp_path / "names"
    names.write_text("classes/a.php\n", encoding="utf-8", newline="\n")
    run = _run(flavor, project, "--names", str(names))
    assert run.returncode == 1, run.stdout + run.stderr
    assert "no pudo medir" not in run.stderr and "phpcs 2 hallazgo(s)" in run.stdout
    _write_tool(project, "vendor/bin", "phpcs", "echo 'something broke'\nexit 16\n")
    run = _run(flavor, project, "--names", str(names))
    assert run.returncode == 1 and "no pudo medir el cambio (exit 16)" in run.stderr


def _real_phpcs() -> str | None:
    candidate = os.environ.get("MAS_TEST_PHPCS") or shutil.which("phpcs")
    if not candidate:
        return None
    standards = subprocess.run([candidate, "-i"], capture_output=True, text=True, check=False).stdout
    return candidate if "moodle-extra" in standards else None


@pytest.mark.skipif(_real_phpcs() is None, reason="phpcs con moodle-cs no está (MAS_TEST_PHPCS)")
def test_d31_03_kit_phpcs_rulesets_flag_real_violations(tmp_path: Path) -> None:
    phpcs = _real_phpcs()
    assert phpcs
    cake = PRESETS / "mas-stack-cakephp2-mysql" / "templates" / "phpcs.xml"
    good = tmp_path / "app" / "Lib" / "Good.php"
    good.parent.mkdir(parents=True)
    good.write_text(
        "<?php\nApp::uses('Hash', 'Utility');\n\n/**\n * Ejemplo.\n */\nclass Good {\n\n"
        "/**\n * Suma.\n *\n * @param int $value Valor.\n * @return int\n */\n"
        "\tprotected function _twice($value) {\n\t\treturn (int)$value * 2;\n\t}\n}\n",
        encoding="utf-8",
    )
    bad = good.with_name("Bad.php")
    bad.write_text("<?php\nclass Bad\n{\n    public function x() { var_dump(1); }\n}\n", encoding="utf-8", newline="\n")
    ok = subprocess.run([phpcs, "-q", "-s", "--report=emacs", f"--standard={cake}", str(good)], capture_output=True, text=True, check=False)
    assert ok.returncode == 0, ok.stdout
    flagged = subprocess.run([phpcs, "-q", "-s", "--report=emacs", f"--standard={cake}", str(bad)], capture_output=True, text=True, check=False)
    assert "Generic.WhiteSpace.DisallowSpaceIndent" in flagged.stdout
    assert "Generic.PHP.ForbiddenFunctions" in flagged.stdout
    assert "OpeningBraceSameLine" in flagged.stdout
    for stack in ("moodle3", "moodle5-plugin", "moodle5-portal"):
        ruleset = PRESETS / f"mas-stack-{stack}" / "templates" / "phpcs.xml"
        plugin = tmp_path / stack / "local" / "demo" / "lib.php"
        plugin.parent.mkdir(parents=True)
        plugin.write_text("<?php\nfunction local_demo_x() { var_dump(eval('return 1;')); }\n", encoding="utf-8", newline="\n")
        run = subprocess.run([phpcs, "-q", "-s", "--report=emacs", f"--standard={ruleset}", str(plugin)], capture_output=True, text=True, check=False)
        assert "moodle.Files.BoilerplateComment" in run.stdout, (stack, run.stdout)
        assert "Generic.PHP.ForbiddenFunctions" in run.stdout and "Squiz.PHP.Eval" in run.stdout, stack


def test_phpcs_skips_kit_ci_scripts(tmp_path: Path) -> None:
    """.github/ holds testing-kit CI scripts (kit-owned, not Moodle/Cake style): rulesets and both scripts skip them."""
    for stack in ("cakephp2-mysql", "moodle3", "moodle5-plugin", "moodle5-portal"):
        ruleset = (PRESETS / f"mas-stack-{stack}" / "templates" / "phpcs.xml").read_text(encoding="utf-8")
        assert "<exclude-pattern>*/.github/*</exclude-pattern>" in ruleset, stack
    sh = (PRESETS / "mas-core" / "scripts" / "bash" / "check-static.sh").read_text(encoding="utf-8")
    ps = (PRESETS / "mas-core" / "scripts" / "powershell" / "check-static.ps1").read_text(encoding="utf-8")
    assert "|.github/*|" in sh
    assert "StartsWith('.github/')" in ps


# --- larastan --------------------------------------------------------------

FAKE_PHPSTAN_OK = "exit 0\n"
FAKE_PHPSTAN_ERRORS = 'echo "/p/app/Models/User.php:12:Method User::x() has no return type specified."\nexit 1\n'
NEON = "includes:\n    - vendor/larastan/larastan/extension.neon\n    - phpstan-baseline.neon\nparameters:\n    level: {level}\n    paths:\n        - app\n"
BASELINE = "parameters:\n\tignoreErrors:\n\t\t-\n\t\t\tmessage: '#^Old$#'\n\t\t\tcount: 3\n\t\t\tpath: app/Old.php\n"


def _laravel(tmp_path: Path, level: str = "6", phpstan: str = FAKE_PHPSTAN_OK) -> Path:
    project = _project(tmp_path, "laravel-inertia-react")
    (project / "phpstan.neon.dist").write_text(NEON.format(level=level), encoding="utf-8", newline="\n")
    (project / "phpstan-baseline.neon").write_text(BASELINE, encoding="utf-8", newline="\n")
    _write_tool(project, "vendor/bin", "phpstan", phpstan)
    return project


@pytest.mark.parametrize("flavor", FAKE_TOOL_FLAVORS)
def test_d31_04_larastan_level_and_baseline_only_shrinks(tmp_path: Path, flavor: str) -> None:
    project = _laravel(tmp_path / "ok")
    assert "larastan ok (level 6)" in _run(flavor, project, "--only", "larastan").stdout
    low = _laravel(tmp_path / "low", level="5")
    run = _run(flavor, low, "--only", "larastan")
    assert run.returncode == 1 and "level 5" in run.stderr
    errors = _laravel(tmp_path / "err", phpstan=FAKE_PHPSTAN_ERRORS)
    run = _run(flavor, errors, "--only", "larastan")
    assert run.returncode == 1 and "larastan 1 error(es)" in run.stdout and "no return type" in run.stderr
    diff = tmp_path / "diff"
    # A new entry in an existing baseline fails.
    diff.write_text(
        "--- a/phpstan-baseline.neon\n+++ b/phpstan-baseline.neon\n@@ -6,0 +7,4 @@\n"
        "+\t\t-\n+\t\t\tmessage: '#^New code$#'\n+\t\t\tcount: 1\n+\t\t\tpath: app/New.php\n",
        encoding="utf-8",
        newline="\n",
    )
    run = _run(flavor, project, "--only", "larastan", "--diff", str(diff))
    assert run.returncode == 1 and "solo puede achicarse" in run.stderr and "entrada nueva" in run.stderr
    # A higher count fails; a lower count passes.
    diff.write_text("--- a/phpstan-baseline.neon\n+++ b/phpstan-baseline.neon\n@@ -5 +5 @@\n-\t\t\tcount: 3\n+\t\t\tcount: 4\n", encoding="utf-8", newline="\n")
    assert "count sube" in _run(flavor, project, "--only", "larastan", "--diff", str(diff)).stderr
    diff.write_text("--- a/phpstan-baseline.neon\n+++ b/phpstan-baseline.neon\n@@ -5 +5 @@\n-\t\t\tcount: 3\n+\t\t\tcount: 2\n", encoding="utf-8", newline="\n")
    assert _run(flavor, project, "--only", "larastan", "--diff", str(diff)).returncode == 0
    # Adoption: the change that adds the baseline may list inherited files, not files it adds.
    adoption = _diff_adding("phpstan-baseline.neon", 1, ["parameters:", "\tignoreErrors:", "\t\t-", "\t\t\tmessage: '#^Old$#'", "\t\t\tpath: app/Old.php"], new_file=True)
    diff.write_text(adoption, encoding="utf-8", newline="\n")
    assert _run(flavor, project, "--only", "larastan", "--diff", str(diff)).returncode == 0
    diff.write_text(adoption + _diff_adding("app/Old.php", 1, ["<?php"], new_file=True), encoding="utf-8", newline="\n")
    run = _run(flavor, project, "--only", "larastan", "--diff", str(diff))
    assert run.returncode == 1 and "archivo nuevo en la baseline: app/Old.php" in run.stderr
    missing = _project(tmp_path / "none", "laravel-inertia-react")
    run = _run(flavor, missing, "--only", "larastan")
    assert run.returncode == 1 and "falta phpstan.neon.dist" in run.stderr


# --- tsc -------------------------------------------------------------------


@pytest.mark.parametrize("flavor", FAKE_TOOL_FLAVORS)
def test_d31_05_tsc_gate(tmp_path: Path, flavor: str) -> None:
    project = _project(tmp_path, "laravel-inertia-react")
    (project / "tsconfig.json").write_text("{}", encoding="utf-8", newline="\n")
    _write_tool(project, "node_modules/.bin", "tsc", 'case "$*" in *"--noEmit"*"-p tsconfig.json"*) exit 0;; esac; exit 9\n')
    assert "STATIC: tsc ok." in _run(flavor, project, "--only", "tsc").stdout
    _write_tool(project, "node_modules/.bin", "tsc", "echo \"resources/js/app.tsx(3,7): error TS2322: Type 'string' is not assignable to type 'number'.\"\nexit 2\n")
    run = _run(flavor, project, "--only", "tsc")
    assert run.returncode == 1 and "tsc 1 error(es)" in run.stdout and "TS2322" in run.stderr
    _write_tool(project, "node_modules/.bin", "tsc", "echo 'Cannot find module typescript'\nexit 1\n")
    run = _run(flavor, project, "--only", "tsc")
    assert run.returncode == 1 and "tsc no pudo correr" in run.stderr
    (project / "tsconfig.json").unlink()
    assert "falta tsconfig.json" in _run(flavor, project, "--only", "tsc").stderr


@pytest.mark.parametrize("flavor", FAKE_TOOL_FLAVORS)
def test_d31_05b_tsc_errors_outside_the_change_are_inherited(tmp_path: Path, flavor: str) -> None:
    """K3: with --names, a starter error in an untouched file informs; one in a changed file blocks."""
    project = _project(tmp_path, "laravel-inertia-react")
    (project / "tsconfig.json").write_text("{}", encoding="utf-8", newline="\n")
    _write_tool(project, "node_modules/.bin", "tsc", (
        "echo \"resources/js/pages/welcome.tsx(221,13): error TS2322: Type '\\\"plus-darker\\\"' is not assignable.\"\n"
        "echo \"resources/js/pages/bookings.tsx(5,1): error TS2304: Cannot find name 'x'.\"\n"
        "exit 2\n"))
    names = tmp_path / "names"
    names.write_text("resources/js/pages/other.tsx\n", encoding="utf-8", newline="\n")
    run = _run(flavor, project, "--only", "tsc", "--names", str(names))
    assert run.returncode == 0, run.stdout + run.stderr
    assert "tsc HEREDADO: resources/js/pages/welcome.tsx(221,13)" in run.stderr
    assert "STATIC: tsc ok (2 heredado(s) fuera del cambio)." in run.stdout
    names.write_text("resources/js/pages/bookings.tsx\n", encoding="utf-8", newline="\n")
    run = _run(flavor, project, "--only", "tsc", "--names", str(names))
    assert run.returncode == 1 and "STATIC: tsc 1 error(es) (1 heredado(s) fuera del cambio)." in run.stdout, run.stdout
    assert "tsc: resources/js/pages/bookings.tsx(5,1)" in run.stderr
    # Without --names (push to main, audit) every error counts.
    run = _run(flavor, project, "--only", "tsc")
    assert run.returncode == 1 and "tsc 2 error(es)." in run.stdout
    # A global error has no file and always counts.
    _write_tool(project, "node_modules/.bin", "tsc", "echo 'error TS5023: Unknown compiler option.'\nexit 1\n")
    run = _run(flavor, project, "--only", "tsc", "--names", str(names))
    assert run.returncode == 1 and "tsc 1 error(es)." in run.stdout


@pytest.mark.parametrize("flavor", FLAVORS)
def test_d31_06_a_missing_tool_fails_the_gate(tmp_path: Path, flavor: str) -> None:
    project = _project(tmp_path, "moodle5-plugin")
    (project / ".specify" / "templates" / "phpcs.xml").write_text("<ruleset name='x'/>", encoding="utf-8", newline="\n")
    (project / "lib.php").write_text("<?php\n", encoding="utf-8", newline="\n")
    names = tmp_path / "names"
    names.write_text("lib.php\n", encoding="utf-8", newline="\n")
    run = _run(flavor, project, "--names", str(names))
    assert run.returncode == 1 and "falta phpcs" in run.stderr and "phpcs no corrio" in run.stdout
    names.write_text("README.md\n", encoding="utf-8", newline="\n")
    run = _run(flavor, project, "--names", str(names))
    assert run.returncode == 0 and "sin archivos PHP" in run.stdout


@requires_bash
@pytest.mark.skipif(PWSH is None, reason="pwsh no está")
def test_d31_07_sh_and_ps1_print_the_same_summary(tmp_path: Path) -> None:
    project = _laravel(tmp_path, phpstan=FAKE_PHPSTAN_ERRORS)
    (project / "tsconfig.json").write_text("{}", encoding="utf-8", newline="\n")
    _write_tool(project, "node_modules/.bin", "tsc", "exit 0\n")
    sh = _run("sh", project)
    ps = _run("ps", project)
    assert sh.returncode == ps.returncode == 1
    assert sh.stdout.strip() == ps.stdout.strip() == "STATIC: larastan 1 error(es), tsc ok."


# --- CI and init -----------------------------------------------------------


def test_d31_08_pr_hygiene_runs_check_static_and_installs_the_tools() -> None:
    workflow = yaml.safe_load((CORE / "templates" / "ci" / "pr-hygiene.yml").read_text(encoding="utf-8"))
    step = next(s for s in workflow["jobs"]["pr-hygiene"]["steps"] if s.get("name", "").startswith("Static analysis gates"))
    run = step["run"]
    assert 'bash "${scripts}/check-static.sh" --config .specify/hygiene.yml --names' in run
    assert "moodlehq/moodle-cs:3.9.2" in run and "squizlabs/php_codesniffer:3.13.6" in run
    assert "composer install" in run and "npm ci" in run
    assert "scripts=.specify/presets/mas-core/scripts/bash" in run
    hygiene = (CORE / "scripts" / "bash" / "check-hygiene.sh").read_text(encoding="utf-8")
    assert "check-static.sh" in hygiene
    for flavor_dir, name in (("bash", "check-static.sh"), ("powershell", "check-static.ps1")):
        assert (REPO / "scripts" / flavor_dir / name).read_bytes() == (CORE / "scripts" / flavor_dir / name).read_bytes()
    assert not re.search(r"[^\x00-\x7f]", PS1.read_text(encoding="utf-8")), "ps1 must stay ASCII for Windows PowerShell 5.1"


def _init(project: Path, stack: str, script: str = "sh") -> None:
    force = ["--force"] if project.exists() else []
    result = CliRunner().invoke(
        app,
        ["init", str(project), *force, "--integration", "codex", "--stack", stack, "--ignore-agent-tools",
         "--script", script, "--skip-external-skills", "--non-interactive"],
        catch_exceptions=False,
    )
    assert result.exit_code == 0, result.output


def test_d31_09_init_installs_rulesets_and_keeps_project_phpstan_config(tmp_path: Path) -> None:
    for stack in ("cakephp2-mysql", "moodle3", "moodle5-plugin", "moodle5-portal"):
        project = tmp_path / stack
        _init(project, stack)
        installed = (project / ".specify" / "templates" / "phpcs.xml").read_text(encoding="utf-8")
        assert installed == (PRESETS / f"mas-stack-{stack}" / "templates" / "phpcs.xml").read_text(encoding="utf-8")
        assert not (project / "phpstan.neon.dist").exists()
    project = tmp_path / "laravel"
    project.mkdir()
    (project / "phpstan.neon.dist").write_text("parameters:\n    level: 8\n", encoding="utf-8", newline="\n")
    _init(project, "laravel-inertia-react")
    assert (project / "phpstan.neon.dist").read_text(encoding="utf-8") == "parameters:\n    level: 8\n"
    baseline = (project / "phpstan-baseline.neon").read_text(encoding="utf-8")
    assert "ignoreErrors: []" in baseline
    assert not (project / ".specify" / "templates" / "phpcs.xml").exists()
    fresh = tmp_path / "laravel-fresh"
    _init(fresh, "laravel-inertia-react")
    neon = (fresh / "phpstan.neon.dist").read_text(encoding="utf-8")
    assert "level: 6" in neon and "larastan/extension.neon" in neon and "phpstan-baseline.neon" in neon


def _kit_scripts_step(workflow: Path, job: str) -> str:
    data = yaml.safe_load(workflow.read_text(encoding="utf-8"))
    return next(s["run"] for s in data["jobs"][job]["steps"] if s.get("name", "").startswith("Kit scripts"))


@requires_bash
def test_d31_10_security_workflow_falls_back_to_the_preset_scripts(tmp_path: Path) -> None:
    """A --script ps project has no .specify/scripts/bash: security.yml uses the mas-core preset copy."""
    core_step = _kit_scripts_step(CORE / "templates" / "ci" / "security.yml", "security")
    nest_step = _kit_scripts_step(NEST_REFERENCE / ".github" / "workflows" / "security.yml", "audit-and-semgrep")
    assert core_step == nest_step
    for script, expected in (("ps", ".specify/presets/mas-core/scripts/bash"), ("sh", ".specify/scripts/bash")):
        project = tmp_path / script
        _init(project, "cakephp2-mysql", script)
        assert (project / ".specify" / "scripts" / "bash").is_dir() == (script == "sh")
        env_file = tmp_path / f"github-env-{script}"
        env_file.write_text("", encoding="utf-8", newline="\n")
        subprocess.run(["bash", "-c", core_step], cwd=project, check=True, env={**os.environ, "GITHUB_ENV": str(env_file)})
        assert env_file.read_text(encoding="utf-8").strip() == f"MAS_SCRIPTS={expected}"
        installed = yaml.safe_load((project / ".github" / "workflows" / "security.yml").read_text(encoding="utf-8"))
        components = next(s["run"] for s in installed["jobs"]["security"]["steps"] if s.get("name", "").startswith("Mandatory components"))
        run = subprocess.run(["bash", "-c", components], cwd=project, capture_output=True, text=True, check=False,
                             env={**os.environ, "MAS_SCRIPTS": expected})
        assert run.returncode == 0, run.stdout + run.stderr
        assert "COMPONENTS (report)" in run.stdout
        assert (project / expected / "check-security.sh").is_file()


def test_d31_11_nest_reference_global_exception_filter() -> None:
    api = NEST_REFERENCE / "apps" / "api"
    filter_ts = (api / "src" / "modules" / "errors" / "all-exceptions.filter.ts").read_text(encoding="utf-8")
    assert "@Catch()" in filter_ts and "requestId" in filter_ts and "X-Request-Id" in filter_ts
    assert re.search(r"interface ErrorBody \{\s*code: string;\s*message: string;\s*requestId: string;\s*\}", filter_ts)
    assert "INTERNAL_ERROR" in filter_ts and "this.logger.error(where, fullError(exception))" in filter_ts
    module = (api / "src" / "modules" / "errors" / "errors.module.ts").read_text(encoding="utf-8")
    assert "provide: APP_FILTER, useClass: AllExceptionsFilter" in module
    assert "ErrorsModule" in (api / "src" / "app.module.ts").read_text(encoding="utf-8")
    spec = (api / "src" / "modules" / "errors" / "all-exceptions.filter.spec.ts").read_text(encoding="utf-8")
    for name in ("PrismaClientKnownRequestError", "PrismaClientUnknownRequestError", "PrismaClientInitializationError"):
        assert name in spec
    assert "does not leak Prisma errors" in spec and 'not.toContain(secret)' in spec
    e2e = (api / "test" / "api.e2e.ts").read_text(encoding="utf-8")
    assert '["code", "message", "requestId"]' in e2e
    layout = (NEST_REFERENCE / "eslint" / "modularity.js").read_text(encoding="utf-8")
    assert "|guard|filter|" in layout
    package = (api / "package.json").read_text(encoding="utf-8")
    assert '"typescript": "6.0.3"' in package

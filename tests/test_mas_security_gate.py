"""D29: Semgrep + gitleaks security gate in every MAS stack (principle I)."""

from __future__ import annotations

import json
import re
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from specify_cli import app
from specify_cli.mas import MAS_STACKS, get_mas_stack
from tests.conftest import requires_bash

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "presets" / "mas-core"
BASH = CORE / "scripts" / "bash" / "check-security.sh"
PS1 = CORE / "scripts" / "powershell" / "check-security.ps1"
STACKS = (
    "cakephp2-mysql",
    "moodle3",
    "moodle5-plugin",
    "moodle5-portal",
    "laravel-inertia-react",
    "nestjs-react",
)
RULES = {
    "cakephp2-mysql": "mas-security-cake.yml",
    "moodle3": "mas-security-moodle.yml",
    "moodle5-plugin": "mas-security-moodle.yml",
    "moodle5-portal": "mas-security-moodle.yml",
    "laravel-inertia-react": "mas-security-laravel.yml",
    "nestjs-react": "mas-security-nest.yml",
}
PWSH = shutil.which("pwsh")


def _init(project: Path, stack: str) -> None:
    result = CliRunner().invoke(
        app,
        [
            "init", str(project), "--integration", "codex", "--stack", stack,
            "--ignore-agent-tools", "--script", "sh", "--skip-external-skills", "--non-interactive",
        ],
        catch_exceptions=False,
    )
    assert result.exit_code == 0, result.output


@pytest.fixture(scope="module")
def projects(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    root = tmp_path_factory.mktemp("d29")
    created: dict[str, Path] = {}
    for stack in STACKS:
        project = root / stack
        _init(project, stack)
        created[stack] = project
    return created


def test_d29_01_each_stack_gets_its_rules_and_gate_config(projects: dict[str, Path]) -> None:
    for stack, project in projects.items():
        installed = sorted(p.name for p in (project / ".specify" / "semgrep").glob("*.yml"))
        assert installed == sorted({"mas-hygiene.yml", RULES[stack]}), stack
        config = yaml.safe_load((project / ".specify" / "hygiene.yml").read_text(encoding="utf-8"))
        assert config["semgrep_packs"] == list(get_mas_stack(stack).semgrep_packs), stack
        assert "p/owasp-top-ten" in config["semgrep_packs"], stack
        assert ".specify" in config["security_excludes"] and "vendor" in config["security_excludes"], stack
        expected = "report" if stack in ("cakephp2-mysql", "moodle3") else "block"
        assert config["security_full_mode"] == expected, stack
        assert (project / ".specify" / "scripts" / "bash" / "check-security.sh").is_file(), stack


def test_d29_02_security_workflow_installed_and_calls_the_script(projects: dict[str, Path]) -> None:
    for stack, project in projects.items():
        workflow = project / ".github" / "workflows" / "security.yml"
        if stack == "nestjs-react":
            # The NestJS workflow comes from the reference skeleton.
            workflow = project / ".specify" / "reference" / ".github" / "workflows" / "security.yml"
            text = workflow.read_text(encoding="utf-8")
            assert 'check-security.sh" --skip gitleaks --base' in text
            continue
        text = workflow.read_text(encoding="utf-8")
        assert text == (CORE / "templates" / "ci" / "security.yml").read_text(encoding="utf-8"), stack
        assert 'check-security.sh" --base "${base}"' in text
        assert 'bash "${MAS_SCRIPTS}/check-security.sh"\n' in text


def test_d29_03_modified_workflow_is_kept_and_unmodified_one_refreshed(tmp_path: Path) -> None:
    from specify_cli.kit_refresh import KitRefreshReport
    from specify_cli.mas import _install_security_workflow
    from specify_cli.file_helper import FileHelper

    project = tmp_path / "p"
    core = project / ".specify" / "presets" / "mas-core"
    (core / "templates" / "ci").mkdir(parents=True)
    (core / "templates" / "ci" / "security.yml").write_text("new: 2\n", encoding="utf-8")
    dest = project / ".github" / "workflows" / "security.yml"
    files = FileHelper(project)
    _install_security_workflow(files, project, core, None, None)
    assert dest.read_text(encoding="utf-8") == "new: 2\n"
    dest.write_text("old: 1\n", encoding="utf-8")
    report = KitRefreshReport()
    _install_security_workflow(files, project, core, b"old: 1\n", report)
    assert dest.read_text(encoding="utf-8") == "new: 2\n"
    dest.write_text("mine: 1\n", encoding="utf-8")
    report = KitRefreshReport()
    _install_security_workflow(files, project, core, b"old: 1\n", report)
    assert dest.read_text(encoding="utf-8") == "mine: 1\n"
    assert any(".github/workflows/security.yml" in str(item) for item in report.kept)


def test_d29_04_rule_files_exist_and_stacks_name_them() -> None:
    for stack in MAS_STACKS.values():
        for rule in stack.semgrep_rules:
            assert (CORE / "semgrep" / rule).is_file(), (stack.id, rule)
    semgrep = shutil.which("semgrep")
    if semgrep is None:
        pytest.skip("semgrep no está en este runner")
    for rule in sorted((CORE / "semgrep").glob("*.yml")):
        result = subprocess.run(
            [semgrep, "--validate", "--metrics=off", "--disable-version-check", "--config", str(rule)],
            capture_output=True, text=True, check=False,
        )
        assert result.returncode == 0, (rule.name, result.stdout, result.stderr)


FAKE_SEMGREP = """#!/usr/bin/env bash
out=""
while [ "$#" -gt 0 ]; do
  case "$1" in --json-output) out=$2; shift 2 ;; *) echo "$1" >> "$FAKE_LOG"; shift ;; esac
done
[ -n "$FAKE_SEMGREP_RC" ] && exit "$FAKE_SEMGREP_RC"
cp "$FAKE_SEMGREP_JSON" "$out"
"""
FAKE_GITLEAKS = """#!/usr/bin/env bash
echo "gitleaks $*" >> "$FAKE_LOG"
report=""
while [ "$#" -gt 0 ]; do
  case "$1" in --report-path) report=$2; shift 2 ;; *) shift ;; esac
done
if [ "${FAKE_LEAK:-0}" = 1 ]; then
  echo '[{"File":"a.php","StartLine":3,"RuleID":"github-pat"}]' > "$report"
  exit 1
fi
echo '[]' > "$report"
"""


def _project(tmp_path: Path, mode: str = "block") -> Path:
    project = tmp_path / "proj"
    (project / ".specify" / "semgrep").mkdir(parents=True)
    (project / ".specify" / "templates").mkdir(parents=True)
    (project / ".specify" / "semgrep" / "mas-hygiene.yml").write_text("rules: []\n", encoding="utf-8")
    (project / ".specify" / "templates" / "gitleaks.toml").write_text("title = 'x'\n", encoding="utf-8")
    (project / ".specify" / "hygiene.yml").write_text(
        f"security_full_mode: {mode}\nsemgrep_packs:\n  - \"p/php\"\nsecurity_excludes:\n  - \"vendor\"\n  - \"*.min.js\"\n",
        encoding="utf-8",
    )
    (project / "x.min.js").write_text("", encoding="utf-8")
    return project


def _env(tmp_path: Path, severity: str | None, *, leak: bool = False, tools: tuple[str, ...] = ("semgrep", "gitleaks")) -> dict[str, str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name, body in (("semgrep", FAKE_SEMGREP), ("gitleaks", FAKE_GITLEAKS)):
        target = bin_dir / name
        if name in tools:
            target.write_text(body, encoding="utf-8")
            target.chmod(0o755)
        elif target.exists():
            target.unlink()
    results = [] if severity is None else [{
        "check_id": "rules.mas-demo", "path": "a.php", "start": {"line": 3},
        "extra": {"severity": severity, "message": "demo"},
    }]
    payload = tmp_path / "semgrep.json"
    payload.write_text(json.dumps({"results": results, "errors": []}), encoding="utf-8")
    env = dict(os.environ)
    env.update({
        "PATH": f"{bin_dir}{os.pathsep}/usr/bin{os.pathsep}/bin",
        "FAKE_SEMGREP_JSON": str(payload),
        "FAKE_LOG": str(tmp_path / "calls.log"),
        "FAKE_LEAK": "1" if leak else "0",
        "FAKE_SEMGREP_RC": "",
    })
    if PWSH:
        env["PATH"] += os.pathsep + str(Path(PWSH).parent)
    if sys.platform == "win32":
        # Git Bash has no python in /usr/bin; the script needs `python` to read the semgrep JSON.
        env["PATH"] += os.pathsep + str(Path(sys.executable).parent)
    return env


def _run(flavor: str, project: Path, env: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
    if flavor == "sh":
        command = ["bash", str(BASH), "--root", str(project), *args]
    else:
        mapped = []
        for arg in args:
            mapped.append({"--base": "-Base", "--report-only": "-ReportOnly", "--skip": "-Skip", "--offline": "-Offline",
                           "--changed": "-Changed", "--write-baseline": "-WriteBaseline"}.get(arg, arg))
        command = [PWSH or "pwsh", "-NoProfile", "-File", str(PS1), "-Root", str(project), *mapped]
    return subprocess.run(command, capture_output=True, text=True, env=env, check=False)


# The fake tools are POSIX shell scripts: Windows PowerShell cannot run an extensionless script
# ("%1 is not a valid Win32 application", "Cannot run a document in the middle of a pipeline").
# The same scenarios run for the PowerShell script on Linux and macOS.
_WIN_NO_POSIX_TOOLS = pytest.mark.skipif(
    sys.platform == "win32", reason="fake tools are POSIX shell scripts that PowerShell cannot run on Windows"
)
FLAVORS = [
    pytest.param("sh", marks=requires_bash),
    pytest.param("ps", marks=[pytest.mark.skipif(PWSH is None, reason="pwsh no está"), _WIN_NO_POSIX_TOOLS]),
]


@pytest.mark.parametrize("flavor", FLAVORS)
def test_d29_05_gate_blocks_error_and_passes_warning(tmp_path: Path, flavor: str) -> None:
    project = _project(tmp_path)
    blocked = _run(flavor, project, _env(tmp_path, "ERROR"))
    assert blocked.returncode == 1, blocked.stderr
    assert "BLOQUEA a.php:3 mas-demo" in blocked.stderr
    assert "semgrep 1 bloqueante(s)" in blocked.stderr
    warned = _run(flavor, project, _env(tmp_path, "WARNING"))
    assert warned.returncode == 0, warned.stderr
    assert "AVISO a.php:3 mas-demo" in warned.stderr
    calls = (tmp_path / "calls.log").read_text(encoding="utf-8")
    assert "p/php" in calls and "*.min.js" in calls and "gitleaks dir" in calls
    report = _run(flavor, project, _env(tmp_path, "ERROR"), "--report-only")
    assert report.returncode == 0, report.stderr


@pytest.mark.parametrize("flavor", FLAVORS)
def test_d29_06_legacy_full_scan_reports_but_diff_blocks(tmp_path: Path, flavor: str) -> None:
    project = _project(tmp_path, mode="report")
    full = _run(flavor, project, _env(tmp_path, "ERROR"))
    assert full.returncode == 0, full.stderr
    assert "(full, report)" in full.stderr
    diff = _run(flavor, project, _env(tmp_path, "ERROR"), "--base", "abc123")
    assert diff.returncode == 1, diff.stderr
    calls = (tmp_path / "calls.log").read_text(encoding="utf-8")
    assert "--baseline-commit" in calls and "abc123" in calls
    assert "--log-opts=abc123..HEAD" in calls and "gitleaks git" in calls


@pytest.mark.parametrize("flavor", FLAVORS)
def test_d29_07_secret_or_missing_tool_fails(tmp_path: Path, flavor: str) -> None:
    project = _project(tmp_path)
    leak = _run(flavor, project, _env(tmp_path, None, leak=True))
    assert leak.returncode == 1, leak.stderr
    assert "SECRETO a.php:3 github-pat" in leak.stderr
    missing = _run(flavor, project, _env(tmp_path, None, tools=("gitleaks",)))
    assert missing.returncode == 1
    assert "semgrep no" in missing.stderr
    missing_report = _run(flavor, project, _env(tmp_path, None, tools=("semgrep",)), "--report-only")
    assert missing_report.returncode == 1, "a missing tool fails even in report mode"
    env = _env(tmp_path, None)
    env["FAKE_SEMGREP_RC"] = "2"
    crashed = _run(flavor, project, env)
    assert crashed.returncode == 1
    skipped = _run(flavor, project, _env(tmp_path, None, tools=("semgrep",)), "--skip", "gitleaks")
    assert skipped.returncode == 0, skipped.stderr


@pytest.mark.parametrize("flavor", FLAVORS)
def test_d29_08_offline_skips_registry_packs(tmp_path: Path, flavor: str) -> None:
    project = _project(tmp_path)
    result = _run(flavor, project, _env(tmp_path, None), "--offline")
    assert result.returncode == 0, result.stderr
    calls = (tmp_path / "calls.log").read_text(encoding="utf-8")
    assert "p/php" not in calls
    assert ".specify/semgrep/mas-hygiene.yml" in calls


def test_d29_09_semgrep_finds_injected_violations_per_stack(tmp_path: Path) -> None:
    """Real Semgrep, offline (kit rules only): one injected violation per stack family."""
    semgrep = shutil.which("semgrep")
    if semgrep is None:
        pytest.skip("semgrep no está en este runner")
    cases = {
        "mas-security-moodle.yml": ("local/x/export.php", "<?php\nrequire_once(__DIR__ . '/../../config.php');\n$id = $_GET['id'];\n", "mas-moodle-entry-without-require-login"),
        "mas-security-laravel.yml": ("bootstrap/app.php", "<?php\nreturn Application::configure(basePath: dirname(__DIR__))\n    ->withRouting(web: __DIR__.'/../routes/web.php')\n    ->withMiddleware(function (Middleware $middleware) {\n        $middleware->web(append: [HandleInertiaRequests::class]);\n    })->create();\n", "mas-laravel-route-without-auth"),
        "mas-security-cake.yml": ("app/Controller/XController.php", "<?php\nclass XController extends AppController {\n  public function beforeFilter() { $this->Auth->allow('reset'); }\n}\n", "mas-cake-auth-allow"),
        "mas-security-nest.yml": ("apps/api/src/x.ts", "export function f(res: any) { res.cookie('sid', 't'); }\n", "mas-nest-cookie-without-flags"),
    }
    for rule_file, (rel, body, rule_id) in cases.items():
        root = tmp_path / rule_file
        (root / rel).parent.mkdir(parents=True)
        (root / rel).write_text(body, encoding="utf-8")
        result = subprocess.run(
            [semgrep, "scan", "--metrics=off", "--disable-version-check", "--quiet", "--json",
             "--config", str(CORE / "semgrep" / rule_file), "."],
            cwd=root, capture_output=True, text=True, check=False,
        )
        found = {item["check_id"].rsplit(".", 1)[-1] for item in json.loads(result.stdout)["results"]}
        assert rule_id in found, (rule_file, found, result.stderr)


def test_d29_10_laravel_global_auth_and_public_route_reasons(tmp_path: Path) -> None:
    """Global `auth` on the web group passes; a public route needs `// public: <reason>`."""
    semgrep = shutil.which("semgrep")
    if semgrep is None:
        pytest.skip("semgrep no está en este runner")
    (tmp_path / "bootstrap").mkdir()
    (tmp_path / "routes").mkdir()
    (tmp_path / "bootstrap" / "app.php").write_text(
        "<?php\nreturn Application::configure(basePath: dirname(__DIR__))\n"
        "    ->withRouting(web: __DIR__.'/../routes/web.php', health: '/up')\n"
        "    ->withMiddleware(function (Middleware $middleware) {\n"
        "        $middleware->web(append: [\n            HandleInertiaRequests::class,\n            'auth',\n        ]);\n"
        "    })->create();\n",
        encoding="utf-8",
    )
    (tmp_path / "routes" / "web.php").write_text(
        "<?php\n"
        "Route::get('/', fn () => 1)->withoutMiddleware('auth'); // public: landing page\n"
        "Route::get('/open', fn () => 1)->withoutMiddleware('auth');\n"
        "Route::middleware('guest')->withoutMiddleware(['auth'])->group(function () { // public: login\n});\n"
        "Route::get('dashboard', fn () => 1);\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [semgrep, "scan", "--metrics=off", "--disable-version-check", "--quiet", "--json",
         "--config", str(CORE / "semgrep" / "mas-security-laravel.yml"), "."],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    found = sorted(
        (item["check_id"].rsplit(".", 1)[-1], item["start"]["line"])
        for item in json.loads(result.stdout)["results"]
    )
    assert found == [
        ("mas-laravel-public-route-review", 2),
        ("mas-laravel-public-route-review", 3),
        ("mas-laravel-public-route-review", 4),
        ("mas-laravel-public-route-without-reason", 3),
    ], found


def test_d29_11_cake_error_views_are_not_echo_findings(tmp_path: Path) -> None:
    """ExceptionRenderer already escapes `$message` in View/Errors; other views still need h()."""
    semgrep = shutil.which("semgrep")
    if semgrep is None:
        pytest.skip("semgrep no está en este runner")
    for rel in ("app/View/Errors/error400.ctp", "app/View/Pages/report.ctp"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("<p><?php echo $message; ?></p>\n", encoding="utf-8")
    result = subprocess.run(
        [semgrep, "scan", "--metrics=off", "--disable-version-check", "--quiet", "--json",
         "--config", str(CORE / "semgrep" / "mas-security-cake.yml"), "."],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    found = sorted(
        (item["check_id"].rsplit(".", 1)[-1], item["path"])
        for item in json.loads(result.stdout)["results"]
    )
    assert found == [("mas-cake-view-echo-without-h", "app/View/Pages/report.ctp")], found


def test_d29_12_nest_reference_has_no_blocking_security_findings() -> None:
    """The skeleton's cookies carry `secure` (SessionCookies), so the cookie rule stays quiet."""
    semgrep = shutil.which("semgrep")
    if semgrep is None:
        pytest.skip("semgrep no está en este runner")
    api = REPO / "presets" / "mas-stack-nestjs-react" / "reference" / "apps" / "api" / "src"
    result = subprocess.run(
        [semgrep, "scan", "--metrics=off", "--disable-version-check", "--quiet", "--json",
         "--config", str(CORE / "semgrep" / "mas-security-nest.yml"), str(api)],
        capture_output=True, text=True, check=False,
    )
    results = json.loads(result.stdout)["results"]
    assert [r for r in results if r["extra"]["severity"] != "WARNING"] == [], result.stdout
    # The only WARNINGs are the skeleton's deliberate @Public() handlers (login, health...).
    assert {r["check_id"].rsplit(".", 1)[-1] for r in results} <= {"mas-nest-public-endpoint"}


@requires_bash
def test_d29_13_cake_env_generates_salt_and_seed_when_unset(tmp_path: Path) -> None:
    """CI gets per-run Security.salt / cipherSeed from cake-env.sh, never a literal."""
    project = tmp_path / "cake"
    (project / "app" / "Console").mkdir(parents=True)
    (project / "app" / "Console" / "cake").write_text("#!/bin/sh\n", encoding="utf-8")
    github_env = tmp_path / "github_env"
    script = CORE / "testing" / "cakephp2" / "project" / ".github" / "scripts" / "cake-env.sh"
    env = {k: v for k, v in os.environ.items() if not k.startswith("CAKE_")}
    env.update({"GITHUB_WORKSPACE": str(project), "GITHUB_ENV": str(github_env), "GITHUB_ACTIONS": "true"})
    result = subprocess.run(["bash", str(script)], capture_output=True, text=True, check=False, env=env)
    assert result.returncode == 0, result.stderr
    values = dict(line.split("=", 1) for line in github_env.read_text(encoding="utf-8").splitlines())
    assert re.fullmatch(r"[0-9a-f]{64}", values["CAKE_SECURITY_SALT"])
    assert re.fullmatch(r"[0-9]{20,29}", values["CAKE_CIPHER_SEED"])
    assert f"::add-mask::{values['CAKE_SECURITY_SALT']}" in result.stdout
    env["CAKE_SECURITY_SALT"] = "s" * 40
    github_env.unlink()
    subprocess.run(["bash", str(script)], capture_output=True, text=True, check=True, env=env)
    assert "CAKE_SECURITY_SALT=" + "s" * 40 in github_env.read_text(encoding="utf-8")


KIT_WORKFLOWS = sorted(
    [*(CORE / "templates" / "ci").glob("*.yml")]
    + [*(CORE / "testing").glob("*/project/.github/workflows/*.yml")]
    + [*(REPO / "presets" / "mas-stack-nestjs-react" / "reference" / ".github" / "workflows").glob("*.yml")]
)
USES = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"\s#]+)['\"]?\s*(#.*)?$")


def test_d29_14_every_kit_workflow_pins_actions_to_a_commit_sha() -> None:
    """Every `uses:` the kit ships (core CI, testing kits, nest reference) is a full SHA with its version."""
    assert len(KIT_WORKFLOWS) >= 14
    bad = []
    for workflow in KIT_WORKFLOWS:
        for number, line in enumerate(workflow.read_text(encoding="utf-8").splitlines(), 1):
            match = USES.match(line)
            if not match or match.group(1).startswith("./"):
                continue
            ref = match.group(1).rsplit("@", 1)
            comment = match.group(2) or ""
            if len(ref) != 2 or not re.fullmatch(r"[0-9a-f]{40}", ref[1]) or not re.search(r"#\s*v?\d", comment):
                bad.append(f"{workflow.relative_to(REPO)}:{number}: {line.strip()}")
    assert bad == []


def test_d29_15_full_scan_mode_per_stack_and_manual_dispatch_runs_it() -> None:
    """Full scan blocks on main for Moodle 5, Laravel and NestJS; legacy stacks only report."""
    for stack in STACKS:
        expected = "report" if stack in ("cakephp2-mysql", "moodle3") else "block"
        assert get_mas_stack(stack).security_full_mode == expected, stack
    core = yaml.safe_load((CORE / "templates" / "ci" / "security.yml").read_text(encoding="utf-8"))
    nest_text = (REPO / "presets" / "mas-stack-nestjs-react" / "reference" / ".github" / "workflows" / "security.yml").read_text(encoding="utf-8")
    nest = yaml.safe_load(nest_text)
    leaks = yaml.safe_load((REPO / "presets" / "mas-stack-nestjs-react" / "reference" / ".github" / "workflows" / "gitleaks.yml").read_text(encoding="utf-8"))
    for workflow in (core, nest):
        triggers = workflow[True] if True in workflow else workflow["on"]
        assert "push" not in triggers and "pull_request" in triggers
        assert triggers["pull_request"]["branches"] == ["testing", "master", "main"]
        assert "workflow_dispatch" in triggers
    # nestjs-react: gitleaks runs on pull requests inside lint-gates.yml; gitleaks.yml is manual only.
    leak_triggers = leaks[True] if True in leaks else leaks["on"]
    assert set(leak_triggers) == {"workflow_dispatch"}
    lint = yaml.safe_load((REPO / "presets" / "mas-stack-nestjs-react" / "reference" / ".github" / "workflows" / "lint-gates.yml").read_text(encoding="utf-8"))
    assert "pull_request" in (lint[True] if True in lint else lint["on"])
    assert any(step.get("id") == "gitleaks" for step in lint["jobs"]["lint-gates"]["steps"])
    assert "push" not in nest[True]
    run = next(step["run"] for step in nest["jobs"]["audit-and-semgrep"]["steps"] if step.get("name", "").startswith("Semgrep"))
    # The full scan is outside the pull_request branch, so a manual dispatch runs it.
    lines = [line.strip() for line in run.rstrip().splitlines()]
    # The scan may run wrapped by ci-summary.sh (`... gate <file> <label> <hint> -- bash check-security.sh ...`).
    assert lines[-3] == "else" and lines[-1] == "fi"
    assert lines[-2].endswith('bash "${MAS_SCRIPTS}/check-security.sh" --skip gitleaks')
    assert 'if [ "${GITHUB_EVENT_NAME}" = "pull_request" ]' in run
    # On a PR the full scan only blocks on files the PR touches (K5).
    assert '--skip gitleaks --changed "${RUNNER_TEMP}/changed.txt"' in run
    core_run = next(step["run"] for step in core["jobs"]["security"]["steps"] if step.get("name", "").startswith("Full security scan"))
    assert '--changed "${RUNNER_TEMP}/changed.txt"' in core_run and 'bash "${MAS_SCRIPTS}/check-security.sh"\n' in core_run


@pytest.mark.parametrize("flavor", FLAVORS)
def test_d29_16_full_scan_never_blocks_on_inherited_code(tmp_path: Path, flavor: str) -> None:
    """K5: baseline pairs and files outside the PR are HEREDADO in full mode; the diff scan still blocks."""
    project = _project(tmp_path)
    env = _env(tmp_path, "ERROR")
    changed = tmp_path / "changed.txt"
    changed.write_text("b.php\n", encoding="utf-8")
    outside = _run(flavor, project, env, "--changed", str(changed))
    assert outside.returncode == 0, outside.stderr
    assert "HEREDADO a.php:3 mas-demo (archivo fuera del PR)" in outside.stderr
    assert "1 heredado(s)" in outside.stderr
    changed.write_text("b.php\na.php\n", encoding="utf-8")
    touched = _run(flavor, project, env, "--changed", str(changed))
    assert touched.returncode == 1 and "BLOQUEA a.php:3 mas-demo" in touched.stderr
    written = _run(flavor, project, env, "--write-baseline")
    assert written.returncode == 0, written.stderr
    baseline = project / ".specify" / "security-baseline.txt"
    assert "a.php\tmas-demo" in baseline.read_text(encoding="utf-8").splitlines()
    full = _run(flavor, project, env)
    assert full.returncode == 0, full.stderr
    assert "HEREDADO a.php:3 mas-demo (security-baseline)" in full.stderr
    diff = _run(flavor, project, env, "--base", "abc123")
    assert diff.returncode == 1, "the diff scan ignores the baseline"
    bad = _run(flavor, project, env, "--base", "abc123", "--write-baseline")
    assert bad.returncode == 2


def _semgrep_rules(rule_file: str, root: Path) -> list[tuple[str, int, str]]:
    semgrep = shutil.which("semgrep")
    if semgrep is None:
        pytest.skip("semgrep no está en este runner")
    result = subprocess.run(
        [semgrep, "scan", "--metrics=off", "--disable-version-check", "--quiet", "--json",
         "--config", str(CORE / "semgrep" / rule_file), "."],
        cwd=root, capture_output=True, text=True, check=False,
    )
    data = json.loads(result.stdout)
    assert data["errors"] == [], data["errors"]
    return [(item["path"], item["start"]["line"], item["check_id"].rsplit(".", 1)[-1]) for item in data["results"]]


def test_d29_17_cake_rules_catch_csrf_turned_off(tmp_path: Path) -> None:
    """K2: csrfCheck/validatePost false, unloading Security and unlockedActions are ERRORs."""
    fixtures = REPO / "tests" / "fixtures" / "semgrep"
    controller = tmp_path / "app" / "Controller"
    controller.mkdir(parents=True)
    shutil.copy(fixtures / "cake_csrf_off.php", controller / "BenchDeleteController.php")
    shutil.copy(fixtures / "cake_csrf_ok.php", controller / "BookingsController.php")
    found = {(line, rule) for path, line, rule in _semgrep_rules("mas-security-cake.yml", tmp_path)
             if path.endswith("BenchDeleteController.php")}
    expected = set()
    for number, line in enumerate((fixtures / "cake_csrf_off.php").read_text(encoding="utf-8").splitlines(), 1):
        match = re.search(r"expect: (\S+)", line)
        if match and number > 3:
            expected.add((number, match.group(1)))
    assert expected and expected <= found, (expected, found)
    clean = [hit for hit in _semgrep_rules("mas-security-cake.yml", tmp_path) if hit[0].endswith("BookingsController.php")]
    assert clean == []


def test_d29_18_moodle_rules_exclude_classes_when_the_plugin_is_the_repo_root(tmp_path: Path) -> None:
    """K4: classes/ and db/ at the repository root are not entry points."""
    (tmp_path / "classes" / "local").mkdir(parents=True)
    (tmp_path / "db").mkdir()
    body = "<?php\nnamespace local_x\\local;\nclass ticket_manager {\n  public function save($data) { global $DB; $DB->insert_record('x', $data); }\n}\n"
    (tmp_path / "classes" / "local" / "ticket_manager.php").write_text(body, encoding="utf-8")
    (tmp_path / "db" / "access.php").write_text("<?php\n$capabilities = [];\n", encoding="utf-8")
    (tmp_path / "export.php").write_text("<?php\nrequire_once(__DIR__ . '/../../config.php');\n$id = $_GET['id'];\n", encoding="utf-8")
    hits = _semgrep_rules("mas-security-moodle.yml", tmp_path)
    paths = {path for path, _line, _rule in hits}
    assert not any(path.startswith(("classes/", "db/")) for path in paths), hits
    assert "export.php" in paths, "an entry script at the root is still checked"


def test_d29_19_nest_public_endpoint_is_listed_as_a_warning(tmp_path: Path) -> None:
    """K1: a new @Public() handler shows up as a WARNING (informs, never blocks)."""
    (tmp_path / "apps" / "api" / "src").mkdir(parents=True)
    (tmp_path / "apps" / "api" / "src" / "users.controller.ts").write_text(
        'import { Controller, Get } from "@nestjs/common";\n'
        '@Controller("users")\nexport class UsersController {\n'
        '  @Public()\n  @Get()\n  list() { return []; }\n'
        '  @Authenticated()\n  @Get("me")\n  me() { return 1; }\n}\n',
        encoding="utf-8",
    )
    hits = _semgrep_rules("mas-security-nest.yml", tmp_path)
    assert [(line, rule) for _path, line, rule in hits] == [(4, "mas-nest-public-endpoint")]
    rules = yaml.safe_load((CORE / "semgrep" / "mas-security-nest.yml").read_text(encoding="utf-8"))["rules"]
    assert next(rule for rule in rules if rule["id"] == "mas-nest-public-endpoint")["severity"] == "WARNING"

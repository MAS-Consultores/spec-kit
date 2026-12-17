"""Per-stack testing kits installed by ``specify init --stack`` (presets/mas-core/testing)."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from specify_cli import app
from specify_cli.mas import get_mas_stack, valid_stack_ids
from tests.conftest import requires_bash
from specify_cli.mas_testing import (
    GITHUB_RUNNER,
    GITIGNORE_HEADER,
    NODE_VERSION,
    TESTING_KITS,
    ensure_gitignore,
    gitignore_entries,
    install_testing_kit,
    render_kit,
    render_text,
    render_to_directory,
    testing_kit_for,
)

REPO = Path(__file__).resolve().parent.parent
KIT_ROOT = REPO / "presets" / "mas-core" / "testing"
CHECKER = KIT_ROOT / "tools" / "check_testing_config.py"
REPORT_PY = KIT_ROOT / "shared" / "project" / ".github" / "scripts" / "report.py"
KIT_STACKS = sorted(TESTING_KITS)
_MAS_INIT_OPTS = ["--ignore-agent-tools", "--script", "sh", "--skip-external-skills", "--non-interactive"]
_TOKEN = re.compile(r"@@[A-Z][A-Z0-9_]*@@")


def _init(project: Path, stack: str, integration: str = "codex") -> None:
    result = CliRunner().invoke(
        app,
        ["init", str(project), "--integration", integration, "--stack", stack, *_MAS_INIT_OPTS],
        catch_exceptions=False,
    )
    assert result.exit_code == 0, result.output


def _run_checker(root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECKER), "--root", str(root), "--json", *extra],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _findings(proc: subprocess.CompletedProcess[str], level: str) -> list[dict]:
    return [f for f in json.loads(proc.stdout)["findings"] if f["level"] == level]


# --- mapping ---------------------------------------------------------------


def test_every_stack_has_a_kit_except_nestjs():
    assert set(KIT_STACKS) == set(valid_stack_ids()) - {"nestjs-react"}
    assert testing_kit_for("nestjs-react") is None
    for stack_id in KIT_STACKS:
        assert (KIT_ROOT / TESTING_KITS[stack_id].kit / "project").is_dir()


def test_node_version_is_26_13_1_and_runner_is_ubuntu_latest():
    assert NODE_VERSION == "26.13.1"
    assert GITHUB_RUNNER == "ubuntu-latest"


# --- rendering -------------------------------------------------------------


def test_render_text_replaces_tokens_and_drops_empty_marker_lines():
    text = "a: @@X@@\n          @@EMPTY@@\nb: 1\r\n"
    assert render_text(text, {"X": "1", "EMPTY": ""}) == "a: 1\nb: 1\n"


def test_render_text_rejects_unknown_tokens():
    with pytest.raises(RuntimeError, match="@@MISSING@@"):
        render_text("x: @@MISSING@@", {})


@pytest.mark.parametrize("stack_id", KIT_STACKS)
def test_rendered_kit_follows_mas_rules(stack_id):
    rendered = render_kit(get_mas_stack(stack_id), testing_kit_for(stack_id))
    project = {rel: data.decode("utf-8") for rel, data in rendered.project.items()}

    for rel, text in project.items():
        assert not _TOKEN.search(text), f"marker left in {rel}"
        assert "\r\n" not in text, f"CRLF in {rel}"

    workflow = yaml.safe_load(project[".github/workflows/tests.yml"])
    assert workflow["env"]["NODE_VERSION"] == NODE_VERSION
    assert workflow["permissions"] == {"contents": "read"}
    for name, job in workflow["jobs"].items():
        assert job["runs-on"] == "ubuntu-latest", name
        for step in job.get("steps", []):
            uses = step.get("uses", "")
            if uses.startswith("actions/setup-node"):
                assert step["with"]["node-version"] == "${{ env.NODE_VERSION }}"
            if uses.startswith("actions/upload-artifact"):
                path = str(step["with"]["path"])
                assert "test-results/**" not in path and ".png" not in path and ".webm" not in path

    # Windows no guarda el bit +x en git: los scripts se llaman siempre con bash.
    raw = project[".github/workflows/tests.yml"]
    assert not re.search(r"(?<![\w/.-])(?<!bash )(?<!-f )\.github/scripts/[\w-]+\.sh", raw)

    config = project["e2e/playwright.config.ts"]
    for key in ("screenshot", "video", "trace"):
        assert re.search(rf"\b{key}: 'off'", config)
    assert "on-first-retry" not in config and "only-on-failure" not in config
    assert project["e2e/.nvmrc"].strip() == NODE_VERSION
    package = json.loads(project["e2e/package.json"])
    assert package["engines"]["node"] == ">=26"
    assert package["devDependencies"]["@playwright/test"].startswith("^1.65")
    for rel, text in project.items():
        if rel.endswith(".spec.ts"):
            assert ".screenshot(" not in text and "toHaveScreenshot(" not in text, rel


def test_cakephp2_runs_mysql_57_on_ubuntu_latest_with_ulimit():
    rendered = render_kit(get_mas_stack("cakephp2-mysql"), testing_kit_for("cakephp2-mysql"))
    workflow = rendered.project[".github/workflows/tests.yml"].decode()
    assert 'image: "mysql:5.7"' in workflow
    assert "--ulimit nofile=65536:65536" in workflow
    assert "ubuntu-22.04" not in workflow


def test_laravel_e2e_job_uses_persistent_sessions():
    rendered = render_kit(get_mas_stack("laravel-inertia-react"), testing_kit_for("laravel-inertia-react"))
    workflow = yaml.safe_load(rendered.project[".github/workflows/tests.yml"])
    assert workflow["env"]["SESSION_DRIVER"] == "array"
    e2e = workflow["jobs"]["e2e"]
    assert e2e["env"]["SESSION_DRIVER"] == "file"
    assert e2e["env"]["CACHE_STORE"] == "file"
    assert "mysql:8.0" not in json.dumps(workflow)


@pytest.mark.parametrize(
    ("stack_id", "branch", "php"),
    [("moodle5-portal", "MOODLE_503_STABLE", "8.3"), ("moodle5-plugin", "MOODLE_503_STABLE", "8.3"), ("moodle3", "MOODLE_311_STABLE", "7.4")],
)
def test_moodle_kits_render_branch_and_php(stack_id, branch, php):
    rendered = render_kit(get_mas_stack(stack_id), testing_kit_for(stack_id))
    workflow = yaml.safe_load(rendered.project[".github/workflows/tests.yml"])
    assert workflow["env"]["MOODLE_BRANCH"] == branch
    assert workflow["env"]["PHP_VERSION"] == php


def test_moodle_setup_node_cache_only_with_lockfile():
    rendered = render_kit(get_mas_stack("moodle5-portal"), testing_kit_for("moodle5-portal"))
    workflow = rendered.project[".github/workflows/tests.yml"].decode()
    for match in re.finditer(r"cache: (.+)", workflow):
        value = match.group(1)
        if "npm" in value:
            assert "hashFiles('e2e/package-lock.json')" in value


# --- init ------------------------------------------------------------------


@pytest.mark.parametrize("stack_id", KIT_STACKS)
def test_init_installs_kit_and_checker_passes(tmp_path, stack_id):
    project = tmp_path / "p"
    _init(project, stack_id)

    manifest = json.loads((project / ".specify/testing/kit.json").read_text(encoding="utf-8"))
    assert manifest["stack"] == stack_id
    assert manifest["node_version"] == NODE_VERSION
    assert manifest["playwright"]["screenshot"] == manifest["playwright"]["video"] == manifest["playwright"]["trace"] == "off"
    assert manifest["skipped_existing"] == []
    for rel in manifest["project_files"]:
        assert (project / rel).is_file(), rel
        assert (project / ".specify/testing/project" / rel).is_file(), rel
    assert (project / ".specify/testing/check_testing_config.py").is_file()
    assert (project / ".specify/presets/mas-core/skills/mas-testing-config/SKILL.md").is_file()
    # El kit fuente no se duplica dentro del preset instalado.
    assert not (project / ".specify/presets/mas-core/testing").exists()
    if sys.platform != "win32":
        assert (project / ".github/scripts/create-db.sh").stat().st_mode & 0o111

    proc = _run_checker(project)
    assert proc.returncode == 0, proc.stdout
    assert _findings(proc, "ERROR") == []


def test_init_with_integration_none_keeps_project_root_clean(tmp_path):
    project = tmp_path / "p"
    _init(project, "laravel-inertia-react", integration="none")

    manifest = json.loads((project / ".specify/testing/kit.json").read_text(encoding="utf-8"))
    assert manifest["written"] == []
    assert not (project / ".github/workflows/tests.yml").exists()
    assert not (project / "e2e").exists()
    assert (project / ".specify/testing/project/.github/workflows/tests.yml").is_file()


def test_nestjs_gets_checker_only(tmp_path):
    project = tmp_path / "p"
    _init(project, "nestjs-react")

    manifest = json.loads((project / ".specify/testing/kit.json").read_text(encoding="utf-8"))
    assert manifest["kit"] is None
    assert (project / ".specify/testing/check_testing_config.py").is_file()
    assert not (project / ".specify/testing/project").exists()


def test_install_never_overwrites_existing_project_files(tmp_path):
    project = tmp_path / "p"
    workflow = project / ".github/workflows/tests.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("name: mine\n", encoding="utf-8")
    (project / ".specify").mkdir()
    (project / ".specify/init-options.json").write_text('{"integration": "codex"}', encoding="utf-8")

    result = install_testing_kit(project, get_mas_stack("moodle5-portal"))

    assert workflow.read_text(encoding="utf-8") == "name: mine\n"
    assert ".github/workflows/tests.yml" in result["skipped"]
    assert ".github/workflows/tests.yml" not in result["written"]
    assert (project / "e2e/playwright.config.ts").is_file()


def test_render_cli_writes_kit_without_overwriting(tmp_path):
    (tmp_path / "e2e").mkdir()
    (tmp_path / "e2e/.nvmrc").write_text("custom\n", encoding="utf-8")
    written = render_to_directory("cakephp2-mysql", tmp_path)
    assert "e2e/.nvmrc" not in written
    assert (tmp_path / "e2e/.nvmrc").read_text(encoding="utf-8") == "custom\n"
    assert (tmp_path / ".github/workflows/tests.yml").is_file()
    with pytest.raises(ValueError):
        render_to_directory("nestjs-react", tmp_path / "x")


# --- checker ---------------------------------------------------------------


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_checker_flags_old_kit_settings(tmp_path):
    _write(tmp_path, ".nvmrc", "22\n")
    _write(tmp_path, ".github/workflows/tests.yml", "jobs:\n  a:\n    runs-on: ubuntu-22.04\n    steps:\n      - uses: actions/setup-node@v6\n        with:\n          node-version: 20\n")
    _write(tmp_path, "e2e/package.json", '{"engines": {"node": ">=18 <21"}}')
    _write(
        tmp_path,
        "e2e/playwright.config.ts",
        "export default { use: { screenshot: 'only-on-failure', trace: 'on-first-retry' } };\n",
    )
    _write(tmp_path, "e2e/tests/a.spec.ts", "await page.screenshot({ path: 'x.png' });\n")

    proc = _run_checker(tmp_path)
    errors = " | ".join(f["message"] for f in _findings(proc, "ERROR"))

    assert proc.returncode == 1
    assert "ubuntu-22.04" in errors
    assert "'22'" in errors
    assert "node-version '20'" in errors
    assert "no acepta Node 26" in errors
    assert "falta video" in errors
    assert "screenshot = ['only-on-failure']" in errors
    assert "trace = ['on-first-retry']" in errors
    assert "screenshot en un spec" in errors


def test_checker_accepts_compliant_project_and_allowed_visual_dir(tmp_path):
    _write(tmp_path, ".nvmrc", "26.13.1\n")
    _write(tmp_path, "package.json", '{"engines": {"node": ">=26"}}')
    _write(tmp_path, "apps/web/package.json", "{}")
    _write(tmp_path, ".github/workflows/ci.yml", "jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: npx playwright test\n")
    _write(tmp_path, "apps/web/playwright.config.ts", "use: { screenshot: 'off', video: 'off', trace: 'off' }\n")
    _write(tmp_path, "apps/web/e2e/visual/home.spec.ts", "await expect(page).toHaveScreenshot();\n")

    assert _run_checker(tmp_path).returncode == 1
    proc = _run_checker(tmp_path, "--allow-visual-dir", "apps/web/e2e/visual")
    assert proc.returncode == 0, proc.stdout
    assert _findings(proc, "WARN") == []


def test_checker_passes_on_nestjs_reference_skeleton():
    proc = _run_checker(REPO / "presets/mas-stack-nestjs-react/reference", "--allow-visual-dir", "apps/web/e2e/visual")
    assert proc.returncode == 0, proc.stdout


def test_checker_flags_leftover_markers(tmp_path):
    _write(tmp_path, ".github/workflows/tests.yml", "env:\n  NODE_VERSION: \"@@NODE_VERSION@@\"\njobs: {}\n")
    errors = _findings(_run_checker(tmp_path), "ERROR")
    assert any("@@NODE_VERSION@@" in f["message"] for f in errors)


# --- report.py ---------------------------------------------------------------


def _load_report():
    spec = importlib.util.spec_from_file_location("mas_report", REPORT_PY)
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True  # no dejar __pycache__ dentro del kit
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def test_report_parses_phpunit_text_variants():
    report = _load_report()
    ok = report.parse_phpunit_text("OK (12 tests, 30 assertions)\nTime: 00:01.234, Memory: 10 MB\n")
    assert (ok["tests"], ok["failures"], ok["errors"]) == (12, 0, 0)
    failed = report.parse_phpunit_text("FAILURES!\nTests: 5, Assertions: 9, Errors: 1, Failures: 2.\n")
    assert (failed["tests"], failed["failures"], failed["errors"]) == (5, 2, 1)


_PLAYWRIGHT_JUNIT = """<testsuites tests="5" failures="0" skipped="3" errors="0">
<testsuite name="x.spec.ts" tests="5" failures="0" skipped="3" errors="0">
<testcase name="estable" classname="x.spec.ts" time="0.007"></testcase>
<testcase name="inestable" classname="x.spec.ts" time="0.004">
<flakyFailure message="expect(received).toBe(expected)" type="expect.toBe" time="0.003"><stackTrace>Error</stackTrace></flakyFailure>
</testcase>
<testcase name="salto con motivo" classname="x.spec.ts">
<properties><property name="skip" value="falta el servicio X"></property></properties><skipped></skipped>
</testcase>
<testcase name="salto sin motivo" classname="x.spec.ts">
<properties><property name="skip" value=""></property></properties><skipped></skipped>
</testcase>
<testcase name="pendiente fixme" classname="x.spec.ts">
<properties><property name="fixme" value=""></property></properties><skipped></skipped>
</testcase>
</testsuite>
</testsuites>
"""

# Formato real de PHPUnit 12 --log-junit: <skipped/> vacío, sin motivo.
_PHPUNIT_JUNIT = """<testsuites>
<testsuite name="SkipTest" tests="3" assertions="1" errors="0" failures="0" skipped="2" time="0.001">
<testcase name="testWithReason" class="SkipTest" classname="SkipTest" assertions="0" time="0.0004"><skipped/></testcase>
<testcase name="testNoReason" class="SkipTest" classname="SkipTest" assertions="0" time="0.0001"><skipped/></testcase>
<testcase name="testOk" class="SkipTest" classname="SkipTest" assertions="1" time="0.0001"/>
</testsuite>
</testsuites>
"""

_PHPUNIT_LOG = """PHPUnit 12.5.45 by Sebastian Bergmann and contributors.

SS.                                                                 3 / 3 (100%)

There were 2 skipped tests:

1) SkipTest::testWithReason
falta servicio X

2) SkipTest::testNoReason

OK, but there were issues!
Tests: 3, Assertions: 1, Skipped: 2.
"""


def _run_report(tmp_path: Path, junit: str, *, status: int = 0, ci: bool = True, log: str = "") -> tuple[subprocess.CompletedProcess, str]:
    report_xml = tmp_path / "junit.xml"
    report_xml.write_text(junit, encoding="utf-8")
    summary = tmp_path / "summary.md"
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_ACTIONS", "GITHUB_STEP_SUMMARY")}
    env["GITHUB_STEP_SUMMARY"] = str(summary)
    if ci:
        env["GITHUB_ACTIONS"] = "true"
    cmd = [sys.executable, str(REPORT_PY), "--stack", "moodle5-portal", "--layer", "e2e_playwright",
           "--status", str(status), "--junit", str(report_xml)]
    if log:
        log_path = tmp_path / "out.txt"
        log_path.write_text(log, encoding="utf-8")
        cmd += ["--log", str(log_path)]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=env, check=False)
    return result, summary.read_text(encoding="utf-8") if summary.is_file() else ""


def test_report_warns_flaky_and_skipped_without_reason_without_changing_exit(tmp_path):
    result, summary = _run_report(tmp_path, _PLAYWRIGHT_JUNIT)
    assert result.returncode == 0, result.stdout + result.stderr
    annotations = [line for line in result.stdout.splitlines() if line.startswith("::warning ")]
    assert len(annotations) == 2, result.stdout
    skipped = next(a for a in annotations if "saltados sin motivo" in a)
    assert "salto sin motivo" in skipped and "pendiente fixme" in skipped
    assert "salto con motivo" not in skipped
    flaky = next(a for a in annotations if "inestables" in a)
    assert "x.spec.ts::inestable" in flaky and "estable," not in flaky
    assert "### Avisos (no cambian el resultado)" in summary
    assert "**Resultado: PASÓ**" in summary
    assert "::warning" not in summary


def test_report_warnings_keep_failure_status_and_zero_tests_rule(tmp_path):
    failed, _ = _run_report(tmp_path, _PLAYWRIGHT_JUNIT, status=1)
    assert failed.returncode == 1
    assert "::warning " in failed.stdout
    empty, _ = _run_report(tmp_path, "<testsuites><testsuite name=\"e\" tests=\"0\"/></testsuites>")
    assert empty.returncode != 0
    assert "::warning " not in empty.stdout


def test_report_has_no_annotations_outside_github_actions(tmp_path):
    result, _ = _run_report(tmp_path, _PLAYWRIGHT_JUNIT, ci=False)
    assert result.returncode == 0
    assert "::warning" not in result.stdout
    assert "Tests inestables (flaky)" in result.stdout


def test_report_reads_phpunit_skip_reasons_from_log(tmp_path):
    report = _load_report()
    assert report.parse_skip_reasons(_PHPUNIT_LOG) == {
        "SkipTest::testWithReason": "falta servicio X",
        "SkipTest::testNoReason": "",
    }
    without_log, _ = _run_report(tmp_path, _PHPUNIT_JUNIT)
    assert without_log.returncode == 0
    assert "testWithReason" in without_log.stdout.split("### Avisos", 1)[1]
    assert "--display-skipped" in without_log.stdout
    with_log, _ = _run_report(tmp_path, _PHPUNIT_JUNIT, log=_PHPUNIT_LOG)
    assert with_log.returncode == 0
    warning = next(line for line in with_log.stdout.splitlines() if line.startswith("::warning "))
    assert "SkipTest::testNoReason" in warning
    assert "testWithReason" not in warning
    assert "--display-skipped" not in warning


def test_report_annotation_escapes_newlines_and_percent():
    report = _load_report()
    line = report.annotation("a: b, c", "100%\nlisto")
    assert line == "::warning title=a%3A b%2C c::100%25%0Alisto\n"


def test_playwright_junit_reporter_includes_retries():
    """Sin includeRetries el JUnit de Playwright no marca los flaky y report.py no los ve."""
    config = (KIT_ROOT / "shared/project/e2e/playwright.config.ts").read_text(encoding="utf-8")
    assert re.search(r"\['junit', \{[^}]*includeRetries: true", config)


def test_ci_templates_and_nestjs_workflows_use_ubuntu_latest():
    paths = [
        *(REPO / "presets/mas-core/templates/ci").glob("*.yml"),
        *(REPO / "presets/mas-stack-nestjs-react/reference/.github/workflows").glob("*.yml"),
    ]
    assert paths
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for value in re.findall(r"runs-on:\s*(\S+)", text):
            assert value == "ubuntu-latest", path


def test_repo_workflows_use_ubuntu_latest_without_version_pins():
    """Los workflows propios del Spec Kit (salvo los .lock.yml que genera gh-aw) no fijan una versión de Ubuntu."""
    paths = [p for p in (REPO / ".github/workflows").glob("*.yml") if not p.name.endswith(".lock.yml")]
    assert paths
    for path in paths:
        assert not re.search(r"ubuntu-\d{2}\.\d{2}", path.read_text(encoding="utf-8")), path.name


def test_kit_workflows_use_latest_verified_action_majors():
    expected = {
        "actions/checkout": "v7",
        "actions/setup-node": "v7",
        "actions/cache": "v6",
        "actions/upload-artifact": "v7",
        "shivammathur/setup-php": "v2",
        "browser-actions/setup-chrome": "v2",
        "nanasess/setup-chromedriver": "v3",
    }
    for workflow in KIT_ROOT.glob("*/project/.github/workflows/*.yml"):
        found = re.findall(r"uses:\s*([\w.-]+/[\w.-]+)@(\S+)(?:[ \t]+#[ \t]*(\S+))?", workflow.read_text(encoding="utf-8"))
        assert found, workflow
        for action, ref, comment in found:
            assert action in expected, f"{workflow}: {action} sin versión verificada"
            # Fijada al SHA completo del commit, con la versión en el comentario.
            assert re.fullmatch(r"[0-9a-f]{40}", ref), f"{workflow}: {action}@{ref} no es un SHA"
            major = expected[action].lstrip("v")
            assert re.fullmatch(rf"v?{major}(\.\d+)*", comment), f"{workflow}: {action} # {comment}"


def test_kit_action_majors_match_checker_minimums():
    checker = importlib.util.spec_from_file_location("mas_checker", CHECKER)
    module = importlib.util.module_from_spec(checker)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.modules["mas_checker"] = module  # dataclasses lo buscan en sys.modules
    try:
        checker.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
        sys.modules.pop("mas_checker", None)
    for workflow in KIT_ROOT.glob("*/project/.github/workflows/*.yml"):
        for action, ref in re.findall(r"uses:\s*([\w.-]+/[\w.-]+)@[0-9a-f]{40}[ \t]+#[ \t]*v?(\d+)", workflow.read_text(encoding="utf-8")):
            assert int(ref) == module.MIN_ACTION_MAJOR[action], f"{workflow}: {action} # v{ref}"


def test_checker_warns_on_old_action_majors(tmp_path):
    _write(
        tmp_path,
        ".github/workflows/ci.yml",
        "jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - uses: actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020 # v4.4.0\n"
        "      - uses: actions/cache@v6\n",
    )
    proc = _run_checker(tmp_path)
    warns = [f["message"] for f in _findings(proc, "WARN") if f["check"] == "actions"]
    assert any("actions/checkout@v4" in w for w in warns)
    assert any("actions/setup-node@49933ea" in w for w in warns)
    assert not any("actions/cache" in w for w in warns)


@pytest.mark.parametrize("stack_id", ["moodle5-portal", "moodle5-plugin", "moodle3"])
def test_moodle_plugin_layout_installs_outside_checkout(stack_id):
    rendered = render_kit(get_mas_stack(stack_id), testing_kit_for(stack_id))
    script = rendered.project[".github/scripts/plugin-ci-install.sh"].decode()
    workflow = rendered.project[".github/workflows/tests.yml"].decode()
    assert "plugin-ci-install.sh" in workflow
    assert "--plugin ." not in workflow
    assert "-- --log-junit" not in workflow
    assert "behat -- --format" not in workflow
    assert "moodle-plugin-ci phpunit" not in workflow
    assert "--format=junit" in workflow
    assert "RUNNER_TEMP" in script
    assert "env -u NODE_VERSION" in script
    assert '--db-port="$DB_PORT"' in script  # B4: respeta DB_PORT
    for excluded in (".git", ".github", "e2e", "moodle", "ci"):
        assert f"--exclude=./{excluded} " in script or f"--exclude=./{excluded}\n" in script


@pytest.mark.parametrize("stack_id", ["moodle5-portal", "moodle5-plugin", "moodle3"])
def test_moodle_kit_runs_no_core_phpunit(stack_id):
    """t39u: isolated PHPUnit, Behat and Playwright only; e2e no longer waits for a core PHPUnit job."""
    rendered = render_kit(get_mas_stack(stack_id), testing_kit_for(stack_id))
    raw = rendered.project[".github/workflows/tests.yml"].decode()
    workflow = yaml.safe_load(raw)
    assert set(workflow["jobs"]) == {"unitarios", "e2e_gate", "e2e", "e2e_playwright"}
    for name in ("e2e", "e2e_playwright"):
        assert workflow["jobs"][name]["needs"] == ["unitarios", "e2e_gate"], name
    for marker in ("phpunit/cli/init.php", "advanced_testcase)", "register-integration-suite", "phpunit.integration.xml", "--layer integracion"):
        assert marker not in raw, marker
    assert ".github/scripts/register-integration-suite.php" not in rendered.project
    stage = rendered.project[".github/scripts/stage-custom-code.sh"].decode()
    assert "tests/integration" not in stage
    config = rendered.project[".github/scripts/write-config.sh"].decode()
    assert "phpunit_dataroot" not in config and "phpunit_prefix" not in config
    examples = KIT_ROOT / "moodle/examples"
    assert not list(examples.rglob("*_integration_test.php"))
    assert not (examples / "tests/integration").exists()


@requires_bash
@pytest.mark.parametrize("stack_id", ["moodle5-portal", "moodle5-plugin", "moodle3"])
def test_moodle_behat_saves_no_screenshots(stack_id, tmp_path):
    """Behat runs without behat_faildump_path or --dump; no artifact uploads images or video."""
    rendered = render_kit(get_mas_stack(stack_id), testing_kit_for(stack_id))
    raw = rendered.project[".github/workflows/tests.yml"].decode()
    code = "\n".join(line for line in raw.splitlines() if not line.lstrip().startswith("#"))
    assert "--dump" not in code
    assert "behat_faildump_path" not in code
    workflow = yaml.safe_load(raw)
    for name, job in workflow["jobs"].items():
        for step in job.get("steps", []):
            if str(step.get("uses", "")).startswith("actions/upload-artifact"):
                path = str(step["with"]["path"])
                for banned in ("behat_dump", "faildump", ".png", ".webm", "test-results/\n", "screenshots"):
                    assert banned not in path, (name, banned)
    script = rendered.project[".github/scripts/plugin-ci-install.sh"].decode()
    assert "--no-plugin-node --no-init)" in script
    assert "sed -i '/behat_faildump_path/d' \"$MOODLE/config.php\"" in script
    assert "admin/tool/behat/cli/init.php" in script
    result, config = _write_config(tmp_path, "http://127.0.0.1:8000", "--behat")
    assert result.returncode == 0, result.stderr
    text = config.read_text(encoding="utf-8")
    assert not re.search(r"\$CFG->behat_faildump_path\s*=", text)


def test_checker_flags_behat_failure_dumps(tmp_path):
    render_to_directory("moodle5-portal", tmp_path)
    clean = _run_checker(tmp_path)
    assert not [f for f in _findings(clean, "ERROR") if f["check"] == "behat"]
    script = tmp_path / ".github/scripts/write-config.sh"
    script.write_text(script.read_text(encoding="utf-8") + "\necho \"\\$CFG->behat_faildump_path = '/tmp/dump';\" >> config.php\n", encoding="utf-8")
    wf = tmp_path / ".github/workflows/tests.yml"
    wf.write_text(wf.read_text(encoding="utf-8").replace("--format=junit \\", "--format=junit --dump \\", 1), encoding="utf-8")
    dirty = _run_checker(tmp_path)
    errors = [f["path"] for f in _findings(dirty, "ERROR") if f["check"] == "behat"]
    assert any("write-config.sh" in p for p in errors), errors
    assert any("tests.yml" in p for p in errors), errors


def test_moodle_stack_rules_move_denied_path_out_of_core_phpunit(tmp_path):
    for stack_id in ("moodle3", "moodle5-plugin", "moodle5-portal"):
        text = (REPO / f"presets/mas-stack-{stack_id}/templates/mas-stack-{stack_id}.md").read_text(encoding="utf-8")
        assert "El kit no corre el PHPUnit del core" in text, stack_id
        for gone in ("setGuestUser()", "redirectEvents()", "authenticate_user_login()", "`advanced_testcase` (`resetAfterTest()`)", "$this->getDataGenerator()"):
            assert gone not in text, (stack_id, gone)
        assert "comprueba la página de error (estado y texto de `nopermissions`" in text, stack_id
        assert "sin `$CFG->behat_faildump_path` ni `--dump`" in text, stack_id


def test_moodle_plugin_template_tests_match_file_names():
    for path in (KIT_ROOT / "moodle/examples").rglob("*_test.php"):
        text = path.read_text(encoding="utf-8")
        match = re.search(r"^(?:final\s+)?class\s+(\w+)", text, re.M)
        assert match and match.group(1) == path.stem, path


def test_playwright_setup_project_uses_chromium_user_agent():
    config = (KIT_ROOT / "shared/project/e2e/playwright.config.ts").read_text(encoding="utf-8")
    setup = config[config.index("name: 'setup'") : config.index("name: 'chromium'")]
    assert "devices['Desktop Chrome']" in setup


def _write_config(tmp_path, *args, extra_env=None):
    moodle = tmp_path / "moodle"
    moodle.mkdir(exist_ok=True)
    env = {"PATH": "/usr/bin:/bin", **({"TMPDIR": os.environ["TEMP"]} if sys.platform == "win32" and "TEMP" in os.environ else {}), "HOME": str(tmp_path), "MOODLE_DIR": str(moodle), "MOODLE_PUBLIC_DIR": str(moodle)}
    env.update(extra_env or {})
    script = KIT_ROOT / "moodle/project/.github/scripts/write-config.sh"
    result = subprocess.run(["bash", str(script), *args], env=env, capture_output=True, text=True, cwd=tmp_path)
    return result, moodle / "config.php"


@pytest.mark.skipif(sys.platform == "win32", reason="bash script")
def test_moodle_write_config_behat_wwwroot_differs_from_wwwroot(tmp_path):
    result, config = _write_config(tmp_path, "http://127.0.0.1:8000", "--behat")
    assert result.returncode == 0, result.stderr
    text = config.read_text(encoding="utf-8")
    assert re.search(r"\$CFG->behat_wwwroot\s*=\s*'http://127\.0\.0\.1:8000'", text)
    assert re.search(r"\$CFG->wwwroot\s*=\s*'http://localhost'", text)

    clash, _ = _write_config(
        tmp_path, "http://127.0.0.1:8000", "--behat",
        extra_env={"MOODLE_NON_BEHAT_WWWROOT": "http://127.0.0.1:8000"},
    )
    assert clash.returncode != 0


def test_checker_skips_cakephp_app_vendor(tmp_path):
    _write(
        tmp_path,
        "app/Vendor/acme/lib/.github/workflows/push.yml",
        "jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/cache@v1\n",
    )
    proc = _run_checker(tmp_path)
    flagged = [f for f in json.loads(proc.stdout)["findings"] if f["path"].startswith("app/Vendor")]
    assert flagged == []


# --- .gitignore ------------------------------------------------------------


def _gitignore_lines(root: Path) -> list[str]:
    return (root / ".gitignore").read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("stack_id", KIT_STACKS)
def test_init_adds_kit_artifacts_to_gitignore(tmp_path, stack_id):
    project = tmp_path / "p"
    _init(project, stack_id)

    lines = _gitignore_lines(project)
    manifest = json.loads((project / ".specify/testing/kit.json").read_text(encoding="utf-8"))
    assert lines.count("/reports/") == 1
    assert ("/moodle-core/" in lines) == stack_id.startswith("moodle")
    assert manifest["gitignore"] == list(gitignore_entries(TESTING_KITS[stack_id]))
    assert "# mas-hygiene-denylist" in lines  # la denylist de higiene se conserva

    proc = _run_checker(project)
    assert not [f for f in _findings(proc, "WARN") if f["check"] == "gitignore"]


def test_gitignore_created_when_missing(tmp_path):
    added = ensure_gitignore(tmp_path, gitignore_entries(TESTING_KITS["moodle5-plugin"]))

    assert added == ["/moodle-core/", "/reports/"]
    assert _gitignore_lines(tmp_path) == [GITIGNORE_HEADER, "/moodle-core/", "/reports/"]
    written = render_to_directory("laravel-inertia-react", tmp_path / "r")
    assert ".gitignore" in written
    assert "/moodle-core/" not in _gitignore_lines(tmp_path / "r")


def test_gitignore_existing_gets_only_missing_lines(tmp_path):
    original = "vendor/\r\n/reports\r\n.env"
    (tmp_path / ".gitignore").write_bytes(original.encode("utf-8"))

    added = ensure_gitignore(tmp_path, gitignore_entries(TESTING_KITS["moodle3"]))

    data = (tmp_path / ".gitignore").read_bytes().decode("utf-8")
    assert added == ["/moodle-core/"]
    assert data.startswith(original + "\r\n")
    assert data.endswith(f"{GITIGNORE_HEADER}\r\n/moodle-core/\r\n")
    assert "\n" not in data.replace("\r\n", "")
    assert data.count("reports") == 1


def test_gitignore_with_all_lines_is_untouched(tmp_path):
    original = "node_modules/\nmoodle-core/\n/reports/\n"
    (tmp_path / ".gitignore").write_text(original, encoding="utf-8")
    (tmp_path / ".specify").mkdir()
    (tmp_path / ".specify/init-options.json").write_text('{"integration": "codex"}', encoding="utf-8")

    result = install_testing_kit(tmp_path, get_mas_stack("moodle5-portal"))

    assert result["gitignore_added"] == []
    assert (tmp_path / ".gitignore").read_text(encoding="utf-8") == original
    assert ensure_gitignore(tmp_path, ("/reports/",)) == []


def test_checker_warns_on_missing_gitignore_lines(tmp_path):
    _write(tmp_path, ".github/workflows/tests.yml", "jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: git clone moodle $GITHUB_WORKSPACE/moodle-core && phpunit --log-junit reports/x.xml\n")
    _write(tmp_path, ".gitignore", "/reports/\n")

    warns = [f["message"] for f in _findings(_run_checker(tmp_path), "WARN") if f["check"] == "gitignore"]
    assert warns == ["falta /moodle-core/: el kit lo genera y no debe subirse a git"]

    _write(tmp_path, ".specify/testing/kit.json", '{"gitignore": ["/reports/"]}')
    assert not [f for f in _findings(_run_checker(tmp_path), "WARN") if f["check"] == "gitignore"]


def test_gitignore_symlink_is_not_followed(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("x\n", encoding="utf-8")
    project = tmp_path / "p"
    project.mkdir()
    try:
        (project / ".gitignore").symlink_to(outside)
    except OSError:
        pytest.skip("symlinks no disponibles")

    assert ensure_gitignore(project, ("/reports/",)) == []
    assert outside.read_text(encoding="utf-8") == "x\n"


def test_cake_testing_kit_defaults_to_utf8mb4():
    """JAR-15 step 5 kit fix 5: the cakephp2 CI database, connection and seed use utf8mb4.

    The stack's control 3 asks for a utf8mb4 schema and `'encoding' => 'utf8mb4'`;
    the testing kit created utf8 (utf8mb3) databases, so a 4-byte character the
    model accepts failed only in production-like runs.
    """
    root = Path(__file__).resolve().parents[1] / "presets" / "mas-core" / "testing" / "cakephp2" / "project" / ".github"
    workflow = (root / "workflows" / "tests.yml").read_text(encoding="utf-8")
    assert "DB_CHARSET: utf8mb4" in workflow
    assert "DB_COLLATION: utf8mb4_unicode_ci" in workflow
    assert "DB_ENCODING: utf8mb4" in workflow
    assert 'DB_CHARSET="${DB_CHARSET:-utf8mb4}"' in (root / "scripts" / "create-db.sh").read_text(encoding="utf-8")
    assert 'DB_ENCODING="${DB_ENCODING:-utf8mb4}"' in (root / "scripts" / "write-database-config.sh").read_text(encoding="utf-8")
    assert "set_charset('utf8mb4')" in (root / "scripts" / "create-playwright-users.php").read_text(encoding="utf-8")
    for path in root.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            assert re.search(r"\butf8(?!mb4)(_general_ci)?\b", text) is None, path


@requires_bash
def test_cake_serve_app_accepts_a_404_home(tmp_path: Path) -> None:
    """K11: with debug=0 the starter home is a 404; the health check still sees a live server."""
    import socket
    import os as _os
    import sys as _sys

    script = REPO / "presets" / "mas-core" / "testing" / "cakephp2" / "project" / ".github" / "scripts" / "serve-app.sh"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake_php = bin_dir / "php"
    # "php -S host:port -t dir" -> a static server where the probed path does not exist (404).
    python = Path(_sys.executable).as_posix()
    fake_php.write_text(f'#!/usr/bin/env bash\nexec "{python}" -m http.server "${{2##*:}}" --bind 127.0.0.1 -d "$4"\n', encoding="utf-8", newline="\n")
    fake_php.chmod(0o755)
    webroot = tmp_path / "webroot"
    webroot.mkdir()
    pid_file = tmp_path / "serve.pid"
    env = {**_os.environ, "PATH": f"{bin_dir}{_os.pathsep}{_os.environ['PATH']}", "WEBROOT": str(webroot),
           "CAKE_HEALTH_PATH": "/pages/home", "SERVE_LOG": str(tmp_path / "serve.log"), "SERVE_PID_FILE": str(pid_file)}
    # Files, not pipes: the server stays alive in the background and would keep a pipe open on Windows.
    out_file, err_file = tmp_path / "out.txt", tmp_path / "err.txt"
    try:
        with out_file.open("w", encoding="utf-8") as out, err_file.open("w", encoding="utf-8") as err:
            run = subprocess.run(["bash", str(script), f"http://127.0.0.1:{port}"], stdout=out, stderr=err, env=env, timeout=60, check=False)
        stdout, stderr = out_file.read_text(encoding="utf-8"), err_file.read_text(encoding="utf-8")
        assert run.returncode == 0, stdout + stderr
        assert "HTTP 404" in stdout
    finally:
        if pid_file.is_file():
            subprocess.run(["bash", "-c", 'kill "$(cat "$0")"', pid_file.as_posix()], check=False)

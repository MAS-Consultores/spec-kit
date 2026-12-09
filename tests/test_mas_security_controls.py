"""D28: constitution 1.7.0 operates principle I (security) in plans, tasks, and stack memory."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from specify_cli import app

REPO = Path(__file__).resolve().parents[1]
STACKS = (
    "cakephp2-mysql",
    "moodle3",
    "moodle5-plugin",
    "moodle5-portal",
    "laravel-inertia-react",
    "nestjs-react",
)
BASELINE_CONTROLS = (
    "Access on every entry point, deny by default.",
    "CSRF and safe methods.",
    "Input validation at the boundary.",
    "Output escaping.",
    "Secrets and environment flags from the environment.",
    "Session cookies.",
    "Login throttling (every stack).",
    "No error leakage in production.",
    "Security logging.",
)
TABLE_HEADER = (
    "| # | Entry point or threat | Control (principle I) | Native mechanism "
    "| Test that proves it (denied path) | Status |"
)
STACK_MECHANISMS = {
    "moodle3": ("require_login(null, false)", "require_capability(", "require_sesskey()", "PARAM_", "format_string()", "debugdisplay", "lockoutthreshold"),
    "moodle5-plugin": ("require_login(null, false)", "require_capability(", "require_sesskey()", "PARAM_", "format_string()", "debugdisplay", "lockoutthreshold"),
    "moodle5-portal": ("require_login(null, false)", "require_capability(", "require_sesskey()", "PARAM_", "format_string()", "Portal multi-institución"),
    "laravel-inertia-react": ("`auth`", "Policy", "VerifyCsrfToken", "FormRequest", "RateLimiter::for('login'", "SESSION_SECURE_COOKIE", "APP_DEBUG", "__Host-"),
    "cakephp2-mysql": ("AuthComponent", "SecurityComponent", "requirePost('logout')", "postLink()", "h()", "getenv()", "Security.cipherSeed", "utf8mb4", "Cache", "__Host-"),
    "nestjs-react": ("APP_GUARD", "CASL", "csrf-csrf", "Sec-Fetch-Site", "pipe Zod", "@nestjs/throttler", "__Host-", "helmet()", "ConfigModule"),
}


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
    root = tmp_path_factory.mktemp("d28")
    created: dict[str, Path] = {}
    for stack in STACKS:
        project = root / stack
        _init(project, stack)
        created[stack] = project
    return created


def _section(text: str, heading: str) -> str:
    return text.split(heading, 1)[1].split("\n## ", 1)[0]


def test_d28_01_constitution_principle_i_is_operational(projects: dict[str, Path]) -> None:
    for stack, project in projects.items():
        text = (project / ".specify/memory/constitution.md").read_text(encoding="utf-8")
        assert "**Version**: 1.9.0" in text, stack
        principle = text.split("### I. Security and Access Control", 1)[1].split("### II.", 1)[0]
        assert "#### Security controls in plans, tasks, and gates" in principle, stack
        for number, control in enumerate(BASELINE_CONTROLS, start=1):
            assert f"{number}. **{control}**" in principle, (stack, control)
        assert "never run on GET" in principle, stack
        assert "`__Host-`" in principle, stack
        flat = " ".join(principle.split())
        assert "does not touch MUST be reviewed against this control (a required task)" in flat, stack
        assert "the row is never `N/A`" in flat, stack
        assert "invalid when the Security Controls table is empty" in principle, stack
        assert "category `security`" in principle, stack
        assert 'MUST NOT say "Deviations: none"' in principle, stack
        assert "the security review passes: every row of the plan's **Security\n    Controls** table" in text, stack
        assert "MINOR bump from 1.6.0 to 1.7.0" in text, stack


def test_d28_02_plan_templates_require_security_table(projects: dict[str, Path]) -> None:
    preset = (REPO / "presets/mas-core/templates/plan-template.md").read_text(encoding="utf-8")
    base = (REPO / "templates/plan-template.md").read_text(encoding="utf-8")
    for template in (preset, base):
        assert TABLE_HEADER in template
        assert "| Problem (file) | Category (security / design / other) |" in template
        assert "**Security (principle I)**: [`PASS` only when" in template
        body = _section(template, "## Security Controls")
        rows = re.findall(r"^\| S(\d) \|", body, flags=re.MULTILINE)
        assert rows == [str(n) for n in range(1, 10)], rows
        assert "`PASS` for security is invalid" in body
    assert _section(preset, "## Security Controls") == _section(base, "## Security Controls")
    assert "and does every Security Controls row have its native mechanism" in preset
    for stack, project in projects.items():
        installed = (project / ".specify/templates/plan-template.md").read_text(encoding="utf-8")
        assert _section(preset, "## Security Controls") in installed, stack
        assert "## Design & Code Quality" in installed, stack


def test_d28_03_tasks_templates_require_security_tasks(projects: dict[str, Path]) -> None:
    for path in ("presets/mas-core/templates/tasks-template.md", "templates/tasks-template.md"):
        text = (REPO / path).read_text(encoding="utf-8")
        assert "**Security**: Security tasks are REQUIRED by Constitution principle I." in text, path
        assert "### Security for User Story 1 (REQUIRED - Constitution principle I)" in text, path
        assert "### Security for User Story 2 (REQUIRED - Constitution principle I)" in text, path
        assert "Security review (REQUIRED - Constitution principle I)" in text, path
        assert "Security hardening" not in text, path
        assert "denied-path test" in text, path
    for stack, project in projects.items():
        installed = (project / ".specify/templates/tasks-template.md").read_text(encoding="utf-8")
        assert "### Security for User Story 1 (REQUIRED - Constitution principle I)" in installed, stack


def test_d28_04_commands_carry_security_rules(projects: dict[str, Path]) -> None:
    plan = (REPO / "presets/mas-core/commands/speckit.plan.md").read_text(encoding="utf-8")
    assert "Fill the plan's `Security Controls` table (REQUIRED, Constitution I)" in plan
    assert "Do not write `PASS` for security" in plan
    tasks = (REPO / "presets/mas-core/commands/speckit.tasks.md").read_text(encoding="utf-8")
    assert "security (REQUIRED, Constitution I): for each story, one task per row" in tasks
    implement = (REPO / "presets/mas-core/commands/speckit.implement.md").read_text(encoding="utf-8")
    assert "## Security before done" in implement
    for stack, project in projects.items():
        for skill in ("speckit-plan", "speckit-tasks", "speckit-implement"):
            body = (project / f".agents/skills/{skill}/SKILL.md").read_text(encoding="utf-8")
            assert "Security Controls" in body, (stack, skill)


def test_d28_05_stack_memory_has_native_security_checklist(projects: dict[str, Path]) -> None:
    for stack, project in projects.items():
        stack_md = (project / ".specify/memory/stack.md").read_text(encoding="utf-8")
        assert "## Controles de seguridad nativos" in stack_md, stack
        body = _section(stack_md, "## Controles de seguridad nativos")
        items = re.findall(r"^(\d+)\. \*\*", body, flags=re.MULTILINE)
        assert items[:9] == [str(n) for n in range(1, 10)], (stack, items)
        for mechanism in STACK_MECHANISMS[stack]:
            assert mechanism in body, (stack, mechanism)
        assert "**Security Controls**" in body, stack
        guidelines = (project / ".specify/memory/security-guidelines.md").read_text(encoding="utf-8")
        assert "**Security Controls** table (Constitution principle I)" in guidelines, stack
        assert 'section "Controles de seguridad nativos"' in guidelines, stack


def test_d28_06_guidelines_and_checklist_do_not_contradict(projects: dict[str, Path]) -> None:
    cake = (projects["cakephp2-mysql"] / ".specify/memory/security-guidelines.md").read_text(encoding="utf-8")
    assert "Read `debug` from the environment with 0 as the default" in cake
    assert "only by POST" in cake
    assert "Throttle login" in cake
    for stack in ("moodle3", "moodle5-plugin"):
        text = (projects[stack] / ".specify/memory/security-guidelines.md").read_text(encoding="utf-8")
        assert "debugdisplay" in text, stack
        assert "sesskey" in text, stack
    laravel = (projects["laravel-inertia-react"] / ".specify/memory/security-guidelines.md").read_text(encoding="utf-8")
    assert "SESSION_SECURE_COOKIE" in laravel
    for stack, project in projects.items():
        body = _section((project / ".specify/memory/stack.md").read_text(encoding="utf-8"), "## Controles de seguridad nativos")
        # Escaping maps to the output helpers, never to the deprecated Sanitize class.
        assert "Sanitize::" not in body, stack
        csrf = body.split("2. **", 1)[1].split("\n3. **", 1)[0]
        assert "GET" in csrf.upper(), stack  # state changes never run on GET


NEST_REFERENCE = REPO / "presets" / "mas-stack-nestjs-react" / "reference"


def test_d28_07_nest_reference_uses_csrf_csrf_passport_and_secure_cookies() -> None:
    auth = NEST_REFERENCE / "apps" / "api" / "src" / "modules" / "auth"
    package = (NEST_REFERENCE / "apps" / "api" / "package.json").read_text(encoding="utf-8")
    lock = (NEST_REFERENCE / "pnpm-lock.yaml").read_text(encoding="utf-8")
    for dependency in ('"csrf-csrf": "4.1.0"', '"@nestjs/passport"', '"passport-jwt"', '"typescript": "6.0.3"'):
        assert dependency in package
    assert "csrf-csrf@4.1.0:" in lock
    cookies = (auth / "session-cookies.service.ts").read_text(encoding="utf-8")
    assert "doubleCsrf(" in cookies
    assert '"__Host-access_token"' in cookies and '"__Host-csrf_token"' in cookies
    assert '"__Host-refresh_token"' in cookies  # D28-26: refresh is __Host- too, path=/
    assert "secure: this.isSecure" in cookies and "httpOnly: true" in cookies
    guard = (auth / "jwt-auth.guard.ts").read_text(encoding="utf-8")
    assert 'extends AuthGuard("jwt")' in guard
    assert "jwt.verify" not in guard
    csrf_guard = (auth / "csrf.guard.ts").read_text(encoding="utf-8")
    assert "csrfValid(" in csrf_guard and "sec-fetch-site" in csrf_guard
    service = (auth / "auth.service.ts").read_text(encoding="utf-8")
    assert "res.cookie(" not in service and "csrf_token" not in service
    example = (NEST_REFERENCE / ".env.example").read_text(encoding="utf-8")
    assert "CSRF_SECRET=" in example and "COOKIE_SECURE=" in example
    e2e = (NEST_REFERENCE / "apps" / "api" / "test" / "api.e2e.ts").read_text(encoding="utf-8")
    assert "sessionCookieNames(true)" in e2e and "cross-site" in e2e

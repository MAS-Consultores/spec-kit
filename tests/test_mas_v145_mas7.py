"""Release 1.4.5+mas.7: junta las mejoras J18-J25 de auto-tests con el arreglo de ramas de feature de main."""

from __future__ import annotations

import ast
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

from tests.conftest import requires_bash

REPO = Path(__file__).resolve().parents[1]
VERSION = "1.4.5+mas.7"
TAG = "v1.4.5-mas.7"


def test_pyproject_version_is_mas7() -> None:
    """The package moved to the v1.5.0 sync; mas.7 stays in the changelog below it."""
    data = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["version"] == "1.5.0+mas.1"


def test_changelog_top_entry_is_mas7_and_covers_both_lines_of_work() -> None:
    text = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    entries = re.findall(r"^## \[([^\]]+)\]", text, flags=re.MULTILINE)
    assert entries[0] == "1.5.0+mas.1"
    assert VERSION in entries
    section = text.split(f"## [{VERSION}]", 1)[1].split("\n## [", 1)[0]
    assert "### Ramas de feature (de `main`, PR #33)" in section
    assert "### J18:" in section
    assert "D28-17" in section and "D28-20" in section
    assert "### Métricas del arnés: se quita `harness-weekly.yml`" in section


def test_regresiones_headings_use_the_new_release_without_a_leftover_mas6() -> None:
    text = (REPO / "presets" / "mas-stack-nestjs-react" / "REGRESIONES.md").read_text(encoding="utf-8")
    assert f"## Ramas de feature ({TAG})" in text
    assert f"## Mejoras J18 (benchmark de kits, {TAG})" in text
    assert "mas.6" not in text


def test_release_tag_matches_the_pyproject_version() -> None:
    """release-trigger.yml compares the tag with pyproject: `+mas.N` in the package, `-mas.N` in the tag."""
    assert TAG == "v" + VERSION.replace("+", "-")


def test_harness_weekly_is_gone_but_the_metrics_pieces_stay() -> None:
    """Simón quitó el workflow que publicaba en la rama `metrics`; el resto de la telemetría se queda."""
    reference = REPO / "presets" / "mas-stack-nestjs-react" / "reference"
    assert not (reference / ".github" / "workflows" / "harness-weekly.yml").exists()
    assert (reference / "scripts" / "merge-week-metrics.mjs").is_file()
    assert (reference / "scripts" / "harness-telemetry.mjs").is_file()
    smoke = (REPO / ".github" / "workflows" / "nestjs-react-smoke.yml").read_text(encoding="utf-8")
    assert "name: harness-telemetry" in smoke
    leftovers = []
    for base in (REPO / "presets", REPO / "src", REPO / "scripts", REPO / "docs", REPO / "tests"):
        for path in base.rglob("*"):
            if not path.is_file() or "node_modules" in path.parts or path.suffix in {".pyc", ".png", ".gz"}:
                continue
            if path == Path(__file__) or path.name == "REGRESIONES.md":
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            # The negative assertion in test_mas_v145_mas5 names the file on purpose.
            if "harness-weekly.yml" in text and path.name != "test_mas_v145_mas5.py":
                leftovers.append(str(path.relative_to(REPO)))
    assert leftovers == []


def _triggers(path: Path) -> dict:
    import yaml

    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    return document[True] if True in document else document["on"]


def test_d28_22_workflows_run_only_on_pull_requests_to_testing_master_main() -> None:
    """Simón (JAR-29): los workflows instalados solo corren en PR a testing y master (y main); sin push ni schedule."""
    presets = REPO / "presets"
    nest = presets / "mas-stack-nestjs-react" / "reference" / ".github" / "workflows"
    core_ci = presets / "mas-core" / "templates" / "ci"
    tests_yml = [presets / "mas-core" / "testing" / stack / "project" / ".github" / "workflows" / "tests.yml" for stack in ("cakephp2", "laravel", "moodle")]
    on_pr = [*tests_yml, core_ci / "pr-hygiene.yml", core_ci / "security.yml", core_ci / "conventional-commits.yml"]
    on_pr += [nest / name for name in ("ci", "lint-gates", "diff-quality", "e2e-critical", "e2e", "security")]
    on_pr = [path if path.suffix else path.with_suffix(".yml") for path in on_pr]
    manual_only = [nest / "gitleaks.yml", nest / "visual.yml", nest / "commits.yml", nest / "upgrade-on-data.yml"]
    for path in on_pr:
        triggers = _triggers(path)
        assert set(triggers) <= {"pull_request", "workflow_dispatch"}, path
        assert triggers["pull_request"]["branches"] == ["testing", "master", "main"], path
    for path in manual_only:
        assert set(_triggers(path)) == {"workflow_dispatch"}, path
    kept_types = {
        "ci.yml": ["opened", "synchronize", "reopened", "ready_for_review"],
        "pr-hygiene.yml": ["opened", "edited", "synchronize", "reopened"],
        "security.yml": None,
    }
    assert _triggers(nest / "ci.yml")["pull_request"]["types"] == kept_types["ci.yml"]
    assert _triggers(core_ci / "pr-hygiene.yml")["pull_request"]["types"] == kept_types["pr-hygiene.yml"]
    # every installed workflow is covered above
    covered = {path.name for path in on_pr + manual_only if path.parent == nest}
    assert covered == {path.name for path in nest.glob("*.yml")}
    ci_text = (nest / "ci.yml").read_text(encoding="utf-8")
    assert "post-merge" not in ci_text
    assert "github.event_name == 'push'" not in ci_text and "github.event_name == 'schedule'" not in ci_text
    for text in (core_ci / "security.yml",):
        assert "PUSH_BEFORE" not in text.read_text(encoding="utf-8")


PHP_STACKS = ("cakephp2-mysql", "laravel-inertia-react", "moodle3", "moodle5-plugin", "moodle5-portal")
CC_REL = ".github/workflows/conventional-commits.yml"


def _init_stack(project: Path, stack: str, *, integration: str = "codex", script: str = "sh") -> None:
    from typer.testing import CliRunner

    from specify_cli import app

    result = CliRunner().invoke(
        app,
        [
            "init", str(project), "--integration", integration, "--stack", stack,
            "--ignore-agent-tools", "--script", script, "--skip-external-skills", "--non-interactive",
        ],
        catch_exceptions=False,
    )
    assert result.exit_code == 0, result.output


def test_d28_23_conventional_commits_is_an_active_pr_workflow_in_every_php_stack(tmp_path: Path) -> None:
    """Simón (t88u): Conventional Commits corre en PR en todos los stacks, no solo como plantilla."""
    template = (REPO / "presets" / "mas-core" / "templates" / "ci" / "conventional-commits.yml").read_text(encoding="utf-8")
    for stack in PHP_STACKS:
        project = tmp_path / stack
        _init_stack(project, stack)
        workflow = project / CC_REL
        assert workflow.is_file(), stack
        assert workflow.read_text(encoding="utf-8") == template, stack
        triggers = _triggers(workflow)
        assert set(triggers) == {"pull_request"}, stack
        assert triggers["pull_request"]["branches"] == ["testing", "master", "main"], stack
        assert triggers["pull_request"]["types"] == ["opened", "edited", "synchronize", "reopened"], stack
        # the local commit-msg hook stays
        assert (project / ".specify" / "templates" / "githooks" / "commit-msg").is_file(), stack
        assert (project / ".specify" / "templates" / "ci" / "conventional-commits.yml").is_file(), stack
        assert (project / ".specify" / "scripts" / "bash" / "check-commit-msg.sh").is_file(), stack


def test_d28_23_ps_projects_resolve_the_bash_validator_from_the_preset(tmp_path: Path) -> None:
    project = tmp_path / "ps"
    _init_stack(project, "laravel-inertia-react", script="ps")
    text = (project / CC_REL).read_text(encoding="utf-8")
    assert "dir=.specify/presets/mas-core/scripts/bash" in text
    assert (project / ".specify" / "presets" / "mas-core" / "scripts" / "bash" / "check-commit-msg.sh").is_file()
    assert (project / ".specify" / "presets" / "mas-core" / "scripts" / "bash" / "ci-summary.sh").is_file()
    assert "bash .specify/scripts/bash/check-commit-msg.sh" not in text


def test_d28_23_nestjs_keeps_commitlint_in_lint_gates_without_a_duplicate(tmp_path: Path) -> None:
    """nestjs-react: lint-gates.yml ya valida título y commits del PR con commitlint; no se instala el genérico."""
    project = tmp_path / "nest"
    _init_stack(project, "nestjs-react")
    assert not (project / CC_REL).exists()
    lint = (REPO / "presets" / "mas-stack-nestjs-react" / "reference" / ".github" / "workflows" / "lint-gates.yml").read_text(encoding="utf-8")
    assert 'node scripts/check-commits.mjs --title "$PR_TITLE"' in lint
    checker = (REPO / "presets" / "mas-stack-nestjs-react" / "reference" / "scripts" / "check-commits.mjs").read_text(encoding="utf-8")
    assert '"commitlint", "--from", base, "--to", "HEAD"' in checker and '"--edit"' in checker


def test_d28_23_modified_workflow_is_kept_and_unmodified_one_refreshed(tmp_path: Path) -> None:
    from specify_cli.file_helper import FileHelper
    from specify_cli.kit_refresh import KitRefreshReport
    from specify_cli.mas import _install_root_workflow

    project = tmp_path / "p"
    source = project / "src.yml"
    project.mkdir()
    source.write_text("new: 2\n", encoding="utf-8")
    dest = project / CC_REL
    files = FileHelper(project)
    _install_root_workflow(files, project, source, CC_REL, None, None, source_hint="x")
    assert dest.read_text(encoding="utf-8") == "new: 2\n"
    dest.write_text("old: 1\n", encoding="utf-8")
    report = KitRefreshReport()
    _install_root_workflow(files, project, source, CC_REL, b"old: 1\n", report, source_hint="x")
    assert dest.read_text(encoding="utf-8") == "new: 2\n"
    dest.write_text("mine: 3\n", encoding="utf-8")
    _install_root_workflow(files, project, source, CC_REL, b"old: 1\n", report, source_hint="x")
    assert dest.read_text(encoding="utf-8") == "mine: 3\n"


def test_d28_23_hygiene_excludes_the_kit_workflow() -> None:
    from specify_cli.mas import _COMMON_EXCLUDES

    assert CC_REL in _COMMON_EXCLUDES


def test_d28_23_integration_none_installs_no_workflow(tmp_path: Path) -> None:
    project = tmp_path / "none"
    _init_stack(project, "cakephp2-mysql", integration="none")
    assert not (project / CC_REL).exists()
    assert not (project / ".github" / "workflows" / "security.yml").exists()
    assert (project / ".specify" / "templates" / "ci" / "conventional-commits.yml").is_file()


# --- JAR-31: Agentic Security Review del esqueleto de auth de Nest (D28-24, D28-25, D28-26) ---

NEST = REPO / "presets" / "mas-stack-nestjs-react"
NEST_API = NEST / "reference" / "apps" / "api"
NEST_AUTH = NEST_API / "src" / "modules" / "auth"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_d28_24_csrf_guard_checks_the_origin_before_the_public_shortcut() -> None:
    """Login CSRF: un POST cross-site a un handler @Public() (el login) es 403; solo se salta el token."""
    guard = _read(NEST_AUTH / "csrf.guard.ts")
    body = guard.split("canActivate(", 1)[1].split("private crossSite", 1)[0]
    assert body.index("this.crossSite(request)") < body.index("guardedRequest(this.reflector, context) === null")
    assert body.index("guardedRequest(this.reflector, context) === null") < body.index("this.cookies.csrfValid(request)")
    assert "SKIP_CSRF" in body.split("this.crossSite(request)", 1)[0]  # @SkipCsrf sigue siendo la exención Bearer
    spec = _read(NEST_AUTH / "csrf.guard.spec.ts")
    assert "rejects a cross-site POST to a @Public() handler such as login (login CSRF)" in spec
    assert "lets a same-origin or header-less POST to a @Public() handler through without a csrf token" in spec
    assert "rejects a foreign Origin on a @Public() POST when CORS_ORIGIN is set" in spec
    e2e = _read(NEST_API / "test" / "api.e2e.ts")
    assert "rejects a cross-site login without setting session cookies (login CSRF)" in e2e
    stack = _read(NEST / "templates" / "mas-stack-nestjs-react.md")
    assert "también cubre el login (login CSRF" in stack
    from specify_cli.mas import MAS_STACKS

    controls = " ".join(MAS_STACKS["nestjs-react"].security_controls)
    assert "`@Public()` login included (login CSRF)" in controls


def test_d28_25_login_has_an_account_lockout_and_its_own_ip_limit() -> None:
    service = _read(NEST_AUTH / "auth.service.ts")
    login = service.split("async login(", 1)[1].split("async refresh(", 1)[0]
    # Argon2 corre antes de decidir, también con la cuenta bloqueada; el contador se reinicia al entrar.
    assert login.index("verifyPresentedPassword(") < login.index("if (lockedUntil !== null)")
    assert login.index("recordLoginFailure(") < login.index("clearLoginFailures(")
    assert 'export function loginAccountKey(email: string)' in service and "email.trim().toLowerCase()" in service
    repository = _read(NEST_AUTH / "auth.repository.ts")
    failure = repository.split("private async lockedFailure(", 1)[1].split("revokeSessions(", 1)[0]
    assert "pg_advisory_xact_lock" in failure and "INSERT INTO rate_limit_buckets" in failure
    assert "tx.user.updateMany" in failure  # misma transacción que el upsert
    assert "this.prisma.$transaction((tx) => this.lockedFailure(tx, input))" in repository
    migration = NEST_API / "prisma" / "migrations" / "20261209000000_login_lockout" / "migration.sql"
    sql = _read(migration)
    assert '"failed_login_count" INTEGER NOT NULL DEFAULT 0' in sql and '"locked_until" TIMESTAMP(3)' in sql
    schema = _read(NEST_API / "prisma" / "schema" / "auth.prisma")
    assert '@map("failed_login_count")' in schema and '@map("locked_until")' in schema
    env = _read(NEST_API / "src" / "config" / "env.ts")
    for name, default in (("LOGIN_IP_THROTTLE_LIMIT", 10), ("LOGIN_LOCKOUT_THRESHOLD", 5),
                          ("LOGIN_LOCKOUT_WINDOW_SECONDS", 900), ("LOGIN_LOCKOUT_COOLDOWN_SECONDS", 900)):
        assert f"{name}: optionalPositive(" in env, name
        assert f"= {default};" in env.split(f"DEFAULT_{name}", 1)[1].split("\n", 1)[0], name
    example = _read(NEST / "reference" / ".env.example")
    for line in ("LOGIN_IP_THROTTLE_LIMIT=10", "LOGIN_LOCKOUT_THRESHOLD=5", "LOGIN_LOCKOUT_WINDOW_SECONDS=900",
                 "LOGIN_LOCKOUT_COOLDOWN_SECONDS=900"):
        assert f"\n{line}\n" in example, line
    module = _read(NEST_API / "src" / "modules" / "throttle" / "throttle.module.ts")
    assert "name: CREDENTIALS_THROTTLER" in module and 'configNumber(config, "LOGIN_IP_THROTTLE_LIMIT")' in module
    assert 'skipIf: (context) => sensitiveKind(context) !== "credentials"' in module
    controller = _read(NEST_AUTH / "auth.controller.ts")
    assert '@Post("login")\n  @SensitiveThrottle("credentials")' in controller
    assert controller.count('@SensitiveThrottle("credentials")') == 1
    for spec in ("auth-lockout.service.spec.ts", "auth.repository.spec.ts", "auth.controller.spec.ts"):
        assert (NEST_AUTH / spec).is_file(), spec
    e2e = _read(NEST_API / "test" / "throttle.e2e.ts")
    assert "limits POST /auth/login per IP on its own throttler, without touching other routes" in e2e
    assert "locks an account after 5 failed logins" in _read(NEST_API / "test" / "api.e2e.ts")
    # CI sube el límite por IP igual que LOGIN_THROTTLE_LIMIT, para que la suite no choque con el 429.
    workflows = [NEST / "reference" / ".github" / "workflows" / name for name in ("e2e.yml", "e2e-critical.yml", "ci.yml")]
    workflows.append(REPO / ".github" / "workflows" / "nestjs-react-smoke.yml")
    for workflow in workflows:
        text = _read(workflow)
        assert text.count('LOGIN_THROTTLE_LIMIT: "1000"') == text.count('LOGIN_IP_THROTTLE_LIMIT: "1000"') > 0, workflow


@requires_bash
def test_d28_25_nest_throttler_requires_account_lockout(tmp_path: Path) -> None:
    """El componente nest-throttler ya no se cumple solo con el paquete: exige el contador por cuenta."""
    import shutil
    import subprocess

    from specify_cli.mas_components import load_stack_components, render_components_json

    registry = load_stack_components("nestjs-react", REPO / "presets")
    throttler = next(c for c in registry.components if c["id"] == "nest-throttler")
    patterns = {ev["contains"]["pattern"] for ev in throttler["evidence"] if "contains" in ev}
    assert {"failed_login_count", "LOGIN_LOCKOUT_THRESHOLD", "^LOGIN_LOCKOUT_THRESHOLD=", "^LOGIN_IP_THROTTLE_LIMIT="} <= patterns
    assert any("package" in ev for ev in throttler["evidence"])

    project = tmp_path / "nest"
    shutil.copytree(NEST / "reference", project, ignore=shutil.ignore_patterns("node_modules"))
    (project / ".specify").mkdir(exist_ok=True)
    (project / ".specify" / "components.json").write_text(render_components_json(registry), encoding="utf-8")
    script = REPO / "presets" / "mas-core" / "scripts" / "bash" / "check-components.sh"
    keep = subprocess.run(["bash", str(script), "--root", str(project)], capture_output=True, text=True, check=False)
    assert "OK       nest-throttler" in keep.stdout, keep.stdout + keep.stderr

    schema = project / "apps" / "api" / "prisma" / "schema" / "auth.prisma"
    schema.write_text(_read(schema).replace("failed_login_count", "failed_logins"), encoding="utf-8")
    (project / "apps" / "api" / "prisma" / "migrations" / "20261209000000_login_lockout" / "migration.sql").unlink()
    lost = subprocess.run(["bash", str(script), "--root", str(project)], capture_output=True, text=True, check=False)
    assert lost.returncode == 1, lost.stdout
    assert "FALTA    nest-throttler:" in lost.stdout, lost.stdout


def test_d28_26_refresh_cookie_is_host_prefixed_at_root_path() -> None:
    cookies = _read(NEST_AUTH / "session-cookies.service.ts")
    assert 'refresh: "__Host-refresh_token"' in cookies
    assert 'refresh: "refresh_token"' in cookies  # HTTP local: mismo nombre sin prefijo, también path=/
    assert "REFRESH_COOKIE_PATH" not in cookies.replace("LEGACY_REFRESH_COOKIE_PATH", "")
    assert 'response.cookie(this.names.refresh, session.refresh, this.options("/"))' in cookies
    assert 'response.clearCookie(this.names.refresh, this.options("/"))' in cookies
    # La cookie vieja (__Secure-refresh_token en /api/v1/auth) se expira al emitir y al limpiar.
    assert 'LEGACY_SECURE_REFRESH = "__Secure-refresh_token"' in cookies
    assert cookies.count("this.clearLegacyRefresh(response);") == 2
    service = _read(NEST_AUTH / "auth.service.ts")
    assert service.count("this.cookies.refreshToken(") == 1  # solo el handler de refresh la lee
    spec = _read(NEST_AUTH / "session-cookies.service.spec.ts")
    assert '"__Host-refresh_token"' in spec and "LEGACY_REFRESH_COOKIE_PATH" in spec
    e2e = _read(NEST_API / "test" / "api.e2e.ts")
    assert '"__Secure-refresh_token="' in e2e and "Path=" in e2e
    for doc in (NEST / "templates" / "mas-stack-nestjs-react.md", NEST / "templates" / "constitution-template-append.md",
                REPO / "src" / "specify_cli" / "mas.py", NEST / "components.yml", REPO / "docs" / "mas" / "components.md"):
        text = _read(doc)
        assert "so it uses `__Secure-`" not in text and "así que usa `__Secure-`" not in text, doc
        assert "__Host-refresh_token" in text, doc


def test_d28_24_26_are_registered_in_regresiones_and_changelog() -> None:
    regresiones = _read(NEST / "REGRESIONES.md")
    changelog = _read(REPO / "CHANGELOG.md").split(f"## [{VERSION}]", 1)[1].split("\n## [", 1)[0]
    for regression in ("D28-24", "D28-25", "D28-26"):
        assert f"| {regression} |" in regresiones, regression
        assert regression in changelog, regression
    assert "### Seguridad del esqueleto de auth de Nest (Agentic Security Review)" in changelog


# --- JAR-32: los 4 checks que fallaron en el PR #35 (D28-27, D28-28, D28-29, D28-30) ---


def _load_file_helper_guard():
    path = REPO / ".github" / "scripts" / "check_file_helper_migration.py"
    spec = importlib.util.spec_from_file_location("file_helper_guard_mas7", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_d28_27_init_wiring_does_no_direct_filesystem_io_and_installers_are_listed_in_the_guard() -> None:
    guard = _load_file_helper_guard()
    kit_modules = {"kit_refresh.py", "mas.py", "mas_components.py", "mas_testing.py"}
    assert {f"src/specify_cli/{name}" for name in kit_modules} <= guard.LOW_LEVEL_BOUNDARY_ALLOWLIST
    design = _read(REPO / "design" / "file-helper.md")
    for name in kit_modules:
        assert f"`{name}`" in design, name
    source = _read(REPO / "src" / "specify_cli" / "__init__.py")
    function = next(
        node for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.FunctionDef) and node.name == "install_mas_stack_presets"
    )
    inside = range(function.lineno, (function.end_lineno or function.lineno) + 1)
    direct = [call for call in guard._scan_calls(source, "src/specify_cli/__init__.py") if call[0] in inside]
    assert direct == [], direct


def test_d28_27_components_doc_keeps_cookie_names_in_code_spans() -> None:
    """markdownlint MD037: `__Host-a, __Host-b` outside backticks reads as emphasis with inner spaces."""
    doc = _read(REPO / "docs" / "mas" / "components.md")
    assert not re.search(r"(?<!`)__Host-[a-z_]+, __", doc)
    assert "`__Host-refresh_token`" in doc
    assert "`clean-code: `" not in _read(REPO / "docs" / "mas" / "clean-code-gate.md")


@pytest.mark.skipif(shutil.which("node") is None, reason="node no está instalado")
def test_d28_28_check_shadcn_skips_the_kit_component_registry(tmp_path: Path) -> None:
    reference = NEST / "reference"
    tmp_path = tmp_path / "ruta con espacios"  # D28-31: pathname dejaba %20
    tmp_path.mkdir()
    (tmp_path / "scripts").mkdir()
    shutil.copy(reference / "scripts" / "check-shadcn.mjs", tmp_path / "scripts" / "check-shadcn.mjs")
    (tmp_path / "apps" / "web").mkdir(parents=True)
    (tmp_path / "apps" / "web" / "components.json").write_text('{"aliases": {"ui": "@demo/ui"}}', encoding="utf-8")
    (tmp_path / ".specify").mkdir()
    (tmp_path / ".specify" / "components.json").write_text('{"stack": "nestjs-react", "components": []}', encoding="utf-8")
    run = subprocess.run(["node", "scripts/check-shadcn.mjs"], cwd=tmp_path, capture_output=True, text=True, check=False)
    assert run.returncode == 0, run.stdout + run.stderr
    # A real shadcn config that does not point at @demo/ui still fails.
    (tmp_path / "apps" / "web" / "components.json").write_text('{"aliases": {"ui": "@/components/ui"}}', encoding="utf-8")
    bad = subprocess.run(["node", "scripts/check-shadcn.mjs"], cwd=tmp_path, capture_output=True, text=True, check=False)
    assert bad.returncode == 1 and "aliases must point at @demo/ui" in bad.stderr


def test_d28_31_reference_builds_file_paths_with_file_url_to_path() -> None:
    """`URL.pathname` deja %20 y en Windows da /C:/...; el esqueleto usa fileURLToPath de node:url."""
    reference = NEST / "reference"
    pathname = re.compile(r"import\.meta\.url\)\s*\.pathname")
    offenders, fixed = [], []
    for path in sorted(reference.rglob("*")):
        rel = path.relative_to(reference)
        if not path.is_file() or path.suffix not in {".js", ".mjs", ".cjs", ".ts", ".tsx", ".mts"}:
            continue
        if {"node_modules", "dist", "api-snapshots"} & set(rel.parts):
            continue
        text = path.read_text(encoding="utf-8")
        if pathname.search(text):
            offenders.append(rel.as_posix())
        if "fileURLToPath(new URL(" in text:
            fixed.append(rel.as_posix())
    assert offenders == [], offenders
    for name in ("check-shadcn", "check-colors", "check-i18n", "check-lint-fixtures", "check-duplicate-contract-fixtures",
                 "check-settings-card", "check-skips", "check-prerelease", "check-mjml", "run-knip", "generate-openapi"):
        script = f"scripts/{name}.mjs"
        assert script in fixed or "fileURLToPath(root)" in _read(reference / script), script
        assert 'import { fileURLToPath } from "node:url";' in _read(reference / script), script
    for other in ("eslint.config.js", "apps/web/vite.config.ts", "apps/web/e2e/global-setup.ts", "apps/api/test/api.e2e.ts"):
        assert other in fixed, other


def test_d28_31_is_registered_in_regresiones_and_changelog() -> None:
    changelog = _read(REPO / "CHANGELOG.md").split(f"## [{VERSION}]", 1)[1].split("\n## [", 1)[0]
    assert "| D28-31 |" in _read(NEST / "REGRESIONES.md")
    assert "(D28-31)" in changelog and "fileURLToPath" in changelog


def test_d28_29_d18_e2e_critical_has_postgres_and_prepares_the_database() -> None:
    workflow = yaml.safe_load(_read(REPO / ".github" / "workflows" / "nestjs-react-d18.yml"))
    job = workflow["jobs"]["e2e-critical"]
    assert job["services"]["postgres"]["image"].startswith("postgres:")
    for name in ("DATABASE_URL", "SEED_DATABASE_URL", "JWT_ACCESS_SECRET", "JWT_REFRESH_SECRET", "CSRF_SECRET"):
        assert name in job["env"], name
    assert job["env"]["LOGIN_IP_THROTTLE_LIMIT"] == "1000"
    names = [step["name"] for step in job["steps"]]
    database = next(step for step in job["steps"] if step["name"].startswith("e2e database"))
    assert "pnpm db:generate" in database["run"] and "prisma migrate deploy" in database["run"] and "pnpm db:seed" in database["run"]
    assert names.index(database["name"]) < names.index("Critical specs")


REQUIRES_BASH = {
    "test_mas_ci_summary": (
        "test_d33_02_report_renders_status_table_and_how_to_fix",
        "test_d33_03_report_never_fails_and_passes_when_all_steps_pass",
        "test_d33_04_cells_escape_pipes_and_newlines",
        "test_d33_05_intro_only_writes_presentation",
        "test_d33_06_without_step_summary_the_report_goes_to_stdout",
        "test_d33_11_pr_hygiene_gate_block_runs_all_gates_and_keeps_failing",
        "test_d33_12_step_row_takes_the_reason_from_the_gate_with_the_same_label",
        "test_d33_13_conventional_commits_lists_every_bad_message",
        "test_d33_14_mentions_are_escaped_outside_code_spans",
        "test_d33_15_preparation_rows_only_show_when_they_do_not_pass",
        "test_d33_16_annex_goes_after_the_table_and_before_the_fixes",
        "test_d33_19_runner_noise_is_not_shown_as_the_failure_reason",
    ),
    "test_mas_components": (
        "test_d30_07_init_installs_registry_section_and_check",
        "test_d30_12_sh_and_ps1_print_the_same_report",
    ),
    "test_mas_security_gate": ("test_d29_13_cake_env_generates_salt_and_seed_when_unset",),
    "test_mas_static_gates": (
        "test_d31_01_hygiene_yml_lists_static_gates_per_stack",
        "test_d31_07_sh_and_ps1_print_the_same_summary",
        "test_d31_10_security_workflow_falls_back_to_the_preset_scripts",
    ),
    "test_mas_testing_kit": (
        "test_moodle_behat_saves_no_screenshots",
        "test_cake_serve_app_accepts_a_404_home",
    ),
    "test_mas_upgrade_and_shared_files": (),
}


@pytest.mark.parametrize("module", sorted(REQUIRES_BASH))
def test_d28_30_tests_that_run_bash_are_gated_on_a_working_bash(module: str) -> None:
    """On windows-latest bare `bash` is the WSL launcher; conftest.HAS_BASH knows it and requires_bash skips."""
    text = _read(REPO / "tests" / f"{module}.py")
    assert "from tests.conftest import requires_bash" in text
    assert 'FLAVORS = ["sh"' not in text, "the sh flavor must carry requires_bash"
    functions = {node.name: node for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)}
    for name in REQUIRES_BASH[module]:
        decorators = [ast.get_source_segment(text, d) for d in functions[name].decorator_list]
        assert "requires_bash" in decorators, name


def test_d28_30_ps_scenarios_with_fake_bash_tools_skip_on_windows() -> None:
    for module in ("test_mas_security_gate", "test_mas_static_gates"):
        text = _read(REPO / "tests" / f"{module}.py")
        assert "_WIN_NO_POSIX_TOOLS" in text and 'sys.platform == "win32"' in text, module


def test_d28_30_kit_python_scripts_write_utf8_whatever_the_console_code_page(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from tests.test_mas_testing_kit import CHECKER, _PLAYWRIGHT_JUNIT, _run_report

    monkeypatch.setenv("PYTHONIOENCODING", "cp1252")
    result, summary = _run_report(tmp_path, _PLAYWRIGHT_JUNIT)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PASÓ" in summary
    raw = subprocess.run(
        [sys.executable, str(CHECKER), "--root", str(tmp_path), "--json"],
        capture_output=True, check=False, env={**os.environ, "PYTHONIOENCODING": "cp1252"},
    )
    raw.stdout.decode("utf-8")
    assert raw.stderr.decode("utf-8") is not None

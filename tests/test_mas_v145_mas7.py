"""Release 1.4.5+mas.7: junta las mejoras J18-J25 de auto-tests con el arreglo de ramas de feature de main."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VERSION = "1.4.5+mas.7"
TAG = "v1.4.5-mas.7"


def test_pyproject_version_is_mas7() -> None:
    data = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["version"] == VERSION


def test_changelog_top_entry_is_mas7_and_covers_both_lines_of_work() -> None:
    text = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    entries = re.findall(r"^## \[([^\]]+)\]", text, flags=re.MULTILINE)
    assert entries[0] == "Unreleased"
    assert entries[1] == VERSION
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

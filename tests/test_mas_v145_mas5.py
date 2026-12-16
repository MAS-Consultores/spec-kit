"""Regresiones del recorte de minutos de CI (1/3). Fallan en main antes de este cambio."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
REFERENCE = REPO / "presets" / "mas-stack-nestjs-react" / "reference"
WORKFLOWS = REFERENCE / ".github" / "workflows"


def _load(name: str) -> tuple[dict, str]:
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    return yaml.safe_load(text), text


def _trigger(document: dict) -> dict:
    trigger = document.get("on", document.get(True))
    assert isinstance(trigger, dict)
    return trigger


def test_d28_01_concurrency_cancels_except_publish() -> None:
    names = sorted(path.name for path in WORKFLOWS.glob("*.yml"))
    assert "harness-weekly.yml" not in names
    assert "ci.yml" in names
    for name in names:
        document, text = _load(name)
        assert "publish-metrics:" not in text
        concurrency = document["concurrency"]
        assert concurrency["cancel-in-progress"] is True
        assert "github.workflow" in concurrency["group"]
        assert "github.event.pull_request.number" in concurrency["group"]
        assert document["permissions"]["contents"] == "read"


def test_d28_02_verify_gates_the_expensive_jobs_and_audit_is_not_duplicated() -> None:
    document, text = _load("ci.yml")
    assert document["jobs"]["integration-shard"]["needs"] == ["verify"]
    assert document["jobs"]["integration"]["needs"] == ["verify", "integration-shard"]
    assert document["jobs"]["upgrade-datos"]["needs"] == ["verify"]
    assert "pnpm audit" not in text
    security, security_text = _load("security.yml")
    assert "pnpm audit" in security_text
    assert "semgrep" in security_text
    assert security["permissions"]["contents"] == "read"


def test_d28_03_cheap_gates_share_one_job_and_one_install() -> None:
    document, text = _load("lint-gates.yml")
    assert list(document["jobs"]) == ["lint-gates"]
    assert text.count("pnpm install --frozen-lockfile") == 1
    assert text.index("id: gitleaks") < text.index("id: commits")
    assert text.index("id: commits") < text.index("id: pr-hygiene")
    assert text.index("id: pr-hygiene") < text.index("id: oxlint")
    assert text.index("id: oxlint") < text.index("id: madge")
    assert "check-pr-body.sh" in text
    assert "check-commits.mjs" in text
    assert "gitleaks detect" in text
    assert "check-gate-gaming.mjs" in text
    assert "check-spec-traceability.mjs" in text
    assert "check-new-deps.mjs" in text
    for name in ("gitleaks.yml", "commits.yml"):
        trigger = _trigger(_load(name)[0])
        assert "pull_request" not in trigger
        assert "workflow_dispatch" in trigger


def test_d28_05_docs_skip_and_pnpm_is_cached() -> None:
    document, text = _load("ci.yml")
    assert "specs/" in text and "docs/" in text and r"\.md$" in text and r"\.mdx$" in text
    prepare = document["jobs"]["prepare"]
    setup = next(step for step in prepare["steps"] if str(step.get("uses", "")).startswith("actions/setup-node"))
    assert setup["with"]["cache"] == "pnpm"
    assert setup["with"]["node-version-file"] == ".nvmrc"
    # v1.4.5-mas.7: CI only runs on pull requests to testing, master and main (no push, no schedule).
    assert "post-merge" not in document["jobs"]
    assert "push" not in text.split("jobs:")[0] and "schedule" not in text.split("jobs:")[0]
    assert "github.event_name == 'push'" not in text and "github.event_name == 'schedule'" not in text
    assert document["jobs"]["verify"]["if"] == "always()"
    trigger = _trigger(document)
    assert set(trigger) == {"pull_request"}
    assert trigger["pull_request"]["branches"] == ["testing", "master", "main"]


def test_d28_06_visual_is_not_a_pull_request_check() -> None:
    document, text = _load("visual.yml")
    trigger = _trigger(document)
    assert "pull_request" not in trigger
    assert "workflow_dispatch" in trigger
    assert "schedule" not in trigger
    assert "screenshot" not in text
    assert "toHaveScreenshot" not in text
    assert "page.screenshot" not in text
    assert "check-visual-policy.mjs" in text


def test_d28_10_install_and_build_are_shared() -> None:
    document, text = _load("ci.yml")
    assert text.count("pnpm install --frozen-lockfile") == 1
    assert "upload-artifact@" in text
    assert text.count("download-artifact@") >= 2
    assert "name: ci-workspace" in text
    assert "hashFiles('pnpm-lock.yaml'" in text
    assert "node-26.13.1" in text
    prepare = document["jobs"]["prepare"]
    assert any(step.get("name") == "Build" for step in prepare["steps"])
    assert any(step.get("name") == "Publicar install y build" for step in prepare["steps"])


def test_d28_11_affected_tests_shards_and_caches() -> None:
    document, text = _load("ci.yml")
    assert "vitest run" in text and "--changed" in text and "--shard=" in text
    assert "github.base_ref" in text
    assert "origin/main" not in text.split("ci-test-plan")[0]
    assert "schedule" not in _trigger(document)
    assert document["jobs"]["unit"]["strategy"]["matrix"]["shard"] == ["1", "2"]
    assert document["jobs"]["verify"]["needs"] == ["prepare", "unit"]
    assert "CI_AFFECTED" in text
    assert "vitest-${{ hashFiles('pnpm-lock.yaml') }}-5.1.0" in text
    e2e, e2e_text = _load("e2e-critical.yml")
    assert e2e["jobs"]["e2e-critical"]["needs"] == ["e2e-shard"]
    assert "--shard=" in e2e_text
    assert "playwright-${{ hashFiles('pnpm-lock.yaml') }}-chromium" in e2e_text
    script = REFERENCE / "scripts" / "ci-test-plan.mjs"
    result = __import__("subprocess").run(["node", str(script), "--self-test"], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    coverage = (REFERENCE / "scripts" / "check-diff-coverage.mjs").read_text(encoding="utf-8")
    assert "CI_AFFECTED" in coverage
    baseline = (REFERENCE / "scripts" / "check-quality-baseline.mjs").read_text(encoding="utf-8")
    assert "no actualiza la baseline" in baseline


def test_d28_04_mutation_runs_only_for_mutable_diffs(tmp_path: Path) -> None:
    document, text = _load("diff-quality.yml")
    job = document["jobs"]["mutation"]
    assert job.get("if") == "github.event.pull_request.draft == false"
    assert job["needs"] == ["diff-quality"]
    assert "check-mutation.mjs --has-mutable" in text
    assert "steps.mutable.outputs.run == 'true'" in text
    install = next(step for step in job["steps"] if step.get("name") == "Install")
    mutation = next(step for step in job["steps"] if step.get("name") == "Mutation")
    assert install["if"] == "steps.mutable.outputs.run == 'true'"
    assert "check-mutation.mjs --run" in mutation["run"]
    assert mutation["if"] == "steps.mutable.outputs.run == 'true'"
    script = (REFERENCE / "scripts" / "check-mutation.mjs").read_text(encoding="utf-8")
    # The threshold does not drop: Stryker's own break is off and the script gates
    # killed / (killed + survived + timeout) against the same plan.threshold.
    assert "break: null" in script and "if (score < plan.threshold)" in script
    assert "incremental: true" in script or "incremental," in script

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "mutation@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "mutation"], cwd=repo, check=True)
    (repo / "quality-gates.json").write_text(
        json.dumps({"mutation": {"modules": ["auth"], "threshold": 80, "paths": {"auth": "apps/api/src/modules/auth"}}}),
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "quality-gates.json"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "base"], cwd=repo, check=True)
    subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True)
    subprocess.run(["git", "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"], cwd=repo, check=True)
    (repo / "README.md").write_text("docs\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "docs"], cwd=repo, check=True)
    env = os.environ.copy()
    env["GITHUB_OUTPUT"] = str(repo / "output.txt")
    result = subprocess.run(
        ["node", str(REFERENCE / "scripts" / "check-mutation.mjs"), "--has-mutable"],
        cwd=repo,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "mutable=false" in result.stdout
    assert "threshold 80" in result.stdout
    assert (repo / "output.txt").read_text(encoding="utf-8").strip() == "run=false"


_PR_TYPES = ["opened", "synchronize", "reopened", "ready_for_review"]
_DRAFT_IF = "github.event.pull_request.draft == false"


def _agent_flow(text: str) -> str:
    lines = text.splitlines()
    start = lines.index("## Flujo de agentes")
    block = [lines[start]]
    for line in lines[start + 1 :]:
        if line[:1].isdigit() or line.startswith("Excepción para agentes en la nube:"):
            block.append(line)
            continue
        if line.strip() == "":
            continue
        break
    return "\n".join(block) + "\n"


def test_d28_08_heavy_jobs_wait_until_the_pull_request_is_ready() -> None:
    for name in ("diff-quality.yml", "ci.yml", "e2e-critical.yml", "lint-gates.yml", "security.yml"):
        trigger = _trigger(_load(name)[0])
        assert trigger["pull_request"]["types"] == _PR_TYPES
    quality = _load("diff-quality.yml")[0]
    assert quality["jobs"]["diff-quality"]["if"] == _DRAFT_IF
    assert quality["jobs"]["mutation"]["if"] == _DRAFT_IF
    ci = _load("ci.yml")[0]
    assert _DRAFT_IF in ci["jobs"]["integration-shard"]["if"]
    assert _DRAFT_IF in ci["jobs"]["integration"]["if"]
    assert _DRAFT_IF in ci["jobs"]["upgrade-datos"]["if"]
    assert "draft" not in ci["jobs"]["verify"]["if"]
    assert "draft" not in str(_load("e2e-critical.yml")[0]["jobs"]["e2e-critical"].get("if", ""))
    assert "if" not in _load("lint-gates.yml")[0]["jobs"]["lint-gates"]
    assert "if" not in _load("security.yml")[0]["jobs"]["audit-and-semgrep"]


def test_d28_09_ci_rules_ship_with_the_preset_and_survive_update(tmp_path: Path) -> None:
    agents = (REFERENCE / "AGENTS.md").read_text(encoding="utf-8")
    rule = (REPO / "presets/mas-stack-nestjs-react/templates/ci-minutes.mdc").read_text(encoding="utf-8")
    stack = (REPO / "presets/mas-stack-nestjs-react/templates/constitution-template-append.md").read_text(encoding="utf-8")
    flow = _agent_flow(agents)
    assert flow == _agent_flow(rule) == _agent_flow(stack)
    for number in range(1, 9):
        assert f"{number}. " in flow
    assert "NO hacer push hasta que el usuario lo indique" in flow
    assert (
        "Excepción para agentes en la nube: hacen push a su rama con el PR en borrador, "
        "solo cuando la funcionalidad está lista o hay un avance que valga la pena, "
        "y nunca lo marcan Ready for review sin el OK del responsable."
    ) in flow
    assert "pnpm verify" in flow
    assert "pnpm lint:fast" in flow and "pnpm typecheck" in flow
    assert "vitest run --changed origin/<rama base>" in flow
    assert "Ready for review solo cuando el usuario lo indique" in flow
    assert "proponer dividirlo" in flow
    assert "pull_request_template.md" in flow
    assert 'commits sueltos de "fix CI"' in flow
    assert "*:Zone.Identifier" in flow
    package = json.loads((REFERENCE / "package.json").read_text(encoding="utf-8"))
    assert "lint:fast" in package["scripts"]
    assert "typecheck" in package["scripts"]
    assert "oxlint" in package["scripts"]["lint:fast"]
    ignored = (REFERENCE / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "*:Zone.Identifier" in ignored
    assert ".env*" in ignored
    assert "!.env.example" in ignored
    assert "dist" in ignored
    assert "build" in ignored
    updater = (REPO / "src/specify_cli/presets/command_update.py").read_text(encoding="utf-8")
    assert "_install_ci_minutes_rule" in updater

    from typer.testing import CliRunner

    from specify_cli import app

    project = tmp_path / "product"
    init = CliRunner().invoke(
        app,
        [
            "init",
            str(project),
            "--integration",
            "cursor-agent",
            "--stack",
            "nestjs-react",
            "--ignore-agent-tools",
            "--script",
            "sh",
            "--skip-external-skills",
            "--non-interactive",
        ],
    )
    assert init.exit_code == 0, init.output
    installed = project / ".cursor" / "rules" / "ci-minutes.mdc"
    installed.write_text("regla vieja\n", encoding="utf-8")
    previous = os.getcwd()
    os.chdir(project)
    try:
        updated = CliRunner().invoke(app, ["preset", "update", "mas-stack-nestjs-react"])
    finally:
        os.chdir(previous)
    assert updated.exit_code == 0, updated.output
    refreshed = installed.read_text(encoding="utf-8")
    assert _agent_flow(refreshed) == flow


def test_d28_12_minimatch_11_is_outside_the_vulnerable_range() -> None:
    workspace = (REFERENCE / "pnpm-workspace.yaml").read_text(encoding="utf-8")
    assert '"minimatch@>=11.0.0 <11.0.7": "11.0.7"' in workspace
    lock = (REFERENCE / "pnpm-lock.yaml").read_text(encoding="utf-8")
    for version in ("11.0.0", "11.0.1", "11.0.2", "11.0.3", "11.0.4", "11.0.5", "11.0.6"):
        assert f"minimatch@{version}:" not in lock
        assert f"minimatch: {version}\n" not in lock
    assert "minimatch: 11.0.7" in lock


def test_d28_13_build_cache_cannot_publish_a_stale_dist() -> None:
    document, _text = _load("ci.yml")
    job = document["jobs"]["prepare"] if "prepare" in document["jobs"] else document["jobs"]["verify"]
    steps = job["steps"]
    names = [step.get("name") for step in steps]
    assert names.index("Caché de builds") < names.index("Build")
    assert names.index("Build") < names.index("Publicar install y build")
    cache = next(step for step in steps if step.get("name") == "Caché de builds")
    key = cache["with"]["key"]
    assert "pnpm-lock.yaml" in key
    assert "apps/**/*.ts" in key
    assert "packages/**/*.ts" in key
    assert "node-26.13.1" in key


def test_d28_14_integration_fails_when_verify_fails() -> None:
    document, text = _load("ci.yml")
    job = document["jobs"]["integration"]
    assert job["needs"] == ["verify", "integration-shard"]
    step = next(step for step in job["steps"] if step.get("name") == "Juntar shards")
    script = step["run"]
    assert 'SHARD_RESULT}" = "skipped"' in script or "SHARD_RESULT" in script
    assert "VERIFY_RESULT" in script
    assert "docs" in script
    assert "PR_DRAFT" in script
    assert '|| test "${{ needs.integration-shard.result }}" = "skipped"' not in text


def test_d28_15_unit_uses_the_same_node_as_the_install() -> None:
    document, _text = _load("ci.yml")
    setup = next(
        step
        for step in document["jobs"]["unit"]["steps"]
        if str(step.get("uses", "")).startswith("actions/setup-node")
    )
    assert setup["with"]["node-version-file"] == ".nvmrc"
    assert setup["with"]["cache"] == "pnpm"


def test_d28_16_diff_coverage_keeps_every_shard_lcov() -> None:
    document, text = _load("ci.yml")
    upload = next(
        step
        for step in document["jobs"]["unit"]["steps"]
        if step.get("name") == "Publicar lcov del shard"
    )
    assert upload["with"]["name"] == "lcov-${{ matrix.shard }}"
    assert "merge-multiple: true" not in text
    measure = next(step for step in document["jobs"]["verify"]["steps"] if step.get("name") == "Medir la cobertura del diff")
    assert "find lcov-shards" in measure["run"]

"""Regresiones del recorte de minutos de CI (1/3). Fallan en main antes de este cambio."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
REFERENCE = REPO / "presets" / "mas-stack-nestjs-react" / "reference"
WORKFLOWS = REFERENCE / ".github" / "workflows"
PUBLISH = {"harness-weekly.yml"}


def _load(name: str) -> tuple[dict, str]:
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    return yaml.safe_load(text), text


def _trigger(document: dict) -> dict:
    trigger = document.get("on", document.get(True))
    assert isinstance(trigger, dict)
    return trigger


def test_d28_01_concurrency_cancels_except_publish() -> None:
    names = sorted(path.name for path in WORKFLOWS.glob("*.yml"))
    assert "harness-weekly.yml" in names
    assert "ci.yml" in names
    for name in names:
        document, text = _load(name)
        if name in PUBLISH:
            assert "publish-metrics:" in text
            assert "cancel-in-progress" not in text
            continue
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


def test_d28_05_docs_skip_and_push_is_light_and_pnpm_is_cached() -> None:
    document, text = _load("ci.yml")
    assert "specs/" in text and "docs/" in text and r"\.md$" in text and r"\.mdx$" in text
    prepare = document["jobs"]["prepare"]
    setup = next(step for step in prepare["steps"] if str(step.get("uses", "")).startswith("actions/setup-node"))
    assert setup["with"]["cache"] == "pnpm"
    assert setup["with"]["node-version-file"] == ".nvmrc"
    assert "github.event_name == 'push'" in document["jobs"]["post-merge"]["if"]
    assert "github.event_name == 'schedule'" in document["jobs"]["post-merge"]["if"]
    assert "github.event_name == 'pull_request'" in document["jobs"]["verify"]["if"]
    trigger = _trigger(document)
    assert trigger["push"]["branches"] == ["testing", "main"]
    assert "pull_request" in trigger


def test_d28_06_visual_is_not_a_pull_request_check() -> None:
    document, text = _load("visual.yml")
    trigger = _trigger(document)
    assert "pull_request" not in trigger
    assert "workflow_dispatch" in trigger
    assert "schedule" in trigger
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
    assert _trigger(document)["schedule"][0]["cron"] == "30 6 * * *"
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

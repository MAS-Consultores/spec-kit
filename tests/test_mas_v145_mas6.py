"""D28-21..26: bugs de CI del preset nestjs-react ya corregidos en generico-reconocimiento."""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
REFERENCE = REPO / "presets" / "mas-stack-nestjs-react" / "reference"


def _run(script: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["node", script, "--self-test"],
        cwd=REFERENCE,
        capture_output=True,
        text=True,
        check=False,
    )


def test_d28_21_push_uses_before_or_testing_not_master() -> None:
    result = _run("scripts/lib/diff-base.mjs")
    assert result.returncode == 0, result.stderr or result.stdout
    assert "diff-base self-test ok" in result.stdout
    source = (REFERENCE / "scripts" / "lib" / "diff-base.mjs").read_text(encoding="utf-8")
    assert "GITHUB_EVENT_BEFORE" in source
    assert "origin/testing" in source
    fetch = (REFERENCE / "scripts" / "fetch-diff-base.mjs").read_text(encoding="utf-8")
    assert "GITHUB_EVENT_BEFORE" in fetch


def test_d28_22_weekly_follows_testing_flow_without_cancelling() -> None:
    text = (REFERENCE / ".github" / "workflows" / "harness-weekly.yml").read_text(encoding="utf-8")
    document = yaml.safe_load(text)
    assert document["concurrency"]["cancel-in-progress"] is False
    assert "workflow_dispatch" in text
    job = document["jobs"]["publish-metrics"]["if"]
    assert "refs/heads/testing" in job
    assert "refs/heads/master" in job
    assert "workflow_dispatch" in job
    ci = (REFERENCE / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "harness-metrics:" in ci
    assert "refs/heads/testing" in ci


def test_d28_23_ci_uploads_harness_telemetry_and_names_the_feature() -> None:
    ci = (REFERENCE / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "name: harness-telemetry" in ci
    assert "retention-days: 7" in ci
    result = _run("scripts/harness-telemetry.mjs")
    assert result.returncode == 0, result.stderr or result.stdout
    feature = (REFERENCE / "scripts" / "lib" / "spec-feature.mjs").read_text(encoding="utf-8")
    assert "skeleton" in feature


def test_d28_24_upgrade_datos_uses_pg_and_fails_when_verify_fails() -> None:
    document = yaml.safe_load((REFERENCE / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    job = document["jobs"]["upgrade-datos"]
    assert "pull_request" in job["if"]
    assert "draft == false" in job["if"]
    assert "push" not in job["if"]
    for name in ("integration", "integration-shard"):
        other = document["jobs"][name]["if"]
        assert "pull_request" in other
        assert "draft == false" in other
        assert "github.event_name == 'push'" not in other
    create = next(step for step in job["steps"] if step["name"] == "Create the upgrade database")
    assert create["working-directory"] == "apps/api"
    assert 'pg from "pg"' in create["run"] or "from \"pg\"" in create["run"]
    gate = next(step for step in job["steps"] if step["name"] == "Exigir verify en código")
    assert "exit 1" in gate["run"]


def test_d28_25_and_26_web_coverage_and_merged_branches() -> None:
    result = _run("scripts/check-diff-coverage.mjs")
    assert result.returncode == 0, result.stderr or result.stdout
    assert "check-diff-coverage self-test ok" in result.stdout
    source = (REFERENCE / "scripts" / "check-diff-coverage.mjs").read_text(encoding="utf-8")
    assert "apps/web/src/" in source
    assert "se omite la cobertura del diff" in source

"""D28-21..26: bugs de CI del preset nestjs-react ya corregidos en generico-reconocimiento."""

from __future__ import annotations

import os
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


def _tokenize_if(expression: str) -> list[str]:
    tokens: list[str] = []
    index = 0
    while index < len(expression):
        char = expression[index]
        if char.isspace():
            index += 1
            continue
        if expression.startswith(("==", "&&", "||"), index):
            tokens.append(expression[index : index + 2])
            index += 2
            continue
        if char in "()":
            tokens.append(char)
            index += 1
            continue
        if char == "'":
            end = expression.index("'", index + 1)
            tokens.append(expression[index : end + 1])
            index = end + 1
            continue
        end = index + 1
        while end < len(expression) and expression[end] not in " \t\n()'":
            if expression.startswith(("==", "&&", "||"), end):
                break
            end += 1
        tokens.append(expression[index:end])
        index = end
    return tokens


def _eval_if(expression: str, context: dict[str, str]) -> bool:
    tokens = _tokenize_if(expression)
    position = 0

    def peek() -> str:
        return tokens[position] if position < len(tokens) else ""

    def take() -> str:
        nonlocal position
        token = tokens[position]
        position += 1
        return token

    def parse_or() -> bool:
        value = parse_and()
        while peek() == "||":
            take()
            right = parse_and()
            value = value or right
        return value

    def parse_and() -> bool:
        value = parse_cmp()
        while peek() == "&&":
            take()
            right = parse_cmp()
            value = value and right
        return value

    def parse_cmp() -> bool:
        if peek() == "(":
            take()
            value = parse_or()
            assert take() == ")"
            return value
        left = take()
        assert take() == "=="
        right = take()
        return _lookup(left, context) == _lookup(right, context)

    value = parse_or()
    assert position == len(tokens), tokens[position:]
    return value


def _lookup(token: str, context: dict[str, str]) -> str:
    if token.startswith("'") and token.endswith("'"):
        return token[1:-1]
    return context[token]


def _weekly_context(**overrides: str) -> dict[str, str]:
    context = {
        "github.event_name": "workflow_run",
        "github.ref": "refs/heads/main",
        "github.repository": "acme/app",
        "github.event.workflow_run.conclusion": "success",
        "github.event.workflow_run.event": "push",
        "github.event.workflow_run.head_branch": "main",
        "github.event.workflow_run.head_repository.full_name": "acme/app",
    }
    context.update(overrides)
    return context


def test_d28_22_weekly_success_still_gates_every_path(tmp_path: Path) -> None:
    text = (REFERENCE / ".github" / "workflows" / "harness-weekly.yml").read_text(encoding="utf-8")
    document = yaml.safe_load(text)
    assert document["concurrency"]["cancel-in-progress"] is False
    trigger = document.get("on", document.get(True))
    assert set(trigger["workflow_run"]["branches"]) == {"main", "testing", "master"}
    expression = document["jobs"]["publish-metrics"]["if"]
    assert "github.ref ==" not in expression

    def runs(**overrides: str) -> bool:
        return _eval_if(expression, _weekly_context(**overrides))

    assert runs(**{"github.event_name": "workflow_dispatch"})
    assert not runs(**{"github.event_name": "schedule", "github.ref": "refs/heads/master"})
    for ref in ("refs/heads/main", "refs/heads/testing", "refs/heads/master"):
        assert not runs(
            **{
                "github.ref": ref,
                "github.event.workflow_run.conclusion": "failure",
                "github.event.workflow_run.head_branch": ref.removeprefix("refs/heads/"),
            }
        )
    for branch in ("main", "testing", "master"):
        assert runs(**{"github.event.workflow_run.head_branch": branch})
    assert not runs(**{"github.event.workflow_run.head_branch": "001-add-login"})
    assert not runs(**{"github.event.workflow_run.event": "pull_request", "github.event.workflow_run.head_branch": "testing"})
    assert not runs(
        **{"github.event.workflow_run.head_repository.full_name": "other/app"}
    )

    merge = next(step["run"] for step in document["jobs"]["publish-metrics"]["steps"] if step["name"] == "Merge runs")
    assert merge.index(': > "$RUNNER_TEMP/jsonl-list.txt"') < merge.index("mapfile")
    # macOS ships Bash 3.2, which has no mapfile. GitHub runs this step on Ubuntu.
    # The stand-in read fails the same way when the list file was never created.
    portable = merge.replace(
        'mapfile -t files < "$RUNNER_TEMP/jsonl-list.txt"\n'
        'node scripts/merge-week-metrics.mjs --out "$RUNNER_TEMP/metrics-out" "${files[@]}"',
        'set --\n'
        'while IFS= read -r line || [ -n "$line" ]; do\n'
        '  [ -n "$line" ] && set -- "$@" "$line"\n'
        'done < "$RUNNER_TEMP/jsonl-list.txt"\n'
        'node scripts/merge-week-metrics.mjs --out "$RUNNER_TEMP/metrics-out" "$@"',
    )
    env = os.environ.copy()
    env["RUNNER_TEMP"] = str(tmp_path)
    result = subprocess.run(["bash", "-c", portable], cwd=REFERENCE, env=env, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "jsonl-list.txt").is_file()
    assert (tmp_path / "metrics-out" / "runs.jsonl").is_file()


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

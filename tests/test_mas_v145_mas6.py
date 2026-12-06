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
        if peek() == "(":
            take()
            assert take() == ")"
            assert left == "always"
            return True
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
    # The create must happen before the read. On 3762925c the create line is absent,
    # so this raises ValueError and the test fails. GitHub runs the step on Ubuntu;
    # the test does not shell out, because Windows CI's bash is a WSL stub and
    # macOS bash 3.2 has no mapfile.
    assert merge.index(': > "$RUNNER_TEMP/jsonl-list.txt"') < merge.index("mapfile")
    list_file = tmp_path / "jsonl-list.txt"
    assert not list_file.exists()
    list_file.write_text("", encoding="utf-8")
    out = tmp_path / "metrics-out"
    result = subprocess.run(
        ["node", "scripts/merge-week-metrics.mjs", "--out", str(out)],
        cwd=REFERENCE,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert list_file.is_file()
    assert (out / "runs.jsonl").is_file()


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


WEB_DIFF = "\n".join(
    [
        "diff --git a/apps/web/src/panel.tsx b/apps/web/src/panel.tsx",
        "--- a/apps/web/src/panel.tsx",
        "+++ b/apps/web/src/panel.tsx",
        "@@ -0,0 +1,2 @@",
        "+export const panel = 1;",
        "+export const ready = 2;",
    ]
)
WEB_LCOV = "SF:apps/web/src/panel.tsx\nDA:1,1\nDA:2,1\nend_of_record\n"


def test_d28_27_web_lcov_is_published_concatenated_and_gates(tmp_path: Path) -> None:
    document = yaml.safe_load((REFERENCE / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    unit = document["jobs"]["unit"]
    affected = next(step for step in unit["steps"] if step["name"] == "Tests afectados")
    assert "--coverage --coverage.provider=v8 --coverage.reporter=lcov" in affected["run"]
    upload = next(step for step in unit["steps"] if step["name"] == "Publicar lcov del shard")
    uploaded = upload["with"]["path"]
    assert "apps/web/coverage/lcov.info" in uploaded
    assert upload["with"]["name"].startswith("lcov-")
    measure = next(step for step in document["jobs"]["verify"]["steps"] if step["name"] == "Medir la cobertura del diff")
    assert "merge-shard-lcov.mjs" in measure["run"]

    shard = tmp_path / "lcov-shards" / "lcov-1" / "apps" / "web" / "coverage"
    shard.mkdir(parents=True)
    (shard / "lcov.info").write_text(WEB_LCOV, encoding="utf-8")
    out = tmp_path / "root"
    merged = subprocess.run(
        ["node", "scripts/merge-shard-lcov.mjs", "--shards", str(tmp_path / "lcov-shards"), "--root", str(out)],
        cwd=REFERENCE,
        capture_output=True,
        text=True,
        check=False,
    )
    assert merged.returncode == 0, merged.stderr
    web_report = out / "apps" / "web" / "coverage" / "lcov.info"
    api_report = out / "apps" / "api" / "coverage" / "lcov.info"
    assert "panel.tsx" in web_report.read_text(encoding="utf-8")
    assert api_report.read_text(encoding="utf-8").strip() == ""

    module_url = (REFERENCE / "scripts" / "check-diff-coverage.mjs").as_uri()
    diff_file = tmp_path / "web.diff"
    diff_file.write_text(WEB_DIFF, encoding="utf-8")
    gated = subprocess.run(
        [
            "node",
            "--input-type=module",
            "-e",
            "\n".join(
                [
                    'import { readFileSync } from "node:fs";',
                    f"import {{ gateReports }} from {module_url!r};",
                    "const api = readFileSync(process.argv[1], 'utf8');",
                    "const web = readFileSync(process.argv[2], 'utf8');",
                    "const diff = readFileSync(process.argv[3], 'utf8');",
                    "const result = gateReports(api, web, diff);",
                    "if (!result.ok) process.exit(1);",
                    'process.stdout.write("diff coverage ok\\n");',
                ]
            ),
            str(api_report),
            str(web_report),
            str(diff_file),
        ],
        cwd=REFERENCE,
        capture_output=True,
        text=True,
        check=False,
    )
    assert gated.returncode == 0, gated.stderr or gated.stdout
    assert "diff coverage ok" in gated.stdout


def test_d28_28_master_push_publishes_from_ci_not_lint_gates() -> None:
    document = yaml.safe_load((REFERENCE / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    expression = document["jobs"]["harness-metrics"]["if"]

    def runs(ref: str, event: str = "push") -> bool:
        return _eval_if(
            expression,
            {
                "github.event_name": event,
                "github.ref": ref,
                "needs.unit.result": "success",
                "needs.verify.result": "success",
            },
        )

    assert runs("refs/heads/testing")
    assert runs("refs/heads/master")
    assert not runs("refs/heads/main")
    assert not runs("refs/heads/001-add-login")
    assert not runs("refs/heads/master", "pull_request")
    lint = yaml.safe_load((REFERENCE / ".github" / "workflows" / "lint-gates.yml").read_text(encoding="utf-8"))
    lint_on = lint.get("on", lint.get(True))
    assert "push" not in lint_on
    trigger = document.get("on", document.get(True))
    assert set(trigger["push"]["branches"]) >= {"testing", "main", "master"}
    weekly = (REFERENCE / ".github" / "workflows" / "harness-weekly.yml").read_text(encoding="utf-8")
    assert "un push de Lint gates" not in weekly


def test_d28_29_dispatch_without_paths_does_not_publish(tmp_path: Path) -> None:
    weekly = yaml.safe_load((REFERENCE / ".github" / "workflows" / "harness-weekly.yml").read_text(encoding="utf-8"))
    push = next(step["run"] for step in weekly["jobs"]["publish-metrics"]["steps"] if step["name"] == "Push the metrics branch")
    assert push.index("--require-publish") < push.index("git push")
    empty = tmp_path / "empty-out"
    wrote = subprocess.run(
        ["node", "scripts/merge-week-metrics.mjs", "--out", str(empty)],
        cwd=REFERENCE,
        capture_output=True,
        text=True,
        check=False,
    )
    assert wrote.returncode == 0, wrote.stderr
    assert (empty / "publish.txt").read_text(encoding="utf-8").strip() == "skip"
    skipped = subprocess.run(
        ["node", "scripts/merge-week-metrics.mjs", "--require-publish", str(empty)],
        cwd=REFERENCE,
        capture_output=True,
        text=True,
        check=False,
    )
    assert skipped.returncode != 0
    sample = tmp_path / "one.jsonl"
    sample.write_text(
        '{"gate":"lint","feature":"a","phase":"ci","at":"2026-11-02T00:00:00Z","ok":true,"round":1,"durationMs":1}\n',
        encoding="utf-8",
    )
    filled = tmp_path / "filled-out"
    kept = subprocess.run(
        ["node", "scripts/merge-week-metrics.mjs", "--out", str(filled), str(sample)],
        cwd=REFERENCE,
        capture_output=True,
        text=True,
        check=False,
    )
    assert kept.returncode == 0, kept.stderr
    assert (filled / "publish.txt").read_text(encoding="utf-8").strip() == "push"
    allowed = subprocess.run(
        ["node", "scripts/merge-week-metrics.mjs", "--require-publish", str(filled)],
        cwd=REFERENCE,
        capture_output=True,
        text=True,
        check=False,
    )
    assert allowed.returncode == 0

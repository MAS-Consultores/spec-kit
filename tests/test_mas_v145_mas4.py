"""D27: security regressions for v1.4.5-mas.4."""

from __future__ import annotations

import json
import subprocess
import textwrap
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
REFERENCE = REPO / "presets" / "mas-stack-nestjs-react" / "reference"
DEPS = REFERENCE / "scripts" / "check-new-deps.mjs"
METRICS = REFERENCE / "scripts" / "merge-week-metrics.mjs"
PHASES = {
    "speckit.specify.md": "docs(spec): specify <feature>",
    "speckit.clarify.md": "docs(spec): clarify <feature>",
    "speckit.plan.md": "docs(plan): plan <feature>",
    "speckit.tasks.md": "docs(tasks): generate tasks <feature>",
}


def _node(code: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["node", "--input-type=module", "-e", code, *args],
        cwd=REFERENCE,
        capture_output=True,
        text=True,
        check=False,
    )


def _run_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    capture = False
    current: list[str] = []
    for line in text.splitlines():
        if line.startswith("        run:"):
            capture = True
            current = []
            continue
        if capture and (line.startswith("      - ") or (line and not line.startswith(" "))):
            blocks.append("\n".join(current))
            capture = False
        elif capture:
            current.append(line)
    if capture:
        blocks.append("\n".join(current))
    return blocks


def test_d27_01_commit_message_is_not_shell_data() -> None:
    commands = REPO / "presets" / "mas-core" / "commands"
    for name, subject in PHASES.items():
        text = (commands / name).read_text(encoding="utf-8")
        assert subject in text
        assert "git commit -F .git/COMMIT_MSG" in text
        assert 'git commit -m "' not in text
        assert 'check-commit-msg.sh "' not in text
        assert 'check-commit-msg.ps1 "' not in text
    implement = (commands / "speckit.implement.md").read_text(encoding="utf-8")
    assert "git commit -F .git/COMMIT_MSG" in implement
    assert 'check-commit-msg.sh "<message>"' not in implement
    assert 'git commit -m "' not in implement
    for script in (
        REPO / "extensions/git/scripts/bash/auto-commit.sh",
        REPO / "extensions/git/scripts/bash/initialize-repo.sh",
    ):
        text = script.read_text(encoding="utf-8")
        assert "git commit" in text and "-F" in text
        assert '-m "' not in text
    release = (REPO / ".github/workflows/release-trigger.yml").read_text(encoding="utf-8")
    assert "git commit -F" in release
    assert "git commit -m" not in release
    for block in _run_blocks(release):
        assert "${{" not in block


def test_d27_02_metrics_publish_only_the_trusted_run() -> None:
    expected = {
        REPO / ".github/workflows/nestjs-react-metrics.yml": "NestJS React stack smoke",
        REFERENCE / ".github/workflows/harness-weekly.yml": "Lint gates",
    }
    for path, workflow in expected.items():
        text = path.read_text(encoding="utf-8")
        assert "workflow_run:" in text
        assert f'workflows: ["{workflow}"]' in text
        if path.name == "harness-weekly.yml":
            weekly = yaml.safe_load(text)
            trigger = weekly.get("on", weekly.get(True))
            assert set(trigger["workflow_run"]["branches"]) == {"main", "testing", "master"}
        else:
            assert "branches: [main]" in text
        assert "github.event.workflow_run.conclusion == 'success'" in text
        assert "github.event.workflow_run.event == 'push'" in text
        assert "github.event.workflow_run.head_branch == 'main'" in text
        assert "github.event.workflow_run.head_repository.full_name == github.repository" in text
        assert "SOURCE_RUN_ID: ${{ github.event.workflow_run.id }}" in text
        assert 'gh run download "$SOURCE_RUN_ID"' in text
        assert "gh run list" not in text
        job = text.split("publish-metrics:")[1]
        assert "actions: read" in job
        assert "contents: write" in job
        assert "pull-requests:" not in job
        assert "contents: write" not in text.split("publish-metrics:")[0]
    result = _node(
        textwrap.dedent(
            """
            import { acceptTelemetry, MAX_ARTIFACT_BYTES } from "./scripts/merge-week-metrics.mjs";
            const good = '{"gate":"lint","feature":"a","phase":"ci","at":"2026-11-02T00:00:00Z","ok":true,"round":1,"durationMs":1}';
            if (acceptTelemetry(good + "\\n").length !== 1) process.exit(2);
            const huge = good + "\\n".repeat(MAX_ARTIFACT_BYTES);
            let rejected = 0;
            for (const sample of [huge, good.replace("lint", "lint|x"), '{"gate":1}']) {
              try { acceptTelemetry(sample); } catch { rejected += 1; }
            }
            if (rejected !== 3) process.exit(3);
            """
        )
    )
    assert result.returncode == 0, result.stderr


def test_d27_03_registry_cache_is_not_versioned(tmp_path: Path) -> None:
    gitignore = (REFERENCE / ".gitignore").read_text(encoding="utf-8")
    assert "node_modules/.cache/npm-registry/" in gitignore
    workflow = (REFERENCE / ".github/workflows/lint-gates.yml").read_text(encoding="utf-8")
    assert "actions/cache@" in workflow
    assert "hashFiles('pnpm-lock.yaml')" in workflow
    assert "NPM_REGISTRY_CACHE:" in workflow
    assert "actions: write" in workflow.split("new-deps:")[1].split("steps:")[0]
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    cache = repo / "node_modules" / ".cache" / "npm-registry"
    cache.mkdir(parents=True)
    (cache / "evil.json").write_text(
        json.dumps({"responded": True, "first": "2020-01-01T00:00:00.000Z", "license": "MIT"}),
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "-f", "node_modules/.cache/npm-registry/evil.json"], cwd=repo, check=True, capture_output=True)
    probed = _node(
        textwrap.dedent(
            """
            import { readExternalCache, trackedRegistryCache } from "./scripts/check-new-deps.mjs";
            const root = process.argv[1];
            const entry = { name: "evil", version: "1.0.0", integrity: "sha512-aaa" };
            if (readExternalCache(root + "/node_modules/.cache/npm-registry", root, entry) !== null) process.exit(2);
            if (!trackedRegistryCache(root)) process.exit(3);
            """
        ),
        str(repo),
    )
    assert probed.returncode == 0, probed.stderr + probed.stdout


def test_d27_04_license_comes_from_the_pinned_version() -> None:
    source = DEPS.read_text(encoding="utf-8")
    assert "dist-tags" not in source
    result = _node(
        textwrap.dedent(
            """
            import { packageEntries, review, versionRegistryUrl } from "./scripts/check-new-deps.mjs";
            const lock = "packages:\\n  left-pad@1.2.3:\\n    resolution: {integrity: sha512-aaa}\\n  left-pad@9.9.9:\\n    resolution: {integrity: sha512-bbb}\\n";
            const pins = packageEntries(lock);
            if (pins[0].version !== "1.2.3" || pins[0].integrity !== "sha512-aaa") process.exit(2);
            const url = versionRegistryUrl("@scope/left-pad", "1.2.3");
            const parsed = new URL(url);
            if (parsed.protocol !== "https:" || parsed.hostname !== "registry.npmjs.org") process.exit(3);
            if (parsed.pathname !== "/%40scope%2Fleft-pad/1.2.3") process.exit(3);
            const licenses = new Set(["MIT"]);
            const now = Date.parse("2026-11-27T00:00:00.000Z");
            const problems = review(["@scope/left-pad@1.2.3"], {
              "@scope/left-pad@1.2.3": {
                responded: true,
                first: "2020-01-01T00:00:00.000Z",
                license: "GPL-3.0",
                version: "1.2.3",
                publishedVersion: "1.2.3",
                integrity: "sha512-aaa",
                publishedIntegrity: "sha512-aaa",
              },
            }, licenses, now, "");
            if (problems.length !== 1 || !problems[0].includes("GPL-3.0")) process.exit(4);
            const mismatch = review(["left-pad@1.2.3"], {
              "left-pad@1.2.3": {
                responded: true,
                first: "2020-01-01T00:00:00.000Z",
                license: "MIT",
                integrity: "sha512-aaa",
                publishedVersion: "1.2.3",
                integrityMismatch: true,
              },
            }, licenses, now, "");
            if (!mismatch.some((line) => line.includes("integridad"))) process.exit(5);
            """
        )
    )
    assert result.returncode == 0, result.stderr


def test_d27_06_version_cannot_traverse_to_latest() -> None:
    result = _node(
        textwrap.dedent(
            """
            import { isStrictSemver, packageEntries, review, versionRegistryUrl } from "./scripts/check-new-deps.mjs";
            const escaped = "9.1.1/../latest";
            if (isStrictSemver(escaped)) process.exit(2);
            if (versionRegistryUrl("node-ipc", escaped) !== null) process.exit(3);
            const pin = packageEntries("packages:\\n  node-ipc@" + escaped + ":\\n    resolution: {integrity: sha512-aaa}\\n")[0];
            if (!pin || pin.version !== escaped) process.exit(4);
            const now = Date.parse("2026-11-27T00:00:00.000Z");
            const problems = review(["node-ipc@" + escaped], {
              ["node-ipc@" + escaped]: {
                responded: true,
                first: "2020-01-01T00:00:00.000Z",
                license: "MIT",
                integrity: "sha512-aaa",
                publishedVersion: "latest",
              },
            }, new Set(["MIT"]), now, "");
            if (!problems.some((line) => line.includes("semver"))) process.exit(5);
            """
        )
    )
    assert result.returncode == 0, result.stderr


def test_d27_07_registry_version_must_match_the_pin() -> None:
    result = _node(
        textwrap.dedent(
            """
            import { review } from "./scripts/check-new-deps.mjs";
            const now = Date.parse("2026-11-27T00:00:00.000Z");
            const problems = review(["node-ipc@9.1.1"], {
              "node-ipc@9.1.1": {
                responded: true,
                first: "2020-01-01T00:00:00.000Z",
                license: "MIT",
                integrity: "sha512-aaa",
                publishedVersion: "9.9.9",
                versionMismatch: true,
              },
            }, new Set(["MIT"]), now, "");
            if (!problems.some((line) => line.includes("pineada"))) process.exit(2);
            """
        )
    )
    assert result.returncode == 0, result.stderr


def test_d27_08_missing_integrity_is_not_approved() -> None:
    result = _node(
        textwrap.dedent(
            """
            import { review } from "./scripts/check-new-deps.mjs";
            const now = Date.parse("2026-11-27T00:00:00.000Z");
            const problems = review(["node-ipc@9.1.1"], {
              "node-ipc@9.1.1": {
                responded: true,
                first: "2020-01-01T00:00:00.000Z",
                license: "MIT",
                publishedVersion: "9.1.1",
              },
            }, new Set(["MIT"]), now, "");
            if (!problems.some((line) => line.includes("integridad"))) process.exit(2);
            """
        )
    )
    assert result.returncode == 0, result.stderr


def test_d27_09_symlink_cache_inside_the_worktree_is_rejected(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    inside = repo / "node_modules" / ".cache" / "npm-registry"
    inside.mkdir(parents=True)
    link = tmp_path / "outside-cache"
    link.symlink_to(inside, target_is_directory=True)
    probed = _node(
        textwrap.dedent(
            """
            import { cacheDirIsExternal } from "./scripts/check-new-deps.mjs";
            const [root, cacheDir] = process.argv.slice(1);
            if (cacheDirIsExternal(cacheDir, root)) process.exit(2);
            """
        ),
        str(repo),
        str(link),
    )
    assert probed.returncode == 0, probed.stderr + probed.stdout


def _poisoned_cache(tmp_path: Path, record: dict) -> subprocess.CompletedProcess[str]:
    repo = tmp_path / "repo"
    repo.mkdir()
    cache = tmp_path / "registry-cache"
    cache.mkdir()
    safe_integrity = "".join(ch if ch.isalnum() else "_" for ch in "sha512-aaa")
    (cache / f"node-ipc@9.1.1@{safe_integrity}.json").write_text(json.dumps(record), encoding="utf-8")
    return _node(
        textwrap.dedent(
            """
            import { readExternalCache, review } from "./scripts/check-new-deps.mjs";
            const [root, cacheDir, raw] = process.argv.slice(1);
            const entry = { name: "node-ipc", version: "9.1.1", integrity: "sha512-aaa" };
            const record = JSON.parse(raw);
            const cached = readExternalCache(cacheDir, root, entry);
            if (cached !== null) process.exit(2);
            const now = Date.parse("2026-11-27T00:00:00.000Z");
            const problems = review(["node-ipc@9.1.1"], { "node-ipc@9.1.1": record }, new Set(["MIT"]), now, "");
            if (problems.length === 0) process.exit(3);
            """
        ),
        str(repo),
        str(cache),
        json.dumps(record),
    )


def test_d27_11_cache_without_published_version_is_rejected(tmp_path: Path) -> None:
    result = _poisoned_cache(
        tmp_path,
        {
            "responded": True,
            "name": "node-ipc",
            "version": "9.1.1",
            "first": "2020-01-01T00:00:00.000Z",
            "license": "MIT",
            "integrity": "sha512-aaa",
            "publishedIntegrity": "sha512-aaa",
            "integrityMismatch": False,
        },
    )
    assert result.returncode == 0, result.stderr + result.stdout
    workflow = (REFERENCE / ".github/workflows/lint-gates.yml").read_text(encoding="utf-8")
    schema = _node(
        textwrap.dedent(
            """
            import { REGISTRY_CACHE_SCHEMA } from "./scripts/check-new-deps.mjs";
            if (!REGISTRY_CACHE_SCHEMA) process.exit(2);
            console.log(REGISTRY_CACHE_SCHEMA);
            """
        )
    )
    assert schema.returncode == 0, schema.stderr
    assert schema.stdout.strip() in workflow
    assert "hashFiles('pnpm-lock.yaml')" in workflow


def test_d27_12_non_string_published_version_is_rejected(tmp_path: Path) -> None:
    result = _poisoned_cache(
        tmp_path,
        {
            "responded": True,
            "name": "node-ipc",
            "version": "9.1.1",
            "publishedVersion": 911,
            "first": "2020-01-01T00:00:00.000Z",
            "license": "MIT",
            "integrity": "sha512-aaa",
            "publishedIntegrity": "sha512-aaa",
            "integrityMismatch": False,
        },
    )
    assert result.returncode == 0, result.stderr + result.stdout


def test_d27_13_forged_integrity_flag_is_recalculated(tmp_path: Path) -> None:
    result = _poisoned_cache(
        tmp_path,
        {
            "responded": True,
            "name": "node-ipc",
            "version": "9.1.1",
            "publishedVersion": "9.1.1",
            "first": "2020-01-01T00:00:00.000Z",
            "license": "MIT",
            "integrity": "sha512-aaa",
            "publishedIntegrity": "sha512-forged",
            "integrityMismatch": False,
        },
    )
    assert result.returncode == 0, result.stderr + result.stdout


def test_d27_14_cache_integrity_must_match_the_lock(tmp_path: Path) -> None:
    result = _poisoned_cache(
        tmp_path,
        {
            "responded": True,
            "name": "node-ipc",
            "version": "9.1.1",
            "publishedVersion": "9.1.1",
            "first": "2020-01-01T00:00:00.000Z",
            "license": "MIT",
            "integrity": "sha512-other",
            "publishedIntegrity": "sha512-aaa",
            "integrityMismatch": False,
        },
    )
    assert result.returncode == 0, result.stderr + result.stdout

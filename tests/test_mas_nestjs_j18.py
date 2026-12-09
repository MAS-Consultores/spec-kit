"""J18: Nest e2e job the constitution requires, @critical collection (B5), upgrade-on-data listing (B3)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
PRESET = REPO / "presets" / "mas-stack-nestjs-react"
REFERENCE = PRESET / "reference"
WORKFLOWS = REFERENCE / ".github" / "workflows"


def _steps(workflow: str, job: str) -> list[dict]:
    data = yaml.safe_load((WORKFLOWS / workflow).read_text(encoding="utf-8"))
    return data["jobs"][job]["steps"]


def test_j18_e2e_full_job_matches_the_constitution() -> None:
    data = yaml.safe_load((WORKFLOWS / "e2e.yml").read_text(encoding="utf-8"))
    job = data["jobs"]["e2e-full"]
    assert job["services"]["postgres"]["image"].startswith("postgres:")
    assert job["env"]["DATABASE_URL"] != job["env"]["SEED_DATABASE_URL"]
    run = "\n".join(step.get("run", "") for step in job["steps"])
    for needle in (
        "pnpm db:generate",
        "prisma migrate deploy",
        'grep -q "No migration found"',
        "pnpm db:seed",
        "node apps/api/dist/main.js",
        "/api/v1/health",
        'test "$code" = 200',
        "pnpm test:e2e:api",
        "pnpm test:e2e:mcp",
        "pnpm test:e2e:web",
    ):
        assert needle in run, needle
    order = [run.index(n) for n in ("prisma migrate deploy", "pnpm db:seed", "node apps/api/dist/main.js", "pnpm test:e2e:api", "pnpm test:e2e:web")]
    assert order == sorted(order)
    text = (WORKFLOWS / "e2e.yml").read_text(encoding="utf-8")
    assert "upload-artifact" not in text and "continue-on-error" not in text
    constitution = (PRESET / "templates" / "constitution-template-append.md").read_text(encoding="utf-8")
    assert "CI MUST include a job with a clean Postgres service" in constitution


def test_j18_critical_specs_are_collected_anywhere_under_e2e() -> None:
    config = (REFERENCE / "apps" / "web" / "playwright.critical.config.ts").read_text(encoding="utf-8")
    assert 'testDir: "./e2e/critical"' not in config
    assert 'testDir: "./e2e"' in config and "grep: /@critical/" in config
    assert 'testIgnore: ["**/visual/**"]' in config
    assert 'import base from "./playwright.config"' in config, "same servers and global setup as the full suite"
    for key in ("screenshot", "video", "trace"):
        assert f'{key}: "off"' in config
    # The specs run in the e2e-shard matrix; the e2e-critical job only joins the shards.
    steps = _steps("e2e-critical.yml", "e2e-shard")
    run = "\n".join(step.get("run", "") for step in steps)
    assert "prisma migrate deploy" in run and "pnpm db:seed" in run
    assert "--config playwright.critical.config.ts --grep @critical" in run
    data = yaml.safe_load((WORKFLOWS / "e2e-critical.yml").read_text(encoding="utf-8"))
    assert "postgres" in data["jobs"]["e2e-shard"]["services"]


def test_j18_upgrade_on_data_lists_base_migrations(tmp_path: Path) -> None:
    source = (REFERENCE / "scripts" / "upgrade-on-data.mjs").read_text(encoding="utf-8")
    assert 'git(["ls-tree", "-d", "--name-only", ref, `${rel}/`])' in source
    repo = tmp_path / "repo"
    migrations = repo / "apps" / "api" / "prisma" / "migrations"
    for name in ("20260101000000_init", "20260102000000_users"):
        (migrations / name).mkdir(parents=True)
        (migrations / name / "migration.sql").write_text("SELECT 1;\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=a@b.c", "-c", "user.name=a", "commit", "-qm", "base"], check=True)
    rel = "apps/api/prisma/migrations"
    listed = subprocess.run(["git", "-C", str(repo), "ls-tree", "-d", "--name-only", "HEAD", f"{rel}/"],
                            capture_output=True, text=True, check=True).stdout.split()
    assert [line.rsplit("/", 1)[-1] for line in listed] == ["20260101000000_init", "20260102000000_users"]

def test_j18_api_e2e_collects_feature_specs() -> None:
    """B6: test:e2e uses the vitest.e2e include glob so a feature's new *.e2e.ts is collected; MCP stays on its own script."""
    scripts = json.loads((REFERENCE / "apps" / "api" / "package.json").read_text(encoding="utf-8"))["scripts"]
    e2e = scripts["test:e2e"]
    assert "--config vitest.e2e.ts" in e2e
    assert "test/api.e2e.ts" not in e2e and "test/throttle.e2e.ts" not in e2e
    assert "--exclude test/mcp.e2e.ts" in e2e
    assert "test/mcp.e2e.ts" in scripts["test:mcp"]
    config = (REFERENCE / "apps" / "api" / "vitest.e2e.ts").read_text(encoding="utf-8")
    assert 'include: ["test/**/*.e2e.ts"]' in config


"""D23: code and pull request hygiene on every MAS stack."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess

import yaml
from pathlib import Path

import pytest
from typer.testing import CliRunner

from specify_cli import app
from tests.conftest import HAS_BASH

REPO = Path(__file__).resolve().parents[1]
STACKS = (
    "cakephp2-mysql",
    "moodle3",
    "moodle5-plugin",
    "moodle5-portal",
    "laravel-inertia-react",
    "nestjs-react",
)
BASH = REPO / "presets/mas-core/scripts/bash"
PS = REPO / "presets/mas-core/scripts/powershell"
TS_SKILL = REPO / "presets/mas-stack-nestjs-react/skills/clean-code-typescript/SKILL.md"


def _init(project: Path, stack: str) -> None:
    result = CliRunner().invoke(
        app,
        [
            "init",
            str(project),
            "--integration",
            "cursor-agent",
            "--stack",
            stack,
            "--ignore-agent-tools",
            "--script",
            "sh",
            "--skip-external-skills",
            "--non-interactive",
        ],
        catch_exceptions=False,
    )
    assert result.exit_code == 0, result.output


@pytest.fixture(scope="module")
def projects(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    root = tmp_path_factory.mktemp("d23")
    created: dict[str, Path] = {}
    for stack in STACKS:
        project = root / stack
        _init(project, stack)
        created[stack] = project
    return created


_PS_FLAGS = {
    "config": "Config",
    "numstat": "Numstat",
    "names": "Names",
    "diff": "Diff",
    "root": "Root",
    "mode": "Mode",
    "findings": "Findings",
    "baseline": "Baseline",
    "labels": "Labels",
    "body": "Body",
    "base": "Base",
    "head": "Head",
    "title": "Title",
    "deleted": "Deleted",
    "promotion": "Promotion",
    "evidence": "Evidence",
}


def _powershell() -> str | None:
    for candidate in ("powershell", "pwsh"):
        found = shutil.which(candidate)
        if found:
            return found
    return None


def _bash(*args: str) -> subprocess.CompletedProcess[str]:
    """Run the bash check, or its PowerShell twin when bash is the WSL stub.

    ``requires_bash`` probes bare ``bash``. On Windows that probe hits the WSL
    launcher, so the same condition skips here unless a ``.ps1`` twin exists.
    """
    script = Path(args[0])
    if not HAS_BASH:
        twin = PS / f"{script.stem}.ps1"
        shell = _powershell()
        if twin.is_file() and shell:
            ps_args: list[str] = []
            rest = list(args[1:])
            index = 0
            while index < len(rest):
                token = rest[index]
                if token.startswith("--"):
                    flag = _PS_FLAGS[token[2:]]
                    if token in ("--promotion", "--evidence"):
                        ps_args.append(f"-{flag}")
                        index += 1
                        continue
                    ps_args.extend([f"-{flag}", rest[index + 1]])
                    index += 2
                    continue
                ps_args.append(token)
                index += 1
            return subprocess.run(
                [shell, "-NoProfile", "-File", str(twin), *ps_args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        pytest.skip("working bash not available")
    return subprocess.run(["bash", *args], capture_output=True, text=True, check=False)


def _ps(script: str, *args: str) -> subprocess.CompletedProcess[str] | None:
    if shutil.which("pwsh") is None:
        return None
    return subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(PS / script), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def test_d23_01_constitution_xii_and_xiii(projects: dict[str, Path]) -> None:
    for stack, project in projects.items():
        text = (project / ".specify/memory/constitution.md").read_text(encoding="utf-8")
        assert "### XII. Higiene de código y PRs" in text, stack
        assert "recomendado; aplica criterio" in text, stack
        assert "### XIII. Código limpio" in text, stack
        assert "**Version**: 1.9.0" in text, stack


def test_d23_02_pr_template_and_ci(projects: dict[str, Path]) -> None:
    for stack, project in projects.items():
        body = (project / ".github/pull_request_template.md").read_text(encoding="utf-8")
        assert "Plantilla recomendada" in body, stack
        for heading in ("Qué y por qué", "Spec/tarea", "Cómo se validó", "Riesgos/rollback", "Fuera de alcance"):
            assert heading in body, stack
        workflow = (project / ".specify/templates/ci/pr-hygiene.yml").read_text(encoding="utf-8")
        assert "contents: read" in workflow, stack
        assert "edited" in workflow, stack
        assert "check-pr-body.sh" in workflow, stack
        assert "check-commit-msg" not in workflow, stack


def test_d23_03_pr_body_sections(tmp_path: Path) -> None:
    good = _write(
        tmp_path / "good.md",
        "\n".join([
            "## Qué y por qué",
            "el login fallaba",
            "## Spec/tarea",
            "specs/001-login",
            "## Cómo se validó",
            "phpunit en verde",
            "## Riesgos/rollback",
            "revertir el commit",
            "## Fuera de alcance",
            "facturación",
            "",
        ]),
    )
    rabbit = _write(
        tmp_path / "rabbit.md",
        "\n".join([
            "## Qué y por qué",
            "<!-- coderabbit -->",
            "resumen automático",
            "<!-- /coderabbit -->",
            "## Spec/tarea",
            "specs/001-login",
            "## Cómo se validó",
            "phpunit",
            "## Riesgos/rollback",
            "revertir",
            "## Fuera de alcance",
            "nada",
            "",
        ]),
    )
    promo = _write(tmp_path / "promo.md", "## Qué y por qué\nfalta el resto\n")
    ok = _bash(str(BASH / "check-pr-body.sh"), str(good))
    assert ok.returncode == 0, ok.stderr
    warned = _bash(str(BASH / "check-pr-body.sh"), str(rabbit))
    assert warned.returncode == 0, warned.stderr
    assert "INFORMA" in warned.stderr
    info = _bash(str(BASH / "check-pr-body.sh"), "--promotion", str(promo))
    assert info.returncode == 0, info.stderr
    assert "INFORMA" in info.stderr
    ps_bad = _ps("check-pr-body.ps1", str(rabbit))
    if ps_bad is not None:
        assert ps_bad.returncode == 0
        assert "INFORMA" in ps_bad.stderr
    bare = _write(tmp_path / "bare.md", "## Qué y por qué\nsolo el motivo\n")
    blocked = _bash(str(BASH / "check-pr-body.sh"), "--evidence", str(bare))
    assert blocked.returncode != 0
    assert "valid" in blocked.stderr
    assert "Riesgos/rollback" in blocked.stderr
    covered = _write(
        tmp_path / "covered.md",
        "## Cómo se validó\nphpunit\n## Riesgos/rollback\nrevertir\n",
    )
    allowed = _bash(str(BASH / "check-pr-body.sh"), "--evidence", str(covered))
    assert allowed.returncode == 0, allowed.stderr
    workflow = (REPO / "presets/mas-core/templates/ci/pr-hygiene.yml").read_text(encoding="utf-8")
    assert "--evidence" in workflow
    assert "upgrade" in workflow.lower() or "Upgrade" in workflow


def test_d23_04_commit_validator_stays_mas2(tmp_path: Path) -> None:
    """Conventional Commits from mas.2 is unchanged, including the Merge prefix."""
    script = str(BASH / "check-commit-msg.sh")
    loose = _bash(script, "Merge 001-x")
    assert loose.returncode == 0, loose.stderr
    workflow = (REPO / "presets/mas-core/templates/ci/conventional-commits.yml").read_text(encoding="utf-8")
    assert "--title" not in workflow
    body = _write(tmp_path / "body.md", "## Qué y por qué\nsolo esto\n")
    warned = _bash(str(BASH / "check-pr-body.sh"), "--title", "Update", str(body))
    assert warned.returncode == 0, warned.stderr
    assert "INFORMA" in warned.stderr


def test_d23_05_generic_titles_inform(tmp_path: Path) -> None:
    body = _write(tmp_path / "body.md", "x\n")
    script = str(BASH / "check-pr-body.sh")
    generic = _bash(script, "--title", "feat(api): Update", str(body))
    assert generic.returncode == 0, generic.stderr
    assert "INFORMA" in generic.stderr
    short = _bash(script, "--title", "Fix12", str(body))
    assert short.returncode == 0, short.stderr
    assert "INFORMA" in short.stderr
    ok = _bash(script, "--title", "chore(release): promover testing a master (#12)", str(body))
    assert ok.returncode == 0, ok.stderr
    assert "título genérico" not in ok.stderr
    ps_ok = _ps("check-pr-body.ps1", "-Title", "feat(api): Update", str(body))
    if ps_ok is not None:
        assert ps_ok.returncode == 0, ps_ok.stderr
        assert "INFORMA" in ps_ok.stderr
    commit = str(BASH / "check-commit-msg.sh")
    generic_commit = _bash(commit, "feat: update")
    assert generic_commit.returncode == 0, generic_commit.stderr
    assert "INFORMA" in generic_commit.stderr
    real_fix = _bash(commit, "fix: add login form")
    assert real_fix.returncode == 0, real_fix.stderr
    assert "INFORMA" not in real_fix.stderr
    broken = _bash(commit, "Update")
    assert broken.returncode != 0


def test_d23_06_junk_and_certificates(tmp_path: Path) -> None:
    names = _write(
        tmp_path / "names.txt",
        ".DS_Store\napp.log\nsecrets/cert.pem\nTest/Fixture/sample.pem\n",
    )
    result = _bash(str(BASH / "check-junk-files.sh"), "--names", str(names))
    assert result.returncode != 0
    assert "cert.pem" in result.stderr
    assert "sample.pem" not in result.stderr
    ps = _ps("check-junk-files.ps1", "-Names", str(names))
    if ps is not None:
        assert ps.returncode != 0


def test_d23_06b_folder_placeholders_are_not_data(tmp_path: Path) -> None:
    """.gitignore/.gitkeep/empty keep a data folder in git; real data under the same path still blocks."""
    config = _write(tmp_path / "h.yml", "data_paths:\n  - \"storage/app/\"\n  - \"app/tmp/\"\n")
    ok = _write(
        tmp_path / "ok.txt",
        "storage/app/.gitignore\nstorage/app/public/.gitignore\napp/tmp/cache/models/empty\napp/tmp/logs/.gitkeep\n",
    )
    bad = _write(tmp_path / "bad.txt", "storage/app/clientes.json\napp/tmp/cache/models/dump.php\n")
    passed = _bash(str(BASH / "check-junk-files.sh"), "--config", str(config), "--names", str(ok))
    assert passed.returncode == 0, passed.stderr
    blocked = _bash(str(BASH / "check-junk-files.sh"), "--config", str(config), "--names", str(bad))
    assert blocked.returncode != 0
    assert "clientes.json" in blocked.stderr and "dump.php" in blocked.stderr
    ps_ok = _ps("check-junk-files.ps1", "-Config", str(config), "-Names", str(ok))
    if ps_ok is not None:
        assert ps_ok.returncode == 0, ps_ok.stderr
        ps_bad = _ps("check-junk-files.ps1", "-Config", str(config), "-Names", str(bad))
        assert ps_bad is not None and ps_bad.returncode != 0


def test_d23_07_size_budget(tmp_path: Path) -> None:
    """Own-code size only warns (t39u): 800+ lines never fail, in warn or block mode."""
    numstat = _write(tmp_path / "numstat.txt", "4000\t0\tsrc/App.php\n4000\t0\tvendor/lib.php\n")
    for mode in ("warn", "block"):
        config = _write(
            tmp_path / f"{mode}.yml",
            f"h4_mode: {mode}\nown_code_warn: 800\nown_code_block: 1500\nsize_excludes:\n  - vendor/\n",
        )
        result = _bash(str(BASH / "check-pr-size.sh"), "--config", str(config), "--numstat", str(numstat))
        assert result.returncode == 0, (mode, result.stderr)
        # Without a usable bash (Windows) the helper falls back to the .ps1 twin, which prints ASCII.
        assert "AVISO: 4000 líneas propias (umbral 800)" in result.stderr or "AVISO: 4000 lineas propias (umbral 800)" in result.stderr, mode
        assert "no bloquea" in result.stderr, mode
        assert "BLOQUEA" not in result.stderr, mode
        ps = _ps("check-pr-size.ps1", "-Config", str(config), "-Numstat", str(numstat))
        if ps is not None:
            assert ps.returncode == 0, (mode, ps.stderr)
            assert "4000" in ps.stderr and "no bloquea" in ps.stderr, mode


def test_d23_07b_second_spec_still_blocks(tmp_path: Path) -> None:
    """One spec per PR stays blocking in block mode; the message names the rule and the escape."""
    config = _write(tmp_path / "block.yml", "h4_mode: block\nown_code_warn: 800\nsize_excludes:\n  - vendor/\n")
    numstat = _write(
        tmp_path / "numstat.txt",
        "10\t0\tspecs/001-a/spec.md\n10\t0\tspecs/002-b/spec.md\n10\t0\tsrc/App.php\n",
    )
    blocked = _bash(str(BASH / "check-pr-size.sh"), "--config", str(config), "--numstat", str(numstat))
    assert blocked.returncode == 1
    assert "BLOQUEA: el PR toca 2 specs" in blocked.stderr
    assert "pr-grande-justificado" in blocked.stderr
    body = _write(tmp_path / "body.md", "motivo pr-grande\n")
    allowed = _bash(
        str(BASH / "check-pr-size.sh"), "--config", str(config), "--numstat", str(numstat),
        "--labels", "pr-grande-justificado", "--body", str(body),
    )
    assert allowed.returncode == 0, allowed.stderr
    ps = _ps("check-pr-size.ps1", "-Config", str(config), "-Numstat", str(numstat))
    if ps is not None:
        assert ps.returncode == 1
        assert "BLOQUEA" in ps.stderr


def test_d23_08_tests_in_diff(tmp_path: Path) -> None:
    numstat = _write(tmp_path / "numstat.txt", "400\t0\tsrc/App.php\n")
    legacy = _write(
        tmp_path / "legacy.yml",
        "harness: false\ntest_line_threshold: 300\ntest_globs:\n  - '*Test.php'\nsize_excludes:\n  - vendor/\n",
    )
    info = _bash(str(BASH / "check-tests-in-diff.sh"), "--config", str(legacy), "--numstat", str(numstat))
    assert info.returncode == 0
    assert "INFORMA" in info.stderr
    harness = _write(tmp_path / "harness.yml", "harness: true\ntest_line_threshold: 300\ntest_globs:\n  - '*.spec.ts'\nsize_excludes:\n  - vendor/\n")
    bad = _bash(str(BASH / "check-tests-in-diff.sh"), "--config", str(harness), "--numstat", str(numstat))
    assert bad.returncode != 0


def test_d23_08c_binary_numstat_counts_as_zero(tmp_path: Path) -> None:
    """git numstat prints '-' for binary files; both checks must not crash on it (bash and PowerShell)."""
    numstat = _write(
        tmp_path / "numstat.txt",
        "-\t-\tpublic/logo.png\n400\t0\tsrc/App.php\n-\t-\tsrc/font.woff2\n120\t0\tsrc/App.spec.ts\n",
    )
    config = _write(
        tmp_path / "bin.yml",
        "h4_mode: block\nharness: true\nown_code_warn: 800\ntest_line_threshold: 300\ntest_globs:\n  - *.spec.ts\nsize_excludes:\n  - vendor/\n",
    )
    size = _bash(str(BASH / "check-pr-size.sh"), "--config", str(config), "--numstat", str(numstat))
    assert size.returncode == 0, size.stderr
    assert "operand expected" not in size.stderr and "integer expression" not in size.stderr
    tests = _bash(str(BASH / "check-tests-in-diff.sh"), "--config", str(config), "--numstat", str(numstat))
    assert tests.returncode == 0, tests.stderr
    assert "operand expected" not in tests.stderr and "integer expression" not in tests.stderr
    only_bin = _write(tmp_path / "only-bin.txt", "-\t-\tpublic/logo.png\n")
    assert _bash(str(BASH / "check-pr-size.sh"), "--config", str(config), "--numstat", str(only_bin)).returncode == 0
    assert _bash(str(BASH / "check-tests-in-diff.sh"), "--config", str(config), "--numstat", str(only_bin)).returncode == 0
    for script in ("check-pr-size.ps1", "check-tests-in-diff.ps1"):
        ps = _ps(script, "-Config", str(config), "-Numstat", str(numstat))
        if ps is not None:
            assert ps.returncode == 0, (script, ps.stderr)


def test_d23_08b_moodle_plugin_root_tests_count_as_tests(projects: dict[str, Path], tmp_path: Path) -> None:
    """In a single-plugin repo tests/ is at the root; a PR with tests there is not 'without tests'."""
    numstat = _write(
        tmp_path / "numstat.txt",
        "400\t0\tclasses/local/report/exporter.php\n120\t0\ttests/local/report/exporter_test.php\n",
    )
    config = projects["moodle5-plugin"] / ".specify/hygiene.yml"
    loaded = yaml.safe_load(config.read_text(encoding="utf-8"))
    assert "tests/*" in loaded["test_globs"]
    assert "*_test.php" in loaded["test_globs"]
    ok = _bash(str(BASH / "check-tests-in-diff.sh"), "--config", str(config), "--numstat", str(numstat))
    assert ok.returncode == 0, ok.stderr
    only_prod = _write(tmp_path / "prod.txt", "400\t0\tclasses/local/report/exporter.php\n")
    bad = _bash(str(BASH / "check-tests-in-diff.sh"), "--config", str(config), "--numstat", str(only_prod))
    assert bad.returncode != 0
    portal = yaml.safe_load((projects["moodle5-portal"] / ".specify/hygiene.yml").read_text(encoding="utf-8"))
    assert "*_test.php" in portal["test_globs"]


def test_d23_09_base_branch(tmp_path: Path) -> None:
    config = _write(
        tmp_path / "hygiene.yml",
        "production_branch: master\nintegration_refs:\n  - testing\n  - hotfix/*\n",
    )
    script = str(BASH / "check-base-branch.sh")
    denied = _bash(script, "--config", str(config), "--base", "master", "--head", "feature/login")
    assert denied.returncode != 0
    testing = _bash(script, "--config", str(config), "--base", "master", "--head", "testing")
    assert testing.returncode == 0, testing.stderr
    hotfix = _bash(script, "--config", str(config), "--base", "master", "--head", "hotfix/login")
    assert hotfix.returncode == 0, hotfix.stderr
    other = _bash(script, "--config", str(config), "--base", "develop", "--head", "feature/login")
    assert other.returncode == 0


@pytest.mark.skipif(not HAS_BASH, reason="needs bash")
def test_d23_09b_base_branch_patterns_are_not_globbed(tmp_path: Path) -> None:
    """B20: integration_refs "*" must match any head even when the working directory has files (no pathname expansion)."""
    config = _write(tmp_path / "hygiene.yml", 'production_branch: main\nintegration_refs:\n  - "*"\n')
    (tmp_path / "README.md").write_text("x", encoding="utf-8", newline="\n")
    (tmp_path / "app").mkdir()
    script = str(BASH / "check-base-branch.sh")
    any_head = subprocess.run(
        ["bash", script, "--config", str(config), "--base", "main", "--head", "feat/anything"],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert any_head.returncode == 0, any_head.stderr
    prefixed = _write(tmp_path / "prefix.yml", "production_branch: main\nintegration_refs:\n  - hotfix/*\n")
    (tmp_path / "hotfix").mkdir()
    (tmp_path / "hotfix" / "x").write_text("x", encoding="utf-8", newline="\n")
    hotfix = subprocess.run(
        ["bash", script, "--config", str(prefixed), "--base", "main", "--head", "hotfix/login"],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert hotfix.returncode == 0, hotfix.stderr


def test_d23_10_debug_leftovers(tmp_path: Path) -> None:
    diff = _write(tmp_path / "diff.txt", "+++ src/App.php\n+    dd($user);\n+    return 1;\n")
    result = _bash(str(BASH / "check-debug-leftovers.sh"), "--diff", str(diff))
    assert result.returncode == 1
    assert "MAS-DEBUG" in result.stderr
    assert "dd(" in result.stderr
    ps = _ps("check-debug-leftovers.ps1", "-Diff", str(diff))
    if ps is not None:
        assert ps.returncode != 0


def test_d23_11_empty_diff(tmp_path: Path) -> None:
    config = _write(tmp_path / "hygiene.yml", "h4_mode: block\nsize_excludes:\n  - vendor/\n")
    numstat = _write(tmp_path / "numstat.txt", "")
    result = _bash(str(BASH / "check-pr-size.sh"), "--config", str(config), "--numstat", str(numstat))
    assert result.returncode == 0
    assert "INFORMA" in result.stderr


def test_d23_12_semgrep_and_security_template() -> None:
    hygiene = (REPO / "presets/mas-core/semgrep/mas-hygiene.yml").read_text(encoding="utf-8")
    cake = (REPO / "presets/mas-core/semgrep/mas-security-cake.yml").read_text(encoding="utf-8")
    assert "mas-user-id-permission" in hygiene
    assert "mas-cake-auth-allow" in cake
    workflow = (REPO / "presets/mas-core/templates/ci/security.yml").read_text(encoding="utf-8")
    assert "--baseline-commit" in workflow
    assert "semgrep==1.186.0" in workflow
    assert "gitleaks_8.24.3" in workflow


def test_d23_13_hygiene_yml_per_stack(projects: dict[str, Path]) -> None:
    cake = (projects["cakephp2-mysql"] / ".specify/hygiene.yml").read_text(encoding="utf-8")
    moodle = (projects["moodle3"] / ".specify/hygiene.yml").read_text(encoding="utf-8")
    nest = (projects["nestjs-react"] / ".specify/hygiene.yml").read_text(encoding="utf-8")
    assert "webroot/files/" in cake
    assert "clean_code_mode: info" in cake
    assert "public_html/lib/" in moodle
    assert "production_branch: main" in nest
    assert "clean_code_mode: block" in nest
    laravel = (projects["laravel-inertia-react"] / ".specify/hygiene.yml").read_text(encoding="utf-8")
    assert "storage/app/" in laravel
    assert "public/build/" in laravel


def test_d23_14_pre_commit_hook(projects: dict[str, Path]) -> None:
    hook = (projects["cakephp2-mysql"] / ".specify/templates/githooks/pre-commit").read_text(encoding="utf-8")
    assert "check-junk-files.sh" in hook
    assert (projects["cakephp2-mysql"] / ".specify/scripts/bash/check-junk-files.sh").is_file()


def test_d23_15_php_skill_and_typescript_untouched(projects: dict[str, Path]) -> None:
    for stack in ("cakephp2-mysql", "moodle3", "moodle5-plugin", "moodle5-portal", "laravel-inertia-react"):
        skill = projects[stack] / ".specify/presets" / f"mas-stack-{stack}" / "skills/clean-code-php/SKILL.md"
        assert skill.is_file(), stack
        assert "PHPMD" in skill.read_text(encoding="utf-8")
    digest = hashlib.sha256(TS_SKILL.read_bytes()).hexdigest()
    recorded = (REPO / "tests/fixtures/clean-code-typescript.sha256").read_text(encoding="utf-8").strip()
    assert digest == recorded


def test_d23_16_clean_diff_mode_and_baseline(tmp_path: Path) -> None:
    findings = _write(tmp_path / "findings.txt", "src/App.php:10:CyclomaticComplexity\n")
    baseline = _write(tmp_path / "baseline.txt", "src/App.php:10:CyclomaticComplexity\n")
    info = _bash(str(BASH / "check-clean-diff.sh"), "--mode", "info", "--findings", str(findings))
    assert info.returncode == 0
    assert "INFORMA" in info.stderr
    blocked = _bash(str(BASH / "check-clean-diff.sh"), "--mode", "block", "--findings", str(findings))
    assert blocked.returncode != 0
    known = _bash(
        str(BASH / "check-clean-diff.sh"),
        "--mode",
        "block",
        "--findings",
        str(findings),
        "--baseline",
        str(baseline),
    )
    assert known.returncode == 0, known.stderr


def test_d23_17_phpmd_and_laravel_eslint() -> None:
    rules = (REPO / "presets/mas-core/templates/phpmd.xml").read_text(encoding="utf-8")
    assert "CyclomaticComplexity" in rules
    eslint = (REPO / "presets/mas-stack-laravel-inertia-react/templates/eslint.clean.config.mjs").read_text(encoding="utf-8")
    assert "sonarjs/cognitive-complexity" in eslint
    assert "threshold" in (REPO / "presets/mas-core/templates/jscpd.json").read_text(encoding="utf-8")


def test_d23_18_moodle_entrypoint(tmp_path: Path) -> None:
    page = tmp_path / "local/demo/index.php"
    page.parent.mkdir(parents=True)
    page.write_text("<?php\necho 1;\n", encoding="utf-8", newline="\n")
    names = _write(tmp_path / "names.txt", "local/demo/index.php\n")
    bad = _bash(str(BASH / "check-moodle-entrypoints.sh"), "--names", str(names), "--root", str(tmp_path))
    assert bad.returncode != 0
    page.write_text("<?php\nrequire_login();\n", encoding="utf-8", newline="\n")
    ok = _bash(str(BASH / "check-moodle-entrypoints.sh"), "--names", str(names), "--root", str(tmp_path))
    assert ok.returncode == 0, ok.stderr


def test_d23_18b_moodle_lib_without_guard_is_not_an_entrypoint(tmp_path: Path) -> None:
    # moodle-cs rejects a MOODLE_INTERNAL guard in a declaration-only lib.php; the gate must accept it.
    lib = tmp_path / "lib.php"
    lib.write_text("<?php\nfunction local_demo_security_checks(): array {\n    return [];\n}\n", encoding="utf-8", newline="\n")
    names = _write(tmp_path / "names.txt", "lib.php\n")
    ok = _bash(str(BASH / "check-moodle-entrypoints.sh"), "--names", str(names), "--root", str(tmp_path))
    assert ok.returncode == 0, ok.stderr
    ps_ok = _ps("check-moodle-entrypoints.ps1", "-Names", str(names), "-Root", str(tmp_path))
    if ps_ok is not None:
        assert ps_ok.returncode == 0, ps_ok.stderr
    # A lib.php that loads config.php is a page and still needs require_login().
    lib.write_text("<?php\nrequire_once(__DIR__ . '/../../config.php');\necho 1;\n", encoding="utf-8", newline="\n")
    bad = _bash(str(BASH / "check-moodle-entrypoints.sh"), "--names", str(names), "--root", str(tmp_path))
    assert bad.returncode != 0
    ps_bad = _ps("check-moodle-entrypoints.ps1", "-Names", str(names), "-Root", str(tmp_path))
    if ps_bad is not None:
        assert ps_bad.returncode != 0


def test_d23_19_nestjs_reference() -> None:
    root = REPO / "presets/mas-stack-nestjs-react/reference"
    template = (root / ".github/PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
    assert "Qué y por qué" in template
    assert ".DS_Store" in (root / ".gitignore").read_text(encoding="utf-8")
    owners = (root / ".github/CODEOWNERS").read_text(encoding="utf-8")
    assert "modules/auth/" in owners
    checker = (root / "scripts/check-commits.mjs").read_text(encoding="utf-8")
    assert 'startsWith("Merge ")' not in checker
    assert "check-junk-names.mjs" in (root / "package.json").read_text(encoding="utf-8")


def test_d23_20_stack_context(projects: dict[str, Path]) -> None:
    for stack, project in projects.items():
        text = (project / ".specify/memory/stack-context.md").read_text(encoding="utf-8")
        assert "Principle XIII" in text, stack
        assert "check-hygiene.sh" in text, stack


def test_d25_01_stack_md_has_preset_conventions(projects: dict[str, Path]) -> None:
    """The constitution points to stack.md sections that live in the stack preset."""
    for stack, project in projects.items():
        text = (project / ".specify/memory/stack.md").read_text(encoding="utf-8")
        assert f"**Canonical ID**: `{stack}`" in text, stack
        assert "# Stack Conventions" in text, stack
        assert "## Testing automático" in text, stack
        assert "## APIs nativas y código limpio" in text, stack
        assert "Future slices" not in text, stack


def test_d25_02_design_and_code_quality_operationalized(projects: dict[str, Path]) -> None:
    for stack, project in projects.items():
        constitution = (project / ".specify/memory/constitution.md").read_text(encoding="utf-8")
        assert "#### Native APIs first and single source of rules" in constitution, stack
        assert "**No test seams in production APIs**" in constitution, stack
        assert "even when\n  tests call it" in constitution, stack
        plan = (project / ".specify/presets/mas-core/templates/plan-template.md").read_text(encoding="utf-8")
        assert "## Design & Code Quality" in plan, stack
        assert "### Business rules" in plan, stack
        tasks = (project / ".specify/presets/mas-core/templates/tasks-template.md").read_text(encoding="utf-8")
        assert "Remove production code that only tests call" in tasks, stack


def test_d25_03_v3_lessons_wording(projects: dict[str, Path]) -> None:
    """1.5.0 closes the escape hatches that v3 agents used."""
    for stack, project in projects.items():
        constitution = (project / ".specify/memory/constitution.md").read_text(encoding="utf-8")
        assert "documented in the plan as the intended behavior" not in constitution, stack
        assert "or the spec names the production caller" not in constitution, stack
        assert "Documenting the fallback\n  in the plan does not replace that trace." in constitution, stack
        assert "Deleting\n    a needed behavior is not compliance" in constitution, stack
        assert "**Lint-forced artifacts**" in constitution, stack
        assert "**Inherited problems**" in constitution, stack
        base_plan = (project / ".specify/templates/plan-template.md").read_text(encoding="utf-8")
        assert "## Test Strategy" in base_plan, stack
        assert "## Design & Code Quality" in base_plan, stack
        assert "### Inherited problems left untouched" in base_plan, stack
        assert "__SPECKIT_COMMAND_" not in base_plan, stack
        preset_plan = (project / ".specify/presets/mas-core/templates/plan-template.md").read_text(encoding="utf-8")
        for heading in ("## Test Strategy", "## Design & Code Quality"):
            body = preset_plan.split(heading, 1)[1].split("\n## ", 1)[0]
            assert body in base_plan, (stack, heading)
        policy = (project / ".specify/memory/language-policy.md").read_text(encoding="utf-8")
        assert "**English values**" in policy or "holds English values" in policy, stack
        stack_md = (project / ".specify/memory/stack.md").read_text(encoding="utf-8")
        if stack.startswith("moodle"):
            assert "Behat no puede probar bien una denegación" in stack_md, stack
            assert "required_capability_exception" in stack_md, stack
            assert "Playwright" in stack_md, stack
        if stack == "laravel-inertia-react":
            assert "La solución preferida y por defecto es calcular una vez en PHP" in stack_md
            assert "eslint-plugin-sonarjs@3.0.1" in stack_md


def test_d25_04_debug_leftovers_real_calls_only(tmp_path: Path) -> None:
    """CakePHP `array(` and method calls are not debug leftovers."""
    quiet = _write(
        tmp_path / "quiet.diff",
        "\n".join([
            "+++ b/app/Model/User.php",
            "+    public $validate = array(",
            "+        'username' => array('rule' => 'notBlank'),",
            '+    $this->Html->link("x", array("a" => 1));',
            '+    $log->debug("ok"); Log::debug("x"); $this->pr("x");',
            "+    $debuggerEnabled = getArray(1); process.exit(1);",
            "",
        ]),
    )
    ok = _bash(str(BASH / "check-debug-leftovers.sh"), "--diff", str(quiet))
    assert ok.returncode == 0, ok.stderr
    assert "MAS-DEBUG" not in ok.stderr
    ps = _ps("check-debug-leftovers.ps1", "-Diff", str(quiet))
    if ps is not None:
        assert ps.returncode == 0, ps.stderr
    for call, token in (
        ("debug($user);", "debug("),
        ("pr($data);", "pr("),
        ("var_dump($x);", "var_dump("),
        ("print_r($x, true);", "print_r("),
        ("die('x');", "die("),
        ("exit(1);", "exit("),
        ("dd($u);", "dd("),
        ("console.log(u);", "console.log("),
        ("debugger;", "debugger"),
        ("if ($a) { debug ($b); }", "debug("),
    ):
        hit = _write(tmp_path / "hit.diff", f"+++ b/app/a.php\n+    {call}\n")
        result = _bash(str(BASH / "check-debug-leftovers.sh"), "--diff", str(hit))
        assert result.returncode == 1, call
        assert f"MAS-DEBUG {token}" in result.stderr, (call, result.stderr)
        ps = _ps("check-debug-leftovers.ps1", "-Diff", str(hit))
        if ps is not None:
            assert ps.returncode == 1, call


def _fake_tools(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, eslint_rc: int = 0) -> Path:
    bindir = tmp_path / "bin"
    bindir.mkdir()
    # phpmd prints the path it was given, like the real tool.
    (bindir / "phpmd").write_text('#!/bin/sh\necho "$1:2:CyclomaticComplexity"\nexit 2\n', encoding="utf-8", newline="\n")
    # jscpd fails like the real tool when a path does not exist.
    (bindir / "jscpd").write_text(
        '#!/bin/sh\nfor f in "$@"; do case "$f" in -*|console) ;; *) [ -e "$f" ] || '
        '{ echo "Error: ENOENT: no such file or directory, lstat \'$f\'"; echo "    at a:1:2"; exit 1; } ;; esac; done\nexit 0\n',
        encoding="utf-8",
        newline="\n",
    )
    (bindir / "eslint").write_text(
        f"#!/bin/sh\necho \"Error [ERR_MODULE_NOT_FOUND]: Cannot find package 'eslint-plugin-sonarjs'\"\nexit {eslint_rc}\n",
        encoding="utf-8",
        newline="\n",
    )
    for tool in bindir.iterdir():
        tool.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    return bindir


@pytest.mark.skipif(os.name == "nt", reason="POSIX fake tools")
def test_d25_05_clean_diff_deleted_files_and_real_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not HAS_BASH:
        pytest.skip("working bash not available")
    _fake_tools(tmp_path, monkeypatch)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "App.php").write_text("<?php\nfunction a(){}\n", encoding="utf-8", newline="\n")
    rules = tmp_path / ".specify" / "templates"
    rules.mkdir(parents=True)
    (rules / "phpmd.xml").write_text("<ruleset/>\n", encoding="utf-8", newline="\n")
    config = _write(tmp_path / "block.yml", 'clean_code_mode: block\nclean_langs:\n  - "php"\n')
    names = _write(tmp_path / "names.txt", "src/Deleted.php\n")
    empty_diff = _write(tmp_path / "empty.diff", "")
    deleted = _bash(
        str(BASH / "check-clean-diff.sh"),
        "--config", str(config), "--names", str(names), "--diff", str(empty_diff), "--root", str(tmp_path),
    )
    assert deleted.returncode == 0, deleted.stderr
    assert "ENOENT" not in deleted.stderr
    # The real tools print "$root/src/App.php:2:"; it must match the diff's src/App.php.
    names = _write(tmp_path / "names2.txt", "src/App.php\nsrc/Deleted.php\n")
    diff = _write(tmp_path / "diff.txt", "+++ b/src/App.php\n@@ -0,0 +2,1 @@\n+function a(){}\n")
    found = _bash(
        str(BASH / "check-clean-diff.sh"),
        "--config", str(config), "--names", str(names), "--diff", str(diff), "--root", str(tmp_path),
    )
    assert found.returncode == 1, found.stderr
    assert "src/App.php:2 CyclomaticComplexity" in found.stderr
    assert "1 hallazgos nuevos" in found.stderr
    hygiene = (BASH / "check-hygiene.sh").read_text(encoding="utf-8")
    assert 'git diff --diff-filter=d --name-only "${base}..HEAD" > "$tmp/names"' in hygiene
    workflow = (REPO / "presets/mas-core/templates/ci/pr-hygiene.yml").read_text(encoding="utf-8")
    assert 'git diff --diff-filter=d --name-only "${base}..HEAD" > "${tmp}/names"' in workflow
    assert "npm install --no-save --no-audit --no-fund eslint@9.39.1 eslint-plugin-sonarjs@3.0.1 typescript-eslint@8.46.2" in workflow


@pytest.mark.skipif(os.name == "nt", reason="POSIX fake tools")
def test_d25_06_clean_diff_eslint_load_failure_is_loud(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not HAS_BASH:
        pytest.skip("working bash not available")
    _fake_tools(tmp_path, monkeypatch, eslint_rc=2)
    (tmp_path / "resources" / "js").mkdir(parents=True)
    (tmp_path / "resources" / "js" / "a.ts").write_text("export const a = 1;\n", encoding="utf-8", newline="\n")
    (tmp_path / "eslint.clean.config.mjs").write_text("export default [];\n", encoding="utf-8", newline="\n")
    names = _write(tmp_path / "names.txt", "resources/js/a.ts\n")
    diff = _write(tmp_path / "diff.txt", "+++ b/resources/js/a.ts\n@@ -0,0 +1,1 @@\n+export const a = 1;\n")
    for mode in ("info", "block"):
        config = _write(tmp_path / f"{mode}.yml", f'clean_code_mode: {mode}\nclean_langs:\n  - "js"\n')
        result = _bash(
            str(BASH / "check-clean-diff.sh"),
            "--config", str(config), "--names", str(names), "--diff", str(diff), "--root", str(tmp_path),
        )
        assert result.returncode == 1, (mode, result.stderr)
        assert "eslint no pudo cargar" in result.stderr, mode


def test_d25_07_nest_modules_need_no_lint_member() -> None:
    reference = REPO / "presets/mas-stack-nestjs-react/reference"
    config = (reference / "eslint.config.js").read_text(encoding="utf-8")
    assert '"@typescript-eslint/no-extraneous-class": ["error", { allowWithDecorator: true }]' in config
    for module in (reference / "apps/api/src").rglob("*.module.ts"):
        assert "readonly label" not in module.read_text(encoding="utf-8"), module
    assert "readonly label" not in (reference / "scripts/gen-module.mjs").read_text(encoding="utf-8")


def test_d25_08_shared_hygiene_scripts_mirror_mas_core() -> None:
    """Projects run .specify/scripts (from scripts/); it must match the mas-core copy."""
    for preset_copy in sorted((REPO / "presets/mas-core/scripts").rglob("*")):
        if not preset_copy.is_file():
            continue
        shared = REPO / "scripts" / preset_copy.relative_to(REPO / "presets/mas-core/scripts")
        assert shared.is_file(), shared
        assert shared.read_bytes() == preset_copy.read_bytes(), shared


def test_d23_21_clean_tools_run_on_new_lines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bindir = tmp_path / "bin"
    bindir.mkdir()
    if os.name == "nt":
        (bindir / "phpmd.cmd").write_text(
            "@echo off\r\necho src/App.php:2:CyclomaticComplexity\r\nexit /b 2\r\n",
            encoding="utf-8",
            newline="\n",
        )
        (bindir / "jscpd.cmd").write_text("@echo off\r\nexit /b 0\r\n", encoding="utf-8", newline="\n")
    # The bash twin (also under Git Bash on Windows, which does not run .cmd shims) finds plain sh scripts.
    phpmd = bindir / "phpmd"
    phpmd.write_text("#!/bin/sh\necho 'src/App.php:2:CyclomaticComplexity'\nexit 2\n", encoding="utf-8", newline="\n")
    phpmd.chmod(0o755)
    jscpd = bindir / "jscpd"
    jscpd.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
    jscpd.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "App.php").write_text("<?php\nfunction a(){ if(1){ if(1){} } }\n", encoding="utf-8", newline="\n")
    names = _write(tmp_path / "names.txt", "src/App.php\n")
    diff = _write(tmp_path / "diff.txt", "+++ b/src/App.php\n@@ -0,0 +2,1 @@\n+function a(){ if(1){ if(1){} } }\n")
    rules = tmp_path / ".specify" / "templates"
    rules.mkdir(parents=True)
    (rules / "phpmd.xml").write_text("<ruleset/>\n", encoding="utf-8", newline="\n")
    blocked = _write(tmp_path / "block.yml", 'clean_code_mode: block\nclean_langs:\n  - "php"\n')
    result = _bash(
        str(BASH / "check-clean-diff.sh"),
        "--config", str(blocked),
        "--names", str(names),
        "--diff", str(diff),
        "--root", str(tmp_path),
    )
    assert result.returncode == 1, result.stderr
    assert "hallazgos nuevos" in result.stderr
    informed = _write(tmp_path / "info.yml", 'clean_code_mode: info\nclean_langs:\n  - "php"\n')
    soft = _bash(
        str(BASH / "check-clean-diff.sh"),
        "--config", str(informed),
        "--names", str(names),
        "--diff", str(diff),
        "--root", str(tmp_path),
    )
    assert soft.returncode == 0, soft.stderr
    assert "INFORMA" in soft.stderr
    workflow = (REPO / "presets/mas-core/templates/ci/pr-hygiene.yml").read_text(encoding="utf-8")
    assert "phpmd" in workflow and "jscpd" in workflow
    eslint = (REPO / "presets/mas-stack-laravel-inertia-react/templates/eslint.clean.config.mjs").read_text(encoding="utf-8")
    assert "eslint-plugin-sonarjs" in eslint


def test_d23_22_nest_codeowners_are_merged(projects: dict[str, Path]) -> None:
    owners = (projects["nestjs-react"] / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
    reference = (projects["nestjs-react"] / ".specify/reference/.github/CODEOWNERS").read_text(encoding="utf-8")
    assert "modules/auth/" in owners
    assert "throttle" in owners
    assert "casl" in owners
    assert "uploads" in owners
    assert "modules/auth/" in reference
    assert "app/Controller" in owners


def test_d23_23_template_comments_are_empty(tmp_path: Path) -> None:
    template = (REPO / "presets/mas-core/templates/github/PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
    path = _write(tmp_path / "pr.md", template)
    result = _bash(str(BASH / "check-pr-body.sh"), "--evidence", str(path))
    assert result.returncode == 1
    assert "valid" in result.stderr
    assert "Riesgos/rollback" in result.stderr


def test_d23_24_evidence_ignores_author_tag(tmp_path: Path) -> None:
    diff = _write(tmp_path / "diff.txt", "+++ b/src/User.php\n@@ -1 +1 @@\n+ * @author Ada\n")
    names = _write(tmp_path / "names.txt", "src/User.php\n")
    quiet = _bash(str(BASH / "check-pr-evidence.sh"), "--names", str(names), "--diff", str(diff), "--title", "feat(user): add profile page")
    assert quiet.returncode == 0
    assert "evidence" not in quiet.stdout
    auth = _write(tmp_path / "auth.txt", "src/auth/login.php\n")
    hit = _bash(str(BASH / "check-pr-evidence.sh"), "--names", str(auth), "--diff", str(diff), "--title", "feat(auth): add login form")
    assert "evidence" in hit.stdout
    upgrade = _bash(
        str(BASH / "check-pr-evidence.sh"),
        "--names", str(names),
        "--diff", str(diff),
        "--title", "chore: upgrade PHP 8.3",
    )
    assert upgrade.returncode == 0, upgrade.stderr
    assert "evidence" in upgrade.stdout
    workflow = (REPO / "presets/mas-core/templates/ci/pr-hygiene.yml").read_text(encoding="utf-8")
    assert "grep -Eiq 'auth|" not in workflow
    assert "check-pr-evidence.sh" in workflow


def test_d23_25_size_never_blocks(projects: dict[str, Path]) -> None:
    for stack, project in projects.items():
        text = (project / ".specify/hygiene.yml").read_text(encoding="utf-8")
        assert "h4_mode: block" in text, stack
        assert "own_code_block" not in text, stack
        constitution = (project / ".specify/memory/constitution.md").read_text(encoding="utf-8")
        assert "Own-code size only warns" in constitution, stack
        assert "1 500" not in constitution, stack
    config = projects["cakephp2-mysql"] / ".specify/hygiene.yml"
    numstat = _write(projects["cakephp2-mysql"] / "numstat-d23.txt", "1600\t0\tsrc/App.php\n9000\t0\tvendor/lib.php\n")
    result = _bash(str(BASH / "check-pr-size.sh"), "--config", str(config), "--numstat", str(numstat))
    assert result.returncode == 0, result.stderr
    assert "AVISO: 1600" in result.stderr


def test_d23_26_hygiene_yml_is_quoted(projects: dict[str, Path]) -> None:
    for stack, project in projects.items():
        path = project / ".specify/hygiene.yml"
        raw = path.read_text(encoding="utf-8")
        loaded = yaml.safe_load(raw)
        assert isinstance(loaded["test_globs"], list), stack
        assert isinstance(loaded["size_excludes"], list), stack
        assert loaded["h4_mode"] == "block", stack
        assert '"' in raw, stack
    eslint = projects["laravel-inertia-react"] / "eslint.clean.config.mjs"
    assert eslint.is_file()
    assert "eslint-plugin-sonarjs" in eslint.read_text(encoding="utf-8")


def test_d23_27_gitleaks_is_limited_to_the_pr() -> None:
    workflow = (REPO / "presets/mas-core/templates/ci/security.yml").read_text(encoding="utf-8")
    assert "--log-opts" in workflow
    # v1.4.5-mas.7: no push trigger, so there is no PUSH_BEFORE range; only the PR range base..HEAD.
    assert "PUSH_BEFORE" not in workflow
    assert "base}..HEAD" in workflow
    assert "github.event_name == 'pull_request'" in workflow
    assert "0000000000000000000000000000000000000000" not in workflow


def test_d23_29_filehelper_reads_hygiene_assets() -> None:
    source = (REPO / "src/specify_cli/mas.py").read_text(encoding="utf-8")
    assert "semgrep_src.iterdir" not in source
    assert "gitignore-base\").read_text" not in source
    assert "files.iterdir(semgrep_src)" in source
    assert "files.read_text(core / \"templates\" / \"gitignore-base\")" in source


def test_d23_30_eslint_sonarjs_pair_runs() -> None:
    workflow = (REPO / "presets/mas-core/templates/ci/pr-hygiene.yml").read_text(encoding="utf-8")
    assert "eslint@9.39.1" in workflow
    assert "eslint-plugin-sonarjs@3.0.1" in workflow
    assert "typescript-eslint@8.46.2" in workflow
    assert "eslint-formatter-unix" not in workflow
    assert "eslint-plugin-sonarjs@3.0.5" not in workflow
    lint = (REPO / ".github/workflows/lint.yml").read_text(encoding="utf-8")
    assert "eslint-sonarjs-smoke.sh" in lint
    if not HAS_BASH or shutil.which("node") is None or shutil.which("npm") is None:
        pytest.skip("working bash not available")
    result = subprocess.run(
        ["bash", str(REPO / ".github/scripts/eslint-sonarjs-smoke.sh")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "eslint sonarjs ok" in result.stdout


_SIZE_OUTSIDE_SPECIFY = (
    ".github/pull_request_template.md",
    ".github/PULL_REQUEST_TEMPLATE/",
    ".github/workflows/commits.yml",
    ".github/workflows/pr-hygiene.yml",
    ".github/workflows/security.yml",
)


def test_d24_01_debug_leftovers_skip_framework_copies(tmp_path: Path) -> None:
    """Literals in the hygiene scripts, Markdown, and .specify/ are not leftovers."""
    diff = _write(
        tmp_path / "framework.diff",
        "\n".join([
            "+++ b/presets/mas-core/scripts/bash/check-debug-leftovers.sh",
            '+        *\"dd(\"*|\"console.log\"*',
            "+++ b/REGRESIONES.md",
            "+`dd(` y `console.log` en lineas nuevas",
            "+++ b/.specify/memory/constitution.md",
            "+console.log and dd( stay documented",
            "+++ b/src/App.php",
            "+    return 1;",
            "",
        ]),
    )
    quiet = _bash(str(BASH / "check-debug-leftovers.sh"), "--diff", str(diff))
    assert quiet.returncode == 0, quiet.stderr
    assert "MAS-DEBUG" not in quiet.stderr
    app_diff = _write(
        tmp_path / "app.diff",
        "+++ b/src/App.php\n+    dd($user);\n+    console.log(user);\n",
    )
    hit = _bash(str(BASH / "check-debug-leftovers.sh"), "--diff", str(app_diff))
    assert hit.returncode == 1
    assert "MAS-DEBUG" in hit.stderr
    allow = _write(
        tmp_path / "hygiene.yml",
        "debug_leftovers_exclude:\n  - src/legacy.php\n",
    )
    allowed = _write(
        tmp_path / "allowed.diff",
        "+++ b/src/legacy.php\n+    dd($user);\n+++ b/src/Live.php\n+    dd($live);\n",
    )
    mixed = _bash(
        str(BASH / "check-debug-leftovers.sh"),
        "--config",
        str(allow),
        "--diff",
        str(allowed),
    )
    assert mixed.returncode == 1, mixed.stderr
    assert "legacy" not in mixed.stderr
    assert "dd($live)" in mixed.stderr
    workflow = (REPO / "presets/mas-core/templates/ci/pr-hygiene.yml").read_text(encoding="utf-8")
    assert "check-debug-leftovers.sh --config .specify/hygiene.yml" in workflow


def test_d24_06_debug_comments_config_and_entry_points(tmp_path: Path) -> None:
    """B3: code blocks; comments, config files and `exit(` in framework entry points do not."""
    shell = shutil.which("pwsh")
    if not HAS_BASH and shell is None:
        pytest.skip("working bash and pwsh are not available")
    cases = (
        # (path, added line, expected exit code)
        ("src/app.ts", "    debugger;", 1),
        ("src/app.ts", "    console.log(x);", 1),
        ("src/Svc.php", "    dd($user);", 1),
        ("src/Svc.php", "    exit(1);", 1),
        ("app/Console/run.php", "exit($status);", 1),
        ("src/app.ts", "    // debugger; dd($x); console.log(x)", 0),
        ("src/Svc.php", "    # dd($x);", 0),
        ("src/Svc.php", "     * usa dd($x) para depurar", 0),
        ("eslint.config.js", '      "no-debugger": "error",', 0),
        ("apps/web/eslint.config.mjs", "    debugger: true,", 0),
        ("src/app.ts", '      "no-debugger": "error",', 0),
        ("tsconfig.json", '    // "mapRoot": "", /* where debugger should locate maps */', 0),
        ("package.json", '    "debug": "dd(1)",', 0),
        ("artisan", "exit($status);", 0),
        ("sub/artisan", "exit($status);", 0),
        ("public/index.php", "exit(0);", 0),
        ("app/webroot/index.php", "exit();", 0),
        ("app/Config/acl.ini.php", ";<?php exit() ?>", 0),
        ("artisan", "dd($x);", 1),
        ("public/index.php", "var_dump($x);", 1),
    )
    for index, (path, line, expect) in enumerate(cases):
        diff = _write(tmp_path / f"case{index}.diff", f"+++ b/{path}\n+{line}\n")
        if HAS_BASH:
            bash = subprocess.run(
                ["bash", str(BASH / "check-debug-leftovers.sh"), "--diff", str(diff)],
                capture_output=True,
                text=True,
                check=False,
            )
            assert bash.returncode == expect, (path, line, bash.stderr)
        if shell is not None:
            ps = subprocess.run(
                [shell, "-NoProfile", "-File", str(PS / "check-debug-leftovers.ps1"), "-Diff", str(diff)],
                capture_output=True,
                text=True,
                check=False,
            )
            assert ps.returncode == expect, (path, line, ps.stderr)


def test_d24_05_debug_skip_matches_bash_and_powershell(tmp_path: Path) -> None:
    """Bash and PowerShell agree on a path that ends in /.specify."""
    cases = (
        ("nested/.specify", 0),
        (".specify", 0),
        (".specify/x", 0),
        ("src/.specify/y", 0),
        ("src/feature.specify.ts", 1),
        ("src/app.ts", 1),
    )
    shell = shutil.which("pwsh")
    if not HAS_BASH and shell is None:
        pytest.skip("working bash and pwsh are not available")
    for path, expect in cases:
        diff = _write(
            tmp_path / f"{path.replace('/', '_')}.diff",
            f"+++ b/{path}\n+    dd($x);\n",
        )
        saw = []
        if HAS_BASH:
            bash = subprocess.run(
                ["bash", str(BASH / "check-debug-leftovers.sh"), "--diff", str(diff)],
                capture_output=True,
                text=True,
                check=False,
            )
            assert bash.returncode == expect, path
            saw.append(bash.returncode)
        if shell is None:
            continue
        ps = subprocess.run(
            [shell, "-NoProfile", "-File", str(PS / "check-debug-leftovers.ps1"), "-Diff", str(diff)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert ps.returncode == expect, path
        saw.append(ps.returncode)
        if HAS_BASH:
            assert saw[0] == saw[1], path
    if shell is None:
        pytest.skip("pwsh is not available; the PowerShell half was not run")


def test_d24_02_init_does_not_ignore_specify(tmp_path: Path) -> None:
    """Fresh init leaves .specify/ visible, and a user-written line stays."""
    kept = tmp_path / "kept"
    kept.mkdir()
    (kept / ".gitignore").write_text("node_modules/\n.specify/\nvendor/\n", encoding="utf-8", newline="\n")
    result = CliRunner().invoke(
        app,
        [
            "init",
            str(kept),
            "--force",
            "--integration",
            "cursor-agent",
            "--stack",
            "moodle5-plugin",
            "--ignore-agent-tools",
            "--script",
            "sh",
            "--skip-external-skills",
            "--non-interactive",
        ],
        catch_exceptions=False,
    )
    assert result.exit_code == 0, result.output
    kept_text = (kept / ".gitignore").read_text(encoding="utf-8")
    assert "node_modules/" in kept_text
    assert "vendor/" in kept_text
    assert ".specify/" in kept_text
    fresh = tmp_path / "fresh"
    fresh_result = CliRunner().invoke(
        app,
        [
            "init",
            str(fresh),
            "--integration",
            "none",
            "--stack",
            "cakephp2-mysql",
            "--ignore-agent-tools",
            "--script",
            "sh",
            "--skip-external-skills",
            "--non-interactive",
        ],
        catch_exceptions=False,
    )
    assert fresh_result.exit_code == 0, fresh_result.output
    fresh_text = (fresh / ".gitignore").read_text(encoding="utf-8")
    assert not any(line.strip() == ".specify/" for line in fresh_text.splitlines())


def test_d24_03_preset_update_keeps_priority(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Update without --priority reinstalls at the priority already recorded."""
    import yaml

    from specify_cli.presets import PresetManager

    project = tmp_path / "proj"
    templates = project / ".specify" / "templates" / "commands"
    templates.mkdir(parents=True)
    (project / ".specify" / "templates" / "spec-template.md").write_text("# Core\n", encoding="utf-8", newline="\n")
    preset = tmp_path / "preset"
    (preset / "templates").mkdir(parents=True)
    (preset / "templates" / "spec-template.md").write_text("# Stack\n", encoding="utf-8", newline="\n")
    (preset / "preset.yml").write_text(
        yaml.safe_dump({
            "schema_version": "1.0",
            "preset": {
                "id": "mas-stack-demo",
                "name": "Stack Demo",
                "version": "1.0.0",
                "description": "Priority fixture",
                "author": "MAS",
                "license": "MIT",
            },
            "requires": {"speckit_version": ">=0.1.0"},
            "provides": {
                "templates": [{
                    "type": "template",
                    "name": "spec-template",
                    "file": "templates/spec-template.md",
                    "description": "Spec",
                    "replaces": "spec-template",
                }]
            },
        }),
        encoding="utf-8",
    )
    monkeypatch.chdir(project)
    runner = CliRunner()
    install = runner.invoke(app, ["preset", "add", "--dev", str(preset), "--priority", "5"])
    assert install.exit_code == 0, install.output
    updated = preset / "templates" / "spec-template.md"
    updated.write_text("# Stack v2\n", encoding="utf-8", newline="\n")
    (preset / "preset.yml").write_text(
        (preset / "preset.yml").read_text(encoding="utf-8").replace("1.0.0", "1.0.1"),
        encoding="utf-8",
    )
    update = runner.invoke(app, ["preset", "update", "mas-stack-demo", "--dev", str(preset)])
    assert update.exit_code == 0, update.output
    metadata = PresetManager(project).registry.get("mas-stack-demo")
    assert metadata is not None
    assert metadata["priority"] == 5
    assert metadata["version"] == "1.0.1"
    explicit = runner.invoke(
        app,
        ["preset", "update", "mas-stack-demo", "--dev", str(preset), "--priority", "10"],
    )
    assert explicit.exit_code == 0, explicit.output
    assert PresetManager(project).registry.get("mas-stack-demo")["priority"] == 10


def test_d24_07_nest_kit_tooling_is_not_counted(projects: dict[str, Path]) -> None:
    """B15: scripts/, eslint/ and the root lint configs are kit tooling (ESLint ignores them), not product code."""
    loaded = yaml.safe_load((projects["nestjs-react"] / ".specify/hygiene.yml").read_text(encoding="utf-8"))
    for item in ("scripts/", "eslint/", "eslint.config.js", ".dependency-cruiser.cjs", ".dependency-cruiser.fixtures.cjs"):
        assert item in loaded["size_excludes"], item
    for stack, project in projects.items():
        if stack == "nestjs-react":
            continue
        other = yaml.safe_load((project / ".specify/hygiene.yml").read_text(encoding="utf-8"))
        assert "eslint/" not in other["size_excludes"], stack


def test_d24_08_laravel_generated_ui_is_not_counted(projects: dict[str, Path]) -> None:
    """B12/B17: shadcn-generated ui/ and the starter's auth/settings scaffolding are not the team's code."""
    loaded = yaml.safe_load((projects["laravel-inertia-react"] / ".specify/hygiene.yml").read_text(encoding="utf-8"))
    excludes = loaded["size_excludes"]
    for scaffold in (
        "resources/js/components/ui/",
        "resources/js/pages/auth/",
        "resources/js/pages/settings/",
        "tests/Feature/Auth/",
    ):
        assert scaffold in excludes
    # Product code stays counted: only the starter scaffolding is excluded.
    for product in ("app/", "resources/js/pages/dashboard.tsx", "resources/js/components/app-header.tsx", "tests/Feature/"):
        assert product not in excludes


def test_d24_04_size_excludes_github_copies(projects: dict[str, Path], tmp_path: Path) -> None:
    """PR templates and the three workflows outside .specify/ do not count."""
    for stack, project in projects.items():
        loaded = yaml.safe_load((project / ".specify/hygiene.yml").read_text(encoding="utf-8"))
        excludes = loaded["size_excludes"]
        for item in _SIZE_OUTSIDE_SPECIFY:
            assert item in excludes, stack
        assert loaded["debug_leftovers_exclude"] == []
    config = projects["nestjs-react"] / ".specify/hygiene.yml"
    numstat = _write(
        tmp_path / "github-numstat.txt",
        "\n".join([
            "4000\t0\t.github/pull_request_template.md",
            "4000\t0\t.github/PULL_REQUEST_TEMPLATE/example.md",
            "4000\t0\t.github/workflows/commits.yml",
            "4000\t0\t.github/workflows/pr-hygiene.yml",
            "4000\t0\t.github/workflows/security.yml",
            "10\t0\tsrc/App.php",
            "",
        ]),
    )
    quiet = _bash(str(BASH / "check-pr-size.sh"), "--config", str(config), "--numstat", str(numstat))
    assert quiet.returncode == 0, quiet.stderr
    blocked = _write(tmp_path / "app-numstat.txt", "1600\t0\tsrc/App.php\n")
    loud = _bash(str(BASH / "check-pr-size.sh"), "--config", str(config), "--numstat", str(blocked))
    assert loud.returncode == 0, loud.stderr
    assert "AVISO: 1600" in loud.stderr


# --- 1.6.0: mandatory clean-code tools, per-stack PHPMD, design tasks, CASL, init ---

PHP_STACKS = ("cakephp2-mysql", "moodle3", "moodle5-plugin", "moodle5-portal", "laravel-inertia-react")
MOODLE_STACKS = ("moodle3", "moodle5-plugin", "moodle5-portal")


def _tool(bindir: Path, name: str, body: str) -> None:
    tool = bindir / name
    tool.write_text("#!/bin/sh\n" + body, encoding="utf-8", newline="\n")
    tool.chmod(0o755)


def _only_bin_path(monkeypatch: pytest.MonkeyPatch, bindir: Path) -> None:
    """PATH with the fake tools plus the system basics (sh, awk, sed, node)."""
    keep = [str(bindir)]
    node = shutil.which("node")
    if node:
        keep.append(str(Path(node).parent))
    keep.extend(["/usr/bin", "/bin"])
    monkeypatch.setenv("PATH", os.pathsep.join(keep))


def test_d26_01_phpmd_ruleset_per_stack(projects: dict[str, Path]) -> None:
    for stack in PHP_STACKS:
        rules = (REPO / "presets" / f"mas-stack-{stack}" / "templates/phpmd.xml").read_text(encoding="utf-8")
        for ruleset in ("cleancode", "codesize", "design", "naming", "unusedcode"):
            assert f'rulesets/{ruleset}.xml' in rules, (stack, ruleset)
        assert '<property name="reportLevel" value="10"/>' in rules, stack
        installed = (projects[stack] / ".specify/templates/phpmd.xml").read_text(encoding="utf-8")
        assert installed == rules, stack
        workflow = projects[stack] / ".github/workflows/pr-hygiene.yml"
        assert workflow.is_file(), stack
    for stack in MOODLE_STACKS:
        rules = (projects[stack] / ".specify/templates/phpmd.xml").read_text(encoding="utf-8")
        assert "DB,CFG,USER,PAGE,OUTPUT,SITE,COURSE" in rules, stack
        assert "*/moodle-core/*" in rules, stack
        loaded = yaml.safe_load((projects[stack] / ".specify/hygiene.yml").read_text(encoding="utf-8"))
        assert "moodle-core/" in loaded["size_excludes"], stack
    for stack in ("cakephp2-mysql", "laravel-inertia-react"):
        rules = (projects[stack] / ".specify/templates/phpmd.xml").read_text(encoding="utf-8")
        assert "DB,CFG" not in rules, stack
        assert '<exclude name="StaticAccess"/>' in rules, stack
    cake = (projects["cakephp2-mysql"] / ".specify/templates/phpmd.xml").read_text(encoding="utf-8")
    assert '<exclude name="UnusedFormalParameter"/>' in cake
    assert not (projects["nestjs-react"] / ".github/workflows/pr-hygiene.yml").exists()


def test_d26_01b_moodle_phpmd_allows_globals_for_entry_script_tests(tmp_path: Path) -> None:
    """A deny-path test that require()s a Moodle entry script declares its globals; moodle-cs rejects
    @SuppressWarnings, so the Moodle rulesets list the globals as UnusedLocalVariable exceptions."""
    for stack in MOODLE_STACKS:
        rules = (REPO / "presets" / f"mas-stack-{stack}" / "templates/phpmd.xml").read_text(encoding="utf-8")
        assert '<exclude name="UnusedLocalVariable"/>' in rules, stack
        assert '<rule ref="rulesets/unusedcode.xml/UnusedLocalVariable">' in rules, stack
        assert 'name="exceptions" value="CFG,DB,OUTPUT,PAGE,SITE,USER,COURSE,SESSION"' in rules, stack
    phpmd = os.environ.get("MAS_TEST_PHPMD") or shutil.which("phpmd")
    if not phpmd:
        return
    sample = tmp_path / "entry_test.php"
    sample.write_text(
        "<?php\nfinal class entry_test {\n    public function run_entry(): void {\n"
        "        global $CFG, $OUTPUT, $PAGE;\n        require(__DIR__ . '/index.php');\n"
        "        $unused = 1;\n    }\n}\n",
        encoding="utf-8",
    )
    ruleset = REPO / "presets/mas-stack-moodle5-plugin/templates/phpmd.xml"
    out = subprocess.run([phpmd, str(sample), "text", str(ruleset)], capture_output=True, text=True).stdout
    assert "$unused" in out
    assert "$CFG" not in out and "$PAGE" not in out


def test_d26_02_eslint_clean_configs(projects: dict[str, Path]) -> None:
    laravel = (projects["laravel-inertia-react"] / "eslint.clean.config.mjs").read_text(encoding="utf-8")
    assert 'import tseslint from "typescript-eslint";' in laravel
    assert "parser: tseslint.parser" in laravel
    nest = (projects["nestjs-react"] / "eslint.clean.config.mjs").read_text(encoding="utf-8")
    assert 'await import("./eslint.config.js")' in nest
    loaded = yaml.safe_load((projects["laravel-inertia-react"] / ".specify/hygiene.yml").read_text(encoding="utf-8"))
    assert loaded["clean_langs"] == ["php", "js"]


@pytest.mark.skipif(os.name == "nt", reason="POSIX fake tools")
def test_d26_03_clean_diff_real_phpmd_format_and_both_languages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """phpmd 2.15 prints `file:line<blanks>Rule<blanks>message`; laravel runs phpmd AND eslint."""
    if not HAS_BASH or shutil.which("node") is None:
        pytest.skip("bash and node required")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    _tool(bindir, "phpmd", 'echo "$1:2      UnusedLocalVariable  Avoid unused local variables such as \'$x\'."\nexit 2\n')
    _tool(
        bindir,
        "eslint",
        'for last; do :; done\n'
        'printf \'[{"filePath":"%s","messages":[{"line":1,"ruleId":"no-magic-numbers","message":"No magic number: 42.","severity":2}]}]\\n\' "$last"\n'
        "exit 1\n",
    )
    _tool(bindir, "jscpd", "exit 0\n")
    _only_bin_path(monkeypatch, bindir)
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "A.php").write_text("<?php\n$x = 1;\n", encoding="utf-8", newline="\n")
    (tmp_path / "resources").mkdir()
    (tmp_path / "resources" / "a.ts").write_text("export const a = 42;\n", encoding="utf-8", newline="\n")
    (tmp_path / "eslint.clean.config.mjs").write_text("export default [];\n", encoding="utf-8", newline="\n")
    config = _write(tmp_path / "hygiene.yml", 'clean_code_mode: block\nclean_langs:\n  - "php"\n  - "js"\n')
    names = _write(tmp_path / "names.txt", "app/A.php\nresources/a.ts\n")
    diff = _write(
        tmp_path / "diff.txt",
        "+++ b/app/A.php\n@@ -0,0 +1,2 @@\n+<?php\n+$x = 1;\n"
        "+++ b/resources/a.ts\n@@ -0,0 +1,1 @@\n+export const a = 42;\n",
    )
    result = _bash(
        str(BASH / "check-clean-diff.sh"),
        "--config", str(config), "--names", str(names), "--diff", str(diff), "--root", str(tmp_path),
    )
    assert result.returncode == 1, result.stderr
    assert "app/A.php:2 UnusedLocalVariable" in result.stderr
    assert "resources/a.ts:1 no-magic-numbers No magic number: 42." in result.stderr
    assert "2 hallazgos nuevos" in result.stderr
    ps = _ps(
        "check-clean-diff.ps1",
        "-Config", str(config), "-Names", str(names), "-Diff", str(diff), "-Root", str(tmp_path),
    )
    if ps is not None:
        assert ps.returncode == 1, ps.stderr
        assert "app/A.php:2 UnusedLocalVariable" in ps.stderr
        assert "resources/a.ts:1 no-magic-numbers" in ps.stderr


@pytest.mark.skipif(os.name == "nt", reason="POSIX fake tools")
def test_d26_04_required_tool_missing_fails_in_every_mode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not HAS_BASH:
        pytest.skip("working bash not available")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    _tool(bindir, "jscpd", "exit 0\n")
    _only_bin_path(monkeypatch, bindir)
    (tmp_path / "A.php").write_text("<?php\n", encoding="utf-8", newline="\n")
    (tmp_path / "a.ts").write_text("export {};\n", encoding="utf-8", newline="\n")
    names = _write(tmp_path / "names.txt", "A.php\n")
    diff = _write(tmp_path / "diff.txt", "+++ b/A.php\n@@ -0,0 +1,1 @@\n+<?php\n")
    for mode in ("info", "block"):
        config = _write(tmp_path / f"{mode}.yml", f'clean_code_mode: {mode}\nclean_langs:\n  - "php"\n')
        result = _bash(
            str(BASH / "check-clean-diff.sh"),
            "--config", str(config), "--names", str(names), "--diff", str(diff), "--root", str(tmp_path),
        )
        assert result.returncode == 1, (mode, result.stderr)
        assert "falta phpmd" in result.stderr, mode
    # JS/TS without the clean ESLint config cannot be measured either.
    _tool(bindir, "eslint", "exit 0\n")
    names = _write(tmp_path / "names-ts.txt", "a.ts\n")
    config = _write(tmp_path / "ts.yml", 'clean_code_mode: info\nclean_langs:\n  - "ts"\n')
    result = _bash(
        str(BASH / "check-clean-diff.sh"),
        "--config", str(config), "--names", str(names), "--diff", str(diff), "--root", str(tmp_path),
    )
    assert result.returncode == 1, result.stderr
    assert "falta eslint.clean.config.mjs" in result.stderr


@pytest.mark.skipif(os.name == "nt", reason="POSIX fake tools")
def test_d26_05_jscpd_clones_and_eslint_parse_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not HAS_BASH or shutil.which("node") is None:
        pytest.skip("bash and node required")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    _tool(
        bindir,
        "eslint",
        'for last; do :; done\n'
        'printf \'[{"filePath":"%s","messages":[{"line":3,"fatal":true,"message":"Parsing error: Unexpected token"}]}]\\n\' "$last"\n'
        "exit 1\n",
    )
    _only_bin_path(monkeypatch, bindir)
    (tmp_path / "src").mkdir()
    for name in ("a.ts", "b.ts"):
        (tmp_path / "src" / name).write_text("export const x = 1;\n", encoding="utf-8", newline="\n")
    (tmp_path / "eslint.clean.config.mjs").write_text("export default [];\n", encoding="utf-8", newline="\n")
    names = _write(tmp_path / "names.txt", "src/a.ts\n")
    diff = _write(tmp_path / "diff.txt", "+++ b/src/a.ts\n@@ -0,0 +3,1 @@\n+export const x = 1;\n")
    config = _write(tmp_path / "info.yml", 'clean_code_mode: info\nclean_langs:\n  - "ts"\n')
    # jscpd prints the paths it was given ("$root/src/a.ts").
    _tool(
        bindir,
        "jscpd",
        f'echo "Clone found (typescript):"\necho " - {tmp_path}/src/a.ts [1:1 - 9:2] (8 lines, 80 tokens)"\n'
        f'echo "   {tmp_path}/src/b.ts [1:1 - 9:2]"\nexit 0\n',
    )
    result = _bash(
        str(BASH / "check-clean-diff.sh"),
        "--config", str(config), "--names", str(names), "--diff", str(diff), "--root", str(tmp_path),
    )
    assert result.returncode == 1, result.stderr
    assert "eslint no pudo analizar src/a.ts:3" in result.stderr
    assert "src/a.ts:1-9 duplicado en src/b.ts:1-9 (jscpd)" in result.stderr


def test_d26_06_moodle_guard_is_not_a_debug_leftover(tmp_path: Path) -> None:
    moodle = _write(tmp_path / "moodle.yml", 'entrypoint_kind: moodle\nsize_excludes:\n  - "public/lib/"\n')
    plain = _write(tmp_path / "plain.yml", "entrypoint_kind: none\n")
    diff = _write(
        tmp_path / "guard.diff",
        "+++ b/local/x/version.php\n+defined('MOODLE_INTERNAL') || die();\n"
        "+++ b/public/lib/core.php\n+var_dump($x);\n"
        "+++ b/moodle-core/lib/setup.php\n+die('core');\n",
    )
    ok = _bash(str(BASH / "check-debug-leftovers.sh"), "--config", str(moodle), "--diff", str(diff))
    assert ok.returncode == 0, ok.stderr
    other = _bash(str(BASH / "check-debug-leftovers.sh"), "--config", str(plain), "--diff", str(diff))
    assert other.returncode == 1
    assert "MAS-DEBUG die(" in other.stderr
    stray = _write(tmp_path / "stray.diff", "+++ b/local/x/lib.php\n+if ($x) { die(); }\n+defined('MOODLE_INTERNAL') || die('no');\n")
    caught = _bash(str(BASH / "check-debug-leftovers.sh"), "--config", str(moodle), "--diff", str(stray))
    assert caught.returncode == 1
    assert caught.stderr.count("MAS-DEBUG die(") == 2, caught.stderr
    for config, expected in ((moodle, 0), (plain, 1)):
        ps = _ps("check-debug-leftovers.ps1", "-Config", str(config), "-Diff", str(diff))
        if ps is not None:
            assert ps.returncode == expected, ps.stderr


def test_d26_07_base_tasks_template_and_plan_checklist(projects: dict[str, Path]) -> None:
    base = (REPO / "templates/tasks-template.md").read_text(encoding="utf-8")
    assert "Tests are OPTIONAL" not in base
    assert "Design tasks are REQUIRED by Constitution principles VII, VIII, XII, and XIII" in base
    assert "Remove production code that only tests call" in base
    assert "Review the diff against Constitution VII, VIII, XII, and XIII" in base
    assert "(REQUIRED - Constitution principle V)" in base
    for template in ("templates/plan-template.md", "presets/mas-core/templates/plan-template.md"):
        text = (REPO / template).read_text(encoding="utf-8")
        assert "spec names its production caller" not in text, template
        assert "unused code is deleted unless the current feature needs it in production" in text, template
    for stack, project in projects.items():
        tasks = (project / ".specify/templates/tasks-template.md").read_text(encoding="utf-8")
        assert "Design tasks are REQUIRED" in tasks, stack
        plan = (project / ".specify/templates/plan-template.md").read_text(encoding="utf-8")
        assert "spec names its production caller" not in plan, stack


def test_d26_08_casl_is_a_required_component(projects: dict[str, Path]) -> None:
    constitution = (REPO / "presets/mas-core/templates/constitution-template.md").read_text(encoding="utf-8")
    assert "**Required stack components are not dead code**" in constitution
    assert "wire a library such as CASL" not in constitution
    append = (REPO / "presets/mas-stack-nestjs-react/templates/constitution-template-append.md").read_text(encoding="utf-8")
    assert "CASL is a REQUIRED stack component" in append
    stack_md = (projects["nestjs-react"] / ".specify/memory/stack.md").read_text(encoding="utf-8")
    assert "CASL es un componente obligatorio del stack" in stack_md
    reference = REPO / "presets/mas-stack-nestjs-react/reference"
    guard = (reference / "apps/api/src/modules/auth/permissions.guard.ts").read_text(encoding="utf-8")
    assert "createAppAbility" in guard and "ability.cannot(" in guard
    assert "scopes.includes(required)" not in guard
    assert (reference / "apps/api/src/modules/auth/permissions.guard.spec.ts").is_file()


def test_d26_09_nest_pipe_suffix_and_knip() -> None:
    import json

    reference = REPO / "presets/mas-stack-nestjs-react/reference"
    layout = (reference / "eslint/modularity.js").read_text(encoding="utf-8")
    assert "interceptor|pipe|token" in layout
    knip = json.loads((reference / "knip.json").read_text(encoding="utf-8"))
    assert "@prisma/client" in knip["ignoreDependencies"]
    assert "eslint.clean.config.mjs" in knip["ignore"]


def test_d26_10_init_needs_an_explicit_integration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SPECKIT_INTEGRATION_DEFAULT", raising=False)
    args = ["init", str(tmp_path / "p"), "--stack", "moodle5-plugin", "--ignore-agent-tools",
            "--script", "sh", "--skip-external-skills", "--non-interactive"]
    result = CliRunner().invoke(app, args, catch_exceptions=False)
    assert result.exit_code == 1, result.output
    output = " ".join(result.output.split())
    assert "--integration is required" in output
    assert "codex" in output and "copilot" in output
    assert not (tmp_path / "p" / ".specify").exists()
    monkeypatch.setenv("SPECKIT_INTEGRATION_DEFAULT", "codex")
    chosen = CliRunner().invoke(app, args, catch_exceptions=False)
    assert chosen.exit_code == 0, chosen.output
    assert "defaulting to 'codex'" in " ".join(chosen.output.split())

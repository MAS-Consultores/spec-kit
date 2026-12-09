"""D28-17..20: /speckit.specify must not multiply branches (Moodle, CakePHP, NestJS)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import requires_bash

REPO = Path(__file__).resolve().parents[1]
HAS_PWSH = shutil.which("pwsh") is not None


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=repo, check=check, capture_output=True, text=True
    )


def _install_scripts(repo: Path, language: str) -> None:
    dest = repo / ".specify" / "scripts" / language
    dest.mkdir(parents=True)
    names = {
        "bash": ("common.sh", "create-new-feature.sh", "finish-feature.sh"),
        "powershell": ("common.ps1", "create-new-feature.ps1", "finish-feature.ps1"),
    }[language]
    for name in names:
        shutil.copy(REPO / "scripts" / language / name, dest / name)
        if language == "bash":
            (dest / name).chmod(0o755)
    templates = repo / ".specify" / "templates"
    templates.mkdir(parents=True)
    (templates / "spec-template.md").write_text("# spec\n", encoding="utf-8")
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "base")


def _repo(tmp_path: Path, base: str, language: str = "bash") -> Path:
    repo = tmp_path / "proj"
    repo.mkdir()
    _git(repo, "init", "-b", base)
    _git(repo, "config", "user.email", "d28@example.com")
    _git(repo, "config", "user.name", "D28")
    _install_scripts(repo, language)
    return repo


def _specify(repo: Path, name: str, *extra: str, language: str = "bash") -> dict[str, str]:
    if language == "bash":
        script = repo / ".specify" / "scripts" / "bash" / "create-new-feature.sh"
        cmd = ["bash", str(script), "--json", "--short-name", name, *extra, f"feature {name}"]
    else:
        script = repo / ".specify" / "scripts" / "powershell" / "create-new-feature.ps1"
        cmd = [
            "pwsh",
            "-NoProfile",
            "-File",
            str(script),
            "-Json",
            "-ShortName",
            name,
            *extra,
            f"feature {name}",
        ]
    out = subprocess.run(cmd, cwd=repo, check=True, capture_output=True, text=True)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", f"docs(spec): specify {name}", "--allow-empty")
    return json.loads(out.stdout.strip().splitlines()[-1])


def _branches(repo: Path) -> list[str]:
    out = _git(repo, "branch", "--format=%(refname:short)").stdout.split()
    return sorted(out)


def test_d28_17_python_number_counts_unmerged_feature_branches(tmp_path: Path) -> None:
    repo = _repo(tmp_path, "main")
    script = REPO / "scripts" / "python" / "create_new_feature.py"

    def specify(name: str) -> dict[str, str]:
        out = subprocess.run(
            [sys.executable, str(script), "--json", "--short-name", name, f"feature {name}"],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
        )
        _git(repo, "add", "-A")
        _git(repo, "commit", "-m", f"docs(spec): specify {name}", "--allow-empty")
        return json.loads(out.stdout.strip().splitlines()[-1])

    first = specify("add-login")
    _git(repo, "checkout", "main")
    second = specify("fix-export")
    assert first["FEATURE_NUM"] == "001"
    assert second["FEATURE_NUM"] == "002"


@requires_bash
def test_d28_17_number_counts_unmerged_feature_branches(tmp_path: Path) -> None:
    repo = _repo(tmp_path, "main")
    first = _specify(repo, "add-login")
    _git(repo, "checkout", "main")
    second = _specify(repo, "fix-export")
    assert first["FEATURE_NUM"] == "001"
    assert second["FEATURE_NUM"] == "002", "numbers restart at 001 on main"


@requires_bash
def test_d28_18_rerun_on_the_feature_branch_reuses_it(tmp_path: Path) -> None:
    repo = _repo(tmp_path, "main")
    first = _specify(repo, "add-login")
    again = _specify(repo, "add-login-v2", "--reuse-current")
    assert again["BRANCH_NAME"] == first["BRANCH_NAME"]
    assert _branches(repo) == ["001-add-login", "main"]


@requires_bash
def test_d28_19_finish_feature_does_not_invent_main_on_a_testing_repo(tmp_path: Path) -> None:
    repo = _repo(tmp_path, "master")
    _git(repo, "checkout", "-b", "testing")
    _specify(repo, "add-login")
    script = repo / ".specify" / "scripts" / "bash" / "finish-feature.sh"
    subprocess.run(["bash", str(script)], cwd=repo, check=True, capture_output=True, text=True)
    assert "main" not in _branches(repo)


@requires_bash
def test_d28_20_git_extension_branch_is_not_duplicated(tmp_path: Path) -> None:
    """The git extension hook checks out NNN-* before specs/ exists."""
    repo = _repo(tmp_path, "main")
    _git(repo, "checkout", "-b", "001-hook-login")
    reused = _specify(repo, "other-name", "--reuse-current")
    assert reused["BRANCH_NAME"] == "001-hook-login"
    assert _branches(repo) == ["001-hook-login", "main"]
    assert (repo / "specs" / "001-hook-login" / "spec.md").is_file()
    command = (REPO / "presets" / "mas-core" / "commands" / "speckit.specify.md").read_text(
        encoding="utf-8"
    )
    assert "--reuse-current" in command
    assert "create-new-feature-branch" in command
    assert "Do not" in command and "create-new-feature-branch" in command


@pytest.mark.skipif(not HAS_PWSH, reason="pwsh not installed")
def test_d28_17_powershell_number_counts_unmerged_feature_branches(tmp_path: Path) -> None:
    repo = _repo(tmp_path, "main", "powershell")
    first = _specify(repo, "add-login", language="powershell")
    _git(repo, "checkout", "main")
    second = _specify(repo, "fix-export", language="powershell")
    assert first["FEATURE_NUM"] == "001"
    assert second["FEATURE_NUM"] == "002"


@pytest.mark.skipif(not HAS_PWSH, reason="pwsh not installed")
def test_d28_18_powershell_rerun_reuses_the_feature_branch(tmp_path: Path) -> None:
    repo = _repo(tmp_path, "main", "powershell")
    first = _specify(repo, "add-login", language="powershell")
    again = _specify(repo, "add-login-v2", "-ReuseCurrent", language="powershell")
    assert again["BRANCH_NAME"] == first["BRANCH_NAME"]
    assert _branches(repo) == ["001-add-login", "main"]


@pytest.mark.skipif(not HAS_PWSH, reason="pwsh not installed")
def test_d28_19_powershell_finish_does_not_invent_main(tmp_path: Path) -> None:
    repo = _repo(tmp_path, "master", "powershell")
    _git(repo, "checkout", "-b", "testing")
    _specify(repo, "add-login", language="powershell")
    script = repo / ".specify" / "scripts" / "powershell" / "finish-feature.ps1"
    subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(script)],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "main" not in _branches(repo)

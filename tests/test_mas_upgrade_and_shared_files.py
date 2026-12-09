"""H15 (Moodle db/upgrade.php gate, K12) and the shared-files hygiene warning (modularization)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from tests.conftest import requires_bash

from specify_cli.mas import SHARED_GLOBS, MAS_STACKS, get_mas_stack, render_hygiene_yml

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "presets" / "mas-core" / "scripts"
PWSH = shutil.which("pwsh")
FLAVORS = [pytest.param("sh", marks=requires_bash), pytest.param("ps", marks=pytest.mark.skipif(PWSH is None, reason="pwsh no está"))]
PS_ARGS = {"--names": "-Names", "--added": "-Added", "--root": "-Root", "--config": "-Config", "--modified": "-Modified"}


def _run(flavor: str, script: str, *args: str) -> subprocess.CompletedProcess[str]:
    if flavor == "sh":
        cmd = ["bash", str(SCRIPTS / "bash" / f"{script}.sh"), *args]
    else:
        cmd = [PWSH or "pwsh", "-NoProfile", "-File", str(SCRIPTS / "powershell" / f"{script}.ps1"),
               *[PS_ARGS.get(arg, arg) for arg in args]]
    return subprocess.run(cmd, capture_output=True, text=True, check=False, env=dict(os.environ))


def _plugin(root: Path, rel: str, version: str, upgrade: str | None, marker: bool = False) -> None:
    base = root / rel if rel else root
    (base / "db").mkdir(parents=True, exist_ok=True)
    (base / "db" / "install.xml").write_text("<XMLDB/>\n", encoding="utf-8")
    note = "// mas-hygiene: sin-upgrade nunca se desplegó\n" if marker else ""
    (base / "version.php").write_text(f"<?php\n{note}$plugin->version = {version};\n$plugin->component = 'local_x';\n", encoding="utf-8")
    if upgrade is not None:
        (base / "db" / "upgrade.php").write_text(upgrade, encoding="utf-8")


def _lists(tmp_path: Path, names: list[str], added: list[str]) -> tuple[str, str]:
    names_file = tmp_path / "names.txt"
    added_file = tmp_path / "added.txt"
    names_file.write_text("".join(f"{name}\n" for name in names), encoding="utf-8")
    added_file.write_text("".join(f"{name}\n" for name in added), encoding="utf-8")
    return str(names_file), str(added_file)


UPGRADE_OK = "<?php\nfunction xmldb_local_x_upgrade($oldversion) {\n  if ($oldversion < 2026120200) {\n    upgrade_plugin_savepoint(true, 2026120200, 'local', 'x');\n  }\n  return true;\n}\n"


@pytest.mark.parametrize("flavor", FLAVORS)
def test_h15_moodle_upgrade_cases(tmp_path: Path, flavor: str) -> None:
    root = tmp_path / "repo"
    files = ["public/local/x/db/install.xml", "public/local/x/version.php", "public/local/x/db/upgrade.php"]
    # Existing plugin, install.xml + version bumped, upgrade step present: OK.
    _plugin(root, "public/local/x", "2026120200", UPGRADE_OK)
    names, added = _lists(tmp_path, files, [])
    run = _run(flavor, "check-moodle-upgrade", "--names", names, "--added", added, "--root", str(root))
    assert run.returncode == 0 and "OK: public/local/x" in run.stderr, run.stderr
    # Upgrade step missing from the diff: blocks.
    names, added = _lists(tmp_path, files[:2], [])
    run = _run(flavor, "check-moodle-upgrade", "--names", names, "--added", added, "--root", str(root))
    assert run.returncode == 1 and "BLOQUEA" in run.stderr and "public/local/x/db/upgrade.php" in run.stderr
    # Upgrade step does not name the new version: blocks.
    _plugin(root, "public/local/x", "2026120300", UPGRADE_OK)
    names, added = _lists(tmp_path, files, [])
    run = _run(flavor, "check-moodle-upgrade", "--names", names, "--added", added, "--root", str(root))
    assert run.returncode == 1 and "2026120300" in run.stderr
    # Marker in version.php: informs.
    _plugin(root, "public/local/x", "2026120300", UPGRADE_OK, marker=True)
    names, added = _lists(tmp_path, files[:2], [])
    run = _run(flavor, "check-moodle-upgrade", "--names", names, "--added", added, "--root", str(root))
    assert run.returncode == 0 and "INFORMA" in run.stderr and "sin-upgrade" in run.stderr
    # install.xml changed without a version bump: warns, never blocks.
    names, added = _lists(tmp_path, files[:1], [])
    run = _run(flavor, "check-moodle-upgrade", "--names", names, "--added", added, "--root", str(root))
    assert run.returncode == 0 and "AVISO" in run.stderr
    # New plugin (version.php added): install.xml is enough.
    names, added = _lists(tmp_path, files[:2], files[:2])
    run = _run(flavor, "check-moodle-upgrade", "--names", names, "--added", added, "--root", str(root))
    assert run.returncode == 0 and "plugin nuevo" in run.stderr


@pytest.mark.parametrize("flavor", FLAVORS)
def test_h15_plugin_at_the_repo_root(tmp_path: Path, flavor: str) -> None:
    root = tmp_path / "repo"
    _plugin(root, "", "2026120200", None)
    names, added = _lists(tmp_path, ["db/install.xml", "version.php"], [])
    run = _run(flavor, "check-moodle-upgrade", "--names", names, "--added", added, "--root", str(root))
    assert run.returncode == 1 and "db/upgrade.php" in run.stderr, run.stderr
    # Vendor and moodle-core copies are not the project's plugins.
    names, added = _lists(tmp_path, ["moodle-core/mod/forum/db/install.xml", "vendor/a/db/install.xml"], [])
    run = _run(flavor, "check-moodle-upgrade", "--names", names, "--added", added, "--root", str(root))
    assert run.returncode == 0 and run.stderr.strip() == ""


def test_h15_runs_in_pr_hygiene_for_moodle_and_is_documented() -> None:
    workflow = (REPO / "presets" / "mas-core" / "templates" / "ci" / "pr-hygiene.yml").read_text(encoding="utf-8")
    assert 'check-moodle-upgrade.sh --names "${tmp}/names" --added "${tmp}/added"' in workflow
    hygiene = (SCRIPTS / "bash" / "check-hygiene.sh").read_text(encoding="utf-8")
    assert "check-moodle-upgrade.sh" in hygiene and "check-shared-files.sh" in hygiene
    for stack in ("moodle3", "moodle5-plugin", "moodle5-portal"):
        template = (REPO / "presets" / f"mas-stack-{stack}" / "templates" / f"mas-stack-{stack}.md").read_text(encoding="utf-8")
        assert "upgrade_plugin_savepoint()" in template and "check-moodle-upgrade" in template, stack
    for name in ("check-moodle-upgrade", "check-shared-files"):
        assert (SCRIPTS / "bash" / f"{name}.sh").read_bytes() == (REPO / "scripts" / "bash" / f"{name}.sh").read_bytes()
        assert (SCRIPTS / "powershell" / f"{name}.ps1").read_bytes() == (REPO / "scripts" / "powershell" / f"{name}.ps1").read_bytes()


@pytest.mark.parametrize("flavor", FLAVORS)
def test_shared_files_warn_and_never_fail(tmp_path: Path, flavor: str) -> None:
    config = tmp_path / "hygiene.yml"
    config.write_text(render_hygiene_yml(get_mas_stack("laravel-inertia-react")), encoding="utf-8")
    modified = tmp_path / "modified.txt"
    modified.write_text("app/Http/Controllers/Auth/LoginController.php\nresources/js/pages/welcome.tsx\n"
                        "app/Http/Controllers/BookingController.php\nroutes/web.php\nconfig/session.php\n", encoding="utf-8")
    run = _run(flavor, "check-shared-files", "--config", str(config), "--modified", str(modified))
    assert run.returncode == 0, run.stdout + run.stderr
    assert "AVISO: el PR modifica 3 archivo(s) compartido(s)" in run.stdout
    assert "  - resources/js/pages/welcome.tsx" in run.stdout and "BookingController" not in run.stdout
    assert "routes/web.php" not in run.stdout, "wiring files are not listed"
    modified.write_text("app/Http/Controllers/BookingController.php\n", encoding="utf-8")
    run = _run(flavor, "check-shared-files", "--config", str(config), "--modified", str(modified))
    assert run.returncode == 0 and run.stdout.startswith("OK:")
    config.write_text("legacy: false\n", encoding="utf-8")
    run = _run(flavor, "check-shared-files", "--config", str(config), "--modified", str(modified))
    assert run.returncode == 0 and "shared_globs vacio" in run.stdout


def test_shared_globs_rendered_for_every_stack() -> None:
    assert set(SHARED_GLOBS) == set(MAS_STACKS)
    for stack_id in MAS_STACKS:
        data = yaml.safe_load(render_hygiene_yml(get_mas_stack(stack_id)))
        assert data["shared_globs"] == list(SHARED_GLOBS[stack_id]) and data["shared_globs"], stack_id
    workflow = (REPO / "presets" / "mas-core" / "templates" / "ci" / "pr-hygiene.yml").read_text(encoding="utf-8")
    assert "git diff --diff-filter=M --name-only" in workflow and "check-shared-files.sh --config .specify/hygiene.yml --modified" in workflow

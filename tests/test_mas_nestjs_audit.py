"""D28-32 y D28-33: audit high del esqueleto y selectores HTML del lockfile."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from packaging.version import InvalidVersion, Version

REPO = Path(__file__).resolve().parents[1]
REFERENCE = REPO / "presets" / "mas-stack-nestjs-react" / "reference"
LOCK = REFERENCE / "pnpm-lock.yaml"
WORKSPACE = REFERENCE / "pnpm-workspace.yaml"
SMOKE = REPO / ".github" / "workflows" / "nestjs-react-smoke.yml"
SECURITY = REFERENCE / ".github" / "workflows" / "security.yml"

# GHSA publicados después del 17-dic-2026. El parche es la versión mínima del aviso.
PATCHED = {
    "mysql2": Version("3.25.0"),  # GHSA-f763-mv98-7rv9
    "parse5": Version("8.1.1"),  # GHSA-wp8c-jm64-5g84
    "domutils": Version("4.1.0"),  # GHSA-42h4-gpjh-8xhf y GHSA-67qx-9g9r-35qr
    "js-yaml": Version("4.3.3"),  # GHSA-2xrw-5p2q-h55j
}
SCOPED_OVERRIDES = (
    '"mysql2@<=3.24.6": "3.25.0"',
    '"parse5@>=7.0.0 <8.1.1": "8.1.1"',
    '"domutils@<=4.0.2": "4.1.0"',
    '"js-yaml@>=4.0.0 <4.3.3": "4.3.3"',
)
PACKAGE_HEADER = re.compile(
    r"^  '?((?:@[^/\s]+/)?[^@\s']+)@([^:\s'(]+)",
    re.MULTILINE,
)


def _resolved_versions(lock: str, name: str) -> list[Version]:
    found: list[Version] = []
    for package, raw in PACKAGE_HEADER.findall(lock):
        if package != name:
            continue
        try:
            found.append(Version(raw))
        except InvalidVersion:
            continue
    return found


def test_d28_32_lockfile_resolves_patched_high_audit_packages() -> None:
    lock = LOCK.read_text(encoding="utf-8")
    workspace = WORKSPACE.read_text(encoding="utf-8")
    smoke = SMOKE.read_text(encoding="utf-8")
    security = SECURITY.read_text(encoding="utf-8")

    for name, minimum in PATCHED.items():
        versions = _resolved_versions(lock, name)
        assert versions, f"{name} no aparece en el lockfile"
        for version in versions:
            assert version >= minimum, f"{name}@{version} < {minimum}"

    for override in SCOPED_OVERRIDES:
        assert override in workspace

    assert "pnpm audit --audit-level=high" in smoke
    assert "pnpm audit --audit-level=high" in security
    assert "audit-level=moderate" not in smoke
    assert "audit-level=low" not in smoke
    assert "GHSA-fc5q-39xc-vjpf" in workspace
    ignored = workspace.split("ignoreGhsas:", 1)[-1]
    for ghsa in (
        "GHSA-f763-mv98-7rv9",
        "GHSA-wp8c-jm64-5g84",
        "GHSA-42h4-gpjh-8xhf",
        "GHSA-67qx-9g9r-35qr",
        "GHSA-2xrw-5p2q-h55j",
    ):
        assert ghsa not in ignored


def test_d28_33_html_selectors_run_against_the_installed_lockfile() -> None:
    script = REFERENCE / "scripts" / "check-html-select.mjs"
    package = (REFERENCE / "package.json").read_text(encoding="utf-8")
    workspace = WORKSPACE.read_text(encoding="utf-8")
    regressions = (REPO / "presets" / "mas-stack-nestjs-react" / "REGRESIONES.md").read_text(
        encoding="utf-8"
    )

    assert script.is_file()
    source = script.read_text(encoding="utf-8")
    assert "cheerio" in source and "juice" in source and "css-select" in source
    assert "node scripts/check-html-select.mjs" in package
    assert "patchedDependencies:" in workspace
    assert "domutils@4.1.0: patches/domutils@4.1.0.patch" in workspace
    assert (REFERENCE / "patches" / "domutils@4.1.0.patch").is_file()
    assert "| D28-33 |" in regressions

    node = shutil.which("node")
    installed = REFERENCE / "node_modules" / ".pnpm"
    if node is None or not installed.is_dir():
        return
    completed = subprocess.run(
        [node, str(script)],
        cwd=REFERENCE,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr

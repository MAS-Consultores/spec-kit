"""Refresh kit-managed files when ``specify init`` runs over an existing project.

``specify init --here --force --stack <id>`` on a project that already has a
``.specify/`` used to keep the installed presets, the constitution, and the
skeleton configuration from the older kit while printing "Project ready". This
module decides, file by file, what the kit owns and may replace, and what the
project changed and must keep.

Rules (documented in docs/mas/initialization-contract.md, "Kit refresh"):

* ``.specify/presets/<id>``: kit-owned. Reinstalled when the bundled preset
  differs from the installed copy.
* ``.specify/scripts``, ``.specify/templates``, ``.specify/testing``,
  ``.specify/reference``, ``.specify/memory/stack*.md`` and the other memory
  files: kit-owned, always rewritten (unchanged behavior).
* ``.specify/memory/constitution.md``: replaced when the installed file is an
  unmodified kit copy (its hash matches ``.constitution-template.json`` or a
  known kit release). When the project amended it, it is kept: if its
  ``**Version**`` is lower than the kit's, the kit's proposal is written next
  to it as ``constitution.kit-<version>.md`` and init reports the project as
  not up to date until someone merges it and sets the version.
* Root files that came from the kit (testing kit files, the nestjs-react
  skeleton's tooling configuration): updated only when the file is still
  byte-identical (ignoring CRLF) to the previous kit copy; otherwise kept and
  listed. Application code, ``specs/`` and project data are never touched.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

CONSTITUTION_VERSION_RE = re.compile(r"\*\*Version\*\*:\s*([0-9]+(?:\.[0-9]+){1,2})")

# sha256 of constitution.md exactly as earlier MAS kits generated it, for
# projects without a .constitution-template.json sidecar.
KNOWN_KIT_CONSTITUTIONS: dict[str, str] = {
    "a52966f0150ef067bac5be91fed58ca30d28a6272455f3d7a60d99d8f427de11": "1.3.0 mas-core",
    "f83f25d063df11aae3c0b5489ac8db5cac777093c8eaf4b523068e77463ee142": "1.3.0 mas-stack-nestjs-react",
    "fda6cd752e8cda3d4455c19b9cb5f5d4e0a1e5fabb65972a95a14a3d568828b5": "1.4.0 mas-core",
    "5eae8ef56902846b4d61aab41c5e0baca7d3172d660886a7904957e88115e043": "1.4.0 mas-stack-nestjs-react",
    "5aa67e1956404c632ae6d0ac3732ad392e5edefa2c9498d42d906ed2ce71d4a4": "1.5.0 mas-core",
    "4293ab32cbb286cc9905ebc108fdf9be497784a26f3bb062a53e8c9ebb7c9080": "1.5.0 mas-stack-nestjs-react",
    "a41f53551c0984da2929613d90055c4489312308c719bb239458ddb121abdfeb": "1.6.0 mas-core",
    "4ae03a840a07bf94e0a9b52e6c223734d40fa5f7ecfa2eb44ba7fd03630cb99b": "1.6.0 mas-stack-nestjs-react",
}

# Skeleton files that are tooling, not application code. Only these may be
# refreshed at the project root from .specify/reference.
SKELETON_TOOLING_DIRS = ("eslint/", "scripts/", ".github/workflows/", ".githooks/", "templates/")
SKELETON_TOOLING_FILES = frozenset({
    "eslint.config.js",
    "knip.json",
    "knip.product.json",
    "quality-gates.json",
    ".dependency-cruiser.cjs",
    ".dependency-cruiser.fixtures.cjs",
    ".oxlintrc.json",
    ".semgrep.yml",
    ".gitleaks.toml",
    ".size-limit.json",
    ".nvmrc",
    "commitlint.config.mjs",
    "renovate.json",
    "tsconfig.base.json",
})

_IGNORED_INSTALLED = frozenset({".composed", "__pycache__"})


@dataclass
class KitRefreshReport:
    """What a re-init over an existing kit install changed, kept, or left stale."""

    active: bool = False
    updated: list[tuple[str, str]] = field(default_factory=list)
    kept: list[tuple[str, str]] = field(default_factory=list)
    current: list[str] = field(default_factory=list)
    stale: list[str] = field(default_factory=list)

    def mark_updated(self, path: str, detail: str = "") -> None:
        self.updated.append((path, detail))

    def mark_kept(self, path: str, reason: str) -> None:
        self.kept.append((path, reason))

    def mark_current(self, path: str) -> None:
        self.current.append(path)

    def mark_stale(self, message: str) -> None:
        self.stale.append(message)

    @property
    def is_current(self) -> bool:
        return not self.stale

    def render_lines(self) -> list[str]:
        lines: list[str] = []
        if self.updated:
            lines.append("[green]Updated from the kit:[/green]")
            lines.extend(f"  • {path}" + (f" [dim]({detail})[/dim]" if detail else "") for path, detail in self.updated)
        if self.kept:
            lines.append("[yellow]Kept (changed by the project):[/yellow]")
            lines.extend(f"  • {path} [dim]— {reason}[/dim]" for path, reason in self.kept)
        if self.current:
            lines.append(f"[dim]Already current: {', '.join(self.current)}[/dim]")
        if self.stale:
            lines.append("[red]Not up to date:[/red]")
            lines.extend(f"  • {message}" for message in self.stale)
        return lines


def normalized(data: bytes) -> bytes:
    """Compare text the same on LF and CRLF checkouts."""
    return data.replace(b"\r\n", b"\n")


def constitution_version(data: bytes | str | None) -> str | None:
    if data is None:
        return None
    text = data.decode("utf-8", "replace") if isinstance(data, bytes) else data
    match = CONSTITUTION_VERSION_RE.search(text)
    return match.group(1) if match else None


def version_tuple(version: str | None) -> tuple[int, ...]:
    if not version:
        return ()
    parts = [int(part) for part in version.split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


# ---------------------------------------------------------------- presets


def _walk(root: Path, ignore: Callable[[str, list[str]], set[str]] | None, skip: frozenset[str]) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    if not root.is_dir():
        return files

    def visit(directory: Path) -> None:
        names = sorted(entry.name for entry in directory.iterdir())
        ignored = set(ignore(str(directory), names)) if ignore else set()
        for name in names:
            if name in ignored or name in skip:
                continue
            path = directory / name
            if path.is_dir():
                visit(path)
            elif path.is_file():
                files[path.relative_to(root).as_posix()] = normalized(path.read_bytes())

    visit(root)
    return files


def preset_differs(bundled: Path, installed: Path) -> bool:
    """True when the installed preset is not the bundled one (content, not version)."""
    from ._install_ignore import load_install_ignore
    from .presets import PresetValidationError

    ignore = load_install_ignore(bundled, ".presetignore", PresetValidationError)
    return _walk(bundled, ignore, frozenset({"__pycache__"})) != _walk(installed, None, _IGNORED_INSTALLED)


# ------------------------------------------------------------ constitution


def resolve_kit_constitution(project_root: Path) -> bytes | None:
    """The constitution the installed presets would generate now."""
    from .presets import PresetResolver

    resolver = PresetResolver(project_root)
    layers = resolver.collect_all_layers("constitution-template", "template")
    if not layers:
        return None
    top = layers[0]
    if top["strategy"] == "replace":
        return top["path"].read_bytes()
    composed = resolver.resolve_content("constitution-template", "template")
    return composed.encode("utf-8") if composed is not None else None


def constitution_is_kit_copy(memory: Path, content: bytes) -> bool:
    """The live constitution is exactly what a kit generated (not amended)."""
    import json

    digest = hashlib.sha256(content).hexdigest()
    provenance = memory.parent / ".constitution-template.json"
    if provenance.is_file():
        try:
            recorded = str(json.loads(provenance.read_text(encoding="utf-8")).get("sha256", ""))
        except (ValueError, OSError, AttributeError):
            recorded = ""
        if recorded.removeprefix("sha256:") == digest:
            return True
    return digest in KNOWN_KIT_CONSTITUTIONS


def refresh_constitution(project_root: Path, tracker, report: KitRefreshReport) -> None:
    """Replace an unmodified kit constitution; keep and flag an amended one."""
    from . import ensure_constitution_from_template
    from .presets import _materialize_constitution_template
    from .shared_infra import _write_shared_bytes

    memory = project_root / ".specify" / "memory" / "constitution.md"
    if not memory.is_file():
        ensure_constitution_from_template(project_root, tracker)
        return
    proposed = resolve_kit_constitution(project_root)
    if tracker:
        tracker.add("constitution", "Constitution setup")
    if proposed is None:
        if tracker:
            tracker.skip("constitution", "existing file preserved (no kit template)")
        return
    current = memory.read_bytes()
    current_version = constitution_version(current) or "?"
    kit_version = constitution_version(proposed) or "?"
    rel = ".specify/memory/constitution.md"
    if normalized(current) == normalized(proposed):
        report.mark_current(f"constitution {kit_version}")
        if tracker:
            tracker.complete("constitution", f"up to date ({kit_version})")
        return
    if constitution_is_kit_copy(memory, current):
        _materialize_constitution_template(project_root, memory)
        detail = f"{current_version} → {kit_version}, unmodified kit copy"
        report.mark_updated(rel, detail)
        if tracker:
            tracker.complete("constitution", f"updated {current_version} → {kit_version}")
        return
    current_tuple = version_tuple(constitution_version(current))
    kit_tuple = version_tuple(constitution_version(proposed))
    if current_tuple and kit_tuple and current_tuple >= kit_tuple:
        report.mark_kept(rel, f"amended by the project; its version {current_version} ≥ kit {kit_version}")
        if tracker:
            tracker.complete("constitution", f"kept amended {current_version} (kit {kit_version})")
        return
    side = memory.with_name(f"constitution.kit-{kit_version}.md")
    _write_shared_bytes(project_root, side, proposed)
    side_rel = f".specify/memory/{side.name}"
    report.mark_kept(rel, f"amended by the project ({current_version}); kit {kit_version} written to {side_rel}")
    report.mark_stale(
        f"constitution is {current_version}, the kit ships {kit_version}: merge {side_rel} into "
        f"{rel} and set its Version to {kit_version} or higher"
    )
    if tracker:
        tracker.error("constitution", f"kept amended {current_version}; kit {kit_version} → {side.name}")


# ---------------------------------------------------- root files from kit


def refresh_root_file(
    project_root: Path,
    rel: str,
    new: bytes,
    previous: bytes | None,
    report: KitRefreshReport | None,
    *,
    source_hint: str,
    mode: int = 0o644,
) -> str:
    """Three-way refresh of one root file the kit wrote earlier.

    Returns ``current``, ``updated``, ``kept`` or ``missing``.
    """
    from .shared_infra import _write_shared_bytes

    dest = project_root / rel
    if not dest.is_file() or dest.is_symlink():
        return "missing"
    existing = normalized(dest.read_bytes())
    if existing == normalized(new):
        return "current"
    if previous is not None and existing == normalized(previous):
        _write_shared_bytes(project_root, dest, new, mode=mode)
        if report is not None:
            report.mark_updated(rel, "unmodified kit copy")
        return "updated"
    if report is not None:
        report.mark_kept(rel, f"differs from the kit; the kit version is in {source_hint}")
    return "kept"


def is_skeleton_tooling(rel: str) -> bool:
    if rel in SKELETON_TOOLING_FILES:
        return True
    return rel.startswith(SKELETON_TOOLING_DIRS) and "/node_modules/" not in f"/{rel}"


def snapshot_tree(path: Path) -> Path | None:
    """Copy ``path`` to a temporary directory (caller removes it)."""
    if not path.is_dir():
        return None
    target = Path(tempfile.mkdtemp(prefix="speckit-ref-")) / "ref"
    shutil.copytree(path, target, symlinks=True)
    return target


def refresh_skeleton_from_reference(
    project_root: Path,
    old_reference: Path | None,
    new_reference: Path,
    report: KitRefreshReport,
) -> None:
    """Update root tooling files that are still the previous reference copy."""
    for path in sorted(new_reference.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(new_reference).as_posix()
        if not is_skeleton_tooling(rel):
            continue
        previous_path = old_reference / rel if old_reference is not None else None
        previous = previous_path.read_bytes() if previous_path is not None and previous_path.is_file() else None
        mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
        refresh_root_file(
            project_root,
            rel,
            path.read_bytes(),
            previous,
            report,
            source_hint=f".specify/reference/{rel}",
            mode=mode,
        )


def discard_snapshot(path: Path | None) -> None:
    if path is not None:
        shutil.rmtree(path.parent, ignore_errors=True)


def replace_reference_skeleton(
    project_root: Path,
    reference: Path,
    report: KitRefreshReport | None,
) -> None:
    """Replace ``.specify/reference`` with the bundled skeleton and refresh the root tooling files."""
    dest = project_root / ".specify" / "reference"
    previous = snapshot_tree(dest) if report is not None and report.active else None
    try:
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(reference, dest)
        if report is not None and report.active:
            refresh_skeleton_from_reference(project_root, previous, dest, report)
    finally:
        discard_snapshot(previous)


def snapshot_root_files(project_root: Path, rels: Iterable[str]) -> dict[str, bytes | None]:
    """Bytes of each root file the kit owns (``None`` when it does not exist yet)."""
    return {
        rel: (project_root / rel).read_bytes() if (project_root / rel).is_file() else None
        for rel in rels
    }


def mark_changed_root_files(
    project_root: Path,
    before: dict[str, bytes | None],
    report: KitRefreshReport,
) -> None:
    """Report the root files whose bytes changed since :func:`snapshot_root_files`."""
    for rel, old in before.items():
        path = project_root / rel
        new = path.read_bytes() if path.is_file() else None
        if new is not None and new != old:
            report.mark_updated(rel, "kit-owned" if old is not None else "added by the kit")


def stale_presets(project_root: Path, preset_ids: Iterable[str]) -> list[str]:
    """Installed presets that still differ from the bundled ones."""
    from ._assets import _locate_bundled_preset

    stale: list[str] = []
    for preset_id in preset_ids:
        bundled = _locate_bundled_preset(preset_id)
        installed = project_root / ".specify" / "presets" / preset_id
        if bundled is None:
            continue
        if not installed.is_dir() or preset_differs(bundled, installed):
            stale.append(preset_id)
    return stale

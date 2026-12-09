"""Per-stack automated testing kits installed by ``specify init --stack``.

The kits live in ``presets/mas-core/testing/``:

``shared/project/``
    Files every PHP kit installs (``report.py``, the Playwright package).
``<kit>/project/``
    Files of one kit (workflow, CI scripts, e2e specs). They override ``shared``.
``<kit>/examples/`` and ``<kit>/README.md``
    Reference material. Copied to ``.specify/testing/`` only.
``tools/check_testing_config.py``
    Deterministic checker used by the ``mas-testing-config`` skill.

Text files may contain ``@@TOKEN@@`` markers. They are rendered per stack with
:func:`testing_tokens`. A line whose only content is a marker with an empty
value is dropped, so optional YAML lines disappear cleanly.

Install rules:

* ``.specify/testing/`` is always refreshed with the rendered kit, examples,
  README, checker, and ``kit.json``.
* Project files (``.github/workflows/tests.yml``, ``.github/scripts/*``,
  ``e2e/*``) are written at the project root only when the integration is not
  ``none`` and the file does not exist yet. Existing files are never replaced.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .mas import MAS_CORE_PRESET_ID, MasStack

NODE_VERSION = "26.13.1"
"""Exact Node.js release for every MAS testing kit (Active LTS "Lithium")."""

GITHUB_RUNNER = "ubuntu-latest"
"""Only GitHub-hosted runner label used by the kit workflows."""

PLAYWRIGHT_VERSION = "1.65.1"
TYPESCRIPT_VERSION = "7.0.2"
PLAYWRIGHT_ARTIFACTS = {"screenshot": "off", "video": "off", "trace": "off"}

TESTING_DIRNAME = "testing"
INSTALLED_DIR = Path(".specify") / "testing"
KIT_MANIFEST = "kit.json"
CHECKER_NAME = "check_testing_config.py"

_TOKEN_RE = re.compile(r"@@([A-Z][A-Z0-9_]*)@@")
_EXECUTABLE_SUFFIXES = (".sh",)
_TEXT_SUFFIXES = (
    ".sh", ".yml", ".yaml", ".py", ".php", ".ts", ".js", ".cjs", ".mjs", ".json",
    ".md", ".xml", ".feature", ".txt", "",
)

_MYSQL_57_OPTIONS = (
    "--ulimit nofile=65536:65536"
)


@dataclass(frozen=True)
class TestingKit:
    """How one stack maps to a kit folder and its rendered values."""

    kit: str
    tokens: dict[str, str] = field(default_factory=dict)


# Moodle 5.3 (MOODLE_503_STABLE, estable desde el 5 de octubre de 2026): PHP >= 8.3 (8.4 soportado),
# MySQL >= 8.4, PHPUnit 12 (moodle/moodle-testing 2.x) y moodle-plugin-ci 4.5.12+.
_MOODLE5 = {
    "MOODLE_BRANCH": "MOODLE_503_STABLE",
    "PHP_VERSION": "8.3",
    "PHPUNIT_CONSTRAINT": "^12",
    "MOODLE_PLUGIN_CI": "^4.5.12",
    "MYSQL_IMAGE": "mysql:8.4",
    "MYSQL_NOTE": "Moodle 5.3 exige MySQL 8.4 o superior",
    "MYSQL_EXTRA_OPTIONS": "",
    "E2E_BASE_URL": "http://127.0.0.1:8001",
}

TESTING_KITS: dict[str, TestingKit] = {
    "cakephp2-mysql": TestingKit(
        kit="cakephp2",
        tokens={
            "PHP_VERSION": "7.1",
            "MYSQL_IMAGE": "mysql:5.7",
            "MYSQL_EXTRA_OPTIONS": _MYSQL_57_OPTIONS,
            "E2E_BASE_URL": "http://127.0.0.1:8000",
        },
    ),
    "laravel-inertia-react": TestingKit(
        kit="laravel",
        tokens={
            "PHP_VERSION": "8.3",
            "MYSQL_IMAGE": "mysql:8.4",
            "MYSQL_EXTRA_OPTIONS": "",
            "E2E_BASE_URL": "http://127.0.0.1:8000",
        },
    ),
    "moodle3": TestingKit(
        kit="moodle",
        tokens={
            "MOODLE_BRANCH": "MOODLE_311_STABLE",
            "PHP_VERSION": "7.4",
            "PHPUNIT_CONSTRAINT": "^9.6",
            "MOODLE_PLUGIN_CI": "^4",
            "MYSQL_IMAGE": "mysql:8.0",
            "MYSQL_NOTE": "Moodle 3.11 acepta MySQL 5.7 u 8.0",
            "MYSQL_EXTRA_OPTIONS": "",
            "E2E_BASE_URL": "http://127.0.0.1:8001",
        },
    ),
    "moodle5-plugin": TestingKit(kit="moodle", tokens=dict(_MOODLE5)),
    "moodle5-portal": TestingKit(kit="moodle", tokens=dict(_MOODLE5)),
}
"""Stacks with a testing kit. ``nestjs-react`` keeps the gates of its reference skeleton."""


GITIGNORE_HEADER = "# Artefactos locales del kit de testing MAS"
GITIGNORE_REPORTS = "/reports/"
GITIGNORE_MOODLE_CORE = "/moodle-core/"


def gitignore_entries(kit: TestingKit) -> tuple[str, ...]:
    """Return the ``.gitignore`` lines the kit needs at the project root.

    Every kit writes JUnit files to ``reports/``. The Moodle kit also clones
    Moodle into ``moodle-core/`` (local runs and the Playwright job).
    """
    if kit.kit == "moodle":
        return (GITIGNORE_MOODLE_CORE, GITIGNORE_REPORTS)
    return (GITIGNORE_REPORTS,)


def _gitignore_key(line: str) -> str:
    return line.strip().strip("/")


def ensure_gitignore(project_path: Path, entries: tuple[str, ...] | list[str]) -> list[str]:
    """Add the missing ``entries`` to ``project_path/.gitignore``. Return the added lines.

    Never rewrites existing lines: an existing file only gets the lines it lacks
    (``reports``, ``reports/``, ``/reports`` and ``/reports/`` count as the same
    line), keeping its line endings. A missing file is created. A symlinked
    ``.gitignore`` is left alone so the kit never writes outside the project.
    """
    path = project_path / ".gitignore"
    if path.is_symlink():
        return []
    text = ""
    if path.is_file():
        with path.open(encoding="utf-8", newline="") as handle:
            text = handle.read()
    lines = text.splitlines()
    present = {_gitignore_key(line) for line in lines}
    missing = [entry for entry in entries if _gitignore_key(entry) not in present]
    if not missing:
        return []
    newline = "\r\n" if "\r\n" in text else "\n"
    block = [] if GITIGNORE_HEADER in (line.strip() for line in lines) else [GITIGNORE_HEADER]
    block += missing
    prefix = ""
    if text:
        prefix = ("" if text.endswith("\n") else newline) + newline
    from .integrations._file_changes import changing_file

    path.parent.mkdir(parents=True, exist_ok=True)
    # Journaled like every other init write, so a rolled-back init also restores the root .gitignore.
    with changing_file(path), path.open("a", encoding="utf-8", newline="") as handle:
        handle.write(prefix + newline.join(block) + newline)
    return missing


def testing_kit_for(stack_id: str) -> TestingKit | None:
    """Return the kit for a stack, or ``None`` when the stack has its own test setup."""
    return TESTING_KITS.get(stack_id)


def testing_tokens(stack: MasStack, kit: TestingKit) -> dict[str, str]:
    """Return every marker value used to render ``kit`` for ``stack``."""
    return {
        "STACK_ID": stack.id,
        "STACK_DISPLAY_NAME": stack.display_name,
        "NODE_VERSION": NODE_VERSION,
        "NODE_MAJOR": NODE_VERSION.split(".")[0],
        "GITHUB_RUNNER": GITHUB_RUNNER,
        "PLAYWRIGHT_VERSION": PLAYWRIGHT_VERSION,
        "TYPESCRIPT_VERSION": TYPESCRIPT_VERSION,
        "E2E_PACKAGE_NAME": f"{kit.kit}-e2e",
        **kit.tokens,
    }


def render_text(text: str, tokens: dict[str, str], *, source: str = "<kit>") -> str:
    """Replace ``@@TOKEN@@`` markers. Unknown markers raise ``RuntimeError``."""
    lines: list[str] = []
    for line in text.replace("\r\n", "\n").split("\n"):
        stripped = line.strip()
        whole = _TOKEN_RE.fullmatch(stripped)
        if whole and whole.group(1) in tokens and tokens[whole.group(1)] == "":
            continue

        def _sub(match: re.Match[str]) -> str:
            name = match.group(1)
            if name not in tokens:
                raise RuntimeError(f"Unknown testing kit marker @@{name}@@ in {source}")
            return tokens[name]

        lines.append(_TOKEN_RE.sub(_sub, line))
    return "\n".join(lines)


def _is_text(path: Path) -> bool:
    return path.suffix in _TEXT_SUFFIXES or path.name.startswith(".")


def _kit_root() -> Path:
    from ._assets import _locate_bundled_preset, _repo_root

    bundled = _locate_bundled_preset(MAS_CORE_PRESET_ID)
    if bundled is not None and (bundled / TESTING_DIRNAME).is_dir():
        return bundled / TESTING_DIRNAME
    fallback = _repo_root() / "presets" / MAS_CORE_PRESET_ID / TESTING_DIRNAME
    if fallback.is_dir():
        return fallback
    raise RuntimeError("MAS testing kit not found in the bundled mas-core preset")


def _files_under(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


@dataclass
class RenderedKit:
    """Rendered kit content keyed by POSIX relative path."""

    project: dict[str, bytes]
    reference: dict[str, bytes]


def render_kit(stack: MasStack, kit: TestingKit, root: Path | None = None) -> RenderedKit:
    """Render the shared and kit files for ``stack`` without touching disk."""
    base = root or _kit_root()
    tokens = testing_tokens(stack, kit)

    def load(path: Path) -> bytes:
        data = path.read_bytes()
        if not _is_text(path):
            return data
        text = render_text(data.decode("utf-8"), tokens, source=path.as_posix())
        return text.encode("utf-8")

    project: dict[str, bytes] = {}
    for layer in (base / "shared" / "project", base / kit.kit / "project"):
        for path in _files_under(layer):
            project[path.relative_to(layer).as_posix()] = load(path)

    reference: dict[str, bytes] = {}
    for rel, payload in project.items():
        reference[f"project/{rel}"] = payload
    examples = base / kit.kit / "examples"
    for path in _files_under(examples):
        reference[f"examples/{path.relative_to(examples).as_posix()}"] = load(path)
    readme = base / kit.kit / "README.md"
    if readme.is_file():
        reference[f"README-{kit.kit}.md"] = load(readme)
    for name in ("README.md", "GUIA.md"):
        doc = base / name
        if doc.is_file():
            reference[name] = load(doc)
    checker = base / "tools" / CHECKER_NAME
    if checker.is_file():
        reference[CHECKER_NAME] = load(checker)
    return RenderedKit(project=project, reference=reference)


def _mode_for(rel: str) -> int:
    return 0o755 if rel.endswith(_EXECUTABLE_SUFFIXES) or rel.endswith(CHECKER_NAME) else 0o644


def install_testing_kit(
    project_path: Path,
    stack: MasStack,
    report: object | None = None,
) -> dict[str, list[str]] | None:
    """Install the stack's testing kit. Return written and skipped project files.

    Root files are written when missing. An existing root file is updated only
    when it is still the copy the previous kit installed (the reference under
    ``.specify/testing/project/``); a file the project changed is kept.

    Returns ``None`` when the stack has no kit (``nestjs-react``).
    """
    from .kit_refresh import refresh_root_file

    from .integrations._file_changes import make_directories, write_text
    from .shared_infra import _write_shared_bytes

    kit = testing_kit_for(stack.id)
    if kit is None:
        _install_checker_only(project_path, stack)
        return None

    rendered = render_kit(stack, kit)
    integration = _read_integration(project_path)

    installed_root = project_path / INSTALLED_DIR
    written: list[str] = []
    skipped: list[str] = []
    updated: list[str] = []
    if integration != "none":
        for rel, payload in rendered.project.items():
            dest = project_path / rel
            if dest.exists() or dest.is_symlink():
                previous_path = installed_root / "project" / rel
                previous = previous_path.read_bytes() if previous_path.is_file() else None
                state = refresh_root_file(
                    project_path,
                    rel,
                    payload,
                    previous,
                    report,  # type: ignore[arg-type]
                    source_hint=f"{INSTALLED_DIR.as_posix()}/project/{rel}",
                    mode=_mode_for(rel),
                )
                if state == "updated":
                    updated.append(rel)
                else:
                    skipped.append(rel)
                continue
            make_directories(dest.parent)
            _write_shared_bytes(project_path, dest, payload, mode=_mode_for(rel))
            written.append(rel)
        gitignore_added = ensure_gitignore(project_path, gitignore_entries(kit))
    else:
        gitignore_added = []

    for rel, payload in rendered.reference.items():
        dest = installed_root / rel
        make_directories(dest.parent)
        _write_shared_bytes(project_path, dest, payload, mode=_mode_for(rel))

    manifest = {
        "stack": stack.id,
        "kit": kit.kit,
        "node_version": NODE_VERSION,
        "github_runner": GITHUB_RUNNER,
        "playwright": {"version": PLAYWRIGHT_VERSION, **PLAYWRIGHT_ARTIFACTS},
        "project_files": sorted(rendered.project),
        "written": sorted(written),
        "updated_unmodified": sorted(updated),
        "skipped_existing": sorted(skipped),
        "gitignore": list(gitignore_entries(kit)),
        "gitignore_added": gitignore_added,
    }
    write_text(installed_root / KIT_MANIFEST, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    return {
        "written": sorted(written),
        "updated": sorted(updated),
        "skipped": sorted(skipped),
        "gitignore_added": gitignore_added,
    }


def _install_checker_only(project_path: Path, stack: MasStack) -> None:
    """Stacks with their own test setup still get the checker and ``kit.json``."""
    from .integrations._file_changes import make_directories, write_text
    from .shared_infra import _write_shared_bytes

    base = _kit_root()
    installed_root = project_path / INSTALLED_DIR
    make_directories(installed_root)
    tokens = {"NODE_VERSION": NODE_VERSION, "NODE_MAJOR": NODE_VERSION.split(".")[0]}
    for name in (CHECKER_NAME,):
        source = base / "tools" / name
        payload = render_text(source.read_text(encoding="utf-8"), tokens, source=source.as_posix())
        _write_shared_bytes(project_path, installed_root / name, payload.encode("utf-8"), mode=_mode_for(name))
    manifest = {
        "stack": stack.id,
        "kit": None,
        "node_version": NODE_VERSION,
        "github_runner": GITHUB_RUNNER,
        "playwright": {**PLAYWRIGHT_ARTIFACTS},
        "note": "Stack con gates propios en su esqueleto de referencia; solo se instala el revisor.",
    }
    write_text(installed_root / KIT_MANIFEST, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


def _read_integration(project_path: Path) -> str:
    options = project_path / ".specify" / "init-options.json"
    try:
        return json.loads(options.read_text(encoding="utf-8")).get("integration") or ""
    except (FileNotFoundError, ValueError):
        return ""


def render_to_directory(stack_id: str, out_dir: Path, *, overwrite: bool = False) -> list[str]:
    """Write the rendered project files of ``stack_id`` under ``out_dir``.

    Used to adapt the kit to a project that was not created with ``specify init``.
    Existing files are kept unless ``overwrite`` is true. ``.gitignore`` only gets
    the kit lines it lacks, even with ``overwrite``. Returns written paths.
    """
    from .mas import get_mas_stack

    stack = get_mas_stack(stack_id)
    kit = testing_kit_for(stack.id)
    if kit is None:
        raise ValueError(f"Stack '{stack_id}' has no MAS testing kit")
    rendered = render_kit(stack, kit)
    written: list[str] = []
    for rel, payload in sorted(rendered.project.items()):
        dest = out_dir / rel
        if dest.exists() and not overwrite:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(payload)
        dest.chmod(_mode_for(rel))
        written.append(rel)
    if ensure_gitignore(out_dir, gitignore_entries(kit)):
        written.append(".gitignore")
    return written


def main(argv: list[str] | None = None) -> int:
    """``python -m specify_cli.mas_testing render --stack <id> --out <dir>``."""
    import argparse

    parser = argparse.ArgumentParser(prog="python -m specify_cli.mas_testing")
    sub = parser.add_subparsers(dest="command", required=True)
    render = sub.add_parser("render", help="write the rendered kit of a stack into a folder")
    render.add_argument("--stack", required=True, choices=sorted(TESTING_KITS))
    render.add_argument("--out", required=True, type=Path)
    render.add_argument("--overwrite", action="store_true", help="replace files that already exist")
    args = parser.parse_args(argv)
    written = render_to_directory(args.stack, args.out, overwrite=args.overwrite)
    for rel in written:
        print(rel)
    print(f"{len(written)} file(s) written to {args.out}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

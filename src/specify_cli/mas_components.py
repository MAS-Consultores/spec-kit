"""Mandatory components per MAS stack: one registry, every copy derived or checked.

Source of truth: ``presets/mas-core/components.yml`` (shared components, each
with the ``stacks`` it applies to) plus ``presets/mas-stack-<id>/components.yml``.
From those files the kit derives:

- ``.specify/components.json`` at init: the machine-readable copy that
  ``check-components.sh`` / ``check-components.ps1`` verify in the project;
- the ``# Mandatory Components`` section of ``.specify/memory/stack.md``;
- ``docs/mas/components.md`` (kept equal to :func:`render_components_doc` by a test).

The prose copies that cannot be generated (stack templates, constitution
append, ``MasStack`` fields in ``mas.py``, Semgrep rule files, gate config) are
pinned by ``docs`` anchors and ``gate_config``; ``tests/test_mas_components.py``
fails when any copy drifts from the registry.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

REGISTRY_FILENAME = "components.yml"
INSTALLED_JSON = Path(".specify") / "components.json"
DEBT_FILE = Path(".specify") / "components-debt.yml"
SCHEMA_VERSION = 1

CATEGORIES = ("security", "quality", "sast", "supply-chain", "testing")
EVIDENCE_KINDS = ("file", "contains", "not_contains", "package", "no_package")
MODES = ("block", "report")
# Principle I base controls (plan-template "Security Controls" rows S1-S9).
SECURITY_CONTROLS = {
    1: "Deny by default",
    2: "CSRF and safe methods",
    3: "Input validation",
    4: "Output escaping",
    5: "Secrets and flags",
    6: "Session cookies",
    7: "Login throttling",
    8: "No error leakage",
    9: "Security logging",
    10: "Multi-institution context",
}
# Directory names skipped anywhere, and kit paths (with "/") skipped from the root,
# so a fresh init (examples, reference skeleton) is not mistaken for app code.
SKIP_DIRS = (
    "node_modules", "vendor", "moodle-core", ".git", "dist", "coverage",
    "app/Vendor", ".specify/presets", ".specify/reference", ".specify/testing/examples",
)
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class ComponentRegistryError(ValueError):
    """A registry file does not follow the schema."""


@dataclass(frozen=True)
class StackComponents:
    stack: str
    mode: str
    applies_when: tuple[str, ...]
    gate_config: dict[str, Any]
    components: tuple[dict[str, Any], ...]

    def by_id(self) -> dict[str, dict[str, Any]]:
        return {c["id"]: c for c in self.components}


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


def glob_to_regex(pattern: str) -> str:
    """Translate a project glob (``**``, ``*``, ``?``) to an anchored regex on posix paths.

    The scripts only ever see the regex, so bash (Python ``re``) and PowerShell
    (.NET) match exactly the same paths.
    """
    out = ["^"]
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    out.append("$")
    return "".join(out)


def _validate_component(comp: dict[str, Any], where: str) -> None:
    for key in ("id", "name", "category", "why", "tool", "proof"):
        if not comp.get(key):
            raise ComponentRegistryError(f"{where}: component without '{key}': {comp.get('id')}")
    if not _ID_RE.match(comp["id"]):
        raise ComponentRegistryError(f"{where}: invalid id {comp['id']!r}")
    if comp["category"] not in CATEGORIES:
        raise ComponentRegistryError(f"{where}: {comp['id']}: category {comp['category']!r} not in {CATEGORIES}")
    for control in _as_list(comp.get("controls")):
        if control not in SECURITY_CONTROLS:
            raise ComponentRegistryError(f"{where}: {comp['id']}: unknown control {control}")
    proof = comp["proof"]
    if not isinstance(proof, dict) or not any(proof.get(k) for k in ("gate", "semgrep_rules", "kit_tests", "project_test")):
        raise ComponentRegistryError(f"{where}: {comp['id']}: proof needs gate, semgrep_rules, kit_tests or project_test")
    for ev in _as_list(comp.get("evidence")):
        if not isinstance(ev, dict) or len([k for k in ev if k in EVIDENCE_KINDS]) != 1:
            raise ComponentRegistryError(f"{where}: {comp['id']}: evidence needs exactly one of {EVIDENCE_KINDS}: {ev}")
        kind = next(k for k in ev if k in EVIDENCE_KINDS)
        body = ev[kind]
        if kind == "file":
            if not _as_list(body):
                raise ComponentRegistryError(f"{where}: {comp['id']}: empty file evidence")
        elif kind in ("contains", "not_contains"):
            if not isinstance(body, dict) or not body.get("path") or not body.get("pattern"):
                raise ComponentRegistryError(f"{where}: {comp['id']}: {kind} needs path and pattern")
            re.compile(body["pattern"])
        elif not isinstance(body, dict) or not body.get("manifest") or not body.get("name"):
            raise ComponentRegistryError(f"{where}: {comp['id']}: {kind} needs manifest and name")
    for doc in _as_list(comp.get("docs")):
        if not isinstance(doc, dict) or not doc.get("contains") or not (doc.get("file") or doc.get("stack_field")):
            raise ComponentRegistryError(f"{where}: {comp['id']}: docs anchor needs file or stack_field, and contains")
    if comp.get("required", True) is False and comp.get("evidence"):
        raise ComponentRegistryError(f"{where}: {comp['id']}: an optional component has no evidence")


def _read_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ComponentRegistryError(f"{path}: schema_version must be {SCHEMA_VERSION}")
    return data


def load_stack_components(stack_id: str, presets_dir: Path) -> StackComponents:
    """Merge mas-core components for ``stack_id`` with the stack preset registry."""
    core_path = presets_dir / "mas-core" / REGISTRY_FILENAME
    stack_path = presets_dir / f"mas-stack-{stack_id}" / REGISTRY_FILENAME
    core = _read_yaml(core_path)
    data = _read_yaml(stack_path)
    if data.get("stack") != stack_id:
        raise ComponentRegistryError(f"{stack_path}: stack must be {stack_id!r}")
    mode = data.get("mode")
    if mode not in MODES:
        raise ComponentRegistryError(f"{stack_path}: mode must be one of {MODES}")
    merged: list[dict[str, Any]] = []
    for comp in core.get("components") or []:
        stacks = _as_list(comp.get("stacks"))
        if not stacks:
            raise ComponentRegistryError(f"{core_path}: {comp.get('id')}: shared component without stacks")
        if stack_id not in stacks:
            continue
        comp = {k: v for k, v in comp.items() if k != "stacks"}
        override = (comp.pop("per_stack", None) or {}).get(stack_id) or {}
        comp.update(override)
        comp["source"] = "mas-core"
        comp["docs"] = [
            {k: (v.replace("{stack}", stack_id) if isinstance(v, str) and k == "file" else v) for k, v in doc.items()}
            for doc in _as_list(comp.get("docs"))
        ]
        merged.append(comp)
    for comp in data.get("components") or []:
        merged.append({**comp, "source": f"mas-stack-{stack_id}"})
    seen: set[str] = set()
    for comp in merged:
        _validate_component(comp, str(stack_path))
        if comp["id"] in seen:
            raise ComponentRegistryError(f"{stack_path}: duplicate id {comp['id']}")
        seen.add(comp["id"])
    return StackComponents(
        stack=stack_id,
        mode=mode,
        applies_when=tuple(_as_list(data.get("applies_when"))),
        gate_config=dict(data.get("gate_config") or {}),
        components=tuple(merged),
    )


def _compile_evidence(ev: dict[str, Any]) -> dict[str, Any]:
    kind = next(k for k in ev if k in EVIDENCE_KINDS)
    body = ev[kind]
    if kind == "file":
        paths = _as_list(body)
        return {"kind": kind, "paths": paths, "path_regex": [glob_to_regex(p) for p in paths]}
    if kind in ("contains", "not_contains"):
        paths = _as_list(body["path"])
        return {
            "kind": kind,
            "paths": paths,
            "path_regex": [glob_to_regex(p) for p in paths],
            "pattern": body["pattern"],
        }
    manifests = _as_list(body["manifest"])
    return {
        "kind": kind,
        "paths": manifests,
        "path_regex": [glob_to_regex(p) for p in manifests],
        "name": body["name"],
    }


def render_components_json(registry: StackComponents) -> str:
    """The installed copy the check scripts read (globs already turned into regexes)."""
    items = []
    for comp in registry.components:
        proof = comp["proof"]
        items.append({
            "id": comp["id"],
            "name": comp["name"],
            "category": comp["category"],
            "controls": _as_list(comp.get("controls")),
            "required": comp.get("required", True) is not False,
            "tool": comp["tool"],
            "proof": _proof_text(proof),
            "applies_when": [glob_to_regex(p) for p in _as_list(comp.get("applies_when"))],
            "evidence": [_compile_evidence(ev) for ev in _as_list(comp.get("evidence"))],
        })
    payload = {
        "schema_version": SCHEMA_VERSION,
        "stack": registry.stack,
        "mode": registry.mode,
        "generated_from": [f".specify/presets/mas-core/{REGISTRY_FILENAME}", f".specify/presets/mas-stack-{registry.stack}/{REGISTRY_FILENAME}"],
        "applies_when": [glob_to_regex(p) for p in registry.applies_when],
        "applies_when_globs": list(registry.applies_when),
        "skip_dirs": list(SKIP_DIRS),
        "components": items,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def _proof_text(proof: dict[str, Any]) -> str:
    parts = []
    if proof.get("gate"):
        parts.append(str(proof["gate"]))
    if proof.get("semgrep_rules"):
        parts.append("Semgrep " + ", ".join(_as_list(proof["semgrep_rules"])))
    if proof.get("project_test"):
        parts.append("test: " + str(proof["project_test"]))
    if proof.get("kit_tests"):
        parts.append("kit: " + ", ".join(_as_list(proof["kit_tests"])))
    return "; ".join(parts)


def _evidence_text(comp: dict[str, Any]) -> str:
    if comp.get("required", True) is False:
        return "not checked (optional)"
    out = []
    for ev in _as_list(comp.get("evidence")):
        kind = next(k for k in ev if k in EVIDENCE_KINDS)
        body = ev[kind]
        if kind == "file":
            out.append(" or ".join(f"`{p}`" for p in _as_list(body)))
        elif kind == "contains":
            out.append(f"`{' | '.join(_as_list(body['path']))}` matches `{body['pattern']}`")
        elif kind == "not_contains":
            out.append(f"no `{body['pattern']}` in `{' | '.join(_as_list(body['path']))}`")
        elif kind == "package":
            out.append(f"`{body['name']}` in `{' | '.join(_as_list(body['manifest']))}`")
        else:
            out.append(f"no `{body['name']}` in `{' | '.join(_as_list(body['manifest']))}`")
    return "; ".join(out) if out else "review (plan validation and PR review)"


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def render_components_table(registry: StackComponents, heading: str = "##") -> str:
    rows = [
        f"{heading} `{registry.stack}` (missing component: `{registry.mode}`)",
        "",
        "| ID | Component | Category | Controls | Tool | Why | Proof | Check in the project |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for comp in registry.components:
        controls = ", ".join(str(c) for c in _as_list(comp.get("controls"))) or "—"
        name = comp["name"] + ("" if comp.get("required", True) is not False else " (optional)")
        rows.append(
            f"| `{comp['id']}` | {_cell(name)} | {comp['category']} | {controls} | {_cell(comp['tool'])} | "
            f"{_cell(comp['why'])} | {_cell(_proof_text(comp['proof']))} | {_cell(_evidence_text(comp))} |"
        )
    return "\n".join(rows) + "\n"


def render_stack_section(registry: StackComponents) -> str:
    """``# Mandatory Components`` for ``.specify/memory/stack.md``."""
    return "\n".join([
        "# Mandatory Components",
        "",
        f"Generated by `specify init` from `.specify/presets/mas-core/{REGISTRY_FILENAME}` and "
        f"`.specify/presets/mas-stack-{registry.stack}/{REGISTRY_FILENAME}` (the single source). "
        "Removing a component means changing that registry, not a cleanup PR. "
        "`.specify/scripts/bash/check-components.sh` (or `powershell/check-components.ps1`) verifies each one in the project; "
        "an accepted gap goes in `.specify/components-debt.yml` as `<id>: <reason>`.",
        "",
        render_components_table(registry, heading="##").rstrip("\n"),
        "",
    ])


def render_components_doc(presets_dir: Path, stack_ids: tuple[str, ...]) -> str:
    parts = [
        "# Mandatory components per stack",
        "",
        "<!-- Generated from presets/mas-core/components.yml and presets/mas-stack-*/components.yml"
        " by specify_cli.mas_components.render_components_doc. Do not edit by hand:"
        " tests/test_mas_components.py fails when this file drifts. -->",
        "",
        "Each stack's mandatory components live in one registry: shared ones in"
        " `presets/mas-core/components.yml` (with the `stacks` they apply to) and the stack's own in"
        " `presets/mas-stack-<id>/components.yml`. Each entry has an `id`, a `category`, the Principle I"
        " `controls` it covers, `why` it is required, the `tool` or package, the `proof` (gate, Semgrep"
        " rule, kit test, project test), the `evidence` that `check-components` verifies in a project,"
        " and `docs` anchors: the exact text each prose copy (stack template, constitution append,"
        " `mas.py`) must keep.",
        "",
        "`specify init` writes `.specify/components.json` (globs compiled to regexes) and the"
        " `# Mandatory Components` section of `.specify/memory/stack.md`."
        " `check-components.sh` / `check-components.ps1` run in `security.yml` (pull requests to `testing`, `master` and `main`)."
        " A missing component fails in `block` stacks and is listed in `report` stacks (legacy)."
        " A project without application code yet (`applies_when`) is `PENDIENTE`, and a kit older"
        " than the registry (no `components.json`) is skipped. An accepted gap goes in"
        " `.specify/components-debt.yml` (`<id>: <reason>`), which the kit never overwrites.",
        "",
        "Evidence kinds: `file` (any glob exists), `contains` / `not_contains` (a file matching the glob"
        " has / no file has the regex), `package` / `no_package` (dependency in `package.json` or"
        " `composer.json`). Components without evidence are checked in plan validation and review.",
        "",
    ]
    for stack_id in stack_ids:
        parts.append(render_components_table(load_stack_components(stack_id, presets_dir)))
    return "\n".join(parts).rstrip("\n") + "\n"


def presets_dir_for_project(project_path: Path) -> Path | None:
    candidate = project_path / ".specify" / "presets"
    return candidate if (candidate / "mas-core" / REGISTRY_FILENAME).is_file() else None


def bundled_presets_dir() -> Path | None:
    try:
        from ._assets import _locate_bundled_preset
    except ImportError:  # pragma: no cover
        return None
    core = _locate_bundled_preset("mas-core")
    return core.parent if core is not None else None


def load_for_project(project_path: Path, stack_id: str) -> StackComponents | None:
    """Registry from the project's installed presets, else the bundled kit, else None."""
    for base in (presets_dir_for_project(project_path), bundled_presets_dir()):
        if base is None:
            continue
        if (base / f"mas-stack-{stack_id}" / REGISTRY_FILENAME).is_file():
            return load_stack_components(stack_id, base)
    return None

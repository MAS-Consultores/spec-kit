#!/usr/bin/env python3
"""Revisa la configuración de testing de un proyecto contra las reglas del kit MAS.

Reglas (las mismas que instala `specify init --stack <stack>`):
  - Node: `.nvmrc` / `.node-version` con la versión exacta; `engines.node`, `volta.node`,
    `actions/setup-node` y las imágenes `node:` de Dockerfiles y workflows con el mismo major.
  - Runners de GitHub Actions: todos los jobs con `runs-on: ubuntu-latest`.
  - Playwright: `screenshot`, `video` y `trace` en `'off'` en cada playwright*.config.*;
    nada de `page.screenshot()` ni `toHaveScreenshot()` en los specs (salvo carpetas visuales
    declaradas con --allow-visual-dir).
  - Behat (Moodle): ningún archivo de .github/ define `$CFG->behat_faildump_path` ni pasa
    `--dump` (capturas y HTML de cada fallo).
  - Kit: workflow de tests, report.py y, si hay e2e/, su package.json; sin marcadores @@...@@.
  - .gitignore: `/reports/` si el CI escribe reportes JUnit y `/moodle-core/` si clona Moodle
    (lista de `.specify/testing/kit.json` o, sin kit.json, deducida de .github/). Falta = aviso.

Uso:
  python3 .specify/testing/check_testing_config.py [--root .] [--node 26.13.1]
      [--runner ubuntu-latest] [--allow-visual-dir apps/web/e2e/visual] [--json]

Sale con 1 si hay algún ERROR. Solo usa la biblioteca estándar de Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

DEFAULT_NODE = "26.13.1"
DEFAULT_RUNNER = "ubuntu-latest"
SKIP_DIRS = {
    # "Vendor": dependencias de Composer en CakePHP 2 (app/Vendor).
    ".git", "node_modules", "vendor", "Vendor", "moodle-core", ".specify", "playwright-report",
    "test-results", "dist", "build", "coverage", ".venv", "__pycache__",
}
PLAYWRIGHT_KEYS = ("screenshot", "video", "trace")
TEST_RUNNER_RE = re.compile(r"playwright test|phpunit|vitest|moodle-plugin-ci|(?:pnpm|npm|yarn)(?: run)? test")
TOKEN_RE = re.compile(r"@@[A-Z][A-Z0-9_]*@@")
# Majors de acciones verificados con runners ubuntu-latest (runtime node24, runner >= 2.327.1).
# Si un workflow usa uno menor se avisa (WARN): puede ser una decisión del proyecto.
MIN_ACTION_MAJOR = {
    "actions/checkout": 7,
    "actions/setup-node": 7,
    "actions/cache": 6,
    "actions/upload-artifact": 7,
    "shivammathur/setup-php": 2,
    "browser-actions/setup-chrome": 2,
    "nanasess/setup-chromedriver": 3,
}
USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([\w.-]+/[\w.-]+)@([^'\"\s#]+)['\"]?\s*(?:#\s*v?(\d+)[\w.]*)?")
SPEC_SUFFIXES = (".spec.ts", ".spec.js", ".spec.mjs", ".test.ts", ".test.js", ".e2e.ts")


@dataclass
class Finding:
    level: str  # ERROR | WARN | OK
    check: str
    path: str
    message: str


class Report:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.findings: list[Finding] = []

    def add(self, level: str, check: str, path: Path | str, message: str) -> None:
        rel = path if isinstance(path, str) else self.rel(path)
        self.findings.append(Finding(level, check, rel, message))

    def rel(self, path: Path) -> str:
        try:
            return path.relative_to(self.root).as_posix()
        except ValueError:
            return path.as_posix()

    @property
    def errors(self) -> int:
        return sum(1 for f in self.findings if f.level == "ERROR")


def walk(root: Path):
    """Archivos del proyecto, sin dependencias ni artefactos."""
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            entries = sorted(current.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir():
                if entry.name not in SKIP_DIRS and not entry.is_symlink():
                    stack.append(entry)
            elif entry.is_file():
                yield entry


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def node_major(version: str) -> str:
    match = re.search(r"(\d+)", version)
    return match.group(1) if match else ""


def detect_node(root: Path, explicit: str | None) -> str:
    if explicit:
        return explicit.lstrip("v")
    kit = root / ".specify" / "testing" / "kit.json"
    if kit.is_file():
        try:
            value = json.loads(read(kit)).get("node_version")
        except ValueError:
            value = None
        if value:
            return str(value).lstrip("v")
    return DEFAULT_NODE


def engines_allows(spec: str, major: str) -> bool:
    """True si un rango simple de engines/volta (>=26, ^26, 26.x, 26.13.1) acepta el major."""
    spec = spec.strip()
    for part in re.split(r"\|\|", spec):
        part = part.strip()
        lower = re.match(r">=\s*v?(\d+)", part)
        if lower and int(major) >= int(lower.group(1)) and "<" not in part:
            return True
        exact = re.match(r"[\^~=v]*\s*(\d+)(?:\.|$|\s)", part + " ")
        if exact and exact.group(1) == major:
            return True
    return False


def check_node_files(report: Report, files: list[Path], node: str) -> None:
    major = node_major(node)
    pins = [p for p in files if p.name in (".nvmrc", ".node-version")]
    for pin in pins:
        value = read(pin).strip().lstrip("v")
        if value == node:
            report.add("OK", "node", pin, f"fija Node {node}")
        else:
            report.add("ERROR", "node", pin, f"dice '{value}' y debe ser exactamente {node}")
    packages = [p for p in files if p.name == "package.json"]
    root_pkg = min(packages, key=lambda p: len(p.parts)) if packages else None
    root_engines = None
    if root_pkg is not None:
        try:
            root_engines = (json.loads(read(root_pkg)).get("engines") or {}).get("node")
        except ValueError:
            root_engines = None
    for pkg in packages:
        try:
            data = json.loads(read(pkg))
        except ValueError:
            report.add("WARN", "node", pkg, "package.json no es JSON válido")
            continue
        engines = (data.get("engines") or {}).get("node")
        if engines is None and pkg != root_pkg and root_engines and engines_allows(str(root_engines), major):
            report.add("OK", "node", pkg, f"sin engines.node; hereda '{root_engines}' del package.json raíz")
        elif engines is None:
            report.add("WARN", "node", pkg, f"sin engines.node; usa \">={major}\"")
        elif engines_allows(str(engines), major):
            report.add("OK", "node", pkg, f"engines.node '{engines}' acepta Node {major}")
        else:
            report.add("ERROR", "node", pkg, f"engines.node '{engines}' no acepta Node {major}")
        volta = (data.get("volta") or {}).get("node")
        if volta and str(volta).lstrip("v") != node:
            report.add("ERROR", "node", pkg, f"volta.node '{volta}' debe ser {node}")
    for docker in (p for p in files if p.name.startswith("Dockerfile") or p.suffix == ".dockerfile"):
        for line_no, line in enumerate(read(docker).splitlines(), 1):
            match = re.match(r"\s*FROM\s+(?:--platform=\S+\s+)?node:([^\s@]+)", line, re.IGNORECASE)
            if match and node_major(match.group(1)) != major:
                report.add("ERROR", "node", f"{report.rel(docker)}:{line_no}",
                           f"imagen node:{match.group(1)}; usa el major {major}")


def workflow_files(files: list[Path]) -> list[Path]:
    return [
        p for p in files
        if p.suffix in (".yml", ".yaml") and p.parent.name == "workflows" and p.parent.parent.name == ".github"
    ]


def check_workflows(report: Report, files: list[Path], node: str, runner: str) -> None:
    major = node_major(node)
    workflows = workflow_files(files)
    if not workflows:
        report.add("WARN", "runner", ".github/workflows", "no hay workflows de GitHub Actions")
        return
    for wf in workflows:
        text = read(wf)
        lines = text.splitlines()
        for line_no, line in enumerate(lines, 1):
            where = f"{report.rel(wf)}:{line_no}"
            runs_on = re.match(r"\s*runs-on:\s*(.*?)\s*(?:#.*)?$", line)
            if runs_on:
                value = runs_on.group(1).strip().strip("'\"")
                if value == runner:
                    continue
                if not value:
                    # Lista en líneas siguientes.
                    nxt = lines[line_no].strip() if line_no < len(lines) else ""
                    value = nxt.lstrip("- ").strip("'\"")
                    if value == runner:
                        continue
                if "${{" in value:
                    report.add("WARN", "runner", where, f"runs-on dinámico ({value}); confirma que resuelve a {runner}")
                else:
                    report.add("ERROR", "runner", where, f"runs-on '{value}'; debe ser {runner}")
            version = re.match(r"\s*node-version:\s*['\"]?([^'\"#\s]+)", line)
            if version:
                value = version.group(1)
                if value.startswith("${{"):
                    continue
                if value.lstrip("v") != node and node_major(value) != major:
                    report.add("ERROR", "node", where, f"node-version '{value}'; usa {node}")
                elif value.lstrip("v") != node:
                    report.add("WARN", "node", where, f"node-version '{value}'; el kit fija {node} exacto")
            image = re.search(r"\b(?:image|container):\s*['\"]?node:([^\s'\"@]+)", line)
            if image and node_major(image.group(1)) != major:
                report.add("ERROR", "node", where, f"imagen node:{image.group(1)}; usa el major {major}")
            env_node = re.match(r"\s*NODE_VERSION:\s*['\"]?([^'\"#\s]+)", line)
            if env_node and env_node.group(1).lstrip("v") != node:
                report.add("ERROR", "node", where, f"NODE_VERSION '{env_node.group(1)}'; debe ser {node}")
            uses = USES_RE.match(line)
            if uses and uses.group(1) in MIN_ACTION_MAJOR:
                ref = uses.group(2)
                tag_major = re.match(r"v?(\d+)", ref) if not re.fullmatch(r"[0-9a-f]{40}", ref) else None
                found = tag_major.group(1) if tag_major else uses.group(3)
                wanted = MIN_ACTION_MAJOR[uses.group(1)]
                if found and int(found) < wanted:
                    report.add("WARN", "actions", where, f"{uses.group(1)}@{ref}; el kit usa v{wanted} (verificada en {runner})")
        if not any(re.match(r"\s*runs-on:", line) for line in lines):
            report.add("WARN", "runner", wf, "workflow sin runs-on (¿solo reusable?)")


def check_playwright(report: Report, files: list[Path], allow_visual: list[str]) -> None:
    configs = [p for p in files if re.match(r"playwright(\.[\w-]+)?\.config\.(ts|js|mjs|cjs)$", p.name)]
    for config in configs:
        text = read(config)
        for key in PLAYWRIGHT_KEYS:
            values = re.findall(rf"\b{key}\s*:\s*['\"]([\w-]+)['\"]", text)
            if not values:
                report.add("ERROR", "playwright", config, f"falta {key}: 'off' en use")
            elif any(v != "off" for v in values):
                report.add("ERROR", "playwright", config, f"{key} = {sorted(set(values))}; debe ser 'off'")
            else:
                report.add("OK", "playwright", config, f"{key}: 'off'")
    specs = [p for p in files if p.name.endswith(SPEC_SUFFIXES)]
    for spec in specs:
        rel = report.rel(spec)
        if any(rel.startswith(d.rstrip("/") + "/") for d in allow_visual):
            continue
        text = read(spec)
        for line_no, line in enumerate(text.splitlines(), 1):
            if re.search(r"\.screenshot\s*\(|toHaveScreenshot\s*\(", line):
                report.add("ERROR", "playwright", f"{rel}:{line_no}", "screenshot en un spec (prohibido por la política MAS)")
            override = re.search(r"\b(screenshot|video|trace)\s*:\s*['\"]([\w-]+)['\"]", line)
            if override and override.group(2) != "off":
                report.add("ERROR", "playwright", f"{rel}:{line_no}", f"{override.group(1)}: '{override.group(2)}' en un spec; debe ser 'off'")


BEHAT_DUMP_RE = re.compile(r"behat_faildump_path['\"]?\s*(=|=>)|(?<![\w-])--dump\b")


def check_behat(report: Report, root: Path, files: list[Path]) -> None:
    github = root / ".github"
    for path in files:
        if github not in path.parents or path.suffix not in (".yml", ".yaml", ".sh", ".php"):
            continue
        for line_no, line in enumerate(read(path).splitlines(), 1):
            stripped = line.lstrip()
            if stripped.startswith(("#", "//", "*")):
                continue
            if BEHAT_DUMP_RE.search(line):
                report.add("ERROR", "behat", f"{report.rel(path)}:{line_no}", "Behat guarda capturas de fallo (behat_faildump_path / --dump); la política MAS no guarda capturas")


def check_kit(report: Report, root: Path, files: list[Path]) -> None:
    tests_wf = [p for p in workflow_files(files) if p.stem in ("tests", "test", "ci")]
    if not tests_wf:
        tests_wf = [p for p in workflow_files(files) if TEST_RUNNER_RE.search(read(p))]
    if tests_wf:
        report.add("OK", "kit", tests_wf[0], "workflow de tests presente")
    else:
        report.add("WARN", "kit", ".github/workflows/tests.yml", "no hay workflow de tests")
    report_py = root / ".github" / "scripts" / "report.py"
    if tests_wf and "report.py" in read(tests_wf[0]) and not report_py.is_file():
        report.add("ERROR", "kit", report_py, "el workflow llama a report.py y no existe")
    e2e = root / "e2e"
    if e2e.is_dir() and any(p.name.endswith(SPEC_SUFFIXES) for p in files if e2e in p.parents):
        if not (e2e / "package.json").is_file():
            report.add("ERROR", "kit", e2e / "package.json", "hay specs en e2e/ sin package.json")
    for path in files:
        if path.suffix in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".woff", ".woff2", ".zip"):
            continue
        try:
            text = read(path)
        except OSError:
            continue
        for line_no, line in enumerate(text.splitlines(), 1):
            token = TOKEN_RE.search(line)
            if token:
                report.add("ERROR", "kit", f"{report.rel(path)}:{line_no}", f"marcador sin renderizar {token.group(0)}")
                break


GITIGNORE_RULES = (
    ("/moodle-core/", re.compile(r"moodle-core")),
    ("/reports/", re.compile(r"(?<![\w.-])reports/")),
)


def gitignore_key(line: str) -> str:
    return line.strip().strip("/")


def expected_gitignore(root: Path, files: list[Path]) -> list[str]:
    kit = root / ".specify" / "testing" / "kit.json"
    if kit.is_file():
        try:
            listed = json.loads(read(kit)).get("gitignore")
        except ValueError:
            listed = None
        if isinstance(listed, list):
            return [str(entry) for entry in listed]
    github = root / ".github"
    text = "\n".join(
        read(p) for p in files
        if github in p.parents and p.suffix in (".yml", ".yaml", ".sh", ".py")
    )
    return [entry for entry, pattern in GITIGNORE_RULES if pattern.search(text)]


def check_gitignore(report: Report, root: Path, files: list[Path]) -> None:
    expected = expected_gitignore(root, files)
    if not expected:
        return
    path = root / ".gitignore"
    present = {gitignore_key(line) for line in read(path).splitlines()} if path.is_file() else set()
    for entry in expected:
        if gitignore_key(entry) in present:
            report.add("OK", "gitignore", path, f"ignora {entry}")
        else:
            report.add("WARN", "gitignore", path, f"falta {entry}: el kit lo genera y no debe subirse a git")


def run(root: Path, node: str | None, runner: str, allow_visual: list[str]) -> Report:
    root = root.resolve()
    report = Report(root)
    files = list(walk(root))
    expected = detect_node(root, node)
    check_node_files(report, files, expected)
    check_workflows(report, files, expected, runner)
    check_playwright(report, files, allow_visual)
    check_behat(report, root, files)
    check_kit(report, root, files)
    check_gitignore(report, root, files)
    return report


def main(argv: list[str] | None = None) -> int:
    # Windows pipes default to the locale code page (cp1252), which cannot encode the arrows
    # and accents printed below; callers read this output as UTF-8.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="raíz del proyecto (default: cwd)")
    parser.add_argument("--node", default=None, help="versión exacta de Node (default: .specify/testing/kit.json o 26.13.1)")
    parser.add_argument("--runner", default=DEFAULT_RUNNER, help="runner obligatorio (default: ubuntu-latest)")
    parser.add_argument("--allow-visual-dir", action="append", default=[],
                        help="carpeta (relativa) con tests visuales aprobados donde se permite toHaveScreenshot")
    parser.add_argument("--json", action="store_true", help="salida JSON")
    parser.add_argument("--quiet", action="store_true", help="no listar los OK")
    args = parser.parse_args(argv)

    report = run(Path(args.root), args.node, args.runner, args.allow_visual_dir)
    if args.json:
        print(json.dumps({
            "errors": report.errors,
            "findings": [asdict(f) for f in report.findings],
        }, ensure_ascii=False, indent=2))
    else:
        for finding in report.findings:
            if args.quiet and finding.level == "OK":
                continue
            print(f"[{finding.level}] {finding.check:<10} {finding.path}: {finding.message}")
        warns = sum(1 for f in report.findings if f.level == "WARN")
        print(f"\nResumen: {report.errors} error(es), {warns} aviso(s).")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())

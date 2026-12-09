#!/usr/bin/env python3
"""Resumen verbal común para unitarios / integración / e2e.

Uso:
  python3 report.py --stack laravel --layer integracion --status 1 \\
      --junit reports/junit.xml --log test-output.txt

Lo instala `specify init --stack <stack>` en .github/scripts/report.py. La fuente
de verdad es presets/mas-core/testing/shared/ del Spec Kit MAS: no lo edites por
proyecto; si necesitas un cambio, hazlo en el kit.
Escribe en stdout y, si existe, en $GITHUB_STEP_SUMMARY.
Devuelve exit code != 0 si el runner falló, si falta algún JUnit o si no se
ejecutó ningún test (regla "cero tests").

Avisos que no cambian el exit code (constitución, principio V):
- tests saltados sin motivo visible (ni en el JUnit ni en el log de PHPUnit);
- tests que Playwright marca como inestables (fallaron y pasaron en el reintento;
  requiere el reporter JUnit con includeRetries, como en el playwright.config del kit).
En GitHub Actions cada aviso sale además como anotación ::warning::.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable


LAYER_LABEL = {
    "unitarios": "unitarios",
    "integracion": "integración",
    "e2e": "end to end",
    "e2e_playwright": "end to end (Playwright)",
}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--stack", required=True)
    p.add_argument("--layer", required=True, choices=LAYER_LABEL)
    p.add_argument("--status", required=True, type=int, help="Exit code del runner")
    p.add_argument("--junit", action="append", default=[], help="Ruta a XML JUnit (repetible)")
    p.add_argument("--log", default="", help="Log de texto (fallback PHPUnit sin JUnit)")
    p.add_argument("--extra", default="", help="Nota libre (skipped suite, etc.)")
    return p.parse_args()


def empty_stats() -> dict:
    return {
        "tests": 0,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
        "time": 0.0,
        "failed_cases": [],
        "skipped_cases": [],
        "flaky_cases": [],
        "incomplete": 0,
    }


def skip_reason(case: ET.Element, skip: ET.Element) -> str:
    """Motivo del skip: mensaje del <skipped> o anotación skip/fixme de Playwright."""
    reason = text(skip)
    if reason:
        return reason
    for prop in case.findall("./properties/property"):
        if (prop.get("name") or "") in ("skip", "fixme") and (prop.get("value") or "").strip():
            return (prop.get("value") or "").strip()
    return ""


def text(el: ET.Element | None) -> str:
    if el is None:
        return ""
    parts = [el.get("message") or "", (el.text or "")]
    return " ".join(x.strip() for x in parts if x and x.strip())


def load_junit(path: Path) -> dict:
    stats = empty_stats()
    if not path.is_file():
        return stats
    try:
        # JUnit XML written by this job's own test runner, not untrusted input.
        root = ET.parse(path).getroot()  # nosemgrep: use-defused-xml-parse -- trusted CI artifact
    except ET.ParseError:
        return stats

    suites: Iterable[ET.Element]
    if root.tag == "testsuite":
        suites = [root]
    else:
        suites = root.findall(".//testsuite")
        if not suites:
            suites = [root]

    seen_cases = False
    for suite in root.findall(".//testcase") if root.tag != "testcase" else [root]:
        seen_cases = True
        stats["tests"] += 1
        time = float(suite.get("time") or 0)
        stats["time"] += time
        name = suite.get("name") or ""
        cls = suite.get("classname") or suite.get("class") or ""
        file_ = suite.get("file") or ""
        line = suite.get("line") or ""
        loc = f"{file_}:{line}" if file_ else cls
        label = f"{cls}::{name}" if cls else name

        fail = suite.find("failure")
        err = suite.find("error")
        skip = suite.find("skipped")
        if fail is not None:
            stats["failures"] += 1
            stats["failed_cases"].append(
                {"kind": "FAIL", "label": label, "loc": loc, "detail": text(fail)[:400]}
            )
        elif err is not None:
            stats["errors"] += 1
            stats["failed_cases"].append(
                {"kind": "ERROR", "label": label, "loc": loc, "detail": text(err)[:400]}
            )
        elif skip is not None:
            stats["skipped"] += 1
            reason = skip_reason(suite, skip)[:200]
            stats["skipped_cases"].append(
                {
                    "label": label,
                    "loc": loc,
                    "reason": reason,
                    "detail": reason or "SKIPPED",
                    # El JUnit de PHPUnit nunca trae el motivo (<skipped/> vacío).
                    "phpunit": suite.get("assertions") is not None,
                }
            )
        retries = [c for c in suite if c.tag in ("flakyFailure", "flakyError")]
        if retries and fail is None and err is None and skip is None:
            stats["flaky_cases"].append(
                {"label": label, "loc": loc, "detail": text(retries[0])[:200], "retries": len(retries)}
            )

    if not seen_cases:
        for suite in suites:
            stats["tests"] += int(suite.get("tests") or 0)
            stats["failures"] += int(suite.get("failures") or 0)
            stats["errors"] += int(suite.get("errors") or 0)
            stats["skipped"] += int(suite.get("skipped") or suite.get("disabled") or 0)
            stats["time"] += float(suite.get("time") or 0)
    return stats


def merge(a: dict, b: dict) -> dict:
    out = {
        "tests": a["tests"] + b["tests"],
        "failures": a["failures"] + b["failures"],
        "errors": a["errors"] + b["errors"],
        "skipped": a["skipped"] + b["skipped"],
        "time": a["time"] + b["time"],
        "failed_cases": a["failed_cases"] + b["failed_cases"],
        "skipped_cases": a["skipped_cases"] + b["skipped_cases"],
        "flaky_cases": a.get("flaky_cases", []) + b.get("flaky_cases", []),
        "incomplete": a.get("incomplete", 0) + b.get("incomplete", 0),
    }
    return out


_SKIP_BLOCK = re.compile(r"^There (?:was|were) \d+ (?:skipped|incomplete) tests?:\s*$", re.MULTILINE)
_ENTRY = re.compile(r"^\d+\) (.+?)\s*$")
_PATH_LINE = re.compile(r"^\S+:\d+$")


def parse_skip_reasons(log: str) -> dict[str, str]:
    """Motivos de skip/incomplete del texto de PHPUnit (--display-skipped o --verbose).

    Formato:
      There were 2 skipped tests:

      1) Clase::test_a
      motivo

      2) Clase::test_b          ← sin motivo
    Devuelve {"Clase::test_a": "motivo", "Clase::test_b": ""}.
    """
    reasons: dict[str, str] = {}
    for block in _SKIP_BLOCK.finditer(log):
        rest = log[block.end():].splitlines()
        current = None
        for raw in rest:
            line = raw.strip()
            if line == "--" or _SKIP_BLOCK.match(line) or line.startswith(("OK", "FAILURES!", "ERRORS!", "Tests:")):
                break
            entry = _ENTRY.match(line)
            if entry:
                current = entry.group(1)
                reasons.setdefault(current, "")
                continue
            if current and line and not reasons[current] and not _PATH_LINE.match(line):
                reasons[current] = line[:200]
    return reasons


def apply_log_reasons(stats: dict, reasons: dict[str, str]) -> None:
    for case in stats["skipped_cases"]:
        if case.get("reason") or case["label"] not in reasons:
            continue
        # El log sí lista el caso: si no trae motivo, es que el test no lo dio.
        case["phpunit"] = False
        if reasons[case["label"]]:
            case["reason"] = reasons[case["label"]]
            case["detail"] = case["reason"]


def collect_warnings(stats: dict) -> list[tuple[str, str]]:
    """(título, mensaje) de los avisos. No cambian el exit code."""
    out: list[tuple[str, str]] = []
    no_reason = [c for c in stats["skipped_cases"] if not c.get("reason")]
    if no_reason:
        names = ", ".join(c["label"] for c in no_reason[:10])
        more = f" y {len(no_reason) - 10} más" if len(no_reason) > 10 else ""
        msg = f"{len(no_reason)} test(s) saltado(s) sin motivo: {names}{more}. Un skip debe decir por qué y no cuenta como cobertura."
        if any(c.get("phpunit") for c in no_reason):
            msg += " El JUnit de PHPUnit no trae el motivo: pásale a report.py --log con la salida de PHPUnit --display-skipped."
        out.append(("Tests saltados sin motivo", msg))
    if stats["skipped"] and not stats["skipped_cases"]:
        out.append((
            "Tests saltados sin motivo",
            f"{stats['skipped']} test(s) saltado(s) sin detalle en el reporte. Un skip debe decir por qué y no cuenta como cobertura.",
        ))
    flaky = stats.get("flaky_cases", [])
    if flaky:
        names = ", ".join(c["label"] for c in flaky[:10])
        more = f" y {len(flaky) - 10} más" if len(flaky) > 10 else ""
        out.append((
            "Tests inestables (flaky)",
            f"{len(flaky)} test(s) pasaron solo en el reintento: {names}{more}. Corrígelos o reemplázalos; no subas los reintentos.",
        ))
    return out


def annotation(title: str, message: str) -> str:
    def esc(value: str, extra: bool = False) -> str:
        value = value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        if extra:
            value = value.replace(":", "%3A").replace(",", "%2C")
        return value
    return f"::warning title={esc(title, True)}::{esc(message)}\n"


def parse_phpunit_text(log: str) -> dict:
    """Lee el resumen de texto de PHPUnit (3.7 a 11) cuando no hay JUnit.

    Formatos soportados:
      OK (12 tests, 30 assertions)
      Tests: 12, Assertions: 30, Failures: 1, Errors: 2, Skipped: 1.   (cualquier orden)
      Time: 00:01.234, Memory: ...   |   Time: 1.2 seconds
    """
    stats = empty_stats()
    if not log:
        return stats
    ok = re.search(r"OK \((\d+) tests?, (\d+) assertions?\)", log)
    summary = re.search(r"^Tests:\s*\d+.*$", log, re.MULTILINE)
    if summary:
        counts = {
            key.lower(): int(value)
            for key, value in re.findall(r"([A-Za-z]+):\s*(\d+)", summary.group(0))
        }
        stats["tests"] = counts.get("tests", 0)
        stats["failures"] = counts.get("failures", 0)
        stats["errors"] = counts.get("errors", 0)
        stats["incomplete"] = counts.get("incomplete", 0)
        stats["skipped"] = counts.get("skipped", 0)
    elif ok:
        stats["tests"] = int(ok.group(1))
    clock = re.search(r"Time:\s*(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)", log)
    seconds = re.search(r"Time:\s*([\d.]+)\s*(?:seconds|ms)", log)
    if clock:
        hours = int(clock.group(1) or 0)
        stats["time"] = hours * 3600 + int(clock.group(2)) * 60 + float(clock.group(3))
    elif seconds:
        value = float(seconds.group(1))
        stats["time"] = value / 1000 if "ms" in seconds.group(0) else value
    return stats


def verdict(status: int, stats: dict) -> str:
    if status != 0 or stats["failures"] or stats["errors"]:
        return "FALLÓ"
    return "PASÓ"


def fmt_time(seconds: float) -> str:
    if seconds <= 0:
        return "n/d"
    if seconds < 60:
        return f"{seconds:.1f}s"
    m, s = divmod(int(seconds), 60)
    return f"{m}m {s}s"


def render(args: argparse.Namespace, stats: dict, warnings: list[tuple[str, str]] | None = None) -> str:
    result = verdict(args.status, stats)
    ok = stats["tests"] - stats["failures"] - stats["errors"] - stats["skipped"]
    if ok < 0:
        ok = 0
    incomplete = stats.get("incomplete", 0)
    lines = [
        f"## Tests — {args.stack} / {LAYER_LABEL[args.layer]}",
        "",
        f"**Resultado: {result}**",
        "",
        f"- Capa: {LAYER_LABEL[args.layer]}",
        f"- Stack: {args.stack}",
        f"- Corridos: {stats['tests']}  |  OK: {ok}  |  Fallos: {stats['failures']}  |  Errores: {stats['errors']}  |  Skipped: {stats['skipped']}  |  Incomplete: {incomplete}",
        f"- Duración: {fmt_time(stats['time'])}",
        "",
    ]
    if args.extra:
        lines += [f"> {args.extra}", ""]

    if stats["failed_cases"]:
        lines += ["### Qué pasó", ""]
        for i, case in enumerate(stats["failed_cases"][:15], 1):
            loc = f"  ({case['loc']})" if case["loc"] else ""
            lines.append(f"{i}. **{case['kind']}** `{case['label']}`{loc}")
            if case["detail"]:
                detail = case["detail"].replace("\n", " ").strip()
                lines.append(f"   {detail}")
        if len(stats["failed_cases"]) > 15:
            lines.append(f"   … y {len(stats['failed_cases']) - 15} más (ver log)")
        lines.append("")
    elif result == "FALLÓ":
        lines += [
            "### Qué pasó",
            "",
            "El runner salió con error pero no hay casos en JUnit. Revisar bootstrap, DB o el log completo.",
            "",
        ]

    if stats["skipped_cases"] or incomplete:
        lines += ["### Skipped / incompletos (no bloquean el detalle, sí se listan)", ""]
        for case in stats["skipped_cases"][:10]:
            lines.append(f"- `{case['label']}` → {case['detail'] or 'SKIPPED'}")
        if incomplete and not stats["skipped_cases"]:
            lines.append(f"- Incomplete reportados por PHPUnit: {incomplete}")
        lines.append("")

    if warnings:
        lines += ["### Avisos (no cambian el resultado)", ""]
        for title, message in warnings:
            lines.append(f"- ⚠️ **{title}**: {message}")
        lines.append("")

    if result == "PASÓ" and stats["tests"] == 0:
        lines += [
            "No se ejecutó ningún caso. Si la suite aún no existe, está bien; si debería existir, es un hueco de cobertura.",
            "",
        ]

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    # Windows pipes default to the locale code page (cp1252), which cannot encode the arrows
    # and accents printed below; callers read this output as UTF-8.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = parse_args()
    stats = empty_stats()
    for raw in args.junit:
        stats = merge(stats, load_junit(Path(raw)))

    log = Path(args.log).read_text(encoding="utf-8", errors="replace") if args.log and Path(args.log).is_file() else ""
    if stats["tests"] == 0 and log:
        text_stats = parse_phpunit_text(log)
        stats.update({k: text_stats[k] for k in ("tests", "failures", "errors", "skipped", "time")})
        stats["incomplete"] = text_stats.get("incomplete", 0)
        if stats["skipped"]:
            stats["skipped_cases"] = [
                {"label": label, "loc": "", "reason": reason, "detail": reason or "SKIPPED", "phpunit": False}
                for label, reason in parse_skip_reasons(log).items()
            ]
    if log:
        apply_log_reasons(stats, parse_skip_reasons(log))

    missing_junit = [raw for raw in args.junit if not Path(raw).is_file()]
    empty_files = []
    for raw in args.junit:
        path = Path(raw)
        if path.is_file() and load_junit(path)["tests"] == 0:
            empty_files.append(raw)
    empty_result = stats["tests"] == 0
    effective_status = args.status
    if missing_junit or empty_result or (empty_files and args.status != 0 and not stats["failed_cases"]):
        effective_status = effective_status or 1
        details = []
        if missing_junit:
            details.append("JUnit ausente: " + ", ".join(missing_junit))
        if empty_result:
            details.append("no se ejecutó ningún test")
        if empty_files and not empty_result:
            # Un XML presente con 0 casos suele ser "No tests executed!" (exit 1): en Moodle,
            # la ruta no está en <testsuites> del phpunit.xml; en Laravel, la suite no existe.
            details.append(
                "suites con 0 casos (revisa que la ruta esté en la suite del runner): "
                + ", ".join(empty_files)
            )
        if details:
            args.extra = " ".join(filter(None, [args.extra, "ERROR: " + "; ".join(details)]))
    args.status = effective_status

    warnings = collect_warnings(stats)
    body = render(args, stats, warnings)
    sys.stdout.write(body)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        for title, message in warnings:
            sys.stdout.write(annotation(f"{title} ({args.stack} / {LAYER_LABEL[args.layer]})", message))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(body)
            fh.write("\n")
    return effective_status


if __name__ == "__main__":
    raise SystemExit(main())

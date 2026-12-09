"""JAR-15 phase B (v6 nestjs-react): regressions found building 001/002 on the reference."""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REFERENCE = REPO / "presets" / "mas-stack-nestjs-react" / "reference"
AUTH = REFERENCE / "apps" / "api" / "src" / "modules" / "auth"


def _production(folder: Path) -> list[Path]:
    return [path for path in sorted(folder.glob("*.ts")) if not path.name.endswith(".spec.ts")]


def test_phase_b_guards_exempt_only_by_metadata() -> None:
    for path in _production(AUTH):
        text = path.read_text(encoding="utf-8")
        for banned in ("originalUrl", "isMcpTransport", "restrictedSessionAllows", "subjectFor"):
            assert banned not in text, f"{path.name}: {banned}"
    helper = (AUTH / "guarded-request.guard.ts").read_text(encoding="utf-8")
    assert "IS_PUBLIC" in helper and "getClass()" in helper
    controller = (AUTH / "auth.controller.ts").read_text(encoding="utf-8")
    assert controller.count("@AllowRestrictedSession()") == 2
    jwt = (AUTH / "jwt-auth.guard.ts").read_text(encoding="utf-8")
    assert "ALLOW_RESTRICTED_SESSION" in jwt
    mcp = (REFERENCE / "apps" / "api" / "src" / "modules" / "mcp" / "mcp.module.ts").read_text(encoding="utf-8")
    assert "decorators: [Public(), SkipCsrf()]" in mcp


def test_phase_b_guard_specs_prove_no_url_exemption() -> None:
    for name in ("jwt-auth.guard.spec.ts", "csrf.guard.spec.ts", "permissions.guard.spec.ts"):
        assert "never" in (AUTH / name).read_text(encoding="utf-8").lower(), name


def test_phase_b_session_stamp_uses_whole_seconds() -> None:
    text = (AUTH / "session.token.ts").read_text(encoding="utf-8")
    assert "Math.floor(user.passwordChangedAt.getTime() / MILLISECONDS_PER_SECOND)" in text


def test_phase_b_errors_module_has_an_api_snapshot() -> None:
    snapshot = REFERENCE / "api-snapshots" / "apps__api__src__modules__errors__index.ts.json"
    assert json.loads(snapshot.read_text(encoding="utf-8")) == ["ErrorBody", "ErrorsModule"]
    assert "modules/errors/index.ts" in (REFERENCE / "api-snapshots" / "JUSTIFICATION.md").read_text(encoding="utf-8")


def test_phase_b_build_skips_specs_and_tamper_test_is_deterministic() -> None:
    build = json.loads((REFERENCE / "apps" / "api" / "tsconfig.build.json").read_text(encoding="utf-8"))
    assert "src/**/*.spec.ts" in build["exclude"]
    spec = (AUTH / "session-cookies.service.spec.ts").read_text(encoding="utf-8")
    assert 'slice(0, -2)}00' not in spec

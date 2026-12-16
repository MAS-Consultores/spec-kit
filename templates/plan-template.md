# Implementation Plan: [FEATURE]

**Branch**: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]

**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `__SPECKIT_COMMAND_PLAN__` command; its definition describes the execution workflow.

## Summary

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: [e.g., Python 3.11, Swift 5.9, Rust 1.75 or NEEDS CLARIFICATION]

**Primary Dependencies**: [e.g., FastAPI, UIKit, LLVM or NEEDS CLARIFICATION]

**Storage**: [if applicable, e.g., PostgreSQL, CoreData, files or N/A]

**Testing**: [e.g., pytest, XCTest, cargo test or NEEDS CLARIFICATION]

**Target Platform**: [e.g., Linux server, iOS 15+, WASM or NEEDS CLARIFICATION]

**Project Type**: [e.g., library/cli/web-service/mobile-app/compiler/desktop-app or NEEDS CLARIFICATION]

**Performance Goals**: [domain-specific, e.g., 1000 req/s, 10k lines/sec, 60 fps or NEEDS CLARIFICATION]

**Constraints**: [domain-specific, e.g., <200ms p95, <100MB memory, offline-capable or NEEDS CLARIFICATION]

**Scale/Scope**: [domain-specific, e.g., 10k users, 1M LOC, 50 screens or NEEDS CLARIFICATION]

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

[Gates determined based on constitution file]

- **Security (principle I)**: [`PASS` only when the Security Controls table has every baseline control and each row has a denied-path test or an `N/A` reason; otherwise `WARNING` or `DEVIATION_REQUIRED`]

## Test Strategy

*Required by Constitution principle V. Use the layers in `.specify/memory/stack.md` (section "Testing automático"). Every acceptance criterion needs at least one row.*

| Requirement / acceptance criterion | Layer (unit / integration / e2e) | Test file or case | Denied path and edge cases |
| --- | --- | --- | --- |
| [FR-001 / US1 scenario 1] | [unit] | [path or test name] | [role without permission, empty, limits] |

- **Test data**: [Fixtures, seeds, or generators; synthetic only, no real user data]
- **Layers that run in CI**: [Jobs from `.github/workflows/tests.yml` or the stack's gates]
- **Regression tests**: [Bug reproduced first, or N/A]


## Design & Code Quality

*Required by Constitution principles VII, VIII, XII, and XIII. Use the stack examples in `.specify/memory/stack.md` (section "APIs nativas y código limpio"). Keep it short: one row per concern or rule the feature touches. A missing table means the plan is not done.*

### Native APIs per concern

| Concern | Native API or mechanism used | Custom code? Why |
| --- | --- | --- |
| [Text normalization / slug / transliteration] | [e.g. `core_text::specialtoascii`, `Inflector::slug`, `Str::slug`] | [No / reason native is insufficient] |
| [Permissions / access] | [e.g. capability + `require_capability()`, Policy, Guard, `Auth->allow()`] | [No] |
| [User-visible strings (i18n)] | [e.g. `get_string()`, `__()`, `t()`; keys listed in Language Strings] | [No] |
| [Validation / errors] | [e.g. FormRequest, `$validate`, validation pipe, `moodle_exception`] | [No] |

### Business rules

| Rule | Single source (file / layer) | Other copies (front end, other module) and how they stay in sync | Invariants enforced in | Error path (user message, log) |
| --- | --- | --- | --- | --- |
| [e.g. initials of a display name] | [`app/Support/DisplayName.php`] | [`use-initials.tsx` removed; value sent as an Inertia prop] | [model / FormRequest / service] | [message key, log context] |

### Inherited problems left untouched

*Problems seen in starter-kit or existing code that this spec does not cover. They stay as they are under Constitution XII; list them so the decision is explicit. Security debt (a committed secret or salt, debug enabled, missing CSRF, an insecure cookie, a GET that changes state) is always listed, with category `security`, and its control is `Inherited` in the Security Controls table. Write "None seen" when empty.*

| Problem (file) | Category (security / design / other) | Origin (starter kit / existing debt) | Why it is left untouched |
| --- | --- | --- | --- |
| [e.g. `HandleInertiaRequests::share()` calls `parent::share()` twice] | [design] | [starter kit] | [outside the spec; XII forbids rewriting legacy outside the spec] |
| [e.g. `Security.salt` literal in `app/Config/core.php`] | [security] | [existing debt] | [outside the spec; tracked as S5 `Inherited`] |

### Code checks before done

- [ ] No production helper that only tests call; unused code is deleted unless the current feature needs it in production (Constitution XIII)
- [ ] No test-only parameter, flag, branch, or export in production code
- [ ] No history, `FR-xxx`, or "used by tests" comments in production code
- [ ] No silent fallback (`?? ''`, `?: []`, catch returning a default) on invalid input: it fails explicitly or logs the cause; validation messages state the real cause
- [ ] Unused helpers deleted; a needed behavior uses the native API instead of being deleted
- [ ] No code that exists only to satisfy a lint rule (fix the lint configuration instead)
- [ ] Every user-visible string goes through the i18n API


## Security Controls

*Required by Constitution principle I. One row per entry point the feature adds or changes (page, route, action, API operation, job, CLI), plus one row for each baseline control 1–9 of principle I. Take the mechanism from `.specify/memory/stack.md` (section "Controles de seguridad nativos"). Every row names the automated test that proves the denied or rejected path, or is `N/A` with the reason. `PASS` for security is invalid while this table is empty, misses a baseline control, or has a row with neither a test nor a reason. Security debt left in place is `Inherited` here and also listed under "Inherited problems left untouched".*

| # | Entry point or threat | Control (principle I) | Native mechanism | Test that proves it (denied path) | Status |
| --- | --- | --- | --- | --- | --- |
| S1 | [GET /dashboard: anonymous or unprivileged user; existing untouched entry points reviewed, failures listed as debt] | [1 Access, deny by default] | [e.g. `require_login()` + `require_capability()`, `auth` middleware + Policy, `AuthComponent` deny + `allow()`, global guard + CASL `@Can()`] | [`tests/...` guest redirected to login; user without permission gets 403] | [Done / Inherited / N/A: reason] |
| S2 | [POST /logout, every form that changes state] | [2 CSRF and safe methods] | [e.g. `require_sesskey()`, `VerifyCsrfToken`, `SecurityComponent` + `requirePost()`, `csrf-csrf` + `Origin` check] | [request without token rejected; GET on the action rejected] | [ ] |
| S3 | [username field] | [3 Input validation at the boundary] | [e.g. `PARAM_*`, FormRequest, `$validate`, validation pipe] | [each rejected case with its own message] | [ ] |
| S4 | [dashboard view] | [4 Output escaping] | [e.g. `s()` / `format_string()`, Blade / React, `h()`] | [hostile value rendered escaped] | [ ] |
| S5 | [config: salts, keys, debug flag] | [5 Secrets and flags from the environment] | [e.g. `env()`, `getenv()`, `ConfigModule`] | [config test or gitleaks / semgrep check] | [ ] |
| S6 | [session cookie] | [6 Session cookies] | [e.g. `session.secure`, `Session.ini`, `res.cookie({ secure, httpOnly, sameSite })`] | [cookie flags asserted in a test] | [ ] |
| S7 | [POST /login] | [7 Login throttling (never N/A)] | [e.g. `RateLimiter`, cache counter, `@nestjs/throttler`; Moodle: core `lockoutthreshold` enabled by config] | [attempt past the limit rejected, or the platform setting enforced] | [ ] |
| S8 | [production error responses] | [8 No error leakage in production] | [e.g. `APP_DEBUG=false`, `debug` 0, exception filter] | [error response has no trace, SQL, or path] | [ ] |
| S9 | [login failure, permission denial] | [9 Security logging] | [e.g. Moodle events, `Log::warning`, `CakeLog`, audit module] | [event or log entry asserted] | [ ] |

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (__SPECKIT_COMMAND_PLAN__ command output)
├── research.md          # Phase 0 output (__SPECKIT_COMMAND_PLAN__ command)
├── data-model.md        # Phase 1 output (__SPECKIT_COMMAND_PLAN__ command)
├── quickstart.md        # Phase 1 output (__SPECKIT_COMMAND_PLAN__ command)
├── contracts/           # Phase 1 output (__SPECKIT_COMMAND_PLAN__ command)
└── tasks.md             # Phase 2 output (__SPECKIT_COMMAND_TASKS__ command - NOT created by __SPECKIT_COMMAND_PLAN__)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# [REMOVE IF UNUSED] Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# [REMOVE IF UNUSED] Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# [REMOVE IF UNUSED] Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure: feature modules, UI flows, platform tests]
```

**Structure Decision**: [Document the selected structure and reference the real
directories captured above]

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |

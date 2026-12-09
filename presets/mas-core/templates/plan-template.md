# Implementation Plan: [FEATURE]

**Branch**: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]

**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `__SPECKIT_COMMAND_PLAN__` command. See `.specify/templates/plan-template.md` for the execution workflow.

## Summary

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with technical details
  grounded in the MAS stack selected during initialization. Do not select a new
  stack here; read `.specify/memory/stack.md` and validate against it.
-->

**Selected Stack**: [Canonical ID and display name from `.specify/memory/stack.md`]

**Language/Version**: [From selected stack and project context, or NEEDS CLARIFICATION]

**Primary Dependencies**: [From selected stack and project context, or NEEDS CLARIFICATION]

**Storage**: [From selected stack and project context, or N/A]

**Testing**: [Stack-appropriate testing approach or NEEDS CLARIFICATION]

**Target Platform**: [Stack target platform or NEEDS CLARIFICATION]

**Project Type**: [Stack project type or NEEDS CLARIFICATION]

**Performance Goals**: [Domain-specific goals, especially reports/exports/admin flows, or NEEDS CLARIFICATION]

**Constraints**: [Constraints from `.specify/memory/stack.md` and `.specify/memory/stack-context.md`]

**Scale/Scope**: [Domain-specific scope or NEEDS CLARIFICATION]

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

[Gates determined based on `.specify/memory/constitution.md`]

- **Security (principle I)**: [`PASS` only when the Security Controls table has every baseline control and each row has a denied-path test or an `N/A` reason; otherwise `WARNING` or `DEVIATION_REQUIRED`]

## Test Strategy

*Required by Constitution principle V. Use the layers in `.specify/memory/stack.md` (section "Testing automático"). Every acceptance criterion needs at least one row.*

| Requirement / acceptance criterion | Layer (unit / integration / e2e) | Test file or case | Denied path and edge cases |
| --- | --- | --- | --- |
| [FR-001 / US1 scenario 1] | [unit] | [path or test name] | [role without permission, empty, limits] |

- **Test data**: [Fixtures, seeds, or generators; synthetic only, no real user data]
- **Layers that run in CI**: [Jobs from `.github/workflows/tests.yml` or the stack's gates]
- **Regression tests**: [Bug reproduced first, or N/A]

## Failure Modes & Error Handling

*Map feature-level handling per Constitution section VII. Start from `spec.md` Edge Cases; fill gaps or mark N/A.*

- **Empty states**: [Non-fatal behavior and user message when no data or results]
- **Validation errors**: [Behavior, user message, and recovery path]
- **Permission errors**: [Behavior, user message, and recovery path]
- **External dependencies**: [Behavior for integration, connectivity, query, or job failures]
- **Unexpected errors**: [Controlled fallback, user message, logging/traceability notes]

## Language Strings & User-Facing Copy

*Map spec user-facing copy to implementation. Required for Moodle stacks; use for any stack with localized UI.*

**Product Locale**: [From `.specify/memory/language-policy.md`]

### Spec Cross-Reference

- [Link to spec `## User-Facing Copy` section or "N/A"]

### New or Changed Strings

| String Key | English (en) | Product Locale ([locale]) | Used In |
| --- | --- | --- | --- |
| [pluginname:key] | [English reference value] | [Literal product-locale value] | [Page/form/component] |

### Moodle Implementation Notes *(Moodle stacks only)*

- [ ] Files under `lang/en/` and `lang/es/` (or configured locale) updated
- [ ] All user-visible text uses `get_string()` — no hardcoded UI copy in PHP/templates

## Native Capability Reuse Review

*Required before proposing custom tables, services, workflows, or integrations. See Constitution section VIII and `.specify/memory/stack-context.md`.*

- **Native APIs/modules/tables reviewed**: [Core platform capabilities, APIs, tables, events, or extension points evaluated]
- **Existing capability reused**: [Native mechanism to use, or N/A with reason]
- **Custom implementation required**: [Yes/No — tables, services, jobs, reports, or other custom artifacts proposed]
- **Justification**: [Why native capability is insufficient; what was reviewed; risks if custom]
- **Risks introduced**: [Maintenance, upgrade, migration, compatibility, and data-consistency risks]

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

## MAS Stack Validation

*GATE: Must validate against the stack selected during `specify init --stack`. Use severities: `PASS`, `WARNING`, `DEVIATION_REQUIRED`, `HARD_FAIL`.*

**Selected Stack**: [Canonical ID and display name from `.specify/memory/stack.md`]

### Stack Alignment

- [PASS/WARNING/DEVIATION_REQUIRED/HARD_FAIL] [Does the plan stay within the selected stack?]

### Stack Constraints

- [PASS/WARNING/DEVIATION_REQUIRED/HARD_FAIL] [Does the plan satisfy fixed boundaries and core constraints from stack memory?]

### Security Guideline Alignment

- [PASS/WARNING/DEVIATION_REQUIRED/HARD_FAIL] [Does the plan address required checks from `security-guidelines.md`, and does every Security Controls row have its native mechanism and a denied-path test or an `N/A` reason? `PASS` is invalid otherwise]

### Expected Artifact Coverage

- [PASS/WARNING/DEVIATION_REQUIRED/HARD_FAIL] [Does the plan include stack-required artifacts or justify not applicable items?]

### Compatibility And Anti-Patterns

- [PASS/WARNING/DEVIATION_REQUIRED/HARD_FAIL] [Does the plan avoid prohibited or high-risk patterns from `stack-context.md`?]

### Deviations

| Rule | Severity | Reason | Mitigation | Approval |
| --- | --- | --- | --- | --- |
| [Rule or N/A] | [DEVIATION_REQUIRED/HARD_FAIL or N/A] | [Reason] | [Mitigation] | [Status/approver] |

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
|-- plan.md              # This file (__SPECKIT_COMMAND_PLAN__ command output)
|-- research.md          # Phase 0 output (__SPECKIT_COMMAND_PLAN__ command)
|-- data-model.md        # Phase 1 output (__SPECKIT_COMMAND_PLAN__ command)
|-- quickstart.md        # Phase 1 output (__SPECKIT_COMMAND_PLAN__ command). For nestjs-react, every `pnpm --filter` uses the `name` field from that workspace package.json (for example `@demo/api`), never the directory name alone. Resolve locale scope against spec.md: if the spec requires only es-CL, do not plan `en.json` or a language switcher, and record that decision in MAS Stack Validation.
|-- contracts/           # Phase 1 output (__SPECKIT_COMMAND_PLAN__ command)
`-- tasks.md             # Phase 2 output (__SPECKIT_COMMAND_TASKS__ command - NOT created by __SPECKIT_COMMAND_PLAN__)
```

### Source Code (repository root)

<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Use the selected stack's likely project shape from
  `.specify/memory/stack-context.md`. Delete unused options and expand the
  chosen structure with real paths.
-->

```text
[Replace with stack-appropriate project/module structure]
```

**Structure Decision**: [Document the selected structure and reference the real directories captured above]

## Complexity Tracking

> **Fill ONLY if Constitution Check or MAS Stack Validation has violations that must be justified**

| Violation | Severity | Why Needed | Simpler / Compliant Alternative Rejected Because |
| --- | --- | --- | --- |
| [e.g., direct Moodle DB access] | [DEVIATION_REQUIRED] | [current need] | [why compliant integration is insufficient] |

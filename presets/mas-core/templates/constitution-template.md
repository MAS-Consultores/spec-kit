# [PROJECT_NAME] Constitution

## Core Principles

### I. Security and Access Control

- Every feature MUST identify its actors, permissions, sensitive data, privacy
  obligations, and abuse or failure paths before implementation begins.

#### Security controls in plans, tasks, and gates

- The plan MUST fill the **Security Controls** table: one row per entry point
  the feature adds or changes (page, route, action, API operation, job, CLI)
  and one row per baseline control below, each with the native mechanism from
  `.specify/memory/stack.md` (section "Controles de seguridad nativos") and the
  automated test that proves the denied or rejected path. A control that does
  not apply is a row marked `N/A` with the reason.
- `PASS` for security in the Constitution Check or in MAS Stack Validation is
  invalid when the Security Controls table is empty, misses a baseline
  control, or has a row with neither a test nor an `N/A` reason.
- Security debt seen in existing or starter-kit code (a committed secret or
  salt, debug enabled, missing CSRF, an insecure cookie, a GET that changes
  state) MUST be listed in the plan's "Inherited problems left untouched"
  table with category `security`, or fixed when the spec covers that code
  (principle XII). A plan with known security debt
  MUST NOT say "Deviations: none".
- `tasks.md` MUST have, per user story, one security task per Security
  Controls row the story touches, each naming its denied-path test; a
  required task that reviews the existing entry points the feature does not
  touch and lists the failing ones as security debt; and a final security
  review task.

**Baseline controls (MUST; each is a row in the Security Controls table)**

1. **Access on every entry point, deny by default.** Every entry point
   requires authentication and an explicit authorization check on the server
   (capability, policy, guard, or role). Public entry points are an explicit
   allow-list in code. Test: anonymous and unprivileged requests are rejected.
   This is required for every entry point the feature adds or changes.
   Existing entry points the feature does not touch MUST be reviewed against
   this control (a required task); each one that fails is listed as security
   debt in the inherited problems table and is not fixed in that feature.
2. **CSRF and safe methods.** Every state-changing request from a browser
   session carries a CSRF token or an equivalent origin check, and is
   rejected without it. State changes, logout included, never run on GET.
   Test: the request without the token fails, and GET on the action fails.
3. **Input validation at the boundary.** Untrusted input is validated on the
   server, with the stack's mechanism, for type, length, encoding, and allowed
   values. Invalid input is rejected with its real cause (principle VII), not
   coerced. Test: each rejected case.
4. **Output escaping.** Dynamic output is escaped in context by the template
   engine or the stack's escaping helper. Raw HTML output needs a sanitized
   source and a reason in the plan.
5. **Secrets and environment flags from the environment.** Salts, cipher
   seeds, application keys, passwords, tokens, and the debug flag are read
   from the environment or a secret store. Committed configuration holds no
   real value and defaults to the safe one (debug off). `.env.example` or the
   stack equivalent lists each name with a placeholder.
6. **Session cookies.** Session and auth cookies are `HttpOnly` and
   `SameSite=Lax` or `Strict`. In production they are `Secure`, and cookies
   the application sets itself (`Path=/`, no `Domain`) use the `__Host-`
   prefix. Only local HTTP development may turn `Secure` and `__Host-` off. The session id or token rotates
   on login and is invalidated on logout.
7. **Login throttling (every stack).** Every login, password reset, and
   credential endpoint is rate-limited per account and per client. When the
   project owns the endpoint, it uses the stack's limiter. When the platform
   owns the login (for example Moodle core), the row is never `N/A`: the
   platform mechanism (for example `lockoutthreshold`) is enabled through
   versioned configuration or an admin setting the plan documents, and a
   test proves it (lockout after N failures, or the setting enforced). Test:
   the attempt past the limit is rejected.
8. **No error leakage in production.** Production configuration disables
   debug output; responses never include stack traces, SQL, file paths, or
   secrets (section 13 and principle VII).
9. **Security logging.** Authentication failures, permission denials,
   throttled attempts, and administrative changes are logged or emitted as
   events with actor, action, and time, without credentials or tokens
   (section 10).

#### Security Standard (Stack-Agnostic)

This document defines cross-stack security expectations aligned with OWASP ASVS Level 2 and the OWASP Top 10. Stack-specific constraints and security guidance are materialized in `.specify/memory/stack.md`, `.specify/memory/security-guidelines.md`, and `.specify/memory/stack-context.md` when a project stack is registered via `specify init --stack`.

##### 1. Authentication and Identity Lifecycle

**MUST**

- Identify all actors (human and system) and authentication mechanisms before implementation.
- Enforce unique, traceable accounts for privileged operations; prohibit shared production credentials.
- Use adaptive password hashing (bcrypt, Argon2, or equivalent) for stored passwords; prohibit md5, sha1, or reversible encoding for credentials.
- Require multi-factor authentication for administrative or high-privilege roles where technically feasible.

**SHOULD**

- Prefer session lifetimes and idle timeouts appropriate to risk; re-authenticate before sensitive actions when justified.

**Evidence in plans / PRs**

- List of authentication flows touched, MFA policy for affected roles, and password-storage approach.

##### 2. Authorization and Access Control

**MUST**

- Deny by default; grant access only through explicit business roles or operational responsibility.
- Enforce authorization on the server for every entrypoint (including APIs, jobs, and CLI); never rely on UI or client-only checks.
- Document permission changes and review impact on existing roles.

**SHOULD**

- Schedule periodic permission reviews for long-lived systems.

**Evidence**

- Capability or role matrix for the feature, denial-path QA notes.

##### 3. Session and Cookie Management

**MUST**

- Use TLS for all authenticated traffic; set cookies with `Secure`, `HttpOnly`, and appropriate `SameSite`, and the `__Host-` prefix where baseline control 6 applies.
- Invalidate or rotate sessions when privilege level changes.

**SHOULD**

- Prefer short-lived tokens for APIs where the product model allows it.

**Evidence**

- Session and cookie configuration notes for each environment.

##### 4. Cryptography

**MUST**

- Use maintained libraries and current algorithms; prohibit custom cryptography.
- Protect data at rest when storing secrets or regulated personal data; manage keys outside source control.

**SHOULD**

- Document key rotation procedures where application-level encryption is used.

**Evidence**

- Algorithms, libraries, and key-handling summary for the change.

##### 5. Secrets and Configuration Management

**MUST**

- Never commit secrets, API keys, salts, cipher seeds, production credentials, or a debug flag set for production to the repository or tickets (baseline control 5).
- Load secrets from secure configuration or secret stores; rotate after exposure.

**Evidence**

- Confirmation that no secrets were added to tracked files or logs.

##### 6. Input Validation and Output Encoding

**MUST**

- Validate all untrusted input on the server with explicit types and bounds.
- Encode output in context (HTML, JSON, SQL) to mitigate XSS and injection.
- Use parameterized queries or ORM bindings; prohibit string-concatenated SQL with user input.
- Protect state-changing requests against CSRF where the stack uses browser sessions.

**Evidence**

- Validation rules, encoding approach, and CSRF strategy for new or changed surfaces.

##### 7. File Upload and File Handling

**MUST**

- Restrict file types, size, and storage location; scan or validate content where risk warrants.
- Serve user-controlled files through controlled endpoints with authorization checks.

**Evidence**

- Upload pipeline description and access checks for downloads.

##### 8. HTTP Security Headers and CORS

**MUST**

- Apply CSP, HSTS, `X-Content-Type-Options`, and a coherent `Referrer-Policy` in production unless formally excepted.
- Restrict CORS to required origins and methods only.

**Evidence**

- Header configuration source (middleware, reverse proxy, or platform).

##### 9. API Security and Rate Limiting

**MUST**

- Authenticate and authorize every API operation; avoid wide-open anonymous write endpoints.
- Rate-limit authentication, password recovery, and abuse-sensitive endpoints.

**Evidence**

- Throttle or limiter configuration and test notes.

##### 10. Logging, Monitoring, and Audit

**MUST**

- Log security-relevant events (authentication failures, permission denials, administrative changes) without storing credentials or unnecessary PII.
- Ensure business-critical and permission-sensitive mutations emit audit evidence (who, what, when).

**Evidence**

- Log and audit event list for the feature.

##### 11. Dependency and Supply Chain

**MUST**

- Track direct and transitive dependencies; run vulnerability scans in CI where available.
- Address or formally accept high-severity findings before production promotion.

**Evidence**

- Audit tool output or ticket references for dependency updates.

##### 12. Privacy and Data Protection

**MUST**

- Classify personal and sensitive data; apply minimization, retention limits, and lawful basis where applicable.
- Prohibit production data in non-production environments unless approved and sanitized.

**Evidence**

- Data classes touched, retention, and sanitization approach.

##### 13. Error Handling and Information Disclosure

**MUST**

- Disable verbose errors and stack traces in production; avoid leaking internals in client-visible messages.

**Evidence**

- Production error-handling configuration for the change.

##### 14. Secure SDLC

**MUST**

- Perform lightweight threat modeling for high-risk changes (auth, payments, bulk data, new integrations).
- Use peer review for security-sensitive code paths.

**SHOULD**

- Integrate SAST or dependency scanning in CI when tooling exists.

**Evidence**

- Threat notes or checklist, review record.

##### 15. Environment Hardening

**MUST**

- Keep non-production parity for security controls where feasible; document gaps.
- Harden administrative interfaces and background job dashboards.

**Evidence**

- Environment-specific configuration checklist.

##### 16. Incident Response and Recovery

**MUST**

- Define how security incidents are reported, contained, and communicated.
- Ensure backups and rollback paths exist for schema and configuration changes that affect security posture.

**Evidence**

- Rollback and recovery notes in the implementation plan.

### II. Traceability and Auditability

- Plans MUST identify operationally relevant actions, reports, exports, and data
  changes that require auditability or review history.
- Requirements, decisions, code changes, data migrations, and releases MUST be
  traceable from specification through deployment.
- Business-critical, permission-sensitive, and data-changing operations MUST emit
  audit evidence sufficient to reconstruct who acted, on what, and when.
- Hotfixes, manual interventions, and emergency changes MUST leave the same
  reviewable record as standard delivery work.

### III. Explicit Data Models and Integrity

- Specifications and plans MUST describe the affected entities, relationships,
  validation rules, and persistence changes before tasks are generated.
- Core entities, relationships, lifecycle states, validation rules, and ownership
  boundaries MUST be modeled explicitly before implementation.
- Persistent changes MUST be backed by an explicit data model, including an ER
  view and data dictionary or equivalent artifact suitable for the chosen stack.
- Data changes MUST preserve referential integrity, deterministic business rules,
  and safe retry behavior where failures or duplicate execution are plausible.
- Irreversible or high-impact data changes MUST include migration, recovery, and
  stakeholder communication planning before release.

### IV. Operational Performance and Reliability

- Reporting, export, integration, and administrative workflows MUST include
  performance assumptions, failure modes, and recovery expectations.
- Every feature MUST declare measurable operational expectations such as response
  time, throughput, latency sensitivity, or batch-processing limits.
- Systems MUST provide actionable logging, diagnostics, and failure visibility so
  support and engineering teams can isolate incidents without ad hoc code changes.
- Integrations, jobs, and high-volume read or write paths MUST be designed for
  bounded resource usage, graceful degradation, and predictable recovery.

### V. Unit Testing and Test Strategy

- Every code modification MUST include unit tests for the changed behavior, or
  document an explicit, reviewed exception when unit coverage is not technically
  feasible.
- Unit tests MUST cover normal behavior, relevant edge cases, and failure paths
  for business rules, validation, authorization decisions, data transformations,
  and reusable components affected by the change.
- Bug fixes MUST add a regression unit test that fails before the fix whenever
  the selected stack and test tooling make that practical.
- Refactors MUST preserve or improve existing unit coverage and MUST NOT remove
  meaningful assertions without a documented replacement.
- Plans and tasks MUST identify the unit test files, suites, or cases required
  for each implementation area before coding starts.

#### Acceptance coverage and test strategy

- Every functional requirement and acceptance criterion in the spec MUST map to
  at least one automated test in some layer (unit, integration, or end-to-end).
  The plan records that mapping and `tasks.md` has a task for each test.
- The plan MUST state the test strategy: which layer covers each area, using
  the layers of the stack's testing kit (section "Testing automático" in
  `.specify/memory/stack.md`).
- Business rules SHOULD be testable without starting the framework, the
  database, or a browser, so they run in the unit layer.
- Integration tests SHOULD use real dependencies (database, framework) in
  isolated, disposable environments.
- End-to-end tests MUST be limited to critical business flows and permission
  paths, unless the stack constitution sets a stricter minimum.
- Tests MUST be written before or together with the implementation. A bug fix
  starts with a test that reproduces the bug, in the lowest layer that can
  reproduce it.
- Permission and data-visibility rules (who can see or change what, by role,
  capability, owner, or context) MUST have explicit tests for the allowed path
  and for the denied path.
- Calculations with grading, financial, or contractual impact MUST have
  edge-case tests: rounding, period boundaries, time zones, and empty and
  maximum values.
- A change to a public API, web service, or integration contract SHOULD have a
  contract test that fails when the request or response shape changes in an
  incompatible way.

#### Test quality

- Tests MUST be fast, independent, repeatable, and self-verifying. They MUST
  NOT depend on execution order, on state left by another test, on the real
  clock, or on network services outside the test environment, and they MUST
  NOT need someone to inspect the output by hand.
- Tests MUST exercise real production code. A tautological test that only
  checks helpers defined in the test file, or only checks its own mocks, does
  not count as coverage.
- Test data MUST be synthetic and created by the test itself or by versioned
  fixtures, seeds, or data generators. Real customer, student, or user data MUST
  NOT appear in fixtures, seeds, tests, or agent prompts.
- A flaky test (fails intermittently or passes only on retry) MUST be fixed, or
  removed with a replacement and a follow-up task. It MUST NOT be ignored,
  skipped without a reason, or hidden behind more retries.
- A coverage percentage MUST NOT be a goal by itself. The measure is the
  acceptance mapping above and meaningful assertions.
- Tests MUST NOT produce screenshots, video, traces, or visual snapshots
  (Playwright `screenshot`, `video`, and `trace` set to `'off'`; Behat without
  `$CFG->behat_faildump_path` or `--dump`), except an explicit opt-in that the
  stack constitution defines.

#### CI gates and Definition of Done

- CI MUST run every test layer that the stack's testing kit defines. A
  required layer with zero tests fails, so CI stays red until real tests
  exist.
- A gate MUST NOT turn green by skipping, deleting, or weakening tests,
  assertions, or CI steps. A skipped or incomplete test states its reason in
  the test and does not count toward an acceptance criterion. A stack may
  require zero skipped tests.
- The testing kit's report (`.github/scripts/report.py`) warns, without
  changing the job result, about skipped tests with no visible reason and about
  tests that Playwright marks flaky (passed only on retry). In GitHub Actions
  each warning is also a `::warning::` annotation. These warnings MUST be
  resolved before the pull request is done. A required layer with zero tests
  still fails.
- AI agents MUST NOT disable, skip, or weaken tests, assertions, or gates to
  make a change pass, and MUST NOT add test dependencies that the plan does not
  justify.
- A task or pull request is done only when:
  - each acceptance criterion it touches has a passing automated test;
  - new and existing tests pass in CI, including the permission tests;
  - it adds no skipped test without a reason and no known flaky test;
  - static analysis and the hygiene checks from principle XII pass;
  - the design and code quality review passes: the plan's **Design & Code
    Quality** table matches the code, and the diff has no finding against the
    checks in principles VII, VIII, XII, and XIII (native API ignored, user
    text outside the i18n API, a business rule changed in one place only,
    dead code, a test seam, a history comment, or a silent fallback);
  - the security review passes: every row of the plan's **Security
    Controls** table is implemented with its native mechanism and has a
    passing denied-path test or an `N/A` reason, and security debt left in
    place is listed in the inherited problems table (principle I);
  - the pull request section **Cómo se validó** lists the test commands or CI
    jobs that ran.

### VI. Administrative Usability

- Coordinator, administrator, and back-office workflows MUST be designed for clear
  state, error handling, and repeatable operational use.
- Administrative and back-office workflows are first-class product surfaces and
  MUST be designed for clarity, efficiency, and safe error recovery.
- Operational users MUST be able to understand record state, recent changes, and
  next available actions without requiring direct database or source-code access.
- Data-heavy screens and operational listings MUST support navigable, bounded
  result sets and predictable filtering or pagination behavior.
- Bulk actions, status transitions, and approval flows MUST include safeguards
  proportionate to their business impact.

### VII. Error Handling and Failure Management

- The system MUST handle expected errors in a controlled manner without causing
  complete failure of pages, views, processes, or user flows.
- Operations at risk of failure—such as database queries, external integrations,
  file operations, HTTP calls, jobs, batch processes, and critical validations—MUST
  include explicit error handling.
- When the selected stack or language permits, `try/catch` or equivalent mechanisms
  SHOULD be used to capture exceptions at relevant system boundaries.
- Errors MUST NOT be suppressed silently. A clear strategy MUST exist to capture
  the error, log useful diagnostic information, respond with a controlled message,
  and keep the application in a safe, consistent state.
- User-visible messages MUST be clear, actionable, and non-technical.
- User-visible messages MUST NOT expose stack traces, SQL queries, internal table
  names, file paths, tokens, secrets, credentials, or internal infrastructure
  details.
- When a database query returns no rows, that outcome SHOULD be treated as a valid
  empty state when appropriate—not as a fatal error. For example, show context-
  appropriate messaging such as “No values were found for this field” rather than
  failing the entire flow.
- Empty states, validation errors, permission errors, connectivity errors, and
  unexpected errors MUST be clearly distinguished in code, logs, and user
  experience.
- Logs MUST be sufficiently clear for technical diagnosis, including relevant
  operational context such as module, action, affected entity, safe identifier when
  applicable, user or role when applicable, timestamp, and a summarized cause.
- Logs MUST avoid storing unnecessary sensitive data, credentials, tokens, excessive
  personal information, or full payloads when not required for diagnosis.
- Administrative and back-office flows MUST maintain operational continuity when
  partial errors occur; for example, a table, filter, or field with no results
  MUST NOT block the entire page when the rest of the view can render safely.
- Unexpected errors MUST have controlled fallback behavior and sufficient
  traceability for support or development follow-up.
- Specifications and plans SHOULD identify the main failure modes of the
  functionality and how each will be communicated to users.
- A fallback MUST NOT turn invalid input into a valid-looking value silently.
  For example, `preg_replace(...) ?? ''` or `?: []` that makes invalid UTF-8
  an empty name, or a `catch` that returns a default, MUST be replaced by an
  explicit check (such as `mb_check_encoding`) with its own outcome: either
  fail explicitly (validation error or exception), or keep the fallback AND
  log or report the cause (for example `Log::warning`, `debugging()`, or the
  stack logger) with enough context to diagnose it. Documenting the fallback
  in the plan does not replace that trace.
- Validation messages MUST state the real cause. Input with an invalid
  encoding MUST NOT be reported as "the user is required"; each rejected case
  gets its own rule and message.

### VIII. Stack-Constrained Design

- Implementation plans MUST stay within the stack selected during MAS
  initialization (`specify init --stack <stack-id>`) unless an explicit deviation
  is documented and approved.
- The system MUST prefer native platform, framework, and stack capabilities before
  introducing custom implementations, custom persistence structures, or duplicated
  abstractions.
- Before creating new tables, services, workflows, reports, logs, authentication
  flows, permission models, or integration mechanisms, the team MUST verify whether
  the selected stack already provides an equivalent or extensible capability,
  including official documentation and supported extension points.
- Custom implementations that replace, duplicate, or bypass existing stack
  functionality MUST be justified in specifications and plans.
- That justification MUST state why the native capability is insufficient; which
  native APIs, tables, modules, services, or extension points were reviewed; and
  what maintenance, compatibility, upgrade, migration, and data-consistency risks
  the custom approach introduces.
- Plans and data models MUST NOT introduce redundant persistence or parallel sources
  of truth for data the selected stack already stores or exposes unless that
  justification is documented and approved.
- Stack-specific constraints, security profiles, and validation expectations live
  in `.specify/memory/stack.md`, `.specify/memory/security-guidelines.md`, and
  `.specify/memory/stack-context.md`; this constitution remains principle-driven
  and stack-agnostic.

#### Native APIs first and single source of rules

- The plan MUST fill the **Design & Code Quality** table: for each concern the
  feature touches (text normalization, transliteration and slugs, dates,
  permissions, validation, user-visible strings, error reporting), the native
  API it uses, or why custom code is needed. Stack examples live in
  `.specify/memory/stack.md` (section "APIs nativas y código limpio").
- Code MUST NOT hand-roll what the framework or language already provides:
  no custom transliteration map when `core_text::specialtoascii`,
  `Inflector::slug`, `Str::slug`, or `Intl` exist; no `isguestuser()` check
  when a capability and `require_capability()` express the rule; no
  hardcoded UI text when `get_string()`, `__()`, or `t()` exist.
- Applying "use the native API" depends on whether the behavior is needed:
  - when the feature needs the behavior in production, replace the homemade
    code with the native call and keep the behavior (and its tests). Deleting
    a needed behavior is not compliance;
  - when nothing in production needs it, the homemade helper is dead code
    under principle XIII and is deleted. Do not keep or wrap it in the native
    API just to satisfy this rule.
- User-visible text MUST go through the stack's i18n API, also in the
  product locale and also in small helpers.
- Each business rule MUST have one source of truth, recorded in the plan with
  the layer that enforces its invariants. When a rule also exists in another
  layer (for example the back end and the front end), the change MUST update
  every copy in the same pull request, or unify them so one layer computes
  the value and the other only displays it.

### IX. Maintainability and Standardization

- Codebases MUST favor shared patterns, reusable components, disciplined schema
  handling, and clear module boundaries over ad hoc feature-by-feature design.
- Repeated form, validation, and administrative interaction patterns MUST be
  standardized through reusable project-level components or equivalents.
- Infrastructure, runtime dependencies, and environment assumptions MUST be
  explicit, reproducible, and appropriate for the selected approved stack.

### X. Controlled Delivery and Rollback Readiness

- Risky changes MUST include rollout, rollback, and data recovery considerations
  before implementation.
- Each release MUST be deployable in controlled increments with validated rollback,
  mitigation, or containment paths proportional to its operational risk.
- Database changes, configuration changes, and third-party dependency changes MUST
  be reversible or explicitly risk-accepted before release.
- Delivery flow MUST preserve traceability: one branch per functionality, clear
  incremental commits whose messages follow principle XI, QA validation before
  release, and promotion through testing before master except for justified hotfixes.
- Production deployment MUST include controlled execution, rollback readiness, and
  post-release validation of critical operational behavior.
- Production promotion MUST be blocked when security, data integrity,
  observability, or recovery readiness cannot be demonstrated.

### XI. Commits Convencionales

- Every commit MUST follow Conventional Commits 1.0.0
  (https://www.conventionalcommits.org/en/v1.0.0/):
  `<type>[optional scope][!]: <description>`.
- Allowed types are `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`,
  `build`, `ci`, `chore`, and `revert`.
- A breaking change MUST be marked with `!` after the type or scope, or with a
  `BREAKING CHANGE:` footer.
- The description MUST be imperative, MUST NOT end with a period, and the header
  MUST be at most 100 characters.
- The pull request title MUST follow the same format.
- Exceptions are git-generated messages that start with `Merge ` or `Revert "`.
- Agents MUST use this format in every commit they create. A non-compliant
  commit is a blocking violation.

### XII. Higiene de código y PRs

#### Alcance y criterio sobre legacy

- Apply these rules to every new or modified line inside the preset.
- In legacy or tightly coupled code, stay inside the spec. Do not rewrite a
  legacy module unless the spec says so.
- Every gate measures `merge-base..HEAD` against a baseline. Pre-existing code
  does not block. New code does. The full security scan prints findings in
  files the PR does not touch, or listed in `.specify/security-baseline.txt`,
  as `HEREDADO`, and `tsc` does the same for errors in files outside the
  change. A mandatory component the starter lacks is added by the first feature
  PR or recorded in `.specify/components-debt.yml` with its reason.
- An exception needs the label `higiene/excepcion` and a reason in the pull
  request body.

#### Higiene de código

- Follow the stack's names, format, and layout.
- Remove dead code, unused imports, temporary logs (`var_dump`, `print_r`,
  `dd(`, `console.log`, `debugger`), and edits outside the spec.
- Do not version OS, editor, or AI junk (`.DS_Store`, `*Zone.Identifier`,
  `*.log`, `tmp-*`, `*.code-workspace`, `.cursor/`).
- Do not version user uploads, certificates, or backups. Run gitleaks.
- Do not add literal user, course, section, or role ids, or emails, in logic.
  A permission conditioned on a user id blocks.
- Feature code lives in its own module (controller, service, page, tests).
  Shared starter files (auth, layouts, base config, shared UI, build config)
  change only for the wiring the spec needs; `check-shared-files` lists the
  ones a PR modifies as a warning, and the body says why.
- Dependencies come from the package manager. Vendor, core upgrades, and Spec
  Kit installs each get their own pull request.

#### Validaciones mínimas

- Run `.specify/scripts/bash/check-hygiene.sh` on the diff before closing.
- More than 300 production lines without tests block where the stack has a
  harness. Legacy stacks require a reproducible "Validación manual" section.
- Authentication, credentials, permissions, and served files need negative-path
  tests and CODEOWNERS review.
- Semgrep and gitleaks on the diff: CRITICAL and HIGH block. MEDIUM informs.

#### Higiene de PR

- Conventional Commits stay the blocking rule from principle XI. This section
  does not change that validator.
- A specific pull request title and a body written by the author are
  recommended; apply judgment («recomendado; aplica criterio»). The spec, the
  plan, and the tasks already record why the change exists.
- Generic titles and commit descriptions (`fix`, `cambios`, `update`, and the
  same list) warn and do not fail. The Conventional Commits format from
  principle XI stays blocking.
- The template sections are a warning, except **Cómo se validó** and
  **Riesgos/rollback**, which block only when the pull request already has
  another finding: a large change without tests, authentication or credentials,
  or an upgrade or a revert. Otherwise those two sections also only warn.
- One `specs/NNN-*` directory per pull request; a second spec blocks, and the
  label `pr-grande-justificado` plus a reason in the body is the exception.
  Own-code size only warns: more than 800 changed lines prints a warning and
  never fails the job, on every stack. Lockfiles, generated files, and vendor
  do not count. Legacy stacks measure the diff only.
- The production branch accepts only the integration refs in
  `.specify/hygiene.yml` (by default `testing` or `hotfix/*`). A re-merge after
  a revert links the revert and includes a test that reproduces the cause.
- A promotion does not merge while security findings are open.
- The agent recommends opening a pull request that follows
  `.github/pull_request_template.md`. When the developer accepts, the agent
  creates and publishes that pull request: feature branch against the
  integration branch (`testing` when it exists), Conventional Commits title,
  **Qué y por qué** and **Fuera de alcance** from `spec.md`, **Riesgos/rollback**
  from `plan.md`, completed tasks from `tasks.md`, and **Cómo se validó** with
  the `check-hygiene` output. The agent does not merge it. Without that
  acceptance the agent does not push and does not open the pull request. This
  remains recommended; apply judgment («recomendado; aplica criterio»). It is
  not a blocking gate. `check-pr-body` only warns.
- The agent may still draft the body from spec, plan, and tasks before the
  developer accepts. It runs `check-hygiene.sh` and does not disable a false
  positive. It proposes an entry in `.specify/hygiene-allowlist.yml` with a
  reason and an expiry.

### XIII. Código limpio

Language-neutral clean code, including the rules that
`clean-code-typescript` states for TypeScript:

- Names reveal intent.
- Functions stay short and do one thing.
- No magic numbers or magic strings.
- No duplication.
- Errors are handled explicitly.
- Commented-out code and dead code do not land.

Precise rules:

- **Dead code**: production code with no production caller is dead, even when
  tests call it. A helper used only from tests (for example a `slugify`, a
  `stats` query, or a `DisplayName` class that no page, route, or service
  uses) is deleted. Keep it only when the current feature needs it in
  production; do not invent a caller to keep unused code alive.
- **Required stack components are not dead code**: a component that the stack
  rules in `.specify/memory/` make mandatory (for example CASL authorization in
  nestjs-react) stays, and production code uses it through the path the stack
  names (the `PermissionsGuard` decides with the CASL ability, not with an
  ad-hoc check). Removing it takes a change to the stack rule, not a dead-code
  cleanup.
- **No test seams in production APIs**: no parameter, flag, branch, or export
  that exists only so tests can call the code (for example
  `require_page_access(bool $preventredirect = false)`). Tests use the
  framework's own tools: expected exceptions, test doubles, dependency
  injection, or the framework's test case classes.
- **Comments explain why the code is the way it is, not its history.** No
  "bug fixed", "v1 did", `FR-xxx`, or "used by Behat/Playwright" comments in
  production code. History goes to the commit message and the changelog;
  requirement mapping goes to the spec, the plan, and the tests. Comments use
  the language the codebase already uses.
- **Lint-forced artifacts**: when a lint rule from the kit or the project
  forces code that exists only to satisfy the linter (for example a dummy
  `readonly label` member in an empty decorated module class), fix the lint
  configuration and remove the artifact. Do not add workaround code.
- **Inherited problems**: problems seen in starter-kit or existing code that
  the spec does not cover stay untouched under principle XII, and are listed
  in the plan's **Design & Code Quality** table (section "Inherited problems
  left untouched") with the reason.

The clean-code gate (`check-clean-diff`) measures the changed files only and
counts findings on added lines:

- PHP stacks (cakephp2, moodle3, moodle5-plugin, moodle5-portal, and the
  Laravel back end) MUST run PHPMD with the stack's ruleset
  (`.specify/templates/phpmd.xml`: cleancode, codesize, design, naming,
  unusedcode, tuned per framework) and jscpd.
- JS/TS code (the Laravel front and nestjs-react api and web) MUST run ESLint
  with `eslint.clean.config.mjs` (sonarjs, complexity, size) and jscpd.
- A required tool that is missing, crashes, or cannot load its configuration
  fails the gate in every stack: an unmeasured diff is not a clean diff.
- cakephp2 and moodle3 report findings and do not block. moodle5, laravel, and
  nestjs-react block findings that are not in `.specify/clean-baseline.txt`.
- Vendored code and Moodle core (`moodle-core/` and the core directories in
  `size_excludes`) are never measured. nestjs-react keeps its own gates and
  its TypeScript skill unchanged.

## Governance

This constitution is the shared MAS governance baseline and overrides local
preferences and lower-level guidance whenever they conflict.

Stack-specific constraints and security guidance are loaded from the MAS stack
selected during `specify init --stack <stack-id>` into `.specify/memory/`.

Constitution compliance MUST be checked during specification, planning, review,
and release approval; unresolved violations block progression.

Amendments require documented rationale, review of impacted templates and workflow
artifacts, approval by the maintainers of this internal distribution, and
documentation of expected impact and migration or communication needed for
active projects.

Versioning follows semantic intent: MAJOR for incompatible governance changes,
MINOR for new principles or materially expanded obligations, and PATCH for
clarifications that do not alter enforcement. Principles XII and XIII were a
MINOR bump (1.1.0 to 1.2.0). The expanded principle V (acceptance coverage,
test quality, CI gates, and Definition of Done) is a MINOR bump from 1.2.0 to
1.3.0. Operationalizing principles VII, VIII, and XIII (native APIs first,
single source of business rules, i18n, a precise dead-code rule, no test
seams or history comments, no silent fallbacks), the plan's **Design & Code
Quality** table, the required design tasks, and the matching Definition of
Done check are a MINOR bump from 1.3.0 to 1.4.0. Closing the escape hatches
(a fallback for invalid input must fail or leave a trace even when it is
documented; dead code is deleted unless the current feature needs it in
production; "use the native API" keeps a needed behavior and deletes an
unneeded helper), fixing lint-forced artifacts in the lint configuration, and
listing inherited problems left untouched are a MINOR bump from 1.4.0 to
1.5.0, because they tighten obligations. Making the clean-code tools
mandatory (PHPMD with a per-stack ruleset, ESLint on all JS/TS, and a failed
gate when a required tool cannot run) and stating that required stack
components are not dead code are a MINOR bump from 1.5.0 to 1.6.0, because a
gate that used to pass without measuring now blocks. Operationalizing
principle I (nine baseline security controls, mandatory login throttling
in every stack, a review of untouched entry points, the plan's **Security
Controls** table with a test per row, security debt in the inherited problems
table, required security tasks, and the security check in the Definition of
Done) is a MINOR bump from 1.6.0 to 1.7.0, because `PASS` for security now
needs evidence. Own-code size that only warns (the line-based block is gone;
a second spec still blocks), Behat without failure screenshots, inherited
findings that inform instead of blocking, and the shared-files rule are a
MINOR bump from 1.7.0 to 1.8.0, because they change what blocks a pull
request. The obligation to spend CI minutes only when a local run has not
already produced the same evidence (**CI minutes**) and the agent flow
(**Flujo de agentes**), including that the agent creates the pull request with
the project template when the developer accepts and that this step stays
non-blocking, are a MINOR bump from 1.8.0 to 1.9.0; quality gates, thresholds,
and blocking rules do not change. Maintainers edit this
template directly; do not amend it by running `/speckit.constitution`.

**Version**: 1.9.0 | **Ratified**: [RATIFICATION_DATE] | **Last Amended**: [LAST_AMENDED_DATE]

## CI minutes

Agents MUST run the stack verify command locally and see it pass before pushing.
On the NestJS + React stack that command is `pnpm verify`. Agents MUST NOT
re-run GitHub Actions when the failed log is unchanged and the tree is unchanged.
A new push is justified only by a new commit that addresses the failure.
This obligation does not weaken a gate: a red local verify still blocks the push,
and CI still runs the same standards.

## Flujo de agentes

1. Hacer commits locales seguidos, pero NO hacer push hasta que el usuario lo indique.
Excepción para agentes en la nube: hacen push a su rama con el PR en borrador, solo cuando la funcionalidad está lista o hay un avance que valga la pena, y nunca lo marcan Ready for review sin el OK del responsable.
2. Antes de pedir el push, correr `pnpm verify` en local y dejarlo en verde; si falla, arreglarlo primero.
3. Mientras se itera, correr solo lo rápido: `pnpm lint:fast`, `pnpm typecheck` y los tests afectados con `vitest run --changed origin/<rama base>` (en reconocimiento la rama base es testing).
4. En el primer push, abrir el PR como borrador y marcarlo Ready for review solo cuando el usuario lo indique.
5. Un PR por funcionalidad, sin juntar features; si crece mucho, proponer dividirlo.
6. Descripción del PR con Qué cambia, Por qué, Cómo probar y Tests (no basta el resumen de CodeRabbit). Que sea coherente con .github/pull_request_template.md y con la regla de PR existente.
7. Nada de commits sueltos de "fix CI": si el CI falla, juntar los arreglos y avisar antes de volver a hacer push.
8. No subir archivos basura (Zone.Identifier, .env, builds). El .gitignore cubre `*:Zone.Identifier`, `.env*` salvo `.env.example`, `dist` y `build`.

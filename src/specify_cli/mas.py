"""MAS stack metadata for internal stack-aware initialization."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path


MAS_CORE_PRESET_ID = "mas-core"
MAS_CORE_PRESET_PRIORITY = 10
MAS_STACK_PRESET_PRIORITY = 5

DEFAULT_ARTIFACT_LANGUAGE = "en"
DEFAULT_PRODUCT_LOCALE = "es-ES"

CONVENTIONAL_COMMITS_RULE = (
    "Every commit and every pull request title MUST follow Conventional Commits 1.0.0 "
    "(https://www.conventionalcommits.org/en/v1.0.0/): "
    "`<type>[optional scope][!]: <description>` with types feat, fix, docs, style, "
    "refactor, perf, test, build, ci, chore, and revert. The description is imperative, "
    "has no trailing period, and the header is at most 100 characters. Breaking changes "
    "use `!` or a `BREAKING CHANGE:` footer. Git-generated `Merge ...` and `Revert \"...\"` "
    "messages are the only exceptions. Agents MUST use this format. A non-compliant commit "
    "is a blocking violation. Before committing, run "
    "`.specify/scripts/bash/check-commit-msg.sh` or "
    "`.specify/scripts/powershell/check-commit-msg.ps1`."
)


@dataclass(frozen=True)
class MasStack:
    """Canonical MAS stack metadata."""

    id: str
    display_name: str
    summary: str
    purpose: str
    when_to_use: tuple[str, ...]
    when_not_to_use: tuple[str, ...]
    fixed_boundaries: tuple[str, ...]
    security_profile: str
    security_controls: tuple[str, ...]
    sensitive_data_surfaces: tuple[str, ...]
    security_pitfalls: tuple[str, ...]
    security_evidence: tuple[str, ...]
    core_constraints: tuple[str, ...]
    typical_risks: tuple[str, ...]
    anti_patterns: tuple[str, ...]
    expected_artifacts: tuple[str, ...]
    preferred_practices: tuple[str, ...]
    plan_validation_checks: tuple[str, ...]
    likely_project_shape: tuple[str, ...]
    default_product_locale: str | None = None
    test_globs: tuple[str, ...] = ()
    size_excludes: tuple[str, ...] = ()
    data_paths: tuple[str, ...] = ()
    hygiene_tools: tuple[str, ...] = ()
    hygiene_legacy: bool = False
    hygiene_harness: bool = False
    production_branch: str = "master"
    integration_refs: tuple[str, ...] = ("testing", "hotfix/*")
    clean_code_mode: str = "block"
    clean_langs: tuple[str, ...] = ()
    entrypoint_kind: str = "none"
    # "path => command": generated code the clean-code gate needs before it
    # measures (typed ESLint). The gate builds a missing path or fails.
    clean_prerequisites: tuple[str, ...] = ()
    # Static analysis gates (check-static): phpcs, larastan, tsc. They block in
    # every stack; phpcs counts added lines only, Larastan keeps a shrinking
    # baseline for inherited code. tsc_projects defaults to tsconfig.json.
    static_gates: tuple[str, ...] = ()
    tsc_projects: tuple[str, ...] = ()
    # Security gate (check-security): stack Semgrep rules installed under
    # .specify/semgrep, registry packs, and whether a full scan blocks.
    semgrep_rules: tuple[str, ...] = ()
    semgrep_packs: tuple[str, ...] = ("p/owasp-top-ten",)
    security_full_mode: str = "block"

    @property
    def stack_preset_id(self) -> str:
        return f"mas-stack-{self.id}"

    @property
    def preset_composition(self) -> tuple[str, str]:
        return (MAS_CORE_PRESET_ID, self.stack_preset_id)

    @property
    def preset_install_plan(self) -> tuple[tuple[str, int], tuple[str, int]]:
        """Return bundled preset IDs and priorities for stack-aware init."""
        return (
            (MAS_CORE_PRESET_ID, MAS_CORE_PRESET_PRIORITY),
            (self.stack_preset_id, MAS_STACK_PRESET_PRIORITY),
        )

    def init_options_payload(self) -> dict[str, object]:
        """Return the machine-readable init-options payload for this stack."""
        return {
            "stack": self.id,
            "stack_display_name": self.display_name,
            "mas_presets": list(self.preset_composition),
            **language_policy_init_options(
                product_locale=self.default_product_locale or DEFAULT_PRODUCT_LOCALE
            ),
        }

    def render_stack_md(self) -> str:
        return "\n".join([
            "# Selected MAS Stack",
            "",
            f"**Canonical ID**: `{self.id}`",
            f"**Display Name**: {self.display_name}",
            f"**Selected During**: `specify init --stack {self.id}`",
            "",
            "## Summary",
            "",
            self.summary,
            "",
            "## Purpose",
            "",
            self.purpose,
            "",
            "## Fixed Stack Boundaries",
            "",
            _bullets(self.fixed_boundaries),
            "",
            "## Use This Stack For",
            "",
            _bullets(self.when_to_use),
            "",
            "## Do Not Use This Stack For",
            "",
            _bullets(self.when_not_to_use),
            "",
            "## Plan Validation",
            "",
            "`speckit-plan` MUST validate proposed implementation plans against "
            "this stack. It MUST NOT ask the user to choose a replacement stack "
            "during planning.",
            "",
        ])

    def render_security_guidelines_md(self) -> str:
        return "\n".join([
            "# Stack Security Guidelines",
            "",
            f"**Stack ID**: `{self.id}`",
            f"**Display Name**: {self.display_name}",
            "",
            "## Security Profile",
            "",
            self.security_profile,
            "",
            "## Security Controls",
            "",
            _bullets(self.security_controls),
            "",
            "## Sensitive Data Surfaces",
            "",
            _bullets(self.sensitive_data_surfaces),
            "",
            "## Security Pitfalls",
            "",
            _bullets(self.security_pitfalls),
            "",
            "## Security Evidence",
            "",
            _bullets(self.security_evidence),
            "",
            "## Plan Validation Use",
            "",
            "Plans must cite how each security control is satisfied, how security "
            "evidence is produced, mark items not applicable with a reason, or "
            "document an explicit approved deviation. Record that in the plan's "
            "**Security Controls** table (Constitution principle I): one row per "
            "entry point and per baseline control 1-9, with the native mechanism "
            "from `.specify/memory/stack.md` (section \"Controles de seguridad "
            "nativos\") and the test that proves the denied path. `PASS` is "
            "invalid while a row lacks a test or an `N/A` reason.",
            "",
        ])

    def render_stack_context_md(self) -> str:
        return "\n".join([
            f"# Stack Context: {self.display_name}",
            "",
            "## Core Constraints",
            "",
            _bullets(self.core_constraints),
            "",
            "## Typical Risks",
            "",
            _bullets(self.typical_risks),
            "",
            "## Anti-Patterns",
            "",
            _bullets(self.anti_patterns),
            "",
            "## Expected Artifacts",
            "",
            _bullets(self.expected_artifacts),
            "",
            "## Preferred Practices",
            "",
            _bullets((CONVENTIONAL_COMMITS_RULE,) + self.preferred_practices),
            "",
            "## Plan Validation Checks",
            "",
            _bullets(self.plan_validation_checks),
            "",
            "## Likely Project Shape",
            "",
            _bullets(self.likely_project_shape),
            "",
            "## Code and PR Hygiene",
            "",
            _bullets(self.hygiene_context_lines()),
            "",
        ])

    def hygiene_context_lines(self) -> tuple[str, ...]:
        mode = "informational" if self.hygiene_legacy else "blocking on new lines"
        langs = ", ".join(self.clean_langs) or "none"
        return (
            "Principle XII applies: PR body sections, junk files, secrets, and diff-only gates.",
            "Principle XIII applies: names that reveal intent, short single-purpose functions, "
            "no magic numbers or strings, no duplication, explicit errors, and no commented-out or dead code.",
            f"Clean code tools ({langs}): {mode}.",
            "Run `.specify/scripts/bash/check-hygiene.sh` and paste the summary under Cómo se validó.",
            *self.hygiene_tools,
        )


def _bullets(items: tuple[str, ...]) -> str:
    """Convert tuple of strings to Markdown bullet list, with heading support.

    Strings starting with '## ' become level-3 headings (### ...).
    Strings starting with '### ' become level-4 headings (#### ...).
    Strings starting with '  - ' are nested bullet items (preserved as-is).
    All other strings become bullet items (- ...).
    Avoids double blank lines between sections.
    """
    lines = []
    for item in items:
        if item.startswith("### "):
            lines.append(f"\n#### {item[4:]}")
        elif item.startswith("## "):
            lines.append(f"\n### {item[3:]}")
        elif item.startswith("  - "):
            lines.append(item)
        else:
            lines.append(f"- {item}")
    result = "\n".join(lines)
    while "\n\n\n" in result:
        result = result.replace("\n\n\n", "\n\n")
    return result


def language_policy_init_options(
    artifact_language: str = DEFAULT_ARTIFACT_LANGUAGE,
    product_locale: str = DEFAULT_PRODUCT_LOCALE,
) -> dict[str, str]:
    """Return machine-readable language policy defaults for init-options.json."""
    return {
        "artifact_language": artifact_language,
        "product_locale": product_locale,
    }


def _locale_label(locale: str) -> str:
    """Return a human-readable label for a product locale."""
    labels = {
        "es-CL": "Spanish — Chile",
        "es-ES": "Spanish — Spain",
    }
    return labels.get(locale, locale)


def render_language_policy_md(
    artifact_language: str = DEFAULT_ARTIFACT_LANGUAGE,
    product_locale: str = DEFAULT_PRODUCT_LOCALE,
) -> str:
    """Render the MAS language policy for `.specify/memory/language-policy.md`."""
    locale_label = _locale_label(product_locale)
    return "\n".join([
        "# MAS Language Policy",
        "",
        f"**Artifact Language**: `{artifact_language}` (English)",
        f"**Product Locale**: `{product_locale}` ({locale_label})",
        "",
        "## Purpose",
        "",
        "MAS projects separate **conversation language** from **persisted artifact "
        "language** from **product copy locale**. Agents must follow all three "
        "zones consistently.",
        "",
        "## Three Language Zones",
        "",
        "### 1. Conversation (match the user)",
        "",
        "- Respond to the user in the language they use (Spanish, Catalan, English, etc.).",
        "- Clarifying questions, summaries, and status updates belong in the user's language.",
        "- When the user switches language mid-session, follow their most recent messages.",
        "",
        "### 2. Persisted Artifacts (English only)",
        "",
        "Write and update these exclusively in English:",
        "",
        "- `.specify/memory/*` (constitution, stack memory, this file)",
        "- Feature `spec.md`, `plan.md`, `tasks.md`, checklists, and related SDD artifacts",
        "- Branch short names, file paths, API identifiers, and language string **keys**",
        "",
        "Requirements, user stories, acceptance criteria, functional requirements, and "
        "technical plans MUST be expressed in English even when the user described them "
        "in another language. Translate faithfully; do not drop nuance—ask in the user's "
        "language when meaning is ambiguous, then record the resolved requirement in English.",
        "",
        "### 3. User-Facing Copy (product locale)",
        "",
        "Text that end users see in the application stays in the **product locale** "
        f"(`{product_locale}` by default), quoted verbatim:",
        "",
        "- Button labels, titles, help text, validation messages, empty states",
        "- Notification and error strings shown in the UI",
        "- Marketing or instructional copy embedded in the product",
        "",
        "Do **not** translate product copy into English inside specs or plans. Capture it "
        "in dedicated sections (see spec and plan templates) with literal quoted strings.",
        "",
        "## Technical Identifiers",
        "",
        "Always use English for:",
        "",
        "- Git branch short names (e.g., `user-auth`, not `autenticacion-usuario`)",
        "- File and directory names",
        "- Code symbols, database columns, API endpoints where applicable",
        "- Moodle language string keys (e.g., `pluginname:submit`) — keys in English; "
        "the `lang/en` values in English and the product-locale values in that locale's file",
        "",
        "## Moodle Language Strings",
        "",
        "For Moodle stacks (`moodle3`, `moodle5-plugin`, `moodle5-portal`):",
        "",
        "- Define new strings in `lang/en/` with English identifier keys **and English "
        "values**, even when the product locale is Spanish. `lang/en` is the fallback "
        "every site and CI run loads; Spanish text there is a bug.",
        f"- Provide the product-locale values (Spanish) in `lang/es/` (or the project's `{product_locale}` locale).",
        "- List new or changed strings in the plan's **Language Strings & User-Facing Copy** "
        "section and in the spec's **User-Facing Copy** section.",
        "",
        "## Translation Files (all stacks)",
        "",
        "The same rule applies to every stack with translation files: the English file "
        "(`lang/en/` in Moodle and Laravel, `Locale/eng/` in CakePHP 2, `en.json` in React "
        "i18n) holds English values; product-locale values go in the product-locale file "
        "(`lang/es/`, `Locale/spa/`, `es.json`). When the spec only requires the product "
        "locale and the stack has no mandatory English file, plan only that locale.",
        "",
        "## Consumption",
        "",
        "| Workflow Stage | Read This File |",
        "| --- | --- |",
        "| All MAS workflow commands | `.specify/memory/language-policy.md` |",
        "| `speckit-specify`, `speckit-clarify` | Apply conversation + artifact rules |",
        "| `speckit-plan`, `speckit-tasks`, `speckit-implement` | English artifacts; preserve product copy |",
        "| `speckit-checklist` | Validate English artifacts + separated localized copy |",
        "",
        "Machine-readable defaults: `.specify/init-options.json` keys `artifact_language` "
        "and `product_locale`.",
        "",
    ])


MAS_STACKS: dict[str, MasStack] = {
    "cakephp2-mysql": MasStack(
        id="cakephp2-mysql",
        semgrep_rules=("mas-security-cake.yml",),
        semgrep_packs=("p/php", "p/owasp-top-ten"),
        security_full_mode="report",
        display_name="CakePHP 2.x + MySQL",
        summary="Legacy CakePHP 2.x platform evolution backed by MySQL.",
        purpose=(
            "Legacy internal and admin-heavy web applications that must stay "
            "compatible with the existing CakePHP 2.x estate and MySQL-backed "
            "operational data."
        ),
        when_to_use=(
            "The feature extends an existing CakePHP 2.x codebase, module, or back-office workflow instead of creating a new platform.",
            "The work is centered on server-rendered CRUD, reporting, operational listings, approvals, exports, or compatibility-sensitive maintenance.",
            "The business value depends on preserving the current authentication, deployment, hosting, and schema model instead of introducing a new application shell.",
        ),
        when_not_to_use=(
            "Greenfield product surfaces that need a modern component-driven frontend or a new application platform.",
            "Work that would require a de facto framework migration, SPA architecture, or a separate runtime to stay maintainable.",
            "Heavy asynchronous integration or event-driven designs that would fight the legacy request lifecycle and operational environment.",
        ),
        fixed_boundaries=(
            "CakePHP 2.x remains the application framework boundary.",
            "MySQL remains the persistence layer unless a deviation is approved.",
            "Legacy routing, controller, model, helper, component, and authentication conventions must be preserved.",
        ),
        security_profile=(
            "Legacy CakePHP 2.x systems often contain older request handling, "
            "authorization, query, and export patterns. Changes must improve "
            "safety without breaking legacy compatibility."
        ),
        security_controls=(
            "Enable `SecurityComponent` with form tampering and CSRF protection on every controller that accepts mutations.",
            "Authorize privileged actions with `AuthComponent` server-side; never rely on view-only checks.",
            "Hash credentials with `Security::hash($pwd, 'blowfish')` or migrate to `password_hash` / `password_verify` in a dedicated layer; never use md5/sha1 for passwords.",
            "Keep `Security.salt` and `Security.cipherSeed` out of version-controlled `app/Config/core.php`; rotate them after credential incidents.",
            "Read `debug` from the environment with 0 as the default; production runs with `debug` 0.",
            "Accept logout and every state-changing action only by POST (`$this->request->allowMethod('post')` or `$this->Security->requirePost()`), rendered with `$this->Form->postLink()`.",
            "Throttle login per user and client IP with a `Cache` counter; past the limit, answer like a failed login.",
            "Set session cookies with `session.cookie_secure` and `session.cookie_httponly` and `SameSite=Lax`; use `utf8mb4` in the schema and in `database.php`.",
            "Use ORM bindings or `$Model->find` parameter arrays; ban string-concatenated `$this->Model->query(...)` for user-controlled input.",
            "Validate and sanitize `$this->request->data` server-side; never echo request data without contextual escaping helpers.",
            "Use the `h()` helper every time user-influenced or stored dynamic text is output in views, elements, layouts, and emails (including inside HTML attributes and JSON-in-script); treat omission of `h()` as a defect unless the value is provably constant and non-HTML.",
            "For every file upload, validate the real MIME type and magic bytes (for example `finfo_file` / `mime_content_type` on a temp path) against an allow-list; never trust the browser `Content-Type` or the original filename alone. Reject `.php`, `.phtml`, `.phar`, `.htaccess`, path traversal in names, and double extensions that smuggle executables.",
            "Store uploads outside the webroot or behind non-executable delivery (no direct PHP execution from the upload directory); normalize stored filenames.",
            "Apply security headers (CSP, HSTS, X-Content-Type-Options, Referrer-Policy) at the web server or reverse proxy; CakePHP 2 has no robust native equivalent.",
            "Maintain a manual CVE and patch inventory because CakePHP 2.x is out of official maintenance; track third-party plugin compatibility per release.",
        ),
        sensitive_data_surfaces=(
            "Legacy user, course, classroom, coordinator, and administrative records.",
            "Report and export outputs generated from MySQL queries.",
            "Uploaded files, temporary generated files, and session-linked records.",
        ),
        security_pitfalls=(
            "Disabling `SecurityComponent` because forms break instead of fixing FormHelper usage.",
            "Calling `$this->Model->query('SELECT ... WHERE id = ' . $id)` with user-controlled input.",
            "Storing `Security.salt` / `cipherSeed` in committed configuration files.",
            "Authorizing only in views or hidden fields instead of `AuthComponent` / `isAuthorized`.",
            "Printing dynamic values with `echo` / short tags without `h()`, or embedding them unescaped in attributes, `<script>`, or JavaScript literals (XSS).",
            "Accepting uploads based only on client `Content-Type` or file extension without server-side MIME and content checks, or allowing `.php` / scriptable types into a web-served folder.",
            "Logging request bodies, sessions, or stack traces that contain credentials or PII.",
            "Letting legacy plugins or vendor trees drift from a known-good patched baseline.",
        ),
        security_evidence=(
            "Plan documents controllers where `SecurityComponent` or `AuthComponent` configuration changes.",
            "Plan lists views or elements that render user-influenced text and confirms `h()` (or equivalent) is applied at every output site.",
            "Plan describes upload handling: MIME and extension allow-list, denial of `.php` and related types, storage path, and how files are served without execution risk.",
            "Plan lists models and queries touched and confirms parameterized access (no raw SQL with user input).",
            "Plan attaches the CVE/patch inventory delta when third-party or core code changes.",
            "QA covers authentication, authorization, CSRF, and pagination for affected operational paths.",
            "Deployment notes include web-server header configuration when applicable.",
        ),
        core_constraints=(
            "Preserve CakePHP 2.x conventions, controller/model/view boundaries, legacy bootstrap behavior, and established auth or ACL patterns.",
            "Favor conservative MySQL migrations, explicit rollback planning, and schema changes that are safe for live operational data.",
            "Assume legacy compatibility and hosting constraints are real unless the plan records an approved exception.",
        ),
        typical_risks=(
            "Tight coupling in reused models, helpers, or components causing regressions far from the feature entry point.",
            "Slow queries, pagination regressions, or export/report timeouts on large operational datasets.",
            "Hidden manual SQL, ad hoc production data fixes, or fragile migrations that bypass traceable delivery controls.",
        ),
        anti_patterns=(
            "Do not smuggle in a parallel frontend architecture or framework migration under a normal feature request.",
            "Do not bypass migrations, data-model documentation, or delivery traceability with direct database changes.",
            "Do not ship large-listing or admin workflow changes without validating performance, pagination, and rollback behavior.",
        ),
        expected_artifacts=(
            "Controller, model, view, component, helper, shell, or config changes that stay aligned with the CakePHP 2.x structure already in use.",
            "Documented MySQL schema or migration impact, validation rules, indexes, seed or backfill needs, and rollback notes.",
            "QA coverage for permissions, admin flows, listings, filters, exports, and other operational paths touched by the feature.",
        ),
        preferred_practices=(
            "Reuse established CakePHP components, helpers, and query patterns before introducing new abstractions.",
            "Keep data-model, pagination, indexing, and report/export impacts explicit in the plan and tasks.",
            "Make risky legacy touchpoints visible early so QA, deployment, and rollback planning are not afterthoughts.",
        ),
        plan_validation_checks=(
            "Confirm CakePHP 2.x and MySQL are fixed constraints.",
            "Reject unapproved framework migration or new framework introduction.",
            "Require schema and rollback notes for database changes.",
            "Require query/export performance review for reporting-heavy work.",
        ),
        likely_project_shape=(
            "CakePHP app controllers, models, views, helpers, components, and config/routes.",
            "MySQL schema migrations or SQL scripts when persistence changes are needed.",
            "Legacy regression tests or documented manual regression paths.",
        ),
    ),
    "moodle3": MasStack(
        id="moodle3",
        semgrep_rules=("mas-security-moodle.yml",),
        semgrep_packs=("p/php", "p/owasp-top-ten"),
        security_full_mode="report",
        display_name="Moodle 3.x (Legacy Exception)",
        summary="Legacy Moodle 3.x maintenance on the documented exception track.",
        purpose=(
            "Sustained work on Moodle 3.x estates that are not yet on Moodle 5. "
            "Changes MUST preserve Moodle 3 stability while structuring implementation "
            "so migration to Moodle 5 is as expedited as possible. Moodle 3.x is not "
            "an approved company stack; every initiative MUST be treated as a "
            "documented exception with rationale, scope, approver, and migration path."
        ),
        when_to_use=(
            "The project still runs on Moodle 3.x and the change is approved under the legacy exception track with a recorded migration path to Moodle 5.",
            "The work is maintenance, security patching, or constrained plugin changes that must not destabilize the existing Moodle 3 instance.",
            "Implementation can follow Moodle 3 APIs today while mirroring Moodle 5 plugin patterns (capabilities, Files API, privacy metadata) where equivalents exist.",
        ),
        when_not_to_use=(
            "Greenfield products or new platforms that should target Moodle 5 Plugin, Moodle 5 Portal, or Laravel + Inertia + React directly.",
            "New privileged features on Moodle 3 without executive security sign-off.",
            "Work that assumes Moodle 5-only APIs, Bootstrap 5 UI, or behaviors that cannot be expressed on the Moodle 3 surface in use.",
        ),
        fixed_boundaries=(
            "Moodle 3.x is not an approved company stack; `Deviation / Exception Needed` MUST appear in the plan with approver and sunset date for Moodle 5 migration.",
            "Only vendor-supported security patches for the exact minor version in use are in scope; build numbers MUST be tracked.",
            "The Moodle 3 instance MUST be isolated from production Moodle 5 estates (network segmentation, dedicated credentials, separate backups).",
            "All entrypoints MUST use the Moodle 3 API surface actually available on the target instance.",
        ),
        security_profile=(
            "Moodle 3.x is not an approved company stack. Work on Moodle 3 MUST be "
            "treated as a documented exception in the implementation plan (rationale, "
            "scope, approver, and migration path). Security posture relies on patching, "
            "isolation, compensating controls, and an explicit sunset toward Moodle 5."
        ),
        security_controls=(
            "Record `Deviation / Exception Needed` in the plan with approver and sunset date for migration to Moodle 5.",
            "Apply only security patches from the vendor-supported line for the exact minor version in use; track build numbers.",
            "Isolate the instance (network segmentation, dedicated credentials, separate backups from production Moodle 5 estates).",
            "Restrict administrative access; enforce MFA at the identity provider or VPN layer when Moodle 3 lacks native MFA.",
            "Validate capabilities and contexts on every entrypoint (`require_login`, `require_capability`) for the Moodle 3 API surface in use.",
            "Protect state-changing flows with `moodleform` or `require_sesskey()`; never change state on a GET without `sesskey`.",
            "Do not force `$CFG->debug` or `$CFG->debugdisplay` from plugin code; production runs with `debugdisplay` off.",
            "Login throttling is mandatory: enable core lockout (`lockoutthreshold`, `lockoutwindow`, `lockoutduration`) through the site `config.php` or admin settings the plan documents, expose it with a Check API check that fails when `lockoutthreshold` is 0, and prove it with a Behat or Playwright lockout test.",
            "Use Moodle database APIs with placeholders; never concatenate user input into SQL.",
            "Use `format_string` / `format_text` for output; never echo raw user input.",
            "Use the Files API and `pluginfile.php` for user content; declare Privacy API metadata where personal data is stored.",
        ),
        sensitive_data_surfaces=(
            "User, grade, enrollment, course, cohort, and participation data on the legacy instance.",
            "Plugin tables, Moodle file areas, and backup or export outputs.",
            "AJAX endpoints, web services, scheduled tasks, and administrative scripts touching personal data.",
        ),
        security_pitfalls=(
            "Shipping new privileged features on Moodle 3 without executive security sign-off.",
            "Installing unmaintained third-party plugins without documented risk acceptance.",
            "Skipping `require_login` or `require_capability` on internal or AJAX entrypoints.",
            "Concatenating user input into `$DB` SQL instead of using bound parameters.",
            "Bypassing the Files API or serving user uploads from executable web paths.",
            "Omitting Privacy API metadata when storing or exporting personal data.",
            "Letting the instance share credentials, backups, or network paths with production Moodle 5 estates.",
        ),
        security_evidence=(
            "Plans MUST reference the Moodle 3 legacy exception track when the feature targets Moodle 3.",
            "Plans MUST list compensating controls: patch level, isolation measures, monitoring, and migration date.",
            "Plan records approver, exception rationale, scope boundaries, and sunset date for Moodle 5 migration.",
            "Plan attaches or references a milestone-level migration plan to Moodle 5 with data and capability mapping.",
            "QA notes cover capability denial paths and regression on supported Moodle 3 roles and contexts.",
        ),
        core_constraints=(
            "Preserve Moodle 3 production behavior; avoid changes that break enrolled users, upgrades, or installed plugins without explicit approval.",
            "Prefer Moodle 3-native APIs and plugin boundaries; do not patch core unless the exception record explicitly allows it.",
            "Structure plugin data, capabilities, events, and file handling so they map forward to Moodle 5 conventions where possible.",
            "Moodle implementations MUST reuse Moodle core APIs, database tables, capabilities, events, logging mechanisms, enrolment models, course and user APIs, access tracking, completion tracking, and reporting facilities before introducing custom tables or duplicated logic.",
            "Before any custom persistence or service, review official Moodle documentation and supported extension points for equivalent native capability.",
        ),
        typical_risks=(
            "Regression on legacy Moodle 3 themes, plugins, or customizations with narrow test coverage.",
            "Security exposure from unmaintained core, plugins, or missing patches on the exact minor version.",
            "Rework during Moodle 5 migration when code ignores forward-compatible capability, privacy, or Files API patterns.",
            "Operational confusion between isolated Moodle 3 estates and production Moodle 5 environments.",
        ),
        anti_patterns=(
            "Do not treat Moodle 3 as a permanent platform without a documented sunset and migration plan.",
            "Do not introduce Moodle 5-only UI or API assumptions into Moodle 3 deliverables.",
            "Do not ship exception-track work without executive approval for new privileged capabilities.",
            "Do not install unmaintained third-party plugins without documented risk acceptance.",
            "Do not create custom Moodle database tables for data Moodle core already stores or exposes—including users, courses, roles, enrolments, capabilities, logs, grades, access records, last access or activity records, or activity completion—unless documented architectural justification exists in the plan.",
            "Do not duplicate Moodle core data in plugin tables when the existing Moodle source of truth can be queried through supported APIs.",
            "Custom Moodle plugin tables MUST be limited to plugin-owned domain data not already represented by Moodle core or an existing supported plugin API.",
        ),
        expected_artifacts=(
            "Exception record in the plan: rationale, scope, approver, sunset date, and migration path to Moodle 5.",
            "Patch and minor-version inventory for the target Moodle 3 instance, including build numbers applied.",
            "Plugin or local changes with `version.php`, install/upgrade steps, capabilities, and privacy metadata appropriate to Moodle 3.",
            "Milestone-level migration plan to Moodle 5 with data model and capability mapping notes.",
            "QA coverage for affected roles, contexts, and regression-sensitive legacy flows.",
        ),
        preferred_practices=(
            "Mirror Moodle 5 plugin patterns (capabilities, contexts, Files API, privacy providers) when Moodle 3 supports equivalents.",
            "Keep diffs minimal, document forward-compatibility notes for the Moodle 5 migration team, and avoid optional abstractions that fight Moodle 3.",
            "Validate isolation, monitoring, and backup separation from Moodle 5 production estates before each release.",
        ),
        plan_validation_checks=(
            "Confirm `Deviation / Exception Needed` is recorded with approver and Moodle 5 sunset date.",
            "Reject new privileged features without executive security sign-off.",
            "Require compensating controls evidence: patch level, isolation, monitoring, and migration date.",
            "Require migration plan attachment with capability and data mapping toward Moodle 5.",
            "Reject unmaintained third-party plugins without documented risk acceptance.",
            "Before any custom database table, require `Native Capability Reuse Review` with relevant Moodle core tables and APIs documented.",
            "If Moodle already stores or exposes the required information, require consuming the existing Moodle source of truth instead of duplicating data.",
        ),
        likely_project_shape=(
            "Moodle 3 plugin or local extension directories with lang strings, db install/upgrade, and capability definitions.",
            "Exception and migration sections in plan.md tied to this stack memory.",
            "Regression tests or documented manual QA for supported Moodle 3 roles and contexts.",
        ),
    ),
    "moodle5-plugin": MasStack(
        id="moodle5-plugin",
        semgrep_rules=("mas-security-moodle.yml",),
        semgrep_packs=("p/php", "p/owasp-top-ten"),
        security_full_mode="block",
        display_name="Moodle 5 Plugin",
        summary="Moodle plugin extension work inside Moodle 5.",
        purpose=(
            "Bounded Moodle 5 extensions delivered as plugins that fit Moodle's "
            "plugin APIs, lifecycle, permissions, privacy model, and Bootstrap 5-based "
            "UI reality."
        ),
        when_to_use=(
            "The feature is a discrete Moodle capability that can live inside a standard plugin boundary with clear ownership.",
            "The work fits Moodle plugin APIs, capabilities, forms, events, privacy APIs, scheduled tasks, and upgrade steps.",
            "UI work can stay inside Moodle's rendering model, Mustache or renderer patterns, and the Bootstrap 5 conventions already present in Moodle 5.",
        ),
        when_not_to_use=(
            "Requests that really require a broader portal or cross-area institutional workflow rather than a bounded plugin.",
            "Features that only work by patching Moodle core, replacing shared portal navigation, or ignoring Moodle's upgrade lifecycle.",
            "Frontend-heavy experiences that assume a custom standalone application shell instead of Moodle's plugin and Bootstrap 5 environment.",
        ),
        fixed_boundaries=(
            "Moodle 5 plugin APIs and plugin structure define the implementation boundary.",
            "Moodle core files must not be modified.",
            "Capabilities, roles, contexts, privacy, install, and upgrade behavior must be explicit.",
        ),
        security_profile=(
            "Moodle plugins operate inside Moodle's permission, context, privacy, "
            "event, and upgrade model. Security failures can expose academic, "
            "personal, grade, enrollment, or course participation data."
        ),
        security_controls=(
            "Call `require_login()` and `require_capability()` with the correct context on every plugin entrypoint (pages, AJAX, web services, scheduled tasks).",
            "Protect state-changing flows with `sesskey()` / `confirm_sesskey()` or Moodle Forms (`moodleform`), which handle sesskey automatically.",
            "Use the `$DB` API with named placeholders only; never concatenate user-controlled input into SQL strings.",
            "Render output with `format_string` / `format_text` using the proper context and filters; never echo raw user input.",
            "Serve uploads via the Files API and `pluginfile.php` with capability checks; never expose raw filesystem paths.",
            "For every upload surface (draft areas, file managers, custom forms), enforce allowed extensions and MIME type groups server-side (`file_extension`, `file_mimetype_in_typegroup`, or equivalent); reject `.php`, `.phtml`, `.phar`, `.htaccess`, path tricks, and double extensions. Never persist user binaries to a web-served directory outside Moodle's file storage model.",
            "Implement the Privacy API (provider, metadata, export, delete) for any plugin that stores or derives personal data.",
            "Use language strings (`get_string`) for user-visible text; keep credentials and identifiers out of debug output.",
            "Do not force `$CFG->debug` or `$CFG->debugdisplay` from plugin code; production runs with `debugdisplay` off.",
            "Login throttling is mandatory: enable core lockout (`lockoutthreshold`, `lockoutwindow`, `lockoutduration`) through the site `config.php` or admin settings the plan documents, expose it with a Check API check that fails when `lockoutthreshold` is 0, and prove it with a Behat or Playwright lockout test.",
            "Track Moodle compatibility via `version.php` and ship `db/upgrade.php` paths that preserve capabilities and privacy metadata across upgrades.",
        ),
        sensitive_data_surfaces=(
            "User, grade, enrollment, course, cohort, and participation data.",
            "Plugin tables and Moodle file areas.",
            "AJAX endpoints, external services, scheduled tasks, events, and exports.",
        ),
        security_pitfalls=(
            "Skipping `require_login` on AJAX endpoints because they are internal.",
            "Calling `$DB->execute` or `$DB->get_records_sql` with concatenated user input.",
            "Using `optional_param` / `required_param` with the wrong type (e.g. PARAM_RAW) where PARAM_INT, PARAM_ALPHANUM, or PARAM_TEXT is required.",
            "Bypassing the Files API by writing directly to `$CFG->dataroot` or returning filesystem paths in URLs.",
            "Accepting uploads without server-side MIME and extension checks, or allowing scriptable types (for example `.php`) to be stored or served in a way that could execute under the web server.",
            "Omitting privacy metadata for new tables, leaving the plugin non-compliant with the Privacy API.",
            "Sharing state with globals across requests instead of session and context APIs.",
        ),
        security_evidence=(
            "Plan lists each entrypoint, the capability checked, and the context level used.",
            "Plan records `version.php`, `db/install.xml` / `db/upgrade.php`, and privacy metadata changes.",
            "Plan lists new or changed language strings.",
            "QA covers teacher, student, admin, and guest flows, including capability denial paths.",
            "Plan documents how uploads are stored and served through the Files API, including MIME or typegroup rules, extension deny-list, and capability checks on `pluginfile`.",
        ),
        core_constraints=(
            "Stay inside Moodle 5 plugin APIs, capability checks, events, privacy handling, versioning, and upgrade-step conventions.",
            "Assume Moodle ecosystem compatibility matters: plugin changes must coexist with the host instance, theme, and upgrade path.",
            "Treat Bootstrap 5, Moodle form APIs, language strings, and renderer or template conventions as the frontend baseline rather than inventing a separate UI system.",
            "Moodle implementations MUST reuse Moodle core APIs, database tables, capabilities, events, logging mechanisms, enrolment models, course and user APIs, access tracking, completion tracking, and reporting facilities before introducing custom tables or duplicated logic.",
            "Before any custom persistence or service, review official Moodle documentation and supported extension points for equivalent native capability.",
        ),
        typical_risks=(
            "Capability, privacy, or data-exposure regressions that leak course, user, grading, or institutional information.",
            "Broken installs or upgrades due to missing `version.php`, `db/install.xml`, `db/upgrade.php`, or incomplete capability and privacy changes.",
            "Maintenance drag from bypassing Moodle APIs or building frontend behavior that fights Moodle's rendering and theming model.",
        ),
        anti_patterns=(
            "Do not patch Moodle core when a plugin extension point is the correct solution.",
            "Do not skip capability, privacy, versioning, install, or upgrade analysis for seemingly small features.",
            "Do not introduce a separate frontend stack that ignores Moodle's Bootstrap 5 and plugin rendering constraints unless an exception is approved.",
            "Do not create custom Moodle database tables for data Moodle core already stores or exposes—including users, courses, roles, enrolments, capabilities, logs, grades, access records, last access or activity records, or activity completion—unless documented architectural justification exists in the plan.",
            "Do not duplicate Moodle core data in plugin tables when the existing Moodle source of truth can be queried through supported APIs.",
            "Custom Moodle plugin tables MUST be limited to plugin-owned domain data not already represented by Moodle core or an existing supported plugin API.",
        ),
        expected_artifacts=(
            "Plugin files such as `version.php`, `db/install.xml`, `db/upgrade.php`, language strings, capabilities, privacy metadata, classes, forms, templates, or renderers as applicable.",
            "Explicit install, upgrade, rollback, and permissions notes for the plugin and any stored or derived data it introduces.",
            "QA coverage for teacher, student, admin, and manager workflows touched by the plugin, including Bootstrap 5 UI states where relevant.",
        ),
        preferred_practices=(
            "Use Moodle forms, capability checks, string management, privacy APIs, and plugin upgrade paths consistently.",
            "Keep plugin data bounded and document any new tables, scheduled tasks, events, or privacy exports explicitly.",
            "Design UI additions to feel native to Moodle 5, including Bootstrap 5-based layout and predictable admin workflows.",
        ),
        plan_validation_checks=(
            "Confirm plugin type and Moodle 5 APIs involved.",
            "Reject Moodle core modification unless approved as a deviation.",
            "Require capability, role, context, and privacy coverage.",
            "Require install/upgrade path for database changes.",
            "Before any custom database table, require `Native Capability Reuse Review` with relevant Moodle core tables and APIs documented.",
            "If Moodle already stores or exposes the required information, require consuming the existing Moodle source of truth instead of duplicating data.",
        ),
        likely_project_shape=(
            "Moodle plugin directory for the selected plugin type.",
            "db/access.php, db/install.xml, db/upgrade.php, classes/, lang/, templates/, and tests as applicable.",
            "Role and context test coverage for protected behavior.",
        ),
    ),
    "moodle5-portal": MasStack(
        id="moodle5-portal",
        semgrep_rules=("mas-security-moodle.yml",),
        semgrep_packs=("p/php", "p/owasp-top-ten"),
        security_full_mode="block",
        display_name="Moodle 5 Portal",
        summary="Institution-facing Moodle 5 portal and cross-area operational workflows.",
        purpose=(
            "Institution-facing Moodle 5 portal work that spans multiple workflows, "
            "operational teams, reports, and user roles while still living inside "
            "Moodle's ecosystem and Bootstrap 5 UI constraints."
        ),
        when_to_use=(
            "The feature crosses portal navigation, reporting, enrollment, certification, institution-facing operations, or multiple Moodle touchpoints.",
            "Operational users need coordinated workflows, dashboards, filters, reports, exports, or support tooling that go beyond a small isolated plugin.",
            "The solution can remain aligned with Moodle 5 services, Bootstrap 5 UI conventions, shared permissions, and portal-wide governance.",
        ),
        when_not_to_use=(
            "Small self-contained functionality that should remain a bounded Moodle plugin instead of portal work.",
            "Greenfield product requests that would be better served by the Laravel + Inertia + React stack rather than portal customizations.",
            "Features that need to ignore shared portal permissions, reporting standards, or Moodle ecosystem constraints to be viable.",
        ),
        fixed_boundaries=(
            "Portal behavior must fit existing Moodle 5 capabilities, service boundaries, navigation patterns, and Bootstrap 5-based operational UI expectations.",
            "Reporting, pagination, exports, cohort or enrollment flows, and institutional data sensitivity are first-class design constraints.",
            "Moodle core must not be modified; portal changes must use approved extension points and shared portal conventions.",
            "Multi-role operational ownership requires traceability, supportability, and rollout safety alongside feature delivery.",
        ),
        security_profile=(
            "Moodle 5 portal work spans multiple operational workflows inside Moodle's "
            "permission, context, and institutional data model. Security failures can "
            "leak cross-institution data, expose grades or enrollments, or break "
            "auditability for bulk administrative actions."
        ),
        security_controls=(
            "Apply institution-aware capability checks on every cross-area page; never assume a global admin context.",
            "Use `format_string` / `format_text` with the proper context for output; never echo raw user input.",
            "Do not force `$CFG->debug` or `$CFG->debugdisplay` from plugin code; production runs with `debugdisplay` off.",
            "Call `require_login()` and `require_capability()` on every entrypoint and protect state changes with `moodleform` or `require_sesskey()`.",
            "Login throttling is mandatory: enable core lockout (`lockoutthreshold`, `lockoutwindow`, `lockoutduration`) through the site `config.php` or admin settings the plan documents, expose it with a Check API check that fails when `lockoutthreshold` is 0, and prove it with a Behat or Playwright lockout test.",
            "Paginate large listings, reports, and exports server-side with explicit per-context permission checks before each batch.",
            "Emit audit events for cohort or enrollment changes, role assignments, and bulk actions through Moodle's event API.",
            "Enforce cohort or tenant isolation: reports, exports, and notifications must scope to the active institution context.",
            "Protect report and export downloads through `pluginfile.php` with capability-aware callbacks.",
            "Coordinate LDAP, SAML, or SSO with central identity ownership; do not bypass Moodle auth plugins for shortcuts.",
            "For portal file intake (imports, attachments, archives, generated exports that re-ingest user files), validate real MIME types and enforce extension allow-lists server-side; reject `.php`, `.phtml`, `.phar`, nested archives with executables, and path-traversal names. Keep persisted user files in Moodle file storage with `pluginfile` delivery, not ad-hoc web directories.",
        ),
        sensitive_data_surfaces=(
            "Institution-scoped user, cohort, enrollment, grade, and course data.",
            "Portal dashboards, operational listings, reports, and exports.",
            "Bulk actions, role assignments, and cohort or enrollment mutations.",
            "AJAX endpoints, scheduled jobs, and file imports tied to portal workflows.",
        ),
        security_pitfalls=(
            "Querying institutional data without filtering by the active context (course, cohort, category).",
            "Building dashboards that mix institutions without explicit tenant scoping.",
            "Shipping bulk actions without confirmation, audit events, or partial-failure handling.",
            "Returning unbounded result sets in admin reports, enabling slow rendering or timeout-based abuse.",
            "Hardcoding institution-specific roles instead of capabilities and contexts.",
            "Bulk-importing or re-hosting user-supplied files without MIME and extension validation, allowing executable content into institutional workflows or web-served paths.",
        ),
        security_evidence=(
            "Plan lists operational roles touched and the capability and context combination each requires.",
            "Plan documents pagination, filtering, and export limits for every large listing or report.",
            "Plan registers audit events for sensitive operations (cohort, enrollment, role assignment, bulk).",
            "QA validates institution isolation: users in institution A must not see institution B data.",
            "Plan describes any portal upload or import path: MIME and extension policy, explicit rejection of `.php` and related types, and how files are stored and delivered without execution risk.",
        ),
        core_constraints=(
            "Portal behavior must fit existing Moodle 5 capabilities, service boundaries, navigation patterns, and Bootstrap 5-based operational UI expectations.",
            "Treat reporting, pagination, exports, cohort or enrollment flows, and institutional data sensitivity as first-class design constraints.",
            "Assume multi-role operational ownership: supportability, traceability, and rollout safety matter as much as the feature itself.",
            "Moodle implementations MUST reuse Moodle core APIs, database tables, capabilities, events, logging mechanisms, enrolment models, course and user APIs, access tracking, completion tracking, and reporting facilities before introducing custom tables or duplicated logic.",
            "Before any custom persistence or service, review official Moodle documentation and supported extension points for equivalent native capability.",
        ),
        typical_risks=(
            "Cross-area permission leakage, role confusion, or inconsistent workflow behavior between portal surfaces.",
            "Performance and operability failures in large listings, reports, exports, enrollments, or synchronization-heavy flows.",
            "Portal drift caused by ad hoc solutions that bypass shared portal conventions, observability needs, or institutional support requirements.",
        ),
        anti_patterns=(
            "Do not treat institution-wide portal changes as if they were isolated plugin tweaks.",
            "Do not bypass shared portal auth, navigation, reporting, or observability standards for local convenience.",
            "Do not ship operationally sensitive portal changes without controlled deployment and rollback planning.",
            "Do not create custom Moodle database tables for data Moodle core already stores or exposes—including users, courses, roles, enrolments, capabilities, logs, grades, access records, last access or activity records, or activity completion—unless documented architectural justification exists in the plan.",
            "Do not duplicate Moodle core data in portal or plugin tables when the existing Moodle source of truth can be queried through supported APIs.",
            "Custom Moodle plugin tables MUST be limited to plugin-owned domain data not already represented by Moodle core or an existing supported plugin API.",
        ),
        expected_artifacts=(
            "Portal page, renderer, template, integration, permission, and reporting changes mapped clearly to the affected operational flows.",
            "Documented pagination, filtering, export, audit, rollout, and rollback expectations for institution-facing screens and jobs.",
            "QA and production validation steps that cover real administrative users, support teams, and shared portal operations.",
        ),
        preferred_practices=(
            "Use Moodle-native capabilities and services while keeping portal workflows explicit, observable, and supportable.",
            "Design for backend pagination, predictable filters, reusable Bootstrap 5 admin patterns, and safe exports or batch actions.",
            "Document which roles, institutions, reports, and support teams are affected so delivery planning reflects operational reality.",
        ),
        plan_validation_checks=(
            "Confirm portal workflows map to Moodle capabilities and context levels.",
            "Require pagination and export limits for large institutional listings.",
            "Require audit events for cohort, enrollment, role, and bulk operations.",
            "Validate institution isolation in QA.",
            "Reject unbounded reports or dashboards without explicit scoping.",
            "Before any custom database table, require `Native Capability Reuse Review` with relevant Moodle core tables and APIs documented.",
            "If Moodle already stores or exposes the required information, require consuming the existing Moodle source of truth instead of duplicating data.",
            "Reject custom tables or duplicated logic for last access, activity, enrolment, grade, capability, or log data when Moodle core already provides the required information.",
        ),
        likely_project_shape=(
            "Moodle portal pages, renderers, Mustache templates, and local or report plugins as applicable.",
            "Capability definitions, event observers, and scheduled tasks for operational flows.",
            "Tests for institution isolation, role denial paths, and Bootstrap 5 UI states.",
        ),
    ),
    "laravel-inertia-react": MasStack(
        id="laravel-inertia-react",
        semgrep_rules=("mas-security-laravel.yml",),
        semgrep_packs=("p/php", "p/typescript", "p/react", "p/owasp-top-ten"),
        security_full_mode="block",
        display_name="Laravel + Inertia + React",
        summary="Modern Laravel/Inertia/React portal or admin product delivery.",
        purpose=(
            "The company's standard modern web application stack for business systems "
            "that use Laravel on the backend and Inertia with React on the frontend."
        ),
        when_to_use=(
            "The feature belongs in a modern Laravel application with server-owned routing, validation, authorization, and data access.",
            "The UI benefits from React components and Inertia pages while still fitting a server-driven application model instead of a disconnected SPA.",
            "The work can follow the company conventions around React + TypeScript starterkit usage, Tailwind, shadcn/ui, backend pagination, reusable form components, and traceable Laravel delivery practices.",
        ),
        when_not_to_use=(
            "Moodle plugin or portal requests that need to live inside Moodle's ecosystem and Bootstrap 5 reality.",
            "Legacy CakePHP 2.x enhancements where compatibility matters more than adopting the modern stack.",
            "Features that only make sense as a standalone public API platform or a custom client-only application outside the current Laravel + Inertia operating model.",
        ),
        fixed_boundaries=(
            "Laravel is the application boundary and Inertia is the server-driven frontend bridge.",
            "React components consume Inertia page contracts and must not own authorization decisions.",
            "Authorization, validation, session, SSO, reports, and exports are enforced server-side.",
        ),
        security_profile=(
            "Laravel/Inertia/React portals concentrate security at Laravel routes, "
            "middleware, validation, policies, sessions, and the server-provided "
            "Inertia prop boundary. The React UI must never be the source of "
            "authorization truth."
        ),
        security_controls=(
            "Deny by default: `bootstrap/app.php` appends `auth` to the whole `web` group (`$middleware->web(append: [..., 'auth'])`). Each public route (login, register, password reset, signed links, landing) opts out with `->withoutMiddleware('auth')` and a same-line `// public: <reason>` comment, plus `guest` where it applies; the plan lists every public route.",
            "Authorize every controller action with Policies and Gates (`$this->authorize(...)` or `can:` middleware); never rely on React or Inertia alone.",
            "For mutating actions (`store`, `update`, and any other write that accepts a request body), type-hint a dedicated `FormRequest` subclass with explicit rules and authorization; do not use `Illuminate\\Http\\Request` in those methods. Read-only endpoints may use `Request` only when no validated body is consumed.",
            "Reject unvalidated array hydration from any request object into models or commands.",
            "Enforce mass-assignment rules with explicit `$fillable` (or guarded models with deliberate fillable lists) on every Eloquent model that accepts user input.",
            "Hash credentials with bcrypt or argon2id via `Hash::make`; encrypt PII with `encrypted` or `encrypted:array` casts and rotate `APP_KEY` per policy.",
            "Apply `RateLimiter` or `throttle:` middleware to authentication, password reset, and sensitive write endpoints; log throttling events.",
            "Keep CSRF middleware enabled on all state-changing routes; forward the XSRF cookie or token for Inertia as documented.",
            "Configure the session cookie with `secure` (from `SESSION_SECURE_COOKIE`, default true), `http_only` true, and `same_site` lax; regenerate the session on login and invalidate it on logout, which is a POST route.",
            "Emit security headers (CSP with nonce or hashes, HSTS, X-Content-Type-Options, Referrer-Policy, Permissions-Policy) via middleware or reverse proxy; align Vite and Inertia HTML with the CSP nonce when used.",
            "Run `composer audit` and `npm audit --omit=dev` in CI; resolve high-severity advisories before release.",
            "Strip sensitive values from Inertia shared data in `HandleInertiaRequests`; expose only minimal session or user fields.",
            "For uploads, validate in Form Requests using `file`, `mimes`, `mimetypes`, and size limits; verify the real MIME type from the stored file (for example `File::mimeType()` or `finfo`) against an allow-list. Reject `.php`, `.phtml`, `.phar`, `.htaccess`, path traversal in original names, and double extensions. Store outside `public/` or serve only through authenticated download routes; never execute uploaded binaries.",
            "Disable debug surfaces in production (`APP_DEBUG=false`); protect Telescope, Horizon, and Pulse behind authorization.",
        ),
        sensitive_data_surfaces=(
            "Inertia props carrying user, role, report, export, or administrative data.",
            "Laravel sessions, SSO callbacks, CSRF-protected actions, uploads, and downloads.",
            "Report filters, generated exports, and back-office administrative actions.",
        ),
        security_pitfalls=(
            "Authorizing only in React or Inertia without a backend Policy or Gate.",
            "Using `Request $request` (or untyped request) in `store`, `update`, or other write actions instead of a dedicated `FormRequest`, which bypasses centralized validation and `authorize()` on the request class.",
            "Using `Model::create($request->all())` or `Model::fill($request->all())` without Form Request validation and `$fillable` enforcement.",
            "Rendering user HTML with `dangerouslySetInnerHTML` without server-side sanitization.",
            "Storing API tokens, signed URLs, or PII in Inertia shared props or client state that leaks in the page payload.",
            "Disabling CSRF middleware instead of wiring the token correctly.",
            "Adding a route outside the global `auth` default, or opening one with `withoutMiddleware('auth')` without a written reason.",
            "Returning raw Eloquent models in Inertia responses, exposing hidden attributes or internal flags.",
            "Running `php artisan tinker`, `migrate:fresh`, or ad hoc `DB::statement` in production without an audit trail.",
            "Trusting the browser filename or `Content-Type` alone, storing uploads under `public/` with predictable URLs, or skipping MIME checks so `.php` or disguised executables can be uploaded or executed.",
        ),
        security_evidence=(
            "Plan lists Policies, Gates, and Form Requests added or reused, with the routes they cover.",
            "Plan or PR lists each `store` / `update` (and other write) action and names the concrete `FormRequest` class used; no generic `Request` type-hint on those methods.",
            "Plan states which Eloquent models change and the fillable or guarded posture for each.",
            "Migrations and seeders document PII handling (encrypted casts, hashing, factory redaction).",
            "Pull requests include `composer audit` and `npm audit` results with remediation for high-severity issues.",
            "QA notes cover authentication boundaries, rate limiting, CSRF on Inertia forms, and CSP or headers in the target environment.",
            "Plan documents each upload endpoint: validation rules, MIME verification, extension deny-list, storage disk and path, and how downloads are authorized.",
        ),
        core_constraints=(
            "Laravel remains the source of truth for routing, validation, authorization, persistence, jobs, notifications, and business rules.",
            "Use the React + TypeScript starterkit direction, Tailwind styling, and shadcn/ui-based reusable components rather than ad hoc UI patterns.",
            "Follow company defaults such as REST-style routes and controllers, `spatie/laravel-permission` for roles or permissions, Socialite where external auth or SSO is in scope, backend-driven pagination, and disciplined migrations or seeders.",
        ),
        typical_risks=(
            "Boundary drift between controllers, requests, policies, Inertia responses, and React pages leading to duplicated or contradictory logic.",
            "Authorization, validation, pagination, or form-state problems caused by pushing too much behavior into the client layer.",
            "Inconsistent UI, brittle deployments, or broken environments when migrations, seeders, assets, permissions, or auth integrations are handled informally.",
        ),
        anti_patterns=(
            "Do not create parallel client-side data flows that bypass Laravel, Inertia, or the established permission model without an approved exception.",
            "Do not duplicate authorization or validation rules across backend and frontend when Laravel should own the canonical behavior.",
            "Do not skip migrations, seeders, permission setup, reusable form components, or backend pagination where the feature clearly needs them.",
        ),
        expected_artifacts=(
            "Laravel routes, controllers, form requests, policies, actions or services, models, migrations, seeders, and tests as required by the feature.",
            "Inertia pages, React + TypeScript components, Tailwind or shadcn/ui composition, and reusable form or table components where the UI changes.",
            "Explicit handling of permissions, Socialite integrations when relevant, backend pagination, QA, deployment, and rollback-sensitive migrations or config changes.",
        ),
        preferred_practices=(
            "Keep business rules, permissions, and validation centered in Laravel while using Inertia page props intentionally.",
            "Prefer reusable Tailwind or shadcn/ui components, typed React props, backend pagination, and shared form patterns over feature-by-feature improvisation.",
            "Treat migrations, seeders, permission changes, QA, and controlled deployment as part of the feature's standard artifact set rather than optional cleanup.",
        ),
        plan_validation_checks=(
            "Confirm Laravel, Inertia, and React are the selected stack boundaries.",
            "Require route/controller/request/policy/page artifact coverage.",
            "Check server-side authorization and validation coverage.",
            "Require Inertia prop review for sensitive data.",
            "Require bounded report/export behavior and tests.",
        ),
        likely_project_shape=(
            "Laravel routes, controllers, form requests, policies, models, migrations, jobs, and tests.",
            "Inertia page components and React UI modules aligned to server props.",
            "Feature, policy, request validation, and critical React state tests.",
        ),
    ),
    "nestjs-react": MasStack(
        id="nestjs-react",
        semgrep_rules=("mas-security-nest.yml",),
        semgrep_packs=("p/typescript", "p/react", "p/owasp-top-ten"),
        security_full_mode="block",
        display_name="NestJS + React (API + SPA)",
        summary="Monorepo with NestJS API backend (Prisma, PostgreSQL) and React SPA frontend communicating over HTTP.",
        purpose=(
            "Full-stack TypeScript applications structured as a monorepo with separated "
            "backend and frontend: `apps/api` (NestJS + Prisma + PostgreSQL REST API with "
            "OpenAPI) and `apps/web` (React + Vite SPA). Unlike Laravel + Inertia + React "
            "which is a single server-rendered application, this stack produces a decoupled "
            "API consumed by an independent SPA over HTTP with typed clients generated from "
            "OpenAPI."
        ),
        when_to_use=(
            "The project requires a decoupled API that can serve multiple clients (web, mobile, third-party integrations) independently.",
            "The backend needs PostgreSQL persistence with Prisma ORM, explicit migrations, and clean separation from presentation concerns.",
            "The frontend is a React TypeScript SPA built with Vite that consumes the API with typed clients generated from OpenAPI.",
            "The architecture benefits from independent deployment, scaling, and team ownership of API vs. frontend.",
        ),
        when_not_to_use=(
            "Moodle plugin or portal requests that need to live inside Moodle's ecosystem and Bootstrap 5 reality.",
            "Legacy CakePHP 2.x enhancements where compatibility matters more than adopting the modern stack.",
            "Laravel + Inertia + React projects where server-driven rendering with Inertia is the established pattern and a separate API is not needed.",
            "Simple admin panels or internal tools where a monolithic server-rendered approach (Laravel + Inertia) is more appropriate than a decoupled SPA.",
        ),
        fixed_boundaries=(
            "Monorepo structure: `apps/api` for NestJS backend, `apps/web` for React frontend.",
            "NestJS with Express adapter is the API boundary; Prisma ORM is the exclusive data access layer.",
            "PostgreSQL is the database; schema changes require `prisma migrate` with reviewed migration files.",
            "REST is the API style with mandatory OpenAPI documentation via `@nestjs/swagger`.",
            "React + Vite + TypeScript is the frontend boundary; API access uses typed clients generated from OpenAPI.",
            "Authentication uses HttpOnly cookies with CSRF protection; no JWT storage in localStorage.",
            "CORS is configured with explicit origin allowlist matching the frontend deployment URL.",
        ),
        security_profile=(
            "This stack separates API and SPA concerns, requiring security at both boundaries. "
            "The NestJS API enforces authentication via HttpOnly cookies and CSRF tokens, "
            "authorization via guards, and input validation via pipes. The React SPA must "
            "treat all authorization as advisory and include CSRF tokens in mutating requests. "
            "Prisma prevents SQL injection when used correctly, but raw queries and exposed "
            "model fields remain risks."
        ),
        security_controls=(
            "## API Security (`apps/api`)",
            "Apply a global `JwtAuthGuard` that denies by default; mark public routes explicitly with `@Public()` decorator.",
            "Guard order: global `JwtAuthGuard` (with `@Public()` opt-out) → `PermissionsGuard` (CASL `@Can()`). Authentication never grants permissions; roles/permissions always come from Role/Permission tables.",
            "CSRF: signed double-submit pattern with `csrf-csrf` (REQUIRED stack component, not dead code under XIII; a hand-rolled CSRF guard does not replace it); validate `Origin` and `Sec-Fetch-Site` headers on every cookie mutation, `@Public()` login included (login CSRF), before the public shortcut; use the `__Host-` cookie prefix for session cookies in production.",
            "MFA for admin roles (`auditoria`, `usuarios:*`, permission management) is OPTIONAL: when a project enables it, use TOTP (`otplib` or similar) and test it; when it does not, the plan records MFA as not enabled.",
            "Throttler: `@nestjs/throttler` with shared storage (Postgres or optional Redis) across replicas; per-account lockout, not only IP-based: a failed-login counter per account (also for unknown emails, same 401) updated in the same transaction as the rate-limit upsert, a cooldown after `LOGIN_LOCKOUT_THRESHOLD` failures, reset on success, plus a per-IP credentials limit (`LOGIN_IP_THROTTLE_LIMIT`) on `/auth/login`.",
            "Client IP for audit and rate limits is `request.ip`. Set `trust proxy` only when `TRUST_PROXY` is `loopback` or a hop count; validate it and reject `true`. Do not read `X-Forwarded-For` directly. CSP is served by whoever serves `index.html` (CloudFront/nginx).",
            "Session timeouts: inactivity timeout via refresh token window; absolute timeout via refresh token family expiration.",
            "## Authentication (`AuthModule`)",
            "Use official `@nestjs/passport` + `@nestjs/jwt` in a dedicated `AuthModule` (`apps/api/src/modules/auth/`), separate from `AuthzModule`. `@nestjs/passport` (with `JwtStrategy`) is a REQUIRED stack component: it is not dead code under XIII, and `JwtAuthGuard` extends `AuthGuard('jwt')`.",
            "### Local Login",
            "Email + password authentication; hash passwords with Argon2id (`argon2` package); apply `@nestjs/throttler` on `/auth/login` and `/auth/reset-password`.",
            "### JWT Token Strategy",
            "Short-lived access token (~15 min) and rotating refresh token (~7-30 days, configurable), both in HttpOnly + SameSite=Lax cookies. Cookies are `Secure` with the `__Host-` prefix in production, the refresh cookie included (`__Host-refresh_token`, `path=/`, no `Domain`, read only by the refresh handler); only local HTTP development may turn `Secure` and the prefixes off (`COOKIE_SECURE=false`).",
            "Refresh tokens stored hashed in DB with family/generation tracking; reuse detection revokes the entire token family (prevents replay attacks).",
            "Logout invalidates refresh token family; admin can revoke all sessions for a user. Secrets and TTLs via Zod-validated env vars.",
            "NEVER store tokens in localStorage or sessionStorage; tokens are not accessible to JavaScript.",
            "### MCP and Machine Clients",
            "MCP and machine clients authenticate with `Authorization: Bearer <token>` validated by the same `JwtStrategy`/`JwtAuthGuard`.",
            "Alternative: scoped API tokens stored hashed in DB with expiration and permission restrictions. Same CASL rules apply to machine clients.",
            "### Third-Party IdPs (OPTIONAL, Disabled by Default)",
            "Google and Microsoft Entra ID via OpenID Connect (authorization code + PKCE, state and nonce validated, issuer/audience checked).",
            "Use a generic OIDC Passport strategy (`openid-client` passport strategy) so both providers share one implementation.",
            "Do NOT use the archived `passport-azure-ad`; it is unmaintained and incompatible with modern Azure AD features.",
            "Microsoft: configurable tenant (single tenant id or `organizations`); NEVER accept `common` without an explicit allowed-tenant whitelist check.",
            "Enable providers via env flags (e.g., `OIDC_GOOGLE_ENABLED=true`); all providers disabled by default.",
            "After IdP callback, the API issues OUR own access/refresh cookies—IdP tokens are not used as app sessions and are not sent to the browser.",
            "### Identity Linking",
            "`UserIdentity` table: `provider`, `providerSubject` (unique per provider), `userId`, `email`, `linkedAt`.",
            "Link by `provider + providerSubject`, NEVER by email alone (email reuse across providers is a security risk).",
            "Only link to an existing account when IdP returns `email_verified: true` AND user explicitly confirms (or admin policy allows auto-link).",
            "JIT (Just-In-Time) provisioning is OFF by default; optional allowed email domains list for auto-provisioning.",
            "New IdP users get NO permissions until a role is assigned (or a configured default role is applied).",
            "### Authentication Audit Events",
            "Audit: login success/failure (without credentials), refresh token reuse (security event), logout, identity link/unlink, IdP login.",
            "Login error messages MUST be generic and translatable (i18n, es-CL); never reveal whether email exists or password was wrong.",
            "### Authentication Tests (Definition of Done)",
            "Unit tests: token rotation logic, refresh token reuse detection, OIDC callback validation with mocked IdP responses.",
            "Playwright E2E: local login/logout flow. IdP flows tested with a mock OIDC provider (e.g., `oidc-provider` in test), NOT real Google/Microsoft.",
            "## Authorization (Custom AuthzModule + CASL)",
            "Implement `AuthzModule` with custom `@Can('category:action')` decorator and `PermissionsGuard` wired directly to `@casl/ability` and `@casl/prisma`.",
            "CASL is a REQUIRED stack component: `PermissionsGuard` decides every `@Can()` with the CASL ability (`createAppAbility`), never with an ad-hoc check such as `scopes.includes(...)`. It is not dead code under mas-core XIII, even before a feature adds per-resource rules.",
            "Do NOT use `@nestjs/authorization`—its class/method-based policies are incompatible with `category:action` string permissions.",
            "Apply the same `@Can()` decorator and `PermissionsGuard` to `@nestjs/mcp` tools; deny-by-default.",
            "## Permission Organization: Categories and Actions",
            "Permissions are organized by CATEGORY (one per domain module, e.g., 'Usuarios', 'Pedidos', 'Artículos').",
            "Each category contains individually restrictable ACTIONS: `category:action` format (e.g., `usuarios:listar`, `usuarios:ver`, `usuarios:crear`, `usuarios:editar`, `usuarios:eliminar`, `usuarios:exportar`, plus custom actions).",
            "Standard actions per category: `listar`, `ver`, `crear`, `editar`, `eliminar`, `exportar`; add custom actions as needed (e.g., `pedidos:aprobar`, `usuarios:desactivar`).",
            "Code checks permissions via `@Can('category:action')`; NEVER check role names.",
            "## Permission Manifests",
            "Each domain module declares its permission manifest in `src/modules/<domain>/<domain>.permissions.ts` with: category name, actions (code + description), optional field list for field-level permissions.",
            "When a new module or feature is created, the permission manifest MUST be created or updated.",
            "Reserved lifecycle actions (`restaurar`, `eliminar_permanente`) may be marked `reserved: true` in the manifest to avoid CI 'unused actions' failures while admin endpoints are not yet exposed.",
            "Run `pnpm permissions:sync` (idempotent Prisma script) on deploy/seed to upsert categories and actions into the database without modifying existing role assignments; removed permissions are flagged (not deleted) for review.",
            "CI test MUST fail if: (1) any REST endpoint or MCP tool references a permission not declared in a manifest, or (2) any manifest action (except `reserved: true`) is not used by any endpoint or MCP tool.",
            "Admin UI groups permissions by category for role assignment; actions are individually togglable.",
            "## Record and Field Level Permissions",
            "Record-level conditions (e.g., same tenant, status=draft, owner) are defined in permission rules and enforced via `@casl/prisma` `accessibleBy(ability, action).ofType('Model')` + `createCaslExtension()` on Prisma Client.",
            "Field-level permissions control which fields can be read or updated; apply to response serialization and update DTO filtering.",
            "## Permission Storage",
            "Store permissions in PostgreSQL via Prisma: `Role`, `PermissionCategory`, `Permission` (category ref, action code, description, optional `conditions` JSON, `fields` JSON), `RolePermission`, `UserRole`, `UserPermission`.",
            "Permissions are assignable to roles or directly to users; all permission changes MUST be audited.",
            "Each domain module declares its own permissions; `AuthzModule` aggregates abilities from all manifests using `@casl/ability` to build per-user abilities.",
            "Frontend uses `@casl/react` with rules served from `/me` endpoint for UI visibility only; the API ALWAYS enforces authorization.",
            "## Unified Validation: Both Sides, Single Source",
            "Shared Zod schemas in `packages/contracts` are the SINGLE SOURCE OF TRUTH for all validation; do NOT duplicate hand-written rules.",
            "EVERYTHING must be validated on BOTH frontend (UX) and backend (authoritative); frontend validation alone is never sufficient.",
            "## Backend Validation (Authoritative)",
            "Use Zod v4.2+ with `nestjs-zod`; register the validation pipe as `{ provide: APP_PIPE, useClass: createZodValidationPipe({ strictSchemaDeclaration: true }) }` (factory returns a class, not an instance—use `useClass`, not `useValue`).",
            "IMPORTANT: `strictSchemaDeclaration: true` throws `ZodSchemaDeclarationException` for ANY parameter without a Zod schema, including custom decorators like `@CurrentUser()`. Solution: create an `AppZodValidationPipe` wrapper that applies strict validation only to `@Body()`, `@Query()`, and `@Param()` decorators, or use `createZodValidationPipe({ strictSchemaDeclaration: false })` and rely on explicit DTO typing.",
            "Headers validated via custom decorator + `ZodValidationPipe`; uploads via `ParseFilePipeBuilder` + magic-bytes MIME check.",
            "Use Zod 4 top-level formats: `z.uuid()`, `z.email()`, `z.url()`, `z.iso.datetime()`.",
            "Dates in contracts: request fields use `z.iso.datetime()`; response dates use a shared codec `z.codec(z.iso.datetime(), z.date(), { decode: (s) => new Date(s), encode: (d) => d.toISOString() })` with `createZodDto(Schema, { codec: true })` so `Date` from Prisma is encoded to ISO strings; never a bare `z.date()` (not representable in JSON Schema/OpenAPI).",
            "Pagination schema: `z.coerce.number().int().min(1).max(100).default(20)` for `limit`; `page` min 1.",
            "Request schemas use `z.strictObject()` (reject unknown keys); response schemas use `z.object()` (strip unknown fields, forward compatible).",
            "Register `ZodSerializerInterceptor` globally; declare responses with `@ZodResponse({ status, type: Dto })` (serializes + documents OpenAPI + sets HTTP code); post-process Swagger with `cleanupOpenApiDoc()`.",
            "Do NOT apply `@ZodResponse()`/`@ZodSerializerDto()` on binary download/stream endpoints (`StreamableFile`); `ZodSerializerInterceptor` passes undecorated handlers through untouched.",
            "All request schemas strict (reject unknown keys) to prevent payload pollution.",
            "Validate MCP tool inputs with Zod schemas before processing; untrusted input even from agents.",
            "Validate and sanitize file uploads: filename, MIME type, size—Zod schema for file metadata.",
            "Define response schemas in Zod to control which fields are returned; validate outputs match expected shape.",
            "Business-rule validations (uniqueness, state transitions, balance checks) live in services with DB access.",
            "Return business-rule errors as RFC 9457 Problem Details with `errors` array containing field-level error codes and messages.",
            "## Frontend Validation (UX)",
            "Forms: React Hook Form with `zodResolver` using schemas from `packages/contracts`; same schemas as backend DTOs.",
            "Route search params: TanStack Router `validateSearch` with Zod schema; type-safe and validated on navigation.",
            "API responses: validate critical responses with Zod `.safeParse()` in development to catch contract drift.",
            "Map RFC 9457 `errors` array to form field errors using `setError()` for server-side validation feedback.",
            "Frontend validation improves UX (instant feedback) but NEVER trust it for security; backend always re-validates.",
            "## Data Access Security",
            "Access configuration only through `ConfigService.getOrThrow()`; keep secrets in environment variables with `.env.example` as documentation; never commit `.env` files.",
            "Use Prisma Client for all database access; never use `$queryRawUnsafe()` with string interpolation. Use `$queryRaw` tagged templates only when raw SQL is unavoidable.",
            "Use `select` or `omit` in Prisma queries to avoid returning sensitive fields (passwords, tokens, internal flags); align Prisma select with response Zod schemas.",
            "Apply `prisma migrate deploy` for shared environments; never use `prisma db push` outside local development. Migrations must be reversible or document rollback.",
            "Configure `PrismaService` with `OnModuleInit` (`$connect`) and `OnModuleDestroy` (`$disconnect`); call `app.enableShutdownHooks()` in `main.ts` for graceful shutdown.",
            "Hash passwords with Argon2id via `argon2` package; never store plaintext credentials.",
            "## Soft Delete Security",
            "Soft delete is mandatory: models include `deletedAt DateTime?` and `deletedBy String?` (populated from `ClsService` when actor is known).",
            "Prisma Client extension intercepts `delete()` → `update({ deletedAt, deletedBy })` and `deleteMany()` → `updateMany({ deletedAt, deletedBy })`.",
            "Reads filter `deletedAt: null` by default; include-deleted only via explicit opt-in (separate method or CLS flag, never a Prisma arg).",
            "AND composition only for `findMany`, `findFirst*`, `count`, `aggregate`, `groupBy`, `updateMany`: wrap as `AND: [args.where ?? {}, { deletedAt: null }]` to preserve CASL OR trees.",
            "Unique ops (`findUnique`, `findUniqueOrThrow`, `update`, `delete`) use `{ ...where, deletedAt: null }` directly.",
            "Filter `deletedAt` in relation `include` (helper or lint); forbid nested `delete` in `update` (use explicit service call).",
            "Extension order: `$extends(createCaslExtension()).$extends(softDeleteExtension)` so soft-delete wraps CASL-filtered queries.",
            "**Model filtering**: The soft-delete extension MUST check if the model supports soft delete before applying filters. Not all models have `deletedAt`/`deletedBy` (e.g., User, Role, Permission are often not soft-deleted). Use a whitelist: `const SOFT_DELETE_MODELS = new Set(['Cliente', 'Producto']); if (!SOFT_DELETE_MODELS.has(model)) return query(args);`",
            "Inside interactive `$transaction`, soft-delete with explicit `tx.<model>.update({ deletedAt, deletedBy })` and write the audit row with the same `tx`; the extension redirect is a safety net outside transactions.",
            "`PrismaService` must export the `ExtendedPrismaClient` type so services and tests get correct typing.",
            "Unique constraints use partial indexes (`WHERE deletedAt IS NULL`) via migrations to allow re-use of soft-deleted values.",
            "Restore (`<category>:restaurar`) and hard delete (`<category>:eliminar_permanente`) are separate permissions—not granted by default.",
            "Hard delete requires justification (legal data erasure, retention policies) and full audit logging.",
            "Cascades handled consistently: soft-deleting a parent soft-deletes or detaches children per business rules.",
            "## Cross-Cutting Context (nestjs-cls)",
            "Use `nestjs-cls` (AsyncLocalStorage) to propagate request context transport-agnostically—required because `@nestjs/mcp` forbids `Scope.REQUEST` providers.",
            "Populate the CLS store via both an HTTP interceptor and an MCP interceptor with: userId, clientId, origin (REST/MCP/job), IP, requestId.",
            "`AuditModule` and the Prisma soft-delete extension (`deletedBy`) read from `ClsService` to capture actor context without injecting request-scoped providers.",
            "## Comprehensive Auditing (Constitution-Level Principle)",
            "EVERY relevant action MUST be audited—this is a foundational stack principle, not optional.",
            "Audit record fields: who (userId, clientId), what (action, permission), when (timestamp), which (entity, recordId), before/after values (sensitive fields masked), origin (REST/MCP/job), context (IP, userAgent, requestId).",
            "Audited actions: create, update, soft delete, restore, hard delete, permission/role changes, login/logout/failed auth, exports, MCP tool calls.",
            "### Audit Snapshot Types (NO `any`)",
            "Store before/after snapshots in Prisma `Json` fields using `Prisma.InputJsonValue`, NEVER `any`:",
            "```typescript",
            "import { Prisma } from '../generated/prisma/index.js';",
            "",
            "interface AuditPayload {",
            "  before: Prisma.InputJsonValue | null;",
            "  after: Prisma.InputJsonValue | null;",
            "}",
            "",
            "// In service:",
            "const snapshot: Prisma.InputJsonValue = {",
            "  id: entity.id,",
            "  nombre: entity.nombre,",
            "  // ... only non-sensitive fields",
            "};",
            "await this.auditService.log({ entity: 'Cliente', action: 'update', before: oldSnapshot, after: snapshot });",
            "```",
            "For reading audit records, use `Prisma.JsonObject` with validation or type guards.",
            "Implementation: `AuditModule` reads actor context from `ClsService`; automatic capture via NestJS interceptor and/or Prisma Client extension.",
            "Storage: append-only `AuditLog` table enforced at DB level (role with only INSERT/SELECT on AuditLog or trigger denying UPDATE/DELETE).",
            "Audit write MUST be in same `$transaction` as the business operation or use an outbox pattern for eventual consistency.",
            "Frontend: user-visible paginated audit view with filters (entity, action, user, date range); permission category `auditoria` with `ver` and `exportar` actions.",
            "Retention: monthly partitions dropped by a separate DB role with truncate permission; configurable policy (audit 1 year, logs 90 days).",
            "Sensitive data: NEVER log passwords, tokens, secrets, or PII unmasked; use field-level masking rules.",
            "Each domain module must declare which actions are audited; plan checks verify new features include audit trail.",
            "## Performance Principles (Constitution-Level)",
            "Performance is a first-class requirement; these principles are foundational, not optional optimizations.",
            "### No N+1 or Repeated Queries",
            "Load relations in one query with Prisma `include`/`select`; batch multiple lookups with `findMany` + `where: { id: { in: ids } }`.",
            "NEVER query inside loops; always fetch related data upfront or use batching patterns.",
            "### Fetch Only What's Needed",
            "Use explicit `select` in every Prisma query; never load full entities when only a subset of fields is needed.",
            "Pagination is mandatory for all list endpoints—no unbounded queries.",
            "### Indexes",
            "Every column used in `WHERE`, `ORDER BY`, or relations MUST have an index in the migration.",
            "Review heavy queries with `EXPLAIN ANALYZE`; add composite indexes where needed.",
            "Use partial indexes for soft-deleted records (e.g., `WHERE deletedAt IS NULL`) in unique constraints.",
            "### Async Heavy Work",
            "Exports, emails, notifications, and long-running processes MUST NOT block the HTTP request.",
            "Default to `@nestjs/event-emitter` for fire-and-forget async; `@nestjs/schedule` for cron jobs.",
            "BullMQ + Redis is OPTIONAL—recommended only when the project requires retries, durability, or high volume; do not mandate it by default.",
            "### Short Transactions",
            "No external calls (HTTP, email, file uploads) inside database transactions.",
            "Use `createMany`/`updateMany`/`deleteMany` for bulk operations instead of loops with individual operations.",
            "Keep transactions short; lock contention degrades throughput.",
            "### Measurable Performance Budget",
            "Target p95 < 300 ms for common endpoints; slow query threshold > 100 ms or full table scan on large tables.",
            "Enable Prisma slow query logging (`log: ['query', 'warn', 'error']` with duration threshold > 100 ms).",
            "## Environment Validation (Fail Fast)",
            "Validate ALL environment variables at startup using Zod schema via `@nestjs/config`; fail immediately if required vars are missing or malformed.",
            "Document every environment variable in `.env.example` with descriptions; never commit `.env` files.",
            "Separate config by concern: `database.config.ts`, `auth.config.ts`, `app.config.ts`—each with its own Zod schema.",
            "## Health Checks",
            "Implement health endpoints via `@nestjs/terminus`: `/health/live` (liveness: process alive) and `/health/ready` (readiness: DB and critical deps connected).",
            "Use `setGlobalPrefix('api', { exclude: [{ path: 'health/(live|ready)', method: RequestMethod.GET }] })` so health endpoints remain at root path.",
            "Health controllers use `VERSION_NEUTRAL` to stay outside API versioning; MCP module declares explicit path with `VERSION_NEUTRAL`.",
            "Kubernetes/Docker use these endpoints; readiness failures prevent traffic routing during startup or dependency issues.",
            "### Final Routes Example",
            "With global prefix `api`, versioning `v1`, and proper exclusions:",
            "  - `/health/live` — Liveness probe (VERSION_NEUTRAL, no prefix)",
            "  - `/health/ready` — Readiness probe (VERSION_NEUTRAL, no prefix)",
            "  - `/docs` — Swagger UI (VERSION_NEUTRAL, auth-protected in prod)",
            "  - `/api/v1/clientes` — REST API endpoint",
            "  - `/api/v1/auth/login` — Authentication",
            "  - `/api/v1/mcp` — MCP Streamable HTTP (VERSION_NEUTRAL path `/mcp` under global prefix, or explicit `/api/v1/mcp`)",
            "## Structured Logging with Correlation",
            "Use `nestjs-pino` for structured JSON logging; include `correlationId`/`requestId` in every log entry.",
            "Propagate `correlationId` from HTTP requests to async jobs and audit records for full request tracing.",
            "Redact sensitive fields before logging: `password`, `token`, `secret`, `authorization`, `cookie`, `creditCard`, `cvv`, `rut` (Chilean ID), `email` in auth contexts.",
            "Configure log levels per environment: `debug` in development, `info` in production.",
            "## Chilean Personal Data Protection (Ley 19.628 / Ley 21.719)",
            "Maintain a data inventory documenting what personal data is collected, why, and how long it is retained.",
            "Record legal basis for processing: consent, contract, legal obligation, or legitimate interest.",
            "Implement data subject rights: access (view own data), rectification (correct data), and erasure/portability.",
            "Erasure requests: anonymize data OR invoke hard delete via `<category>:eliminar_permanente` (restricted, audited, requires `reason` field).",
            "Default retention: personal data 2 years unless legal requirement; audit logs 1 year; application logs 90 days—configurable per project.",
            "Breach notification: document procedure to notify authority (within 72h) and affected users if high risk.",
            "Data minimization: collect only necessary data; avoid storing sensitive data (health, biometrics) unless explicitly required.",
            "### Chilean RUT and Phone Validation (packages/contracts)",
            "RUT (Rol Único Tributario): Chilean tax/ID number in format `12.345.678-9` (with dots and hyphen) or `12345678-9` (no dots).",
            "  - `z.string().max(12)` is too restrictive for formatted RUT with dots (e.g., `12.345.678-K` is 12 chars); use `max(14)` for safe margin or strip dots before validation.",
            "  - Create a `rutSchema` with `z.preprocess()` to normalize: strip dots, uppercase verifier digit, validate checksum.",
            "  - Store normalized (no dots, uppercase K), display formatted on read.",
            "Phone (`telefono`): Chilean format `+56 9 XXXX XXXX` (mobile) or `+56 2 XXXX XXXX` (landline).",
            "  - Empty string `telefono: ''` breaks React Hook Form controlled inputs; use `z.string().optional()` with `undefined` for empty, not empty string.",
            "  - Use `z.preprocess()` to normalize: strip spaces, ensure `+56` prefix.",
            "  - RHF: use `setValueAs` in field registration to handle normalization on blur/submit.",
            "Example normalization:",
            "```typescript",
            "const rutSchema = z.preprocess(",
            "  (val) => typeof val === 'string' ? val.replace(/\\./g, '').toUpperCase() : val,",
            "  z.string().regex(/^\\d{7,8}-[\\dK]$/, 'RUT inválido')",
            ");",
            "```",
            "## Rate Limiting and Headers",
            "Apply `@nestjs/throttler` with appropriate limits on login, password reset, and sensitive write endpoints.",
            "Enable Helmet middleware for security headers; configure CORS with explicit `origin` allowlist matching frontend URLs—never use `origin: '*'` or `credentials: true` with wildcard.",
            "Validate uploads server-side: check real MIME type against allowlist, enforce size limits, reject executable extensions, store outside public directory, serve through authenticated endpoints.",
            "Use the global exception filter (`apps/api/src/modules/errors/all-exceptions.filter.ts`): every error leaves as `{ code, message, requestId }`, the full error is logged with that requestId, and stack traces, Prisma errors, or internal paths never reach the client.",
            "Enable `helmet()` in `apps/api/src/main.ts` for security headers.",
            "### pnpm audit Gate",
            "Run `pnpm audit` in CI as a separate job (not in `pnpm verify`—audit requires network and can fail without code changes).",
            "Block on high and critical vulnerabilities in production dependencies; resolve before deployment.",
            "Dev-only vulnerabilities (e.g., Vitest UI, testing tools): document in `SECURITY.md` or `.audit-exceptions.json` with justification, reassess quarterly.",
            "Example exception format: `{ \"package\": \"@vitest/ui\", \"severity\": \"moderate\", \"reason\": \"Dev-only, not in production bundle\", \"reviewed\": \"2026-11-12\" }`.",
            "Run `pnpm audit --prod` to audit only production dependencies when dev exceptions are documented.",
            "## REST API Documentation (Mandatory)",
            "Use `@nestjs/swagger` with `nestjs-zod` integration to generate OpenAPI from Zod schemas automatically.",
            "Every endpoint MUST have `@ApiTags`, `@ApiOperation`, and documented responses (success + applicable 400/401/403/404/422).",
            "Declare authentication on endpoints with `@ApiCookieAuth()` or `@ApiBearerAuth()` as applicable.",
            "Expose Swagger UI at `/docs` only outside production or behind authentication; never expose unauthenticated in production.",
            "## Deterministic OpenAPI Generation",
            "File name: `openapi-v1.json` (one spec per API version); versioned in repo.",
            "Scripts MUST be deterministic and DB-free: `pnpm --filter api openapi:generate` and `pnpm --filter web api-client:generate`.",
            "`openapi-diff` in CI blocks breaking changes vs. base branch (main) but does NOT block new endpoints in the same PR.",
            "Use URI versioning (`/api/v1/...`) for API evolution; document versioning strategy.",
            "Return errors in RFC 9457 Problem Details format; document the standard error schema in OpenAPI.",
            "## Server-Side Pagination (Mandatory)",
            "ALL list/collection endpoints MUST be paginated server-side; no unbounded lists.",
            "Define a standard pagination Zod schema in `packages/contracts`; document in OpenAPI for all list endpoints.",
            "Enforce default page size (e.g., 20) and max page size (e.g., 100); reject requests exceeding max.",
            "Use cursor-based pagination for large/infinite datasets (better performance, no offset drift); offset/page allowed for admin tables.",
            "Require stable sorting (include unique field like `id` in ORDER BY) to prevent duplicate/missing items across pages.",
            "Whitelist allowed filter fields and sort columns; reject arbitrary filter/sort parameters.",
            "Combine Prisma `take`/`skip` (or `cursor`) with CASL `accessibleBy()` filtering for paginated queries.",
            "MCP list tools MUST also be paginated with the same schema; return pagination metadata in tool output.",
            "## MCP Security (`@nestjs/mcp`)",
            "### Package Version",
            "`@nestjs/mcp` is currently 0.0.x (pre-1.0); minimum tested version is `0.0.4`. Pin exact version; watch changelog for breaking changes.",
            "Use the OFFICIAL `@nestjs/mcp` package with `@modelcontextprotocol/server` `^2.4.0` and Zod v4.2+; do NOT use `@rekog/mcp-nest` or deprecated `@modelcontextprotocol/sdk` imports.",
            "### MCP Authentication Modes",
            "**Pilot/Development mode**: Bearer token validated by the same `JwtStrategy` used for REST (app's own JWT). Simple to implement, works with the existing auth flow.",
            "**Production/Full OAuth 2.1 mode (Phase 2)**: `/mcp` as an OAuth 2.1 resource server with proper token introspection, audience validation (RFC 8707), and scope mapping. Recommended for production multi-client scenarios.",
            "MCP auth: `/mcp` accepts `Authorization: Bearer` only (no cookies); CSRF check exempt only for that route; validate `Origin` header.",
            "### AuthInfo Contract",
            "`McpTokenVerifier.verifyAccessToken()` MUST return `AuthInfo` (imported from `@modelcontextprotocol/server`, NOT from `@modelcontextprotocol/sdk`). Required fields: `token`, `clientId`, `scopes`, `expiresAt` (number, UNIX seconds), and `resource` (URL matching `auth.resource`).",
            "### Lazy Secret Resolution (CRITICAL for testing)",
            "**NEVER read JWT secret at module import time.** If `McpJwtVerifier` reads `ConfigService.get('JWT_SECRET')` in its constructor AND the module is imported before env vars are set, tests will fail or be skipped.",
            "**Registration (required)**: `McpModule.forRoot` with the verifier class. The class reads the JWT secret inside `verifyAccessToken`, after configuration is available, not at import:",
            "```typescript",
            "McpModule.forRoot({",
            "  name: 'api', version: '1.0.0', path: 'mcp',",
            "  decorators: [Public(), SkipCsrf()],",
            "  imports: [AuthModule],",
            "  auth: { verifier: BearerVerifier, resource: new URL('http://127.0.0.1/api/v1/mcp'), authorizationServers: ['http://127.0.0.1'] }",
            "});",
            "```",
            "**Verifier**: Lazy resolution inside `verifyAccessToken` — read the secret on first call, not in the constructor:",
            "```typescript",
            "class McpJwtVerifier implements McpTokenVerifier {",
            "  private secret?: string;",
            "  constructor(private jwt: JwtService, private config: ConfigService) {}",
            "  async verifyAccessToken(token: string): Promise<AuthInfo> {",
            "    this.secret ??= this.config.getOrThrow('JWT_SECRET');",
            "    // ... use this.secret",
            "  }",
            "}",
            "```",
            "**Test setup**: E2E tests set env vars in a `setupFiles` script that runs BEFORE `AppModule` is imported. Example `vitest.config.ts`:",
            "```typescript",
            "export default defineConfig({ test: { setupFiles: ['./test/setup-env.ts'] } });",
            "// test/setup-env.ts",
            "process.env.JWT_SECRET = 'test-secret-min-32-chars-for-hs256!!';",
            "process.env.MCP_RESOURCE = 'http://localhost:3000/mcp';",
            "```",
            "### Module Registration",
            "`McpModule.forRoot({ name, version, path: 'mcp', decorators: [Public(), SkipCsrf()], imports: [AuthModule], auth: { verifier: BearerVerifier, resource, authorizationServers, scopesSupported } })` — pass the verifier as a class and import the module that exports `JwtModule`. Resolve the JWT secret inside `verifyAccessToken`, not at import. Mount that module only when `MCP_ENABLED` is `true` or `1`; the example env defaults to `false`.",
            "### MCP Tool Implementation",
            "Tools: `@Tool({ name, description, inputSchema, outputSchema?, annotations, scopes? })` with handler `(input, ctx: McpContext)`; identity comes from `ctx.authInfo` (guards: `context.getType<McpContextType>() === 'mcp'` + `McpExecutionContext.create(context).getAuthInfo()`). `@CurrentUser()` is for HTTP controllers only.",
            "MCP requests do NOT pass through HTTP middleware; `ClsService` context is unavailable in tool handlers. Do not call `cls.set()` or `cls.get()` in MCP tools.",
            "### MCP Auth/Testing Checklist",
            "  - Verifier returns `AuthInfo` with `token`, `clientId`, `scopes`, `expiresAt`, and `resource` (all required)",
            "  - `AuthInfo.resource` MUST be a `URL` matching `auth.resource` config (not a string)",
            "  - Import `AuthInfo` from `@modelcontextprotocol/server`",
            "  - Guards check `context.getType<McpContextType>() === 'mcp'` before calling `McpExecutionContext`",
            "### Mandatory MCP E2E Tests (CRITICAL)",
            "**Every MCP module MUST have these test cases. Do NOT accept multiple status codes (e.g., `expect([401,403,406])`) — be exact.**",
            "**1. No token / invalid token → exact 401 + WWW-Authenticate**:",
            "```typescript",
            "// Use supertest for HTTP-level auth tests (connectMcpClient bypasses HTTP auth)",
            "it('returns 401 without token', async () => {",
            "  const res = await request(app.getHttpServer()).post('/api/v1/mcp').send({});",
            "  expect(res.status).toBe(401); // EXACT, not .toBeOneOf([401,403])",
            "  expect(res.headers['www-authenticate']).toMatch(/^Bearer/);",
            "});",
            "```",
            "**2. Valid token lists tools**:",
            "```typescript",
            "it('lists tools with valid token', async () => {",
            "  const client = await connectMcpClient(app, { token: validJwt });",
            "  const tools = await client.listTools();",
            "  expect(tools.tools.length).toBeGreaterThan(0);",
            "  expect(tools.tools.map(t => t.name)).toContain('clientes_listar');",
            "});",
            "```",
            "**3. Valid token calls tool successfully**:",
            "```typescript",
            "it('calls tool with valid token and permission', async () => {",
            "  const client = await connectMcpClient(app, { token: validJwt });",
            "  const result = await client.callTool({ name: 'clientes_listar', arguments: {} });",
            "  expect(result.content).toBeDefined();",
            "});",
            "```",
            "**4. Valid token without permission → 403**:",
            "```typescript",
            "it('returns 403 when user lacks permission', async () => {",
            "  const client = await connectMcpClient(app, { token: noPermissionJwt });",
            "  await expect(client.callTool({ name: 'clientes_listar', arguments: {} })).rejects.toThrow(/forbidden|403/i);",
            "});",
            "```",
            "Map OAuth scopes to `category:action` permissions; `@Can()` remains the authoritative check.",
            "Apply `@Can()` policies to MCP tools exactly as to REST endpoints; each tool declares its required `category:action` permission.",
            "MCP tools accessing records MUST apply record-level conditions via `@casl/prisma` `accessibleBy(ability, action).ofType('Model')`; filtered data only.",
            "Destructive or sensitive MCP tools MUST require explicit authorization, clear descriptions, and `annotations.destructiveHint` or equivalent metadata.",
            "Apply rate limiting to MCP tool invocations; log all tool calls for audit with caller identity, permission checked, and input summary.",
            "Never return secrets, credentials, tokens, or restricted fields in MCP tool outputs; apply field-level permissions to output filtering.",
            "Treat MCP tool inputs as untrusted; validate with Zod schemas and be aware of prompt-injection risks—do not execute arbitrary code or queries from tool input.",
            "## Frontend Security (`apps/web`)",
            "Never store secrets, API keys, or auth tokens accessible to JavaScript; rely on HttpOnly cookies set by the API.",
            "Include CSRF token in all mutating requests (POST, PUT, PATCH, DELETE); read it from the designated cookie or header.",
            "Never use `dangerouslySetInnerHTML` without DOMPurify or equivalent sanitization.",
            "Generate typed API clients from the OpenAPI spec; do not hardcode endpoints or duplicate response types.",
            "Use shared Zod schemas from `packages/contracts` with React Hook Form and `zodResolver` for frontend validation.",
            "Use Content Security Policy headers served by the API or deployment platform to mitigate XSS.",
            "## Implementation Priorities (P0/P1/P2)",
            "Not all requirements are day-one blockers. Implement in phases:",
            "### P0 — Day One (MVP blockers)",
            "  - Auth: `@nestjs/passport` + `@nestjs/jwt`, HttpOnly cookies (Secure + `__Host-` in production), basic refresh rotation",
            "  - CSRF: `csrf-csrf` signed double-submit plus `Origin` / `Sec-Fetch-Site` checks",
            "  - AuthzModule + CASL: `@Can()` decorator, permission manifests, `accessibleBy()` for lists",
            "  - Soft delete: Prisma extension, `deletedAt` filter, `restaurar`/`eliminar_permanente` permissions",
            "  - Audit: `AuditModule` with append-only table, basic CUD + auth events",
            "  - i18n: es-CL default, `nestjs-i18n` for API, `react-i18next` for frontend, no hardcoded strings",
            "  - Verify gates: `pnpm verify` (lint, typecheck, tests), `pnpm audit` (high/critical block)",
            "  - Health endpoints: `/health/live`, `/health/ready`",
            "  - Structured logging: `nestjs-pino` with correlationId",
            "  - Env validation: Zod schema at startup",
            "### P1 — Second Iteration",
            "  - MFA: optional TOTP for admin roles (`otplib` or similar), only when the project enables it",
            "  - Mail outbox: durable `EmailOutbox` table + `@nestjs/schedule` worker",
            "  - Audit partitions: monthly partitions, retention policy automation",
            "  - `openapi-diff` in CI: detect breaking changes vs. main",
            "  - Throttler: `@nestjs/throttler` on sensitive endpoints",
            "### P2 — Future Enhancements",
            "  - Field-level `accessibleBy()`: fine-grained field permissions in responses/updates",
            "  - SAST: `semgrep` integration",
            "  - Secret scanning: `gitleaks` or `trufflehog` in CI",
            "  - SBOM: `@cyclonedx/cyclonedx-npm` for supply chain visibility",
            "  - Full OAuth 2.1 resource server for MCP (vs. pilot Bearer mode)",
            "  - BullMQ + Redis for durable async jobs (if volume/durability needs grow)",
            "## CI/CD Gates (Required)",
            "All gates must pass before merge: lint (`eslint`), typecheck (`tsc --noEmit`), tests with coverage, `pnpm audit` (high/critical block).",
            "Coverage thresholds: 80% for services and permission policies; 70% for controllers; 60% for components.",
            "`openapi-diff` to detect breaking API changes (P1); `madge --circular --exclude '**/generated/prisma/**'` for cycle detection (Prisma 7 client has internal cycles); `eslint-plugin-boundaries` so `apps/api` and `apps/web` never import each other, `apps/api` does not import `@demo/ui`, and `packages/contracts` imports no app. Shared types and schemas go in `packages/contracts`.",
            "SAST with `semgrep` or equivalent (P2); secret scanning with `gitleaks` or `trufflehog` (P2)—fail on findings when enabled.",
            "## Dependency Management",
            "Configure Renovate or Dependabot for automated dependency updates; review and merge security patches promptly.",
            "Generate SBOM (P2) for supply chain visibility (`@cyclonedx/cyclonedx-npm` or equivalent).",
            "## Container and Deployment",
            "Dockerfile: multi-stage build, non-root user, current Active Node LTS major pinned with digest (`node:<lts-major>-alpine@sha256:...`, same major as `.nvmrc`), only production dependencies in final image. Resolve `<lts-major>` from `https://nodejs.org/dist/index.json` (see Node.js Active LTS); never a remembered major, never odd/Current/alpha, never a floating `lts` or `latest` tag.",
            "Inject secrets via environment variables or mounted files at runtime; never bake secrets into images.",
            "Set `TZ=UTC` in container; `@Cron` expressions use `{timeZone:'America/Santiago'}` where business hours matter.",
            "## Database Migrations in CI/CD",
            "Run `prisma migrate deploy` as a pre-deploy job; never run migrations during application startup.",
            "Backup database before applying migrations in staging/production; document rollback or forward-fix procedure.",
            "Test migrations in CI against a real PostgreSQL instance (not SQLite) before deploying.",
            "## Time Zones",
            "Store all timestamps in UTC (`DateTime @default(now()) @db.Timestamptz(3)` in Prisma); never store local times.",
            "Convert to user's timezone (`America/Santiago` default for Chile) in frontend using `date-fns-tz` or Intl API.",
            "API responses always return UTC ISO 8601 timestamps; frontend handles display conversion.",
            "`@Cron` jobs requiring Chilean business hours use `{timeZone:'America/Santiago'}`; container TZ remains UTC.",
            "## Internationalization (Multi-Language from Day One)",
            "NO hardcoded user-facing strings anywhere—all text must be externalized for translation.",
            "Default locale: `es-CL` (overrides the default `product_locale` for this stack); resolve from user preference → `Accept-Language` header → fallback `es-CL`.",
            "### Frontend (`apps/web`)",
            "Use `i18next` + `react-i18next`. Locale files follow the feature spec: if the spec requires only es-CL, ship `locales/es-CL.json` and do not add `en.json` or a language switcher. Add `en` only when the spec asks for it. `/speckit.plan` records that resolution under MAS Stack Validation so stack defaults do not contradict the spec.",
            "CI MUST validate that all keys exist in `es-CL` locale; fail build on missing keys (does not block dynamic keys).",
            "Lazy-load translation namespaces per route; provide language switcher in UI.",
            "Use `Intl` API for locale-aware date, number, and currency formatting—never hardcode formats.",
            "### Backend (`apps/api`)",
            "Use `nestjs-i18n` (or equivalent) for translated error/validation messages; configure Zod error map for i18n.",
            "Translate emails, exports, and user-facing API responses based on resolved locale.",
            "Document translatable DB content strategy (e.g., JSON columns, separate translation tables) when needed.",
            "### CI",
            "Run i18n key check in CI: fail if translation keys are missing for `es-CL` (do not fail on dynamic key prefixes).",
            "## API Versioning",
            "Use NestJS URI versioning (`/api/v1/...`); new major version only for breaking changes detected by `openapi-diff` in CI.",
            "Deprecation policy: add `Deprecation` and `Sunset` headers to deprecated endpoints; document notice period (e.g., 6 months) before removal.",
            "Generate one OpenAPI spec per version (`openapi-v1.json`, `openapi-v2.json`); version specs in repo.",
            "## Email (AWS SES via SMTP)",
            "Configure SMTP credentials via env vars (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_TLS`); validate with Zod env schema.",
            "Use a dedicated mail module (`@nestjs-modules/mailer` or `nodemailer`); send emails asynchronously—never block HTTP requests.",
            "Durable outbox: write email job to `EmailOutbox` table in same transaction as business operation; `@nestjs/schedule` worker polls and sends with retries.",
            "BullMQ queue only if explicitly enabled (requires Redis); outbox pattern is the default for durability without Redis.",
            "Email templates are translatable (es-CL default); resolve locale from user preference.",
            "Audit email sends (recipient, template, timestamp) without logging PII or email content.",
            "Local development: use mail catcher (Mailpit or MailHog) instead of real SMTP; configure via env.",
            "Optional: handle SES bounces/complaints via SNS webhook to update user email status.",
            "## Accessibility (WCAG 2.1 AA)",
            "All interactive elements must be keyboard-navigable; visible focus indicators required.",
            "Provide `aria-label` or `aria-labelledby` for non-text interactive elements; use semantic HTML.",
            "Color contrast must meet WCAG 2.1 AA (4.5:1 for normal text, 3:1 for large text).",
            "Run `axe-core` checks in component tests and Playwright E2E; fail CI on critical a11y violations.",
            "## Frontend Testing & Quality Gate (Mandatory, Definition of Done)",
            "Every new feature, hook, store, schema, or route MUST include automated tests before the task is complete.",
            "Stack: Vitest + React Testing Library (`@testing-library/user-event`) + MSW for API mocking; Playwright E2E at `apps/web/e2e/*.spec.ts`.",
            "Zod schemas in `packages/contracts/*.schema.ts`: co-located `*.schema.test.ts` testing valid payloads, missing required fields, type mismatches, edge cases.",
            "Zustand stores (`*.store.ts`): co-located `*.store.test.ts` verifying initial state and all actions.",
            "TanStack Query hooks (`use*.ts`): test with MSW handlers for loading/success/error states; NEVER mock `useQuery` directly.",
            "Feature components and forms (`*.tsx`): co-located `*.test.tsx`; query strictly by role/label (`getByRole`, `getByLabelText`); test interactions and validation messages; do NOT test implementation details or Tailwind classes.",
            "Do NOT generate tests for unmodified shadcn/ui primitives in `packages/ui`.",
            "Critical user flows (auth, CRUD, multi-step forms): Playwright spec with accessible locators; assert on translated text via i18n keys/es-CL, not hardcoded strings.",
            "Playwright and Vitest tests MUST NOT generate or save screenshots, video, or traces (`screenshot`, `video`, and `trace` are `'off'` in `playwright.config.ts`; no `page.screenshot()`, `toHaveScreenshot()`, or `toMatchSnapshot()` with image files), except visual fidelity tests in `apps/web/e2e/visual/` (`toHaveScreenshot`, versioned baselines, screens listed in `fidelity-map.json`).",
            "AI agents MUST NOT take, generate, or save ad hoc screenshots during `/speckit.implement`, demos, or pilots—not with Playwright, not with a browser, and not with scripts. Visual review of product work is performed by a human (revisión visual humana), except the opted-in fidelity baselines in `apps/web/e2e/visual/`. Playwright + axe-core gates, including computed Tailwind style verification, remain mandatory and MUST run without screenshots (`screenshot: 'off'`; no `toHaveScreenshot()` outside `apps/web/e2e/visual/`; no `page.screenshot()`).",
            "Verification: before finishing any task run `pnpm test:unit` (Vitest) and `pnpm typecheck` (`tsc --noEmit`) and fix all failures; both are part of offline `pnpm verify`.",
            "### Test Quality Rules (CRITICAL — /speckit-analyze and /speckit-implement enforce these)",
            "**Tautological tests are FORBIDDEN**: Tests that only exercise helper functions or mocks defined within the same test file are invalid. Every test MUST import and exercise code from production source files (`src/`).",
            "  - Bad: `describe('MyHelper', () => { const helper = () => 'test'; it('works', () => expect(helper()).toBe('test')); })`",
            "  - Good: `import { MyService } from '../my.service.js'; it('returns data', () => expect(service.getData()).toBeDefined());`",
            "**MCP tests MUST use real module**: MCP tool tests use `connectMcpClient(app, { token })` + `client.callTool({ name, arguments })` against the actual NestJS app, not mocked handlers.",
            "  - 401 (no token): test with supertest against HTTP endpoint (`/api/v1/mcp`) because `connectMcpClient` bypasses HTTP auth",
            "  - 403 (forbidden): use `connectMcpClient` with valid token lacking required permission",
            "  - Success: use `connectMcpClient` with valid token having required permission",
            "  - Filtered data: verify `accessibleBy()` returns only permitted records",
            "**Version verification in /speckit-implement**: Before declaring implementation complete, compare installed package versions against the Minimum Required Major Versions table. FAIL if any package is below minimum major (e.g., TanStack Table v8 when v9 required, React 18 when 19 required).",
            "  - Run: `pnpm list @nestjs/core prisma zod react @casl/ability @tanstack/react-table @tanstack/react-router @tanstack/react-query madge --depth=0`",
            "  - Compare each major version against the table; flag any below minimum",
            "### Vitest + unplugin-swc for NestJS ESM (apps/api)",
            "NestJS 12 ESM requires decorator metadata for DI. Vitest alone does not emit this; use `unplugin-swc` with SWC:",
            "```typescript",
            "// apps/api/vitest.config.ts",
            "import swc from 'unplugin-swc';",
            "import { defineConfig } from 'vitest/config';",
            "export default defineConfig({",
            "  test: { globals: true, root: './' },",
            "  plugins: [swc.vite({ module: { type: 'es6' }, jsc: { transform: { legacyDecorator: true, decoratorMetadata: true } } })],",
            "});",
            "```",
            "Dependencies: `pnpm add -D vitest unplugin-swc @swc/core`.",
            "Without `decoratorMetadata: true`, NestJS constructor injection fails with `undefined` dependencies.",
            "### Testing TanStack Router Components",
            "Components using TanStack Router hooks (`useSearch`, `useParams`, `useNavigate`, `Link`) require a router context:",
            "```typescript",
            "// test-utils/router-wrapper.tsx",
            "import { createMemoryHistory, createRootRoute, createRoute, createRouter, RouterProvider } from '@tanstack/react-router';",
            "const rootRoute = createRootRoute();",
            "const testRoute = createRoute({ getParentRoute: () => rootRoute, path: '/test', component: () => null });",
            "const routeTree = rootRoute.addChildren([testRoute]);",
            "export function createTestRouter(initialPath = '/test') {",
            "  return createRouter({ routeTree, history: createMemoryHistory({ initialEntries: [initialPath] }) });",
            "}",
            "export function RouterWrapper({ children }: { children: React.ReactNode }) {",
            "  const router = createTestRouter();",
            "  return <RouterProvider router={router}>{children}</RouterProvider>;",
            "}",
            "```",
            "Use in tests: `render(<MyComponent />, { wrapper: RouterWrapper })`.",
            "For route-specific search params, create a custom route tree with `validateSearch` matching the real route.",
        ),
        sensitive_data_surfaces=(
            "User credentials, session cookies, CSRF tokens, and refresh tokens.",
            "Database records containing PII, internal IDs, or business-sensitive information.",
            "API responses that may inadvertently include Prisma model fields not intended for exposure.",
            "File uploads and downloads with user-provided content.",
            "Frontend state that may cache sensitive API responses.",
        ),
        security_pitfalls=(
            "Hallucinated NestJS imports or decorators that do not exist in the installed version (e.g., importing from wrong `@nestjs/*` package).",
            "Missing global `JwtAuthGuard` registration, leaving endpoints unprotected by default.",
            "Storing auth tokens in localStorage instead of using HttpOnly cookies, exposing them to XSS.",
            "Missing or misconfigured CSRF protection, enabling cross-site request forgery.",
            "Using `prisma db push` in shared or production environments instead of `prisma migrate deploy`.",
            "Using `$queryRawUnsafe()` with string interpolation or concatenation, enabling SQL injection.",
            "Returning full Prisma models in responses without `select`/`omit`, leaking password hashes or internal fields.",
            "Committing `.env` files with production secrets to version control.",
            "Placing authorization logic only in React components without backend guard enforcement.",
            "## Authentication Pitfalls",
            "Using `passport-azure-ad` (archived, unmaintained) instead of a generic OIDC strategy (`openid-client`) for Microsoft Entra ID.",
            "Storing refresh tokens in plaintext instead of hashed with family/reuse detection.",
            "Linking IdP accounts by email alone instead of `provider + providerSubject`—email reuse across providers leads to account takeover.",
            "Accepting Microsoft tenant `common` without an allowed-tenant whitelist, allowing any Azure AD tenant to authenticate.",
            "Using IdP tokens as app sessions instead of issuing your own access/refresh cookies after callback.",
            "Revealing whether email exists in login errors; login error messages must be generic and translatable.",
            "Skipping throttling on `/auth/login` and `/auth/reset-password`, enabling brute-force attacks.",
            "## Authorization Pitfalls",
            "Checking role names in code (e.g., `if (user.role === 'admin')`) instead of checking permissions (`@Can('category:action')`).",
            "Authorizing only in the UI with `@casl/react`; the API must ALWAYS enforce via `@Can()` and `accessibleBy()`.",
            "Returning list queries without `accessibleBy()` filtering, exposing records the user should not see.",
            "Returning fields the user lacks permission to read; apply field-level filtering to responses.",
            "Accepting updates to fields the user lacks permission to modify; filter incoming DTOs by field permissions.",
            "Hardcoding permissions in code instead of storing in database and loading into CASL abilities.",
            "Missing audit logging for permission changes (role assignments, permission grants/revokes).",
            "Adding endpoints or MCP tools without updating the domain's permission manifest (`<domain>.permissions.ts`).",
            "Forgetting to run `pnpm permissions:sync` after adding or changing permission manifests.",
            "Declaring permissions in manifests that are not used by any endpoint or MCP tool (CI should fail).",
            "Using permissions in `@Can()` that are not declared in any manifest (CI should fail).",
            "Confusing `@nestjs/bull` with `@nestjs/bullmq`; they have different APIs and the former is deprecated.",
            "Using `origin: '*'` in CORS configuration with `credentials: true`, which browsers reject but indicates misconfiguration intent.",
            "Using `dangerouslySetInnerHTML` in React without sanitization, enabling XSS.",
            "Forgetting to include CSRF token in fetch/axios requests from the SPA.",
            "## Validation Pitfalls",
            "Using class-validator/class-transformer instead of Zod; the stack requires Zod v4.2+ everywhere.",
            "Using Zod v3 instead of v4.2+; older versions are incompatible with `@nestjs/mcp` and `nestjs-zod`.",
            "Not configuring Zod request schemas as strict, allowing unknown keys to pass through (payload pollution).",
            "Defining validation schemas in multiple places instead of sharing from `packages/contracts`.",
            "## MCP Pitfalls",
            "Using `@rekog/mcp-nest` (community package) instead of official `@nestjs/mcp`.",
            "Using deprecated imports from `@modelcontextprotocol/sdk` instead of `@modelcontextprotocol/server`.",
            "Exposing `/mcp` endpoint without OAuth 2.1 authentication, allowing unauthorized tool access.",
            "Using request-scoped providers in MCP tools; MCP operates outside HTTP request lifecycle.",
            "MCP tools directly accessing Prisma instead of calling domain services, bypassing business logic and authorization.",
            "Not applying rate limiting to MCP endpoint, enabling abuse.",
            "Returning secrets or excessive data in MCP tool outputs.",
            "## Frontend Pitfalls",
            "Storing server state in Zustand instead of TanStack Query, leading to stale data and manual cache management.",
            "Using string-based routes instead of TanStack Router's type-safe route definitions.",
            "Making fetch calls outside the generated OpenAPI client, losing type safety and contract synchronization.",
            "Using CSS-in-JS runtime libraries instead of Tailwind CSS, adding bundle size and runtime overhead.",
        ),
        security_evidence=(
            "Plan lists guards and their registration scope: global `JwtAuthGuard` (`@Public()` opt-out) → `PermissionsGuard`.",
            "Plan documents authentication flow: `@nestjs/passport` + `@nestjs/jwt`, short-lived access token (~15 min), rotating refresh token (hashed, family/reuse detection), HttpOnly + SameSite cookies (Secure + `__Host-` in production), CSRF token generation/validation.",
            "If IdP enabled: plan documents OIDC strategy (`openid-client`, NOT `passport-azure-ad`), `UserIdentity` table, link by `provider + providerSubject`, JIT provisioning policy.",
            "Plan documents authorization strategy: custom `AuthzModule` with `@Can()` decorator and `PermissionsGuard` backed by CASL abilities, permission declarations per endpoint/tool.",
            "For each endpoint and MCP tool: plan lists required `category:action` permission, record-level conditions, and field-level restrictions.",
            "Plan documents permission schema: `Role`, `Permission`, `RolePermission`, `UserRole`, `UserPermission` tables and audit logging.",
            "Plan confirms list queries use `@casl/prisma` `accessibleBy()` to filter records by user permissions.",
            "Plan confirms response serialization applies field-level permissions; update DTOs are filtered by writable fields.",
            "Plan lists DTOs for each endpoint with validation decorators and response field selections.",
            "Plan confirms global `ZodValidationPipe` and `ZodSerializerInterceptor` with strict schemas from `packages/contracts`.",
            "Plan documents Prisma models touched, `select`/`omit` usage for responses, and migration strategy.",
            "Plan confirms CORS configuration with explicit origin allowlist.",
            "Plan lists upload endpoints with MIME validation rules, size limits, and storage paths.",
            "Plan confirms Helmet and throttler configuration for the deployment environment.",
            "QA covers authentication flows, CSRF validation, authorization denial paths (allowed + denied cases), and input validation rejection.",
            "QA includes tests for record-level filtering (user sees only permitted records) and field-level restrictions.",
            "Frontend plan documents API client generation from OpenAPI and CSRF token inclusion in requests.",
            "Frontend plan confirms `@casl/react` rules from `/me` are for UI visibility only; API enforcement is documented.",
            "Pull requests include `pnpm audit` results with remediation for high and critical severity issues.",
        ),
        core_constraints=(
            "## Monorepo Structure",
            "The project is a monorepo with `apps/api` (NestJS) and `apps/web` (React + Vite) as separate applications.",
            "Shared Zod schemas and contracts live in `packages/contracts`; this is the ONLY coupling between API and Web.",
            "Each app has independent build, test, and deployment pipelines.",
            "## Package Manager: pnpm",
            "pnpm is the package manager and build tool; do NOT use npm or yarn.",
            "`pnpm-workspace.yaml` defines workspaces: `apps/*` and `packages/*`.",
            "Root `package.json` must have `packageManager: 'pnpm@X.Y.Z'` (exact version). Node 25+ does not bundle Corepack (the `node-v26.13.1` tarball has no `bin/corepack`; Node 24 still does). Do not install Corepack into `/usr`. On Linux and macOS set a user prefix first: `npm config set prefix ~/.local` and put `~/.local/bin` on `PATH`, or install Node with nvm (which keeps globals under the user nvm directory). On Windows use nvm-windows or `npm config set prefix %USERPROFILE%\\.local` and add that directory to the user PATH. Then `npm i -g corepack@latest && corepack enable`. Installing that exact `pnpm@X.Y.Z` globally with the same prefix is the alternative.",
            "`pnpm-lock.yaml` must be committed; CI uses `pnpm install --frozen-lockfile`.",
            "Internal packages use workspace protocol: `\"@project/contracts\": \"workspace:*\"`.",
            "Run scripts with `pnpm -r` (recursive all) or `pnpm --filter <app>` (single workspace).",
            "### pnpm allowBuilds (pnpm 10+, required)",
            "Commit `pnpm-workspace.yaml` with an explicit `allowBuilds` map. pnpm 10+ and pnpm 12 fail the install when a package has a lifecycle script and is absent from `allowBuilds` (for example `@scarf/scarf`). `pnpm approve-builds --all` writes `false` for every package and blocks required scripts (Prisma engines, argon2, esbuild). Set each entry by hand.",
            "```yaml",
            "packages:",
            "  - apps/*",
            "  - packages/*",
            "allowBuilds:",
            "  prisma: true",
            "  '@prisma/engines': true",
            "  argon2: true",
            "  esbuild: true",
            "  '@swc/core': true",
            "  msw: true",
            "  '@scarf/scarf': false",
            "```",
            "When install fails because a new package is not in the map, add that package in the same commit: `true` only if the project needs its install script, `false` for telemetry-only scripts such as `@scarf/scarf`. Do not run `pnpm approve-builds --all`.",
            "### Dependency versions (do not invent them)",
            "Do not write version numbers into `package.json` from memory or from this document. Copy `package.json` and `pnpm-lock.yaml` from `.specify/reference/`. Do not run `npm view` to pick versions. `prisma` and `@prisma/client` MUST stay the same exact stable 7.x version already in that lockfile.",
            "### TypeScript peer exception",
            "`typescript-eslint` may reject the absolute latest TypeScript. The reference lockfile already pins the highest stable TypeScript that satisfies that peer range. Do not run `npm view` to choose another. This is the only allowed departure from latest stable for application code, and it is not a downgrade below the peer range.",
            "`scripts/check-casl.ts` is a second documented pin: run it with the latest TypeScript 5.x stable (`typescript@5`, exact `5.9.3` as of 2026-11-13). TypeScript 7's package root does not export `createSourceFile`, so the script cannot import the compiler API from `typescript@7`. Keep the application on the typescript-eslint peer. Review this pin when a stable TypeScript release exports an equivalent parser; do not switch the script to a prerelease to get that API.",
            "## Version Policy (CRITICAL — Read Before Any Downgrade)",
            "### Minimum Required Major Versions",
            "| Package | Minimum Major | Verified Latest Stable |",
            "|---------|---------------|------------------------|",
            "| @nestjs/core | 12 | 12.5.0 |",
            "| prisma / @prisma/client | 7 | 7.10.1 |",
            "| zod | 4 | 4.6.7 |",
            "| react | 19 | 19.3.1 |",
            "| @casl/ability | 7 | 7.1.2 |",
            "| @tanstack/react-table | 9 | 9.3.1 |",
            "| @tanstack/react-router | 1 | pinned in the reference lockfile |",
            "| @tanstack/react-query | 5 | pinned in the reference lockfile |",
            "| madge | 8 | pinned in the reference lockfile |",
            "| typescript | peer of typescript-eslint | highest stable inside the peer range |",
            "### NEVER Downgrade Major Versions",
            "**PROHIBITION**: Downgrading to a lower major version (e.g., NestJS 12 → 11, Prisma 7 → 6, Zod 4 → 3, React 19 → 18) is FORBIDDEN without explicit written approval.",
            "If an AI agent or tool suggests a version 'does not exist' or proposes a downgrade, STOP and verify:",
            "1. Run `npm config get registry` — must show `https://registry.npmjs.org/`",
            "2. Run `npm view <package> dist-tags` — shows all dist-tags including `latest`",
            "3. Run `npm view <package> version` — shows the current `latest` version",
            "4. Paste the full output as evidence in the conversation",
            "5. If the version exists on npmjs.org, the issue is local (proxy, cache, network) — do NOT downgrade",
            "6. Ask for human review before proceeding with any version change",
            "### Version Verification Commands",
            "```bash",
            "npm config get registry  # Must be https://registry.npmjs.org/",
            "npm view @nestjs/core dist-tags version",
            "npm view prisma dist-tags version",
            "npm view zod dist-tags version",
            "npm view react dist-tags version",
            "npm view @casl/ability dist-tags version",
            "npm view madge dist-tags version",
            "```",
            "### General Version Rules",
            "New projects copy the exact `package.json` files and `pnpm-lock.yaml` from `.specify/reference/`. Those versions already passed CI. Do not resolve a fresh set at implementation time.",
            "Renovate updates versions only in that skeleton, through a pull request that must pass the NestJS React smoke workflow. That is how this stack stays on the latest stable set.",
            "Install latest STABLE versions of all packages when updating the skeleton (never beta/rc/canary/next).",
            "npm `latest` dist-tag can point to a prerelease: check `npm view <pkg> dist-tags versions` and reject any version with a `-rc`/`-beta`/`-alpha`/`-dev`/`-canary` suffix.",
            "### Node.js Active LTS (STRICT — index.json is the only source)",
            "The single source of truth is `https://nodejs.org/dist/index.json`. Do not use memory, release blogs, or other nodejs.org prose pages. Do not use Current, odd-numbered, alpha, beta, or rc releases.",
            "Algorithm: take the entries whose `lts` field is not `false`, then pick the one with the highest version (semver). The file is sorted newest first, so that entry is the first whose `lts` is not `false`. Its `version` (strip the leading `v`) is the exact pin for `.nvmrc`. Its major is the pin for `engines.node`, `@types/node`, CI, Docker, and the README.",
            "One-liner (prints exact version, then major):",
            "```bash",
            "curl -s https://nodejs.org/dist/index.json | node -e 'let s=\"\";process.stdin.on(\"data\",c=>s+=c);process.stdin.on(\"end\",()=>{const hit=JSON.parse(s).find(e=>e.lts!==false);if(!hit){console.error(\"no Active LTS\");process.exit(1)}const exact=hit.version.replace(/^v/,\"\");console.log(exact);console.log(exact.split(\".\")[0])})'",
            "```",
            "jq equivalent: `curl -s https://nodejs.org/dist/index.json | jq -r 'first(.[] | select(.lts != false)) | .version | ltrimstr(\"v\")'`.",
            "As of 2026-11-13 that entry is Node 26 (codename Lithium, exact `26.13.1`); Node 22 is Maintenance LTS, not Active. The major changes; the rule is the index, not a hardcoded `26`.",
            "Pin that result everywhere, and keep the pins consistent:",
            "  - `.nvmrc` is mandatory and contains the exact version (example for that date: `26.13.1`).",
            "  - Root `engines.node` is `>=<major>` (example: `\">=26\"`).",
            "  - `@types/node` matches that same major.",
            "  - CI (`actions/setup-node` with `node-version-file: .nvmrc`, or the same major) and Docker (`node:<major>-alpine@sha256:<digest>`) use that major.",
            "  - README requirements state that major.",
            "`/speckit.analyze` runs before implement and is read-only, so a missing `.nvmrc` is not by itself CRITICAL. It marks **CRITICAL** (not a warning) when `tasks.md` has no setup task that creates `.nvmrc` with the exact version from this algorithm. When `.nvmrc` already exists, a major that differs from the index-resolved Active LTS is **CRITICAL**. The same CRITICAL applies when an existing `engines.node`, `@types/node`, CI, Docker, or README major differs.",
            "Lock exact versions via `pnpm-lock.yaml`, exact pnpm version in `packageManager`, and the index-resolved Active LTS in `engines` and `.nvmrc`.",
            "Docker base image: that same Active LTS major pinned with digest (`node:<lts-major>-alpine@sha256:<digest>`), never a floating tag.",
            "### Prisma 7.x and the Active LTS (known warning, not a blocker)",
            "Resolve the latest Prisma 7 stable with `npm view prisma@7 version` (and the matching `@prisma/client`). Reject any prerelease suffix. Do not use the npm `latest` tag and do not install Prisma 8 release candidates.",
            "That stable release's `engines.node` (verified on 7.10.1) is `^20.19 || ^22.12 || >=24.0`. The Active LTS major from `index.json` satisfies `>=24.0` when that major is 24 or higher (Node 26 does).",
            "The Prisma CLI preinstall uses a narrower table (`20.19+`, `22.12+`, `24.0+`). A Node major above 24 prints `Prisma only supports Node.js versions 20.19+, 22.12+, 24.0+` with `console.warn` and continues. A major that is missing from that table and is not higher calls `process.exit(1)`.",
            "Treat the Node 26 line as a known warning. Do not change `.nvmrc` to an older LTS to silence it. `pnpm verify` and CI MUST NOT fail because that warning is present.",
            "Renovate or Dependabot keeps packages on latest stable (no prereleases); review and merge promptly.",
            "When peer dep conflicts arise, pick newest mutually compatible stable set. pnpm 12 ignores `package.json#pnpm.peerDependencyRules`. Document the exception under `peerDependencyRules.allowedVersions` in `pnpm-workspace.yaml`.",
            "## Prisma Version Policy (Critical)",
            "**Required**: Use Prisma 7.x stable (the version `npm view prisma version` returns when it has no prerelease suffix) with `prisma-client` generator and `@prisma/adapter-pg` driver adapter for NestJS 12 ESM + SWC projects.",
            "Pin Prisma to that exact stable version; `prisma` and `@prisma/client` MUST be the same exact version.",
            "NEVER install with `prisma@latest`—npm's `latest` dist-tag can point to a prerelease (e.g., `8.0.0-rc.33`). Always specify an explicit stable version.",
            "IGNORE the CLI 'update available' banner if it points to an RC/prerelease version; only update when the new version is stable.",
            "Prisma 8 adoption: only after it ships stable, via a Renovate major-upgrade PR with explicit migration review.",
            "### Prisma 7.x ESM + SWC Configuration (Mandatory)",
            "**prisma/schema/base.prisma**: `generator client { provider = \"prisma-client\" output = \"../../src/generated/prisma\" moduleFormat = \"esm\" importFileExtension = \"js\" }` — note: `importFileExtension` is `\"js\"` without leading dot. Domain models live in sibling files, not in `base.prisma`.",
            "`datasource db { provider = \"postgresql\" }` — no `url` in schema; configure via `apps/api/prisma.config.ts` (package root). Prisma 7 does not load `apps/api/prisma/prisma.config.ts`.",
            "**apps/api/prisma.config.ts** (Prisma 7.10.1): `schema: 'prisma/schema'` (one `.prisma` file per domain, generator only in `base.prisma`). Pass `schema` and `migrations.path` as absolute paths (`path.join(import.meta.dirname, 'prisma/schema')` and `path.join(import.meta.dirname, 'prisma/migrations')`). With a schema directory, a missing or relative migrations path makes `migrate deploy` print `No migration found` and exit 0. `datasource.url` is `DATABASE_URL` when that variable is a non-empty string. An empty string is unset and MUST NOT fall through to `SEED_DATABASE_URL`. `migrations.seed` is `node --import tsx prisma/seed.ts`. Do not set `migrate.adapter`. The driver adapter is constructed in `PrismaService` (`new PrismaPg(pool)`), not in the config file. Migrate the second database by running migrate again with `DATABASE_URL` set to the e2e URL.",
            "**PrismaService**: Create `pg.Pool`, wrap with `PrismaPg` adapter, pass to `new PrismaClient({ adapter })`. Import from generated path: `import { PrismaClient } from '../../generated/prisma/client.js';`",
            "**Dependencies**: install `prisma`, `@prisma/client`, and `@prisma/adapter-pg` at the same exact stable version from `npm view`, plus `pg` and dev `@types/pg`. Do not paste a version guessed from this document.",
            "**Build**: with `tsconfig.build.json` `rootDir: src` (and generator output `src/generated/prisma`), `nest build` emits `dist/generated/prisma/client.js`. Verify that file exists. Do not look for `dist/src/generated/prisma/client.js`.",
            "**Test database reset**: do NOT run `prisma migrate reset` (the AI-agent consent guard blocks it). Reset with `prisma migrate deploy` plus `TRUNCATE ... RESTART IDENTITY CASCADE` (or `prisma db execute`) against the test database.",
            "**Seed**: `node --experimental-strip-types` does not resolve the generated client's `.js` specifiers to `.ts`. Depend on `tsx` and set `migrations.seed` to `node --import tsx prisma/seed.ts`. When `SEED_DATABASE_URL` is set it MUST differ from `DATABASE_URL` and the seed uses only that variable. A blank value is unset. Then `pnpm db:setup` and `pnpm db:seed` use `DATABASE_URL` only if the host is `127.0.0.1`, `localhost`, or `::1`; any other host is refused. CI sets a distinct `SEED_DATABASE_URL`. The seed is not a production deploy step. `prisma migrate` does not read `SEED_DATABASE_URL`.",
            "### Scripts Configuration (Mandatory)",
            "`apps/api/nest-cli.json` MUST set `compilerOptions.builder` to `\"swc\"` and `compilerOptions.typeCheck` to `true`. `.swcrc` MUST set `jsc.transform.legacyDecorator` and `jsc.transform.decoratorMetadata` to `true`, and `module.type` to `\"es6\"`.",
            "**`dev` script**: MUST be `nest start --watch`. The Nest CLI compiles with that SWC builder (it emits decorator metadata). It MUST NOT be `tsx src/main.ts`, `ts-node`, or `node --experimental-strip-types src/main.ts`. Those runners do not emit `emitDecoratorMetadata`, so Nest dependency injection fails.",
            "**`build` script**: MUST be `nest build` (plain, no pre/post hooks that modify output).",
            "**`start:e2e` script**: MUST build with SWC and then run the compiled entry: `nest build && node dist/main.js`. API e2e and the Playwright `webServer` API process MUST use `start:e2e` (or `node dist/main.js` after `nest build`). They MUST NOT start the API with `tsx`.",
            "**`openapi:generate`**: MUST run the SWC build, then set `OPENAPI_GENERATE=1` in the same process before importing the compiled entry. Example bootstrap (`dist/openapi-run.js`, compiled from a `.ts` file): `process.env.OPENAPI_GENERATE = '1'; await import('./main.js');`. A shell prefix is valid only when it is applied to `node dist/...` after `nest build`, never to `tsx src/main.ts`. `main.ts` reads `process.env.OPENAPI_GENERATE` only after that assignment.",
            "**PROHIBITED**: Scripts that post-process generated or compiled code to fix imports (e.g., `fix-prisma-imports.ts`, `fix-esm-imports.sh`). If imports fail, the root cause is incorrect generator config (`importFileExtension` missing or wrong) or missing `.js` extensions in source imports—fix the source, not the output.",
            "**PROHIBITED**: `tsx src/main.ts` (and any tsx launch of the Nest process) for dev, e2e, or OpenAPI. `tsx` remains allowed only for `prisma.seed` (`node --import tsx prisma/seed.ts`).",
            "## NestJS 12 ESM and SWC Requirement",
            "NestJS 12 is ESM-only: `\"type\": \"module\"` in `apps/api/package.json`, Vitest as test runner (not Jest).",
            "SWC is REQUIRED for decorator metadata emit (tsx/esbuild/Vite do not emit decorator metadata, causing DI failures like `ConfigService undefined`).",
            "Development, e2e, and OpenAPI generation run on the SWC build (`nest build` / `nest start --watch`) with `builder: swc` and `typeCheck: true`.",
            "Fallback: explicit `@Inject(ConfigService)` on constructor parameters when decorator metadata is unavailable (not recommended as primary approach).",
            "### Internal packages at runtime",
            "`packages/contracts` (for example `@demo/contracts`) is TypeScript that imports with `.js` specifiers. Node cannot load those `.ts` files from `dist/main.js`. The package MUST have a build (`tsc` or SWC) and `package.json` `exports` MUST point at the compiled `.js` (and `.d.ts`), not at `.ts` sources. `dev`, `start:e2e`, and `openapi:generate` MUST build `packages/contracts` before starting or importing the API. `packages/ui` stays source-only for Tailwind.",
            "### ESM Type Imports (Critical)",
            "In ESM with SWC, TypeScript types are erased at compilation. Import interfaces and types with `import type` to avoid runtime errors:",
            "`import type { Request, Response } from 'express';` (not `import { Request, Response }`).",
            "`import { Controller } from '@nestjs/common';` for values, `import type { CurrentUserData } from './decorator.js';` for types.",
            "Mixed imports: `import { SomeClass } from 'module'; import type { SomeType } from 'module';` on separate lines.",
            "### nestjs-i18n Asset Configuration",
            "nestjs-i18n requires translation files in `dist/i18n/`. Configure `nest-cli.json` to copy assets: `compilerOptions: { assets: ['i18n/**/*'], watchAssets: true }`.",
            "Create `src/i18n/<locale>/<namespace>.json` files (e.g., `src/i18n/es/common.json`); NestJS CLI copies them to `dist/i18n/` during build.",
            "### nestjs-zod Peer Dependency Exception",
            "Known exception: `nestjs-zod`, `nestjs-pino`, `nestjs-i18n`, `@nestjs/config`, `@nestjs/passport`, `@nestjs/jwt` peers declare `@nestjs/common ^10||^11` and `@nestjs/swagger` up to `^11`; allow NestJS 12 and Swagger 12 in `pnpm-workspace.yaml` under `peerDependencyRules.allowedVersions` (pnpm 12 ignores the same key in `package.json`).",
            "Required CI smoke test (until upstream widens peers): verify `ZodValidationPipe`, `ZodSerializerInterceptor`, `@ZodResponse`, `cleanupOpenApiDoc`, and `openapi:generate` all work on NestJS 12.",
            "Date codec smoke test: confirm `createZodDto(schema, { codec: true })` correctly encodes `Date` objects from Prisma to ISO strings in responses.",
            "Add to `pnpm-workspace.yaml` `peerDependencyRules.allowedVersions`: `{ '@nestjs/common': '^12', '@nestjs/core': '^12', '@nestjs/swagger': '^12' }`. Do not put that map in `package.json#pnpm`.",
            "## Authorization (see security-guidelines.md for details)",
            "Custom `AuthzModule` with `@Can('category:action')` decorator + `PermissionsGuard` wired to `@casl/ability` v7+ and `@casl/prisma`; permission manifests per domain.",
            "Prisma abilities: `createPrismaAbility` from `@casl/prisma`. `@casl/ability` 7.1.3 does not export `PureAbility`. Type the ability as `ReturnType<typeof createPrismaAbility>`. With a custom client output, import `accessibleBy` from `@casl/prisma` (or `@casl/prisma/runtime` when the package root does not see that client). Call `accessibleBy(ability, action).ofType('Note')`.",
            "`contains` filters do not escape LIKE wildcards. Use `escapeLike` so a search for `%` or `_` is literal: `term.replace(/[\\\\%_]/g, (char) => '\\\\' + char)` and pass that string to `contains`.",
            "Record-level (`accessibleBy().ofType()`) and field-level filtering; audit all permission changes. Frontend `@casl/react` is UI-only.",
            "## Validation (see security-guidelines.md for details)",
            "Zod v4.2+ is the ONLY validation library; shared schemas in `packages/contracts` are the SINGLE SOURCE OF TRUTH.",
            "Validate on BOTH frontend (UX) and backend (authoritative); `nestjs-zod` + `ZodValidationPipe`; RFC 9457 errors.",
            "## REST API with OpenAPI",
            "REST with `@nestjs/swagger` + `nestjs-zod`; URI versioning (`/api/v1`); `openapi-diff` in CI for breaking changes.",
            "RFC 9457 Problem Details for errors; typed frontend client generated from OpenAPI.",
            "## MCP Support",
            "Official `@nestjs/mcp` package (>=0.0.4) with HTTP transport under `/api/v1/mcp`; MCP tools in domain modules calling services (not Prisma directly).",
            "`@nestjs/mcp/testing` imports `@modelcontextprotocol/client` without declaring it. `apps/api` MUST list `@modelcontextprotocol/client` as an explicit `devDependency` at the latest stable version from `npm view @modelcontextprotocol/client version` (reject prereleases). Add a one-line comment in `apps/api/package.json` or the task notes: required because `@nestjs/mcp/testing` does not depend on it.",
            "Auth: Bearer JWT via the same `JwtStrategy` used for REST; production may use OAuth 2.1 with `AuthInfo` from `@modelcontextprotocol/server` (includes `expiresAt`).",
            "`McpModule.forRoot({ decorators: [Public(), SkipCsrf()] })` is mandatory. The global `CsrfGuard` otherwise runs first and a missing token returns 403 instead of 401.",
            "Reference pattern for `@nestjs/mcp` 0.0.4: the global `JwtAuthGuard` MUST return true when `context.getType() !== 'http'` so it does not intercept the MCP transport. MCP auth is the module `auth.verifier` (Bearer). `@Tool` `inputSchema` MUST be a Zod 4 object schema the SDK can convert (`~standard.jsonSchema`); a schema that throws while the tool is registered fails before the handler and is invalid. Insufficient scope is the MCP HTTP 403 with `error=\"insufficient_scope\"` and `WWW-Authenticate` (the `@Tool({ scopes })` check), not an HTTP problem-details body from the REST filter.",
            "The global exception filter MUST rethrow when the host context is not HTTP so MCP errors are not rewritten as HTTP problem details.",
            "Same `@Can()` decorator + `PermissionsGuard` as REST for authorization.",
            "MCP tests have two layers: `@Tool({ scopes })` denial is HTTP 403 with `insufficient_scope` via supertest. `@Can()` denial through `connectMcpClient` returns a result with `isError: true` (the call does not reject).",
            "## Modular API Architecture (`apps/api`)",
            "One NestJS module per bounded context: `src/modules/<domain>/` with controller, service, DTOs, MCP tools, repository, tests.",
            "Modules expose only public API via barrel `index.ts`; no cross-module internal imports; use events for decoupling.",
            "Prisma exclusive ORM; soft delete default; comprehensive auditing mandatory; TypeScript strict mode.",
            "## Modular Frontend Architecture (`apps/web`)",
            "React + Vite + TypeScript strict (`no any`); feature-based structure: `src/features/<domain>/` with components, hooks, api, routes, locales, tests.",
            "TanStack Router: file-based routing with `autoCodeSplitting` and `createLazyFileRoute`; typed search params via `validateSearch` with Zod; loaders call `queryClient.query(options)` (React Query deprecates `ensureQueryData` and `prefetchQuery`; `no-deprecated` fails lint). Non-blocking preload: `void queryClient.query(options).catch(() => undefined)`.",
            "TanStack Query: all API caching, mutations, invalidations; NEVER duplicate server data into Zustand or global stores.",
            "Zustand for ephemeral UI state only (modals, sidebars, filters); React Context strictly for static DI (Auth user, Theme, Locale).",
            "## TanStack Table v9 (BREAKING CHANGES from v8)",
            "TanStack Table v9 introduces a completely new feature-based API. **Do NOT use v8 patterns.**",
            "### v9 API vs v8 API — Key Differences",
            "| v8 (DO NOT USE) | v9 (REQUIRED) |",
            "|-----------------|---------------|",
            "| `useReactTable({ data, columns, getCoreRowModel: getCoreRowModel() })` | `useTable({ features, data, columns })` |",
            "| `getCoreRowModel()`, `getSortedRowModel()` | `stockFeatures` + `createCoreRowModel<StockFeatures, T>()` |",
            "| `createColumnHelper<T>()` | `createColumnHelper<typeof features, T>()` (new generics) |",
            "| Columns with `accessorFn` | Columns as object literals with `accessorKey` preferred |",
            "### v9 Feature-Based Setup (Required Pattern)",
            "```typescript",
            "import { QueryClient } from '@tanstack/query-core';",
            "import { useTable, flexRender, type ColumnDef } from '@tanstack/react-table';",
            "import { stockFeatures, createCoreRowModel } from '@tanstack/table-core';",
            "",
            "type Cliente = { id: number; nombre: string; email: string };",
            "",
            "const features = {",
            "  ...stockFeatures,",
            "  coreRowModel: createCoreRowModel<typeof stockFeatures, Cliente>(),",
            "};",
            "",
            "// Columns as object literals with accessorKey (simpler, better types)",
            "const columns: ColumnDef<typeof features, Cliente>[] = [",
            "  { accessorKey: 'id', header: 'ID' },",
            "  { accessorKey: 'nombre', header: 'Nombre' },",
            "  { accessorKey: 'email', header: 'Email' },",
            "];",
            "",
            "// useTable, NOT useReactTable",
            "const table = useTable({ features, data, columns });",
            "```",
            "### createColumnHelper Warning",
            "**`createColumnHelper` in v9 requires new generic parameters.** Without them, you get complex type errors.",
            "If you use it, you MUST pass both generics: `createColumnHelper<typeof features, RowType>()`.",
            "**Prefer object literals with `accessorKey`** — simpler and avoids the generic complexity.",
            "### Rendering",
            "`table.getHeaderGroups()`, `table.getRowModel()`, `row.getVisibleCells()`, `flexRender(cell.column.columnDef.cell, cell.getContext())`.",
            "### Legacy Mode",
            "Avoid `useLegacyTable`—it exists for v8 migration but is not exported from the main package in 9.3+; use the native v9 API with `stockFeatures`.",
            "TanStack Virtual MANDATORY for lists/tables with > 50 items on screen.",
            "React Hook Form + `@hookform/resolvers/zod`; share Zod schemas from `packages/contracts` across forms, API responses, MCP tool input contracts.",
            "Tailwind CSS + shadcn/ui from `packages/ui`; i18next + react-i18next with namespaces per feature; `Intl` API for locale-aware formatting.",
            "## Tailwind 4 Monorepo Configuration (CRITICAL)",
            "With `@tailwindcss/vite` (Tailwind 4), the entry CSS (`apps/web/src/index.css`) MUST declare `@source` for external packages:",
            "```css",
            "@import 'tailwindcss';",
            "@import 'tw-animate-css';",
            "@import 'shadcn/tailwind.css';",
            "@source '../../../packages/ui/src';",
            "@theme inline {",
            "  --color-destructive: var(--destructive);",
            "}",
            ":root {",
            "  --destructive: oklch(0.505 0.213 27.518); /* red 700: AA on the light tint */",
            "}",
            "```",
            "Default radix-nova `--destructive` on a 10% tint is about 4:1 and fails WCAG 2.1 AA. Ship the darker token above.",
            "Do not enable sonner `richColors`: the colored toast is about 4.25:1. Use the neutral toast.",
            "Without `@source`, Tailwind 4 only scans the local `apps/web/src` directory, and classes used in `packages/ui` will NOT be generated—the UI renders unstyled even though all gates pass.",
            "**Verification**: After build, confirm classes unique to `packages/ui` appear in the CSS output (e.g., Button's `bg-primary`).",
            "## Module Boundaries and CI",
            "Flat config is `eslint.config.js`, not `.eslintrc.cjs`. Enforce boundaries with `eslint-plugin-boundaries`: `apps/api` and `apps/web` never import each other; `apps/api` does not import `@demo/ui`; `packages/contracts` imports no app. Shared types and schemas go in `packages/contracts`. Detect cycles with `madge --circular --exclude '**/generated/prisma/**'` (Prisma 7 client has internal cycles); all gates must pass before merge.",
            "Controllers (`*.controller.ts`) and MCP tools (`apps/api/src/mcp/**`) must not touch Prisma (`PrismaClient`, `@prisma/client`, the generated client, or `PrismaService`). Move the query to the domain service.",
            "`process.env` and `requiredEnv` are read only in `apps/api/src/config`. Zod validation runs when Nest creates the global `ConfigService` (`NestFactory.create`), not at import. `@nestjs/config` `ConfigModule.forRoot` reads the environment as soon as it is called, so do not call it from a module decorator. Add the variable to the config module and to `.env.example`, then inject `ConfigService`. Also allowed: `prisma.config.ts`, `prisma/database-url.ts`, `scripts/**`, and e2e configs (`*.e2e.ts`, `e2e/**`, `playwright.config.ts`, `vitest.e2e.ts`, and `vite.config.ts` for `API_PROXY_TARGET`).",
            "`useEffect` is forbidden in product code and allowed only in `apps/web/src/shared/hooks/**`. Server state goes through TanStack Query.",
            "`eslint-disable` requires a justification or ticket after `--`. `@ts-ignore` and `@ts-expect-error` require a description (`@typescript-eslint/ban-ts-comment`). `@eslint-community/eslint-plugin-eslint-comments` enforces `require-description`. Disabling `no-explicit-any` is forbidden outright.",
            "## ESLint Configuration (TypeScript Strict Mode — MANDATORY)",
            "**This stack enforces TypeScript strict mode with ZERO `any` tolerance.** ESLint configuration MUST follow these rules exactly.",
            "### Required Configuration",
            "`tsconfig.json` includes the whole package (src, tests, e2e) so the editor and `parserOptions.projectService: true` typecheck tests. `tsconfig.build.json` extends it with `rootDir`/`include` limited to `src` and is what `nest build` uses. A single `tsconfig.json` that excludes tests leaves `projectService` without types for specs.",
            "```javascript",
            "// eslint.config.js (flat config, ESM)",
            "import eslint from '@eslint/js';",
            "import tseslint from 'typescript-eslint';",
            "",
            "export default tseslint.config(",
            "  eslint.configs.recommended,",
            "  ...tseslint.configs.strictTypeChecked,  // NOT just 'recommended'",
            "  {",
            "    languageOptions: {",
            "      parserOptions: {",
            "        projectService: true,  // REQUIRED for type-aware linting",
            "        tsconfigRootDir: import.meta.dirname,",
            "      },",
            "    },",
            "    rules: {",
            "      '@typescript-eslint/no-explicit-any': 'error',  // MANDATORY - cannot be 'off' or 'warn'",
            "      '@typescript-eslint/no-unsafe-assignment': 'error',",
            "      '@typescript-eslint/no-unsafe-member-access': 'error',",
            "      '@typescript-eslint/no-unsafe-call': 'error',",
            "      '@typescript-eslint/no-unsafe-return': 'error',",
            "      '@typescript-eslint/no-unsafe-argument': 'error',",
            "    },",
            "  },",
            "  {",
            "    // ONLY generated files are ignored — nothing else",
            "    ignores: [",
            "      '**/routeTree.gen.ts',",
            "      '**/generated/prisma/**',",
            "      '**/dist/**',",
            "      '**/node_modules/**',",
            "    ],",
            "  },",
            ");",
            "```",
            "### Prohibited Configurations",
            "**NEVER set these rules to 'off' or 'warn':**",
            "  - `'@typescript-eslint/no-explicit-any': 'off'` — FORBIDDEN",
            "  - `'@typescript-eslint/no-explicit-any': 'warn'` — FORBIDDEN",
            "  - `// eslint-disable-next-line @typescript-eslint/no-explicit-any` — FORBIDDEN",
            "  - `/* eslint-disable @typescript-eslint/no-explicit-any */` — FORBIDDEN, even when the comment has a justification",
            "**Alternative to `recommendedTypeChecked`:** If using `recommendedTypeChecked` instead of `strictTypeChecked`, you MUST explicitly set all `no-unsafe-*` rules to 'error'.",
            "### Prisma Json Fields (avoiding `any`)",
            "Prisma `Json` fields return `Prisma.JsonValue` (which includes `null`). For input, use `Prisma.InputJsonValue`:",
            "```typescript",
            "import { Prisma } from './generated/prisma/index.js';",
            "",
            "// For audit snapshots or JSON fields:",
            "const snapshot: Prisma.InputJsonValue = { field: 'value', nested: { data: 123 } };",
            "await prisma.auditLog.create({ data: { snapshot } });",
            "",
            "// For reading JSON with type assertion (after validation):",
            "const data = record.jsonField as Prisma.JsonObject;",
            "```",
            "**NEVER use `any` for JSON fields.** Use `Prisma.InputJsonValue`, `Prisma.JsonValue`, `Prisma.JsonObject`, or `Prisma.JsonArray`.",
            "## Contrast with Laravel + Inertia",
            "NestJS + React is a decoupled architecture (API + SPA); choose Laravel + Inertia for server-driven apps where SSR is preferred.",
        ),
        typical_risks=(
            "Type safety gaps between Prisma, DTOs, API responses, and generated frontend types.",
            "Auth/CORS/CSRF/cookie misconfiguration leaving endpoints vulnerable.",
            "Migration drift between environments; N+1 queries and unbounded result sets.",
            "Frontend-backend contract drift when OpenAPI is not regenerated.",
            "Module boundary erosion and circular dependencies preventing independent evolution.",
        ),
        anti_patterns=(
            "Do not store auth tokens in localStorage or sessionStorage; use HttpOnly + SameSite cookies (Secure + `__Host-` in production) only.",
            "Do not bypass Prisma with raw SQL unless documented as a deviation; when unavoidable, use `$queryRaw` tagged templates only.",
            "Do not create scripts that post-process generated or compiled code to fix imports (e.g., `fix-prisma-imports.ts`); fix the generator config (`importFileExtension = \"js\"`) or add `.js` extensions to source imports instead.",
            "Do not place authorization logic only in React; the API must enforce all access control.",
            "Do not return full Prisma models in API responses; always use response Zod schemas with explicit field selection.",
            "Do not use `prisma db push` in shared environments; always use `prisma migrate deploy` with reviewed migrations.",
            "Do not commit secrets or use hardcoded credentials; all sensitive configuration comes from environment variables.",
            "Do not skip OpenAPI client regeneration after API changes; keep frontend types synchronized.",
            "Do not use `origin: '*'` in CORS when credentials are enabled.",
            "## Authentication Anti-Patterns",
            "Do not use long-lived access tokens; keep access tokens short (~15 min) with rotating refresh tokens (~7-30 days).",
            "Do not store refresh tokens in plaintext; store hashed in DB with family tracking for reuse detection.",
            "Do not use `passport-azure-ad`; it is archived and unmaintained—use a generic OIDC strategy (`openid-client`) for Microsoft Entra ID and Google.",
            "Do not link IdP accounts by email alone; always use `provider + providerSubject` to prevent account takeover via email reuse across providers.",
            "Do not auto-provision IdP users without explicit policy; JIT provisioning is disabled by default; configure allowed email domains if needed.",
            "Do not accept Microsoft tenant `common` without an allowed-tenant whitelist check; restrict to single tenant id or `organizations` with validation.",
            "Do not use IdP tokens as app sessions; issue your own access/refresh cookies after IdP callback.",
            "Do not reveal whether email exists in login errors; use generic translatable error messages (i18n, es-CL).",
            "Do not skip throttling on `/auth/login` and `/auth/reset-password`; apply `@nestjs/throttler` with shared storage (Redis or Postgres) in production — in-memory storage does not work across instances. Read the limits from Zod-validated env vars (for example `LOGIN_THROTTLE_LIMIT` and the per-IP `LOGIN_IP_THROTTLE_LIMIT`) and raise them in API tests. Playwright authenticates once per role via `storageState` so login is not repeated into HTTP 429.",
            "Register `ThrottlerGuard` with dependency injection. SWC emits metadata for classes Nest instantiates; `new ThrottlerGuard()` leaves `Reflector` undefined and the guard throws. Import `ThrottlerModule` in the same module and add `{ provide: APP_GUARD, useClass: ThrottlerGuard }` to `providers`. Do not call `app.useGlobalGuards(new ThrottlerGuard(...))`.",
            "Do not skip auth audit events; login success/failure, refresh token reuse (security event), logout, and identity link/unlink must be logged.",
            "Do not skip auth tests; unit tests for token rotation/reuse detection and OIDC callback validation (mock IdP); Playwright E2E for local login/logout.",
            "## Package Manager Anti-Patterns",
            "Do not use npm or yarn; pnpm is the required package manager.",
            "Do not commit `package-lock.json` or `yarn.lock`; only `pnpm-lock.yaml` is allowed.",
            "Do not use `npm install` or `yarn install` in CI; use `pnpm install --frozen-lockfile`.",
            "Do not use `npm audit` or `yarn audit`; use `pnpm audit`.",
            "Do not use `^` or `~` for internal workspace dependencies; use `workspace:*` protocol.",
            "## Authorization Anti-Patterns",
            "Do not check role names in code (`if (user.role === 'admin')`); check permissions via `@Can('category:action')`.",
            "Do not authorize only in the UI with `@casl/react`; the API MUST enforce via `@Can()` and `accessibleBy()`.",
            "Do not return list queries without `accessibleBy()` filtering; all lists must be filtered by user permissions.",
            "Do not return fields the user lacks permission to read; apply field-level filtering to all responses.",
            "Do not accept updates to fields the user cannot modify; filter incoming DTOs by writable field permissions.",
            "Do not hardcode permissions in code; store in database and load into CASL abilities dynamically.",
            "Do not skip audit logging for permission changes (role assignments, permission grants/revokes).",
            "Do not add endpoints or MCP tools without updating the domain's permission manifest (`<domain>.permissions.ts`).",
            "Do not forget to run `pnpm permissions:sync` after creating or modifying permission manifests.",
            "Do not declare unused actions in manifests or use undeclared permissions in code; CI must fail for both.",
            "## Validation Anti-Patterns",
            "Do not use class-validator or class-transformer; Zod v4.2+ is the only validation library.",
            "Do not use Zod v3; v4.2+ is required for `@nestjs/mcp` and `nestjs-zod` compatibility.",
            "Do not use `z.date()` in `packages/contracts`; it breaks `z.toJSONSchema()`. Use `z.iso.datetime()` for UTC timestamps.",
            "Do not disable strict mode on Zod request schemas; unknown keys must be rejected.",
            "Do not validate only on the frontend; backend MUST re-validate every input—frontend validation is UX only.",
            "Do not duplicate validation rules outside `packages/contracts`; diverging hand-written rules cause bugs.",
            "Do not skip query/param/header validation; use Zod schemas for all input surfaces, not just body.",
            "Do not return unvalidated data from services; define response schemas and validate outputs match.",
            "Do not ignore RFC 9457 field errors on frontend; map server `errors` array to form field errors via `setError()`.",
            "## Soft Delete Anti-Patterns",
            "Do not use hard delete (`prisma.model.delete()`) without explicit justification; use soft delete by default.",
            "Do not query without the soft delete filter; Prisma Client extension should filter `deletedAt: null` by default.",
            "Do not bypass the Prisma Client extension to perform raw deletes; all deletes go through the soft-delete extension (hard delete only via the audited CLS `softDelete.hardDelete` flag).",
            "Do not forget to handle cascades; soft-deleting a parent must soft-delete or detach children consistently.",
            "Do not create unique constraints without partial indexes (`WHERE deletedAt IS NULL`) to allow re-use of soft-deleted values.",
            "Do not allow restore without the `<category>:restaurar` permission; it is a separate audited action.",
            "Do not allow hard delete without the `<category>:eliminar_permanente` permission and audit logging.",
            "## Auditing Anti-Patterns",
            "Do not ship features without audit trail; every create, update, delete, restore, and sensitive action must be logged.",
            "Do not log passwords, tokens, secrets, or PII unmasked; apply field-level masking rules for sensitive data.",
            "Do not allow updates or deletes on the `AuditLog` table; it must be append-only for integrity.",
            "Do not bypass the audit interceptor/extension; all audited actions must flow through the `audit` module.",
            "Do not forget to declare audited actions when adding new features; plan checks must verify audit coverage.",
            "Do not expose audit logs without permission; `auditoria:ver` and `auditoria:exportar` are separate permissions.",
            "Do not skip auditing for MCP tool calls; they are as important as REST endpoints.",
            "Do not ignore retention policy; configure appropriate retention and archival for audit records.",
            "## Performance Anti-Patterns",
            "Do not query inside loops (N+1); load relations with `include`/`select` or batch with `findMany({ where: { id: { in: ids } } })`.",
            "Do not load full entities when only a subset of fields is needed; always use explicit `select`.",
            "Do not omit indexes on columns used in `WHERE`, `ORDER BY`, or relations; add them in migrations.",
            "Do not block HTTP requests with heavy work (exports, emails, long processes); use async patterns.",
            "Do not make external calls (HTTP, email, uploads) inside database transactions; keep transactions short.",
            "Do not use individual operations in loops; use `createMany`/`updateMany`/`deleteMany` for bulk operations.",
            "Do not skip pagination for list endpoints; unbounded queries are forbidden.",
            "Do not ignore slow queries; enable Prisma query logging and review with `EXPLAIN ANALYZE`.",
            "Do not mandate BullMQ/Redis for all async work; use `@nestjs/event-emitter` or `@nestjs/schedule` for simple cases.",
            "## MCP Anti-Patterns",
            "Do not use `@rekog/mcp-nest` or deprecated `@modelcontextprotocol/sdk` imports; use official `@nestjs/mcp` + `@modelcontextprotocol/server`.",
            "Do not use request-scoped providers for MCP tools; MCP operates outside the HTTP request lifecycle.",
            "Do not expose `/mcp` endpoint without authentication; it must be protected as OAuth 2.1 resource server.",
            "Do not let MCP tools bypass domain services to access Prisma directly; tools must call the owning module's service.",
            "## Architecture Anti-Patterns",
            "Do not organize by technical layer (all controllers together, all services together); organize by feature module.",
            "Do not create 'god services' that handle multiple unrelated concerns; each service should have a single responsibility.",
            "Do not resolve services dynamically via `ModuleRef.get()` (service locator pattern); declare dependencies in constructor.",
            "Do not provide the same service in multiple modules; create a dedicated module that exports it and import that module.",
            "Do not swallow errors silently; log with context before converting to user-safe messages.",
            "Do not use property injection (`@Inject()` on properties); use constructor injection for explicit, testable dependencies.",
            "## Modularity Anti-Patterns",
            "Do not import another module's internal files; use only the module's public exports via its barrel `index.ts`.",
            "Do not use `forwardRef()` to resolve circular dependencies; refactor module boundaries or use events instead.",
            "Do not let shared/common modules grow into catch-all containers; each utility must have a clear owner or live in a dedicated thin module.",
            "Do not query another domain's Prisma models directly from a module; call the owning module's service instead.",
            "Do not create cross-feature imports in the frontend (e.g., `import { X } from '../users/components/internal/...'`); features expose public APIs only.",
            "Do not skip lazy-loading for feature routes; eager-loading all features defeats code splitting.",
            "Do not couple API and Web directly; the only allowed coupling is through `packages/contracts` (Zod schemas) or the generated OpenAPI client.",
            "## Pagination Anti-Patterns",
            "Do not create list endpoints without server-side pagination; all collection responses MUST be paginated.",
            "Do not fetch full datasets and paginate client-side; always use server-side pagination with TanStack Query.",
            "Do not exceed max page size; API must reject requests over the configured limit.",
            "Do not use offset pagination for large/infinite lists; use cursor-based pagination to avoid drift and performance issues.",
            "Do not allow arbitrary sort/filter parameters; whitelist allowed fields to prevent injection and performance abuse.",
            "## Lazy Loading Anti-Patterns",
            "Do not eager-load all feature routes; use React.lazy() and code-splitting per feature.",
            "Do not render long lists without virtualization; use TanStack Virtual for lists over ~50 items.",
            "Do not load full-size images immediately; use lazy loading and appropriate image sizes.",
            "## Frontend Anti-Patterns",
            "Do not store server data in Zustand; use TanStack Query for all server state (cache, loading, errors, mutations).",
            "Do not call `useEffect` in product components, routes, or features. Server state goes through TanStack Query. `useEffect` is allowed only in `apps/web/src/shared/hooks/**`.",
            "Do not use untyped routes; TanStack Router provides type-safe routes and search params—use them.",
            "Do not make ad-hoc fetch calls outside the generated OpenAPI client; wrap the client in TanStack Query hooks per feature.",
            "Do not use CSS-in-JS runtime libraries (styled-components, Emotion); use Tailwind CSS for styling.",
            "Do not create custom form validation logic; use React Hook Form with `zodResolver` and shared Zod schemas from `packages/contracts`.",
            "Do not scatter shadcn/ui components across features; shared UI lives in `packages/ui` (shadcn/ui base components + Tailwind config).",
            "## Frontend Performance Anti-Patterns",
            "Routes auto-split via TanStack Router `autoCodeSplitting`/`createLazyFileRoute`; use `React.lazy()` only for heavy non-route components (charts, editors).",
            "Do not render large lists without virtualization; use TanStack Virtual for lists > 50 items.",
            "Do not load images eagerly; use `loading='lazy'` and size-appropriate srcsets.",
            "Do not cause unnecessary re-renders; memoize expensive computations and use stable callbacks.",
            "## i18n Anti-Patterns",
            "Do not hardcode user-facing strings; all text must be externalized via i18next (frontend) or nestjs-i18n (backend).",
            "Do not skip translation namespace for new features; es-CL is required minimum.",
            "Do not hardcode date/number/currency formats; use `Intl` API with user's locale.",
            "## Email Anti-Patterns",
            "Do not send emails synchronously; always use async (event-emitter or queue).",
            "Do not log email content or recipient PII in audit; log only template name and timestamp.",
            "Do not commit SMTP credentials; load from env vars validated by Zod schema.",
            "## Accessibility Anti-Patterns",
            "Do not skip keyboard navigation or focus indicators; all interactive elements must be accessible.",
            "Do not omit aria-labels on icon-only buttons or non-text elements.",
            "Do not ignore axe-core violations in tests; critical violations fail CI.",
            "## Testing Anti-Patterns",
            "Do not skip tests for new features, hooks, stores, schemas, or routes; automated tests are part of Definition of Done.",
            "Do not mock `useQuery` directly; use MSW 3 handlers for loading/success/error states. MSW 3 renamed `onUnhandledRequest` to `onUnhandledFrame`; the old option is ignored and unhandled requests pass silently. Use `server.listen({ onUnhandledFrame: 'error' })` and `server.boundary({ onUnhandledFrame: 'error' })`.",
            "Do not query components by implementation details or Tailwind classes; use `getByRole`, `getByLabelText`.",
            "Do not test unmodified shadcn/ui primitives in `packages/ui`.",
            "Do not hardcode strings in Playwright assertions; assert on translated text via i18n keys/es-CL.",
            "AI agents MUST NOT take, generate, or save ad hoc screenshots during `/speckit.implement`, demos, or pilots—not with Playwright, not with a browser, and not with scripts. Visual review of product work is performed by a human (revisión visual humana), except the opted-in fidelity baselines in `apps/web/e2e/visual/`. Playwright + axe-core gates, including computed Tailwind style verification, remain mandatory and MUST run without screenshots (`screenshot: 'off'`; no `toHaveScreenshot()` outside `apps/web/e2e/visual/`; no `page.screenshot()`).",
            "Do not skip `pnpm test:unit` and `pnpm typecheck` before finishing a task.",
            "### Tautological Test Anti-Pattern (CRITICAL)",
            "Do not write tests that only exercise helper functions, mocks, or constants defined within the test file itself.",
            "Every test MUST import and call production code from `src/`. Tests that pass without touching real implementation are worthless.",
            "Bad example: `const mockData = {...}; it('works', () => expect(mockData.id).toBe(1));` — this tests nothing.",
            "Good example: `import { ClientesService } from '../clientes.service.js'; it('returns client', async () => { const result = await service.findOne(1); expect(result).toBeDefined(); });`",
            "### MCP Test Anti-Pattern (CRITICAL)",
            "Do not mock MCP tool handlers. Use `connectMcpClient(app, { token })` from `@nestjs/mcp/testing` to call real tool implementations.",
            "Do not test 401 with `connectMcpClient` — it bypasses HTTP auth. Use supertest: `request(app.getHttpServer()).post('/api/v1/mcp').expect(401)`.",
            "Do not skip `accessibleBy()` filtering tests — verify users only see records they have permission to access.",
        ),
        expected_artifacts=(
            "## Monorepo Root",
            "`pnpm-workspace.yaml` with `apps/*` and `packages/*`; `pnpm-lock.yaml` committed.",
            "Root `package.json` with `packageManager: 'pnpm@X.Y.Z'` (exact) and `engines.node` `>=<Active LTS major>` from `https://nodejs.org/dist/index.json`.",
            "Mandatory `.nvmrc` with the exact Active LTS version from that index (first entry whose `lts` is not false). `@types/node`, CI, Docker, and the README use the same major.",
            "Corepack is not bundled on Node 25+. Do not write to `/usr`. Linux and macOS: `npm config set prefix ~/.local` (or nvm). Windows: nvm-windows or `npm config set prefix %USERPROFILE%\\.local`. Then `npm i -g corepack@latest && corepack enable` (or install the exact `pnpm@X.Y.Z` globally with that prefix).",
            "Shared TypeScript configuration and linting rules.",
            "Flat `eslint.config.js` with `eslint-plugin-boundaries` (`apps/api` and `apps/web` do not import each other; shared types and schemas live in `packages/contracts`), no Prisma in controllers or MCP tools, `process.env` only in the Zod `ConfigModule`, no `useEffect` outside `apps/web/src/shared/hooks/**`, and described `@ts-ignore` / justified `eslint-disable` comments. Disabling `no-explicit-any` stays forbidden.",
            "## Single Self-Verification Command",
            "Root script `pnpm verify` chains (deterministic, offline): `openapi:generate`, `api-client:generate`, es-CL i18n key validation, CASL permissions consistency test, `eslint` (boundaries), `madge --circular --exclude '**/generated/prisma/**'`, `tsc --noEmit`, unit/integration tests (including in-memory MCP client and axe-core).",
            "`pnpm audit` runs as a separate CI gate (requires network, can fail without code changes).",
            "## API (`apps/api`) — Modular Structure",
            "Each domain as a NestJS module under `src/modules/<domain>/` with:",
            "  - `<domain>.module.ts` — NestJS module with explicit exports",
            "  - `<domain>.controller.ts` — REST endpoints with `@ApiTags`, `@ApiOperation`, response decorators",
            "  - `<domain>.service.ts` — Business logic",
            "  - `<domain>.mcp.ts` — MCP tools (`@Tool`, `@Resource`, `@Prompt`) reusing domain service (optional per module)",
            "  - `dto/` — Zod schemas wrapped with `createZodDto()` for request/response; use `z.iso.datetime()` not `z.date()`",
            "  - `entities/` or `repositories/` — Prisma access layer; export `ExtendedPrismaClient` type",
            "  - `__tests__/` — Vitest unit tests including MCP tool tests via `connectMcpClient()` (`@nestjs/mcp/testing`)",
            "  - `index.ts` — Barrel exporting public API only",
            "  - `<domain>.permissions.ts` — Permission manifest: category, actions (code + description + optional `reserved: true`), optional field list",
            "Infrastructure modules: `PrismaModule`, `ConfigModule` (Zod env validation), `AuthModule` (`@nestjs/passport` + `@nestjs/jwt`, local login, refresh tokens, optional OIDC), `AuthzModule`, `AuditModule`, `MailModule`, `I18nModule`, `ClsModule` (nestjs-cls), `McpModule`.",
            "`AuthModule`: `JwtStrategy`, `JwtAuthGuard` (global), refresh token rotation with family/reuse detection, `UserIdentity` table for IdP linking, generic OIDC strategy (`openid-client`) for Google/Microsoft.",
            "`ClsModule`: AsyncLocalStorage for cross-cutting context (userId, clientId, origin, IP, requestId) populated by HTTP and MCP interceptors.",
            "`MailModule`: async email sending via SMTP (AWS SES), translatable templates, audit without PII.",
            "`I18nModule`: `nestjs-i18n` for translated error messages, Zod error map, locale resolution.",
            "`scripts/permissions-sync.ts` — run via `pnpm permissions:sync` on deploy/seed.",
            "Prisma schema with soft delete, authorization tables, audit tables; `prisma/migrations/`.",
            "OpenAPI per version (`openapi-v1.json`); Swagger UI at `/docs` (auth-protected in production).",
            "Health endpoints: `/health/live`, `/health/ready` via `@nestjs/terminus`.",
            "Vitest unit tests per module; e2e: REST via supertest, MCP via in-memory `connectMcpClient(app, { token })` + `client.callTool({ name, arguments })` (HTTP middleware/route guards do not run there—cover CSRF/throttling with supertest).",
            "Environment configuration with `.env.example` documenting all required variables.",
            "## Frontend (`apps/web`) — Modular Structure",
            "Each domain as a feature under `src/features/<domain>/` with: `components/`, `hooks/`, `api/`, `routes/`, `locales/` (i18n), `__tests__/`, `index.ts`.",
            "  - `locales/es-CL.json` (and `en.json` only when the spec requires it)",
            "  - Co-located tests: `*.test.tsx` for components, `*.store.test.ts` for Zustand, `use*.test.ts` for hooks (MSW, not mock useQuery)",
            "TanStack Router (file-based, type-safe, lazy-loaded); loaders use `queryClient.query(options)`; TanStack Query for all server state.",
            "TanStack Virtual MANDATORY for lists/tables with > 50 items on screen; TanStack Table for complex data grids.",
            "React Hook Form + `@hookform/resolvers/zod` with schemas from `packages/contracts`.",
            "Shared UI components in `packages/ui` (shadcn/ui + Tailwind CSS)—do NOT test unmodified primitives; language switcher in `apps/web/src/shared/`.",
            "Generated typed API client from OpenAPI via `pnpm --filter <apps/web package.json name> api-client:generate` (the package name, for example `@demo/web`, not the directory `web`).",
            "Testing: Vitest + React Testing Library + MSW + axe-core; Playwright E2E at `apps/web/e2e/*.spec.ts`. `screenshot`, `video`, and `trace` are `'off'`.",
            "AI agents MUST NOT take, generate, or save ad hoc screenshots during `/speckit.implement`, demos, or pilots—not with Playwright, not with a browser, and not with scripts. Visual review of product work is performed by a human (revisión visual humana), except the opted-in fidelity baselines in `apps/web/e2e/visual/`. Playwright + axe-core gates, including computed Tailwind style verification, remain mandatory and MUST run without screenshots (`screenshot: 'off'`; no `toHaveScreenshot()` outside `apps/web/e2e/visual/`; no `page.screenshot()`).",
            "Scripts: `pnpm test:unit` (Vitest), `pnpm typecheck` (`tsc --noEmit`)—both in `pnpm verify`.",
            "## Packages",
            "`packages/contracts` — Shared Zod schemas (single source); pagination and RFC 9457 error schemas; TypeScript types via `z.infer<typeof Schema>`. No `z.date()`—use `z.iso.datetime()`. Co-located `*.schema.test.ts` for each schema. Build to JavaScript and point `exports` at the compiled `.js` files so `@demo/contracts` (`.js` specifiers) loads from `node dist/main.js`.",
            "`packages/ui` is source-only: no `dist` build. `package.json` exports `./components/*` to `./src/components/*.tsx` and `./lib/*` to `./src/lib/*`. `components.json` aliases point at the workspace package (for example `@demo/ui/src/components`), not a bare `cn` package. After `shadcn add`, verify imports are `from '<ui-package>/lib/utils'` (or the local `src/lib/utils`) and that `radix-ui` is a direct dependency.",
        ),
        preferred_practices=(
            "## Validation",
            "Zod v4.2+ in `packages/contracts` is the SINGLE SOURCE OF TRUTH; validate both frontend (UX) and backend (authoritative).",
            "RFC 9457 for errors; frontend maps `errors` array to form fields via `setError()`.",
            "## Architecture",
            "Feature modules (not layers); repository pattern; events for cross-module; avoid circular deps.",
            "Constructor injection; singleton scope for MCP; global exception filter returning `{ code, message, requestId }`.",
            "## Database",
            "Prisma transactions for consistency; `prisma migrate` only (no `db push`); indexed columns.",
            "## Soft Delete",
            "Prisma Client extension for soft delete; `deletedAt DateTime?`, `deletedBy String?` (required when actor known).",
            "Partial unique indexes (`WHERE deletedAt IS NULL`); `restaurar` and `eliminar_permanente` permissions.",
            "## Auditing",
            "Append-only `AuditLog` (no update/delete); all CUD + auth + exports + MCP audited; PII masked; retention 90 days/1 year.",
            "## Performance",
            "p95 < 300 ms; slow query = > 100 ms; indexes on WHERE/ORDER BY; async heavy work; no N+1; short transactions.",
            "## Authorization",
            "`@Can('category:action')` on all endpoints/MCP; CASL `accessibleBy()` for lists; field-level filtering; test allowed+denied.",
            "## API",
            "One module per bounded context; MCP tools call services not Prisma; OpenAPI per version; events for cross-module.",
            "## Frontend",
            "Feature structure with i18n namespace; TanStack Router/Query/Table; Zustand for UI only; axe-core for a11y.",
            "Lazy-load routes; code-split heavy components; virtualize lists > 50 items; lazy images.",
            "## Monorepo",
            "`packages/contracts` for shared Zod; `madge --circular --exclude '**/generated/prisma/**'` + `openapi-diff` in CI; boundary enforcement.",
        ),
        plan_validation_checks=(
            "## Stack Boundaries",
            "Confirm monorepo: `apps/api` (NestJS), `apps/web` (React/Vite), `packages/contracts` (shared Zod).",
            "## Authentication",
            "Confirm `AuthModule` with `@nestjs/passport` + `@nestjs/jwt`; guard order: global `JwtAuthGuard` (`@Public()` opt-out) → `PermissionsGuard`.",
            "Confirm short-lived access token (~15 min) + rotating refresh token (hashed in DB, family/reuse detection) in HttpOnly + SameSite cookies (Secure + `__Host-` in production).",
            "Confirm throttler on `/auth/login` and `/auth/reset-password`; Argon2id for password hashing; generic login errors (i18n).",
            "Confirm MCP/machine clients use `Authorization: Bearer` validated by same `JwtStrategy`; same CASL rules apply.",
            "If IdP enabled: confirm generic OIDC strategy (`openid-client`), NOT `passport-azure-ad`; `UserIdentity` table links by `provider + providerSubject`, never email alone.",
            "Confirm auth audit events: login success/failure, refresh reuse, logout, identity link/unlink.",
            "Confirm auth unit tests (token rotation, reuse detection, OIDC callback with mock IdP) and Playwright E2E (local login/logout).",
            "## Stack Boundaries",
            "Confirm HttpOnly cookies with CSRF; global JwtAuthGuard; explicit CORS allowlist.",
            "## Validation",
            "Confirm Zod v4.2+ only; shared schemas in `packages/contracts`; backend `ZodValidationPipe` + `ZodSerializerInterceptor`; frontend `zodResolver`.",
            "Confirm NO `z.date()` in contracts—use `z.iso.datetime()` for UTC timestamps.",
            "Confirm RFC 9457 errors mapped to form fields; strict schemas; validation tests.",
            "## API",
            "Confirm `openapi-v1.json` generated via deterministic `pnpm --filter api openapi:generate`; `openapi-diff` blocks breaking changes vs main.",
            "Confirm server-side pagination (default 20, max 100); `accessibleBy()` filtering; explicit `select`; MCP calls services.",
            "## Authorization",
            "Confirm custom `AuthzModule` with `@Can('category:action')` + `PermissionsGuard` (NOT `@nestjs/authorization`); permission manifests per domain.",
            "Confirm reserved lifecycle actions (`restaurar`, `eliminar_permanente`) marked `reserved: true` in manifests to avoid CI unused-action failures.",
            "Confirm soft delete extension wraps where as `AND: [args.where ?? {}, { deletedAt: null }]` for safe CASL composition.",
            "## Cross-Cutting Context",
            "Confirm `nestjs-cls` (AsyncLocalStorage) populated by HTTP and MCP interceptors; `AuditModule` and soft-delete extension read from `ClsService`.",
            "## Auditing",
            "Confirm append-only `AuditLog`; all CUD + auth + exports audited; PII masked; retention documented (audit 1 year, logs 90 days).",
            "Reject features without audit trail.",
            "## Performance",
            "Confirm no N+1; explicit `select`; indexes; async heavy work; short transactions; slow query logging > 100 ms.",
            "## Frontend",
            "Confirm features under `src/features/<domain>/` with the locales the spec requires (es-CL by default; `en` only if the spec says so), TanStack Router/Query/Table, Zustand UI-only.",
            "Confirm `/speckit.plan` resolved any locale contradiction between this stack context and `spec.md` inside MAS Stack Validation.",
            "Confirm TanStack Virtual for lists/tables > 50 items; lazy routes; code-split heavy components.",
            "Confirm shadcn/ui initialized: `packages/ui/components.json` and `apps/web/components.json` exist; primitives in `packages/ui/src/components/`.",
            "Confirm NO reimplemented primitives—all UI components use shadcn/ui from `packages/ui`, not raw Tailwind recreations.",
            "Confirm `apps/web/src/index.css` includes `@source` directive pointing to `packages/ui/src` (required for Tailwind 4 to generate classes for shared primitives).",
            "Confirm at least one Playwright spec verifies computed styles (e.g., button background not transparent, table cell padding > 0) to catch CSS generation failures.",
            "## i18n and a11y",
            "Confirm es-CL is default locale; CI validates all keys exist in es-CL; no hardcoded strings; `nestjs-i18n` for API errors.",
            "Confirm axe-core in tests; WCAG 2.1 AA compliance; fail CI on critical violations.",
            "## Frontend Testing (Definition of Done)",
            "Confirm every feature, hook, store, schema, or route has co-located automated tests.",
            "Confirm Zod schemas in `packages/contracts` have `*.schema.test.ts` covering valid, invalid, and edge cases.",
            "Confirm Zustand stores have `*.store.test.ts`; TanStack Query hooks tested with MSW (not mocked `useQuery`).",
            "Confirm component tests use `getByRole`/`getByLabelText`, not implementation details or Tailwind classes.",
            "Confirm no tests for unmodified shadcn/ui primitives in `packages/ui`.",
            "Confirm Playwright E2E at `apps/web/e2e/*.spec.ts` for critical flows; assert on translated text via i18n keys/es-CL.",
            "Confirm `playwright.config.ts` sets `screenshot`, `video`, and `trace` to `'off'`; no `page.screenshot()`, `toHaveScreenshot()`, or image snapshots in test code.",
            "Confirm AI agents MUST NOT take, generate, or save ad hoc screenshots during `/speckit.implement`, demos, or pilots—not with Playwright, not with a browser, and not with scripts. Visual review of product work is performed by a human (revisión visual humana), except the opted-in fidelity baselines in `apps/web/e2e/visual/`. Playwright + axe-core gates, including computed Tailwind style verification, remain mandatory and MUST run without screenshots (`screenshot: 'off'`; no `toHaveScreenshot()` outside `apps/web/e2e/visual/`; no `page.screenshot()`).",
            "## Single Verification Command",
            "Confirm `pnpm verify` script exists and chains (deterministic, offline): openapi:generate, api-client:generate, es-CL i18n validation, CASL consistency, eslint, madge, `pnpm typecheck` (`tsc --noEmit`), `pnpm test:unit` (Vitest + MSW + axe-core).",
            "Confirm `pnpm audit` runs as separate CI gate (not in `pnpm verify`).",
            "## No Any Gate (TypeScript Strict Mode)",
            "Confirm ESLint config uses `strictTypeChecked` (or `recommendedTypeChecked` + explicit `no-unsafe-*: 'error'`) with `parserOptions.projectService`.",
            "Confirm `@typescript-eslint/no-explicit-any` is set to `'error'` — NOT `'off'` or `'warn'`.",
            "Confirm `eslint.config.js` (not `.eslintrc.cjs`) uses `eslint-plugin-boundaries` so `apps/api` and `apps/web` do not import each other, `apps/api` does not import `@demo/ui`, and `packages/contracts` does not import an app. Shared types and schemas go in `packages/contracts`.",
            "Confirm controllers and MCP tools do not touch Prisma; the domain service owns the query.",
            "Confirm `process.env` and `requiredEnv` are read only in `apps/api/src/config` (Nest `ConfigModule` with Zod) plus `prisma.config.ts`, `prisma/database-url.ts`, scripts, and e2e configs. A new variable is added to that module and `.env.example`.",
            "Confirm product code does not call `useEffect` outside `apps/web/src/shared/hooks/**`. Server state goes through TanStack Query.",
            "Confirm `@ts-ignore` and `@ts-expect-error` include a description, and `eslint-disable` includes a justification or ticket. Disabling `no-explicit-any` is still forbidden.",
            "Confirm ESLint ignores only generated files: `routeTree.gen.ts`, `generated/prisma/**`, `dist/**`. Commit `apps/web/src/routeTree.gen.ts` (TanStack Router requires it for `tsc --noEmit` on a clean clone). Do not list it in `.gitignore`.",
            "**Verification gate (must pass before merge):**",
            "```bash",
            "# Search for any usage in apps and packages (excluding generated)",
            "rg -n ': any|as any|<any>' apps packages --glob '!**/generated/**' --glob '!**/routeTree.gen.ts' --glob '!**/dist/**'",
            "# Must return EMPTY (no matches)",
            "",
            "# Search for eslint-disable of no-explicit-any",
            "rg -n 'eslint-disable.*no-explicit-any' apps packages",
            "# Must return EMPTY (no matches)",
            "```",
            "**If any matches are found, the implementation is NOT complete.**",
            "Common fixes for `any`:",
            "  - Prisma JSON fields: use `Prisma.InputJsonValue` or `Prisma.JsonValue`",
            "  - Unknown API responses: define a Zod schema and infer the type",
            "  - Event handlers: use proper React event types (`React.ChangeEvent<HTMLInputElement>`)",
            "  - Generic callbacks: use generics or `unknown` with type guards",
            "## Mandatory Auth Phase (tasks.md MUST include this when AuthModule is absent)",
            "If the repository has no `AuthModule`, `/speckit.tasks` adds a blocking auth phase before user stories: login, HttpOnly + SameSite cookies (Secure + `__Host-` in production), CSRF, rotating refresh tokens with reuse detection, roles, and a user seed. `/speckit.analyze` marks the absence of that phase CRITICAL.",
            "## pnpm verify tasks (required)",
            "`tasks.md` MUST include tasks for `openapi:generate`, `api-client:generate`, and `scripts/check-casl.ts`, and `pnpm verify` MUST run all three. The CASL check walks the TypeScript AST (not regex) and MUST run on the latest TypeScript 5.x stable (the `typescript@5` dist-tag, 5.9.3). TypeScript 7's package root does not export `createSourceFile`; do not point this script at TypeScript 7. `@Tool({ name, scopes })` reads `scopes` from that options object and still accepts a second argument object. A `@Tool` without `scopes` fails when the handler has `@Can`. Every HTTP handler has `@Can`, `@Public`, or `@Authenticated`. `@Public()` is for routes with no session (login, refresh, health). `@Authenticated()` is a valid access token and no CASL permission (logout, me, and session-only feature reads). `@Can('category:action')` is for permission-gated feature routes. MCP tools still require `@Can` and scopes that include that permission; `@Authenticated` does not satisfy a tool. Undeclared permissions fail, and manifest actions other than `reserved: true` are used. Negative fixtures for an HTTP handler missing all three, an MCP tool without `@Can`, misaligned MCP scopes, a tool without scopes, and an unused action must fail the check.",
            "## nestjs-zod RFC 9457 filter",
            "`ZodValidationException.getZodError()` returns `unknown`. Narrow with `value instanceof ZodError` before mapping issues to RFC 9457 `errors`. Do not annotate the result as `any`.",
            "## Playwright (tasks.md MUST include this)",
            "Install browsers with `pnpm exec playwright install --with-deps chromium`. `globalSetup` runs `prisma migrate deploy`, truncates, and seeds a dedicated e2e database (not `migrate reset`). A setup project writes `storageState` per role. `webServer` uses ports that do not collide with the dev servers. A recorded port pair is reused only when both ports are free or both servers still answer. A port that is occupied and does not answer is discarded, so a second Playwright run does not attach to a dead listener. `screenshot: 'off'`. Axe helper waits for `document.getAnimations()` to finish before `analyze()` so entrance animations do not false-fail contrast.",
            "## Mandatory Setup Tasks (tasks.md MUST include these)",
            "/speckit-analyze runs before implement and is read-only. A missing `.nvmrc` is not by itself CRITICAL. Flag as CRITICAL a `tasks.md` that has no setup task creating `.nvmrc` with the exact Active LTS from `https://nodejs.org/dist/index.json`. When `.nvmrc` already exists, flag CRITICAL only if its major differs from that Active LTS.",
            "/speckit-analyze MUST flag as CRITICAL any tasks.md missing the following setup tasks:",
            "### shadcn/ui Initialization (CRITICAL)",
            "  - Add the `shadcn` package as a direct dependency of `packages/ui` and `apps/web` (latest stable). `apps/web/src/index.css` imports `shadcn/tailwind.css`, which Node resolves from that package. `shadcn init` alone does not install primitives",
            "  - Initialize with `shadcn init --yes` (non-interactive) in BOTH `packages/ui` and `apps/web`",
            "  - Verify `components.json` exists at `packages/ui/components.json` AND `apps/web/components.json`",
            "  - Primitives installed to `packages/ui/src/components/`, exported by the package, consumed by `apps/web`",
            "  - `shadcn init` and `shadcn add` MUST be non-interactive. Prefer a committed `components.json` (aliases `@demo/ui` / `src/components`, never a path that nests `src/src`) and then `shadcn add button input label card badge dialog select dropdown-menu table skeleton form --yes --overwrite`. If the CLI still asks a question, the step fails",
            "  - Post-step: run `scripts/check-shadcn.mjs`. It exits 1 when any source file contains `src/src`, imports from the package `cn` (`from \"cn\"`), or when `components.json` aliases do not point at the workspace UI package. A prompt on stdout is also a failure",
            "  - Install base primitives: Button, Input, Label, Card, Badge, Dialog, Select, DropdownMenu, Table, Skeleton, Form",
            "  - MUST NOT reimplement these primitives with raw Tailwind—use shadcn/ui components from `packages/ui`",
            "  - Task example: 'Initialize shadcn/ui in packages/ui and apps/web; install base primitives (Button, Input, Card, Dialog, Table, etc.)'",
            "### Tailwind 4 @source Configuration (CRITICAL)",
            "  - `apps/web/src/index.css` MUST include `@import 'tw-animate-css'`, `@import 'shadcn/tailwind.css'`, `@theme inline`, and `@source '../../../packages/ui/src'`",
            "  - Without `@source`, classes used only in `packages/ui` are NOT generated—UI renders unstyled",
            "  - `--destructive` MUST meet WCAG 2.1 AA (red 700 / oklch equivalent). Do not enable sonner `richColors`",
            "  - `packages/ui` stays source-only (`exports` to `./src/...`); `components.json` aliases use the workspace package name; after shadcn add, `cn` is not imported from the npm package `cn`, and `radix-ui` is a dependency",
            "  - Verify after build: classes like `bg-primary` from `packages/ui` appear in compiled CSS",
            "  - Task example: 'Configure Tailwind 4 @theme inline, tw-animate-css, shadcn/tailwind.css, and @source for packages/ui/src'",
            "### Playwright Style Verification (CRITICAL)",
            "  - At least one Playwright spec MUST verify computed styles to catch CSS generation failures",
            "  - Test that Button background is not transparent, Table cell padding > 0, Card has border/shadow",
            "  - This catches @source misconfigurations that pass all other gates but produce unstyled UI",
            "  - Task example: 'Add Playwright spec verifying computed styles (button background, cell padding) to catch CSS failures'",
            "### TanStack Router Setup",
            "  - File-based routing with `@tanstack/router-plugin` in `vite.config.ts`",
            "  - `validateSearch` with Zod schema for typed, validated search params",
            "  - Loaders call `queryClient.query(options)`, not deprecated `ensureQueryData` or `prefetchQuery`",
            "  - Task example: 'Configure TanStack Router with file-based routes, Zod validateSearch, and queryClient.query loaders'",
            "### Vitest + SWC for NestJS ESM",
            "  - `vitest.config.ts` with `unplugin-swc` for decorator metadata emission",
            "  - `decoratorMetadata: true` in SWC config (required for NestJS DI)",
            "  - Task example: 'Configure Vitest with unplugin-swc and decoratorMetadata for NestJS 12 ESM tests'",
            "### Playwright + axe-core with webServer",
            "  - `playwright.config.ts` with `webServer` array starting both API and Web",
            "  - axe-core integration via `@axe-core/playwright` for a11y testing",
            "  - `screenshot: 'off'`, `video: 'off'`, `trace: 'off'`",
            "  - AI agents MUST NOT take, generate, or save ad hoc screenshots during `/speckit.implement`, demos, or pilots—not with Playwright, not with a browser, and not with scripts. Visual review is performed by a human (revisión visual humana)",
            "  - Playwright + axe-core gates, including computed Tailwind style verification, remain mandatory and MUST run without screenshots (`screenshot: 'off'`; no `toHaveScreenshot()`; no `page.screenshot()`)",
            "  - Task example: 'Configure Playwright with webServer (API + Web), axe-core, and no screenshots; visual review is human (revisión visual humana)'",
            "### MCP E2E Tests",
            "  - E2E tests using `connectMcpClient(app, { token })` from `@nestjs/mcp/testing`",
            "  - HTTP (supertest): no token → 401 with `WWW-Authenticate: Bearer`; `@Tool({ scopes })` without that scope → 403 `insufficient_scope`",
            "  - `connectMcpClient`: `@Can()` denial returns `{ isError: true }` and does not reject the promise; success returns data filtered by `accessibleBy().ofType()`",
            "  - Task example: 'Add MCP tests: HTTP 401 and 403 insufficient_scope, plus connectMcpClient isError for @Can denials'",
            "### pnpm audit Gate",
            "  - CI job running `pnpm audit --audit-level=high`",
            "  - Block on high and critical vulnerabilities in production deps",
            "  - Dev-only exceptions documented in `.audit-exceptions.json`",
            "  - Task example: 'Add pnpm audit CI gate blocking on high/critical vulnerabilities'",
            "## Mandatory test minimums (CRITICAL — tasks, analyze, implement)",
            "`tasks.md` MUST contain, and `/speckit.implement` MUST run, all of the following. `/speckit.analyze` marks **CRITICAL** when any bullet is missing from `tasks.md`. Implementation is not complete until the commands have been run and the counts below are met. A handful of unit tests plus one Playwright spec is not enough.",
            "### API e2e against real Postgres",
            "Supertest against the compiled API (`start:e2e` / `node dist/main.js`) with `DATABASE_URL` pointing at PostgreSQL. Prisma is not mocked.",
            "Minimum: at least one e2e test per REST endpoint, plus these cases somewhere in the API e2e suite: unauthenticated request returns 401; a CASL denial returns 403; refresh-token rotation rejects reuse of the previous refresh token; a throttled login returns 429.",
            "### MCP e2e against real Postgres",
            "Minimum: at least one e2e per MCP tool. Missing or invalid Bearer returns 401 with `WWW-Authenticate: Bearer` (supertest). A token whose scopes omit the tool's permission returns 403 `insufficient_scope` or a `connectMcpClient` result with `isError: true`. A token with the required scope succeeds. The same Postgres database is used.",
            "### Playwright and axe per user story",
            "Minimum: at least one Playwright spec per user story in `spec.md`, each calling axe-core. `screenshot`, `video`, and `trace` are `'off'`. No screenshot files, no `toHaveScreenshot()`, no `page.screenshot()`.",
            "### Unit tests",
            "Minimum: at least one unit test file for each domain service, each guard (`JwtAuthGuard`, `PermissionsGuard`, `ThrottlerGuard` registration), and each CASL policy/ability builder. Tests import production code from `src/`.",
            "`/speckit.implement` MUST run, and keep the output: API e2e (`pnpm --filter <api> test:e2e` or the script that launches supertest against Postgres), MCP e2e, `pnpm exec playwright test`, and `pnpm test:unit`. Declaring the feature done without those runs is forbidden.",
            "## Gates Are NOT Optional (merge blockers)",
            "A task/PR CANNOT be declared 'done' or merged while any gate is 'pending' or 'failing':",
            "  - Playwright E2E tests MUST pass (use `webServer` to start API + Web)",
            "  - MCP e2e tests MUST pass (401/403/filtered data scenarios)",
            "  - `pnpm audit` MUST pass (no high/critical in production deps)",
            "  - `pnpm verify` MUST pass (lint, typecheck, unit tests)",
            "  - Version check MUST pass (no package below minimum major version)",
            "  - **Skipped tests count MUST be 0** (see below)",
            "  - **No `any` gate MUST pass** (see 'No Any Gate' section above)",
            "If a gate requires servers, configure `playwright.config.ts` webServer or use docker-compose in CI.",
            "NEVER skip gates with 'will fix later' — gates are part of Definition of Done.",
            "### No Skipped Tests Rule (CRITICAL)",
            "**No test can remain `.skip`, `.todo`, `.only`, `xit`, or `xdescribe` when closing a gate.**",
            "  - Tests marked as skipped indicate incomplete work or broken functionality",
            "  - `/speckit-implement` MUST report the skipped test count and FAIL if > 0",
            "  - Fix the root cause (e.g., env vars not set before module import) instead of skipping",
            "  - The only exception is a documented, time-boxed skip with a linked issue (rare)",
            "**Implement verification**: Before declaring complete, run tests and check summary:",
            "```bash",
            "pnpm test:unit 2>&1 | grep -E 'skipped|todo'",
            "# Must show: 0 skipped, 0 todo",
            "```",
            "If tests are skipped due to env var issues, use `setupFiles` in vitest.config.ts to set vars BEFORE module import.",
            "## Test Quality Checks (/speckit-analyze MUST flag violations)",
            "**Tautological tests**: Flag as CRITICAL any test file where all `it()` blocks only exercise functions/constants defined within that same test file. Every test MUST import production code from `src/`.",
            "**MCP test structure**: Flag as CRITICAL any MCP test that:",
            "  - Mocks the tool handler instead of calling through `connectMcpClient`",
            "  - Tests 401 without supertest on HTTP endpoint (connectMcpClient bypasses HTTP auth)",
            "  - Does not verify `accessibleBy()` filtering returns only permitted records",
            "## Version Compliance (/speckit-implement MUST verify)",
            "Before completing implementation, run `pnpm list` and compare against Minimum Required Major Versions table:",
            "  - @nestjs/core >= 12, prisma >= 7, zod >= 4, react >= 19",
            "  - @casl/ability >= 7, @tanstack/react-table >= 9, @tanstack/react-router >= 1, @tanstack/react-query >= 5, madge >= 8",
            "FAIL implementation if any package is below minimum. Do NOT downgrade to 'fix' peer dependency warnings.",
            "## shadcn/ui Verification (/speckit-implement MUST verify)",
            "Before completing implementation, verify shadcn/ui is properly initialized in the monorepo:",
            "```bash",
            "# components.json MUST exist in BOTH packages/ui and apps/web",
            "test -f packages/ui/components.json && test -f apps/web/components.json || echo 'FAIL: components.json missing - run shadcn init in packages/ui AND apps/web'",
            "",
            "# Primitives MUST exist in packages/ui/src/components/",
            "ls packages/ui/src/components/*.tsx 2>/dev/null | head -5 || echo 'FAIL: no shadcn components in packages/ui'",
            "```",
            "FAIL implementation if `components.json` is missing from either location or no primitives exist in `packages/ui/src/components/`.",
            "FAIL if code reimplements shadcn primitives (Button, Input, Dialog, Card, Table, Badge, Select) with raw Tailwind instead of importing from `packages/ui`.",
            "## Tailwind 4 @source Verification (/speckit-implement MUST verify)",
            "Before completing implementation, verify Tailwind 4 is configured to scan `packages/ui`:",
            "```bash",
            "# @source directive MUST exist in apps/web entry CSS",
            "rg -q '@source.*packages/ui' apps/web/src/index.css || echo 'FAIL: @source missing - add @source directive for packages/ui/src'",
            "",
            "# After build, verify classes from packages/ui are in output",
            "WEB_PKG=$(node -e \"process.stdout.write(require('./apps/web/package.json').name)\")",
            "pnpm --filter \"$WEB_PKG\" build && rg -q 'bg-primary' apps/web/dist/assets/*.css || echo 'FAIL: packages/ui classes not in build output'",
            "```",
            "FAIL implementation if `@source` directive is missing or `packages/ui` classes are not in the build output.",
            "## Playwright Style Verification (/speckit-implement MUST verify)",
            "Before completing implementation, verify at least one Playwright spec tests computed styles:",
            "```bash",
            "# Search for getComputedStyle or style assertions in Playwright specs",
            "rg -q 'getComputedStyle|toHaveCSS|backgroundColor|padding' apps/web/e2e/*.spec.ts || echo 'FAIL: no Playwright spec verifies computed styles'",
            "```",
            "FAIL implementation if no Playwright spec verifies computed styles (catches CSS generation failures that pass all other gates).",
            "AI agents MUST NOT take, generate, or save ad hoc screenshots during `/speckit.implement`, demos, or pilots—not with Playwright, not with a browser, and not with scripts. Visual review of product work is performed by a human (revisión visual humana), except the opted-in fidelity baselines in `apps/web/e2e/visual/`. Playwright + axe-core gates, including computed Tailwind style verification, remain mandatory and MUST run without screenshots (`screenshot: 'off'`; no `toHaveScreenshot()` outside `apps/web/e2e/visual/`; no `page.screenshot()`).",
            "## Prisma ESM Configuration Verification (/speckit-implement MUST verify)",
            "Before completing implementation, verify Prisma generator is correctly configured for ESM:",
            "```bash",
            "# importFileExtension MUST be in prisma/schema (base.prisma)",
            "rg -q 'importFileExtension' apps/api/prisma/schema/*.prisma || echo 'FAIL: importFileExtension missing from Prisma generator config'",
            "",
            "# NO post-processing scripts for imports",
            "ls apps/api/scripts/*fix*import* 2>/dev/null && echo 'FAIL: found import-fixing script - delete it and fix generator config instead'",
            "ls scripts/*fix*import* 2>/dev/null && echo 'FAIL: found import-fixing script - delete it and fix generator config instead'",
            "",
            "# build script MUST be plain 'nest build'",
            "jq -r '.scripts.build' apps/api/package.json | grep -qx 'nest build' || echo 'FAIL: build script must be exactly \"nest build\"'",
            "",
            "# compiled client MUST land at dist/generated/prisma/client.js (rootDir src)",
            "test -f apps/api/dist/generated/prisma/client.js || echo 'FAIL: expected dist/generated/prisma/client.js after nest build'",
            "",
            "# dev script MUST NOT include build step",
            "jq -r '.scripts.dev' apps/api/package.json | grep -qv 'build' || echo 'FAIL: dev script must not include build step (use nest start --watch)'",
            "```",
            "FAIL implementation if `importFileExtension` is missing, import-fixing scripts exist, or scripts are misconfigured.",
        ),
        likely_project_shape=(
            "## Monorepo Root",
            "`pnpm-workspace.yaml` (`apps/*`, `packages/*`); `pnpm-lock.yaml` committed; `packageManager: pnpm@X.Y.Z`; Corepack via `npm i -g corepack@latest && corepack enable` because Node 25+ does not bundle it.",
            "Mandatory `.nvmrc` (exact Active LTS from `https://nodejs.org/dist/index.json`) and the same major in `engines`, `@types/node`, CI, Docker, and the README.",
            "`pnpm verify` script chains all offline validation steps; CI runs `pnpm verify` + `pnpm audit` (separate job) + semgrep + gitleaks.",
            "`Dockerfile` multi-stage non-root; `docker-compose.yml` for local PostgreSQL + Mailpit.",
            "## API (`apps/api/`)",
            "`src/modules/<domain>/` — controller, service, DTOs (Zod), MCP tools, permissions manifest (`reserved: true` for lifecycle), repository, tests, `index.ts` barrel.",
            "`src/common/` — `PrismaModule` (exports `ExtendedPrismaClient`), `ConfigModule` (Zod env), `AuthModule` (`@nestjs/passport` + `@nestjs/jwt`, `JwtAuthGuard`, refresh tokens with family/reuse detection, `UserIdentity` for IdP linking), `AuthzModule` (custom `@Can()` + `PermissionsGuard`), `AuditModule`, `MailModule`, `I18nModule`, `ClsModule` (nestjs-cls), `HealthModule`, `McpModule`.",
            "`/health/live` (liveness), `/health/ready` (readiness) via `@nestjs/terminus`.",
            "`prisma/` — schema with soft delete + authz tables; `migrations/` run `prisma migrate deploy` pre-deploy.",
            "`openapi-v1.json` via `pnpm --filter api openapi:generate`; Swagger at `/docs` (auth-protected in prod).",
            "nestjs-pino structured JSON logs with correlationId; PII redaction (password, token, secret, rut, email, card data).",
            "## Frontend (`apps/web/`)",
            "`src/features/<domain>/` — `components/`, `hooks/`, `api/`, `routes/`, `locales/es-CL.json` (plus `en.json` only if the spec requires it), `__tests__/`, `index.ts`.",
            "Co-located tests: `*.test.tsx` (RTL + MSW), `*.store.test.ts` (Zustand), `use*.test.ts` (hooks with MSW).",
            "`src/shared/` — App shell and layout only (e.g. language switcher); NOT for shadcn/ui components (those live in `packages/ui`).",
            "i18next + react-i18next namespaces per feature; `Intl` API for dates/numbers; TanStack Virtual for lists > 50 items.",
            "`e2e/*.spec.ts` — Playwright E2E with axe-core; assert on translated text via i18n keys/es-CL, not hardcoded strings.",
            "Scripts: `pnpm test:unit` (Vitest), `pnpm typecheck` (tsc --noEmit); API client via `pnpm --filter <package name from apps/web/package.json> api-client:generate`.",
            "## Packages",
            "`packages/contracts/` — Shared Zod schemas (single source of truth); pagination, RFC 9457 errors; only coupling point. No `z.date()`—use `z.iso.datetime()`. Co-located `*.schema.test.ts`.",
            "`packages/ui/` — source-only shadcn/ui (`exports` to `./src/components/*.tsx`) + shared Tailwind config (do NOT test unmodified primitives).",
        ),
        default_product_locale="es-CL",
    ),
}


_COMMON_EXCLUDES = (
    "vendor/",
    "node_modules/",
    "composer.lock",
    "pnpm-lock.yaml",
    "package-lock.json",
    ".specify/",
    ".github/pull_request_template.md",
    ".github/PULL_REQUEST_TEMPLATE/",
    ".github/workflows/commits.yml",
    ".github/workflows/conventional-commits.yml",
    ".github/workflows/pr-hygiene.yml",
    ".github/workflows/security.yml",
)

_MOODLE3_CORE = tuple(
    f"public_html/{name}/"
    for name in (
        "lib", "admin", "course", "enrol", "grade", "user", "login", "question",
        "repository", "cache", "cohort", "comment", "completion", "calendar",
        "blog", "backup", "auth", "webservice", "search", "message", "filter",
        "editor",
    )
)

_MOODLE5_CORE = tuple(item.replace("public_html/", "public/") for item in _MOODLE3_CORE)


def _apply_hygiene_profiles() -> None:
    profiles: dict[str, dict[str, object]] = {
        "cakephp2-mysql": {
            "test_globs": ("*Test.php", "*/Test/*", "*/tests/*"),
            "size_excludes": _COMMON_EXCLUDES,
            "data_paths": ("webroot/files/", "app/tmp/", "tmp/"),
            "hygiene_tools": (
                "phpcs (.specify/templates/phpcs.xml: CakePHP 2 conventions plus the compatible PSR-12 rules) blocks findings on added lines (check-static.sh).",
                "PHPMD (stack ruleset) and jscpd must run on the diff; their findings are informational.",
                "Semgrep mas-cake-auth and mas-user-id-permission block.",
            ),
            "hygiene_legacy": True,
            "hygiene_harness": False,
            "clean_code_mode": "info",
            "clean_langs": ("php",),
            "entrypoint_kind": "cake",
            "static_gates": ("phpcs",),
        },
        "moodle3": {
            "test_globs": ("*Test.php", "*/tests/*", "*_test.php"),
            "size_excludes": _COMMON_EXCLUDES + ("moodle-core/",) + _MOODLE3_CORE,
            "data_paths": ("moodledata/",),
            "hygiene_tools": (
                "phpcs (.specify/templates/phpcs.xml: moodle-extra from moodle-cs plus MAS additions) blocks findings on added lines (check-static.sh).",
                "PHPMD (stack ruleset) and jscpd must run on the diff; their findings are informational.",
                "New entry PHP calls require_login() or declares mas-hygiene: public.",
            ),
            "hygiene_legacy": True,
            "hygiene_harness": False,
            "clean_code_mode": "info",
            "clean_langs": ("php",),
            "entrypoint_kind": "moodle",
            "static_gates": ("phpcs",),
        },
        "moodle5-plugin": {
            # The repo is the plugin: tests/ sits at the root, so "*/tests/*" alone misses it.
            "test_globs": ("*Test.php", "tests/*", "*/tests/*", "*_test.php"),
            "size_excludes": _COMMON_EXCLUDES + ("moodle-core/",),
            "data_paths": ("moodledata/",),
            "hygiene_tools": (
                "phpcs (.specify/templates/phpcs.xml: moodle-extra from moodle-cs, the standard moodle-plugin-ci runs, plus MAS additions) blocks findings on added lines (check-static.sh).",
                "thirdpartylibs.xml is required when third-party libraries are vendored.",
                "PHPMD (stack ruleset) and jscpd must run and block new findings against .specify/clean-baseline.txt.",
            ),
            "hygiene_legacy": False,
            "hygiene_harness": True,
            "clean_code_mode": "block",
            "clean_langs": ("php",),
            "entrypoint_kind": "moodle",
            "static_gates": ("phpcs",),
        },
        "moodle5-portal": {
            "test_globs": ("*Test.php", "*/tests/*", "*_test.php"),
            "size_excludes": _COMMON_EXCLUDES + ("moodle-core/",) + _MOODLE5_CORE,
            "data_paths": ("moodledata/",),
            "hygiene_tools": (
                "phpcs (.specify/templates/phpcs.xml: moodle-extra from moodle-cs plus MAS additions) blocks findings on added lines of own plugins (check-static.sh).",
                "A core upgrade is its own pull request, with no functional edits.",
                "PHPMD (stack ruleset) and jscpd must run and block new findings against the baseline.",
            ),
            "hygiene_legacy": False,
            "hygiene_harness": True,
            "clean_code_mode": "block",
            "clean_langs": ("php",),
            "entrypoint_kind": "moodle",
            "static_gates": ("phpcs",),
        },
        "laravel-inertia-react": {
            "test_globs": ("tests/*", "*.test.ts", "*.test.tsx", "*.spec.ts"),
            # resources/js/components/ui/ is shadcn-generated code, not written by the team. The Laravel starter's
            # auth/settings pages and its auth tests are also scaffolding that ships with the starter kit (B17).
            "size_excludes": _COMMON_EXCLUDES + (
                "public/build/",
                "resources/js/components/ui/",
                "resources/js/pages/auth/",
                "resources/js/pages/settings/",
                "tests/Feature/Auth/",
            ),
            "data_paths": ("storage/app/",),
            "hygiene_tools": (
                "Larastan (PHPStan level 6, phpstan.neon.dist) blocks; phpstan-baseline.neon lists only inherited code and may only shrink (check-static.sh).",
                "tsc --noEmit on tsconfig.json blocks (check-static.sh). Pint and ESLint on touched files.",
                "Pest or PHPUnit plus Vitest. No gate measures diff coverage on this stack; untested code is caught by check-tests-in-diff (more than 300 production lines without tests blocks).",
                "PHPMD (stack ruleset) on PHP, ESLint sonarjs (TypeScript parser) on the front, and jscpd must run and block new findings.",
            ),
            "hygiene_legacy": False,
            "hygiene_harness": True,
            "clean_code_mode": "block",
            "clean_langs": ("php", "js"),
            "entrypoint_kind": "none",
            "static_gates": ("larastan", "tsc"),
            "tsc_projects": ("tsconfig.json",),
        },
        "nestjs-react": {
            "test_globs": ("*.spec.ts", "*.test.ts", "*.e2e.ts"),
            # scripts/, eslint/ and the root lint/dependency-cruiser configs are kit tooling: the stack's
            # ESLint already ignores them, so the size and clean-code gates (jscpd) do not count them either.
            "size_excludes": _COMMON_EXCLUDES
            + (
                "openapi.json",
                "api-snapshots/",
                "src/generated",
                "scripts/",
                "eslint/",
                "eslint.config.js",
                ".dependency-cruiser.cjs",
                ".dependency-cruiser.fixtures.cjs",
            ),
            "data_paths": ("uploads/",),
            "hygiene_tools": (
                "Existing nest gates stay in force: diff coverage, gitleaks, Semgrep, jscpd.",
                "check-clean-diff always runs ESLint (eslint.clean.config.mjs = the project's eslint.config.js) on changed api and web files.",
                "CODEOWNERS covers auth, throttle, casl, and uploads.",
                "Pull request titles do not use the Merge exemption.",
            ),
            "hygiene_legacy": False,
            "hygiene_harness": True,
            "production_branch": "main",
            "integration_refs": ("*",),
            "clean_code_mode": "block",
            "clean_langs": ("ts",),
            "entrypoint_kind": "none",
            "clean_prerequisites": (
                "apps/api/src/generated/prisma => node scripts/ensure-prisma-client.mjs",
                "packages/contracts/dist/index.d.ts => pnpm --filter @demo/contracts build",
            ),
        },
    }
    for stack_id, fields in profiles.items():
        MAS_STACKS[stack_id] = replace(MAS_STACKS[stack_id], **fields)


_apply_hygiene_profiles()


def yaml_quote(value: str) -> str:
    """Quote a YAML scalar so globs such as ``*.php`` stay strings."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


# Paths the security gate never scans: kit copies, dependencies, and build output.
SECURITY_EXCLUDES = (
    ".specify", "node_modules", "vendor", "moodle-core", "storage",
    "bootstrap/cache", "public/build", "dist", "coverage", "*.min.js",
)


# Shared starter files per stack (check-shared-files, warning only). Feature code
# lives in its own module; these change only for wiring. Plain route/module
# registration files (routes/web.php, app.module.ts, feature-routes.ts) are left
# out on purpose: every feature touches them.
_MOODLE_SHARED_GLOBS = ("config.php", "public/config.php", "theme/*", "*/theme/*")
SHARED_GLOBS: dict[str, tuple[str, ...]] = {
    "cakephp2-mysql": (
        "app/Config/core.php", "app/Config/bootstrap.php", "app/Config/database.php*",
        "app/Controller/AppController.php", "app/Model/AppModel.php",
        "app/View/Layouts/*", "app/View/Pages/*", "app/webroot/*",
    ),
    "laravel-inertia-react": (
        "app/Http/Controllers/Auth/*", "app/Http/Middleware/*", "bootstrap/app.php", "config/*",
        "resources/js/pages/auth/*", "resources/js/pages/settings/*", "resources/js/layouts/*",
        "resources/js/components/ui/*", "resources/js/pages/welcome.tsx",
        "vite.config.ts", "tsconfig.json", "package.json", "composer.json",
    ),
    "nestjs-react": (
        "apps/api/src/modules/auth/*", "apps/api/src/main.ts", "apps/api/src/http.ts", "apps/api/src/config/*",
        "apps/web/src/shell/*", "apps/web/src/shared/*", "packages/*", "scripts/*", "eslint/*",
        "eslint.config.js", "tsconfig*.json", "package.json", "apps/*/package.json", "pnpm-workspace.yaml",
    ),
    "moodle3": _MOODLE_SHARED_GLOBS,
    "moodle5-plugin": _MOODLE_SHARED_GLOBS,
    "moodle5-portal": _MOODLE_SHARED_GLOBS,
}


# The PR size check only warns (own_code_warn); there is no line-based block.
# A file from an older kit may still carry own_code_block: it is kept as an
# unknown key and nothing reads it.
_HYGIENE_SCALARS = (
    "legacy",
    "harness",
    "h4_mode",
    "production_branch",
    "clean_code_mode",
    "entrypoint_kind",
    "own_code_warn",
    "test_line_threshold",
    "security_full_mode",
)
_HYGIENE_LISTS = (
    "integration_refs",
    "test_globs",
    "size_excludes",
    "data_paths",
    "clean_langs",
    "clean_prerequisites",
    "static_gates",
    "tsc_projects",
    "debug_leftovers_exclude",
    "semgrep_packs",
    "security_excludes",
    "shared_globs",
)
# Lists written only when they have values (an empty one is left out).
_HYGIENE_OPTIONAL_LISTS = ("clean_prerequisites", "tsc_projects")


def _hygiene_defaults(stack: MasStack) -> dict[str, object]:
    return {
        "stack": stack.id,
        "legacy": stack.hygiene_legacy,
        "harness": stack.hygiene_harness,
        "h4_mode": "block",
        "production_branch": stack.production_branch,
        "clean_code_mode": stack.clean_code_mode,
        "entrypoint_kind": stack.entrypoint_kind,
        "own_code_warn": 800,
        "test_line_threshold": 300,
        "integration_refs": list(stack.integration_refs),
        "test_globs": list(stack.test_globs),
        "size_excludes": list(stack.size_excludes),
        "data_paths": list(stack.data_paths),
        "clean_langs": list(stack.clean_langs),
        "clean_prerequisites": list(stack.clean_prerequisites),
        "static_gates": list(stack.static_gates),
        "tsc_projects": list(stack.tsc_projects),
        "debug_leftovers_exclude": [],
        "security_full_mode": stack.security_full_mode,
        "semgrep_packs": list(stack.semgrep_packs),
        "security_excludes": list(SECURITY_EXCLUDES),
        "shared_globs": list(SHARED_GLOBS.get(stack.id, ())),
    }


def _render_hygiene_mapping(data: dict[str, object], extras: dict[str, object] | None = None) -> str:
    def flag(key: str) -> str:
        return f"{key}: {'true' if data[key] else 'false'}"

    def lines(key: str) -> list[str]:
        values = data.get(key) or []
        if not isinstance(values, list):
            values = [values]
        if not values and key in _HYGIENE_OPTIONAL_LISTS:
            return []
        body = [f"{key}:"]
        if not values:
            return [f"{key}: []"]
        body.extend(f"  - {yaml_quote(str(value))}" for value in values)
        return body

    rows = [
        f"stack: {data['stack']}",
        flag("legacy"),
        flag("harness"),
        f"h4_mode: {data['h4_mode']}",
        f"production_branch: {data['production_branch']}",
        f"clean_code_mode: {data['clean_code_mode']}",
        f"entrypoint_kind: {data['entrypoint_kind']}",
        f"own_code_warn: {data['own_code_warn']}",
        f"test_line_threshold: {data['test_line_threshold']}",
        *lines("integration_refs"),
        *lines("test_globs"),
        *lines("size_excludes"),
        *lines("data_paths"),
        *lines("clean_langs"),
        *lines("clean_prerequisites"),
        *lines("static_gates"),
        *lines("tsc_projects"),
        *lines("debug_leftovers_exclude"),
        f"security_full_mode: {data['security_full_mode']}",
        *lines("semgrep_packs"),
        *lines("security_excludes"),
        *lines("shared_globs"),
    ]
    if extras:
        import yaml

        dumped = yaml.safe_dump(extras, sort_keys=True).rstrip()
        if dumped and dumped != "{}":
            rows.append(dumped)
    return "\n".join(rows) + "\n"


def render_hygiene_yml(stack: MasStack) -> str:
    """Render `.specify/hygiene.yml` for one stack."""
    return _render_hygiene_mapping(_hygiene_defaults(stack))


# Lists the user fills in. They are not part of a stack profile.
_HYGIENE_USER_LISTS = ("debug_leftovers_exclude",)


def merge_hygiene_yml(
    rendered: str,
    existing: str | None,
    *,
    previous_stack: str | None = None,
) -> str:
    """Keep project overrides when the stack id does not change.

    The rendered file records ``stack``. A reinstall of that same stack keeps
    scalar overrides and unions list keys with the new defaults. Switching
    stacks replaces stack-owned keys (branch, entrypoint, globs, excludes)
    with the new defaults. ``debug_leftovers_exclude`` is the exception: it
    is a user list and is kept across a stack change. Unknown keys are kept.
    An unreadable file is left unchanged.

    Files written before ``stack`` was recorded (mas.1 and mas.4) have no
    ``stack`` key. Those use ``previous_stack``, the id stored in
    ``.specify/init-options.json`` before this init rewrote it. When that id
    matches the stack being installed, overrides are kept. When it is missing
    or names another stack, stack-owned keys reset.
    """
    if not existing or not existing.strip():
        return rendered
    import yaml

    try:
        current = yaml.safe_load(existing)
        fresh = yaml.safe_load(rendered)
    except yaml.YAMLError:
        return existing
    if not isinstance(current, dict) or not isinstance(fresh, dict):
        return rendered if not isinstance(current, dict) else existing
    merged = dict(fresh)
    fresh_stack = fresh.get("stack")
    recorded = current.get("stack")
    if not isinstance(recorded, str) or not recorded.strip():
        recorded = previous_stack if isinstance(previous_stack, str) else None
    same_stack = isinstance(recorded, str) and recorded.strip() == fresh_stack
    list_keys = _HYGIENE_LISTS if same_stack else _HYGIENE_USER_LISTS
    if same_stack:
        for key in _HYGIENE_SCALARS:
            if key in current and current[key] is not None:
                merged[key] = current[key]
    for key in list_keys:
        fresh_values = list(fresh.get(key) or [])
        old_values = current.get(key)
        if isinstance(old_values, list):
            for item in old_values:
                if item not in fresh_values:
                    fresh_values.append(item)
        merged[key] = fresh_values
    known = set(_HYGIENE_SCALARS) | set(_HYGIENE_LISTS) | {"stack"}
    extras = {key: value for key, value in current.items() if key not in known}
    return _render_hygiene_mapping(merged, extras)


_PR_RULE_START = "<!-- mas-pr-rule:start -->"
_PR_RULE_END = "<!-- mas-pr-rule:end -->"


def _pr_agent_rule_body() -> str:
    return "\n".join([
        "When implementation finishes, recommend that the developer open a pull request.",
        "Tell them the body follows `.github/pull_request_template.md`.",
        "Until the developer accepts, do not push and do not open the pull request.",
        "When the developer accepts, or whenever they ask to create a pull request,",
        "create and publish it yourself:",
        "- Feature branch against the integration branch (`testing` when it exists,",
        "  otherwise the integration ref in `.specify/hygiene.yml`).",
        "- Title in Conventional Commits.",
        "- **Qué y por qué** and **Fuera de alcance** from `spec.md`.",
        "- **Riesgos/rollback** from `plan.md`.",
        "- Completed tasks from `tasks.md`.",
        "- **Cómo se validó** includes the `check-hygiene` output.",
        "The developer does not assemble the pull request by hand.",
        "The agent never merges the pull request.",
        "`check-pr-body` only warns; it does not block.",
    ])


def _install_pr_agent_rule(project_path: Path, integration: str, files: object) -> None:
    """Install the pull-request rule for the active integration."""
    if not integration or integration == "none":
        return
    from .integrations._file_changes import make_directories, write_text

    body = _pr_agent_rule_body()
    if integration == "cursor-agent":
        dest = project_path / ".cursor" / "rules" / "pr.mdc"
        make_directories(dest.parent)
        text = (
            "---\n"
            "description: Open a pull request only after the developer accepts\n"
            "alwaysApply: true\n"
            "---\n\n"
            f"{_PR_RULE_START}\n{body}\n{_PR_RULE_END}\n"
        )
        write_text(dest, text)
        return
    dest = project_path / "AGENTS.md"
    section = f"{_PR_RULE_START}\n{body}\n{_PR_RULE_END}\n"
    try:
        current = files.read_text(dest)  # type: ignore[attr-defined]
    except FileNotFoundError:
        current = ""
    start = current.find(_PR_RULE_START)
    end = current.find(_PR_RULE_END)
    if start != -1 and end != -1 and end > start:
        end = end + len(_PR_RULE_END)
        if end < len(current) and current[end] == "\n":
            end += 1
        updated = current[:start] + section + current[end:]
    else:
        sep = "" if current.endswith("\n") or current == "" else "\n"
        updated = f"{current}{sep}{section}"
    write_text(dest, updated)


def _install_ci_minutes_rule(project_path: Path) -> None:
    """Install the NestJS CI-minutes rule. The reference gitignores ``.cursor``."""
    from .file_helper import FileHelper
    from .integrations._file_changes import make_directories, write_text

    source = (
        project_path
        / ".specify"
        / "presets"
        / "mas-stack-nestjs-react"
        / "templates"
        / "ci-minutes.mdc"
    )
    dest = project_path / ".cursor" / "rules" / "ci-minutes.mdc"
    make_directories(dest.parent)
    write_text(dest, FileHelper(project_path).read_text(source))


def install_hygiene_assets(
    project_path: Path,
    stack: MasStack,
    report: object | None = None,
    *,
    previous_stack: str | None = None,
) -> None:
    """Copy PR, CI, hook, and Semgrep assets and write stack hygiene.yml."""
    core = project_path / ".specify" / "presets" / "mas-core"
    kit_security = project_path / ".specify" / "templates" / "ci" / "security.yml"
    previous_security = kit_security.read_bytes() if kit_security.is_file() else None
    from .file_helper import FileHelper
    from .integrations._file_changes import write_text
    from .shared_infra import _write_shared_bytes

    files = FileHelper(project_path)
    integration = ""
    try:
        import json

        integration = json.loads(files.read_text(project_path / ".specify" / "init-options.json")).get("integration") or ""
    except (FileNotFoundError, ValueError):
        integration = ""
    copies = []
    if integration != "none":
        copies.extend((
            (core / "templates" / "github" / "PULL_REQUEST_TEMPLATE.md", project_path / ".github" / "pull_request_template.md", False),
            (core / "templates" / "github" / "PROMOTION_TEMPLATE.md", project_path / ".github" / "PROMOTION_TEMPLATE.md", False),
        ))
    copies.extend((
        (core / "templates" / "ci" / "pr-hygiene.yml", project_path / ".specify" / "templates" / "ci" / "pr-hygiene.yml", False),
        (core / "templates" / "ci" / "security.yml", project_path / ".specify" / "templates" / "ci" / "security.yml", False),
        (core / "templates" / "githooks" / "pre-commit", project_path / ".specify" / "templates" / "githooks" / "pre-commit", True),
        (core / "templates" / "gitignore-base", project_path / ".specify" / "templates" / "gitignore-base", False),
        (core / "templates" / "gitleaks.toml", project_path / ".specify" / "templates" / "gitleaks.toml", False),
        (_stack_phpmd_ruleset(files, project_path, core, stack), project_path / ".specify" / "templates" / "phpmd.xml", False),
        (core / "templates" / "jscpd.json", project_path / ".specify" / "templates" / "jscpd.json", False),
    ))
    from .integrations._file_changes import directory_created, make_directories

    directory_created(project_path / ".specify")
    for source, dest, executable in copies:
        content = files.read_text(source)
        make_directories(dest.parent)
        _write_shared_bytes(
            project_path,
            dest,
            content.encode("utf-8"),
            mode=0o755 if executable else 0o644,
        )
    if "phpcs" in stack.static_gates:
        ruleset = project_path / ".specify" / "presets" / stack.stack_preset_id / "templates" / "phpcs.xml"
        make_directories(project_path / ".specify" / "templates")
        _write_shared_bytes(
            project_path,
            project_path / ".specify" / "templates" / "phpcs.xml",
            files.read_text(ruleset).encode("utf-8"),
            mode=0o644,
        )
    if "larastan" in stack.static_gates:
        # Project-owned: written only when missing, never overwritten.
        for name in ("phpstan.neon.dist", "phpstan-baseline.neon"):
            if not (project_path / name).exists():
                source = project_path / ".specify" / "presets" / stack.stack_preset_id / "templates" / name
                _write_shared_bytes(project_path, project_path / name, files.read_text(source).encode("utf-8"), mode=0o644)
    if integration != "none":
        _install_codeowners(files, project_path, core, stack)
    if "php" in stack.clean_langs and integration != "none":
        # PHP stacks get the PR hygiene job in CI: it installs phpmd, jscpd and,
        # for the Laravel front, ESLint with the TypeScript parser.
        workflow = project_path / ".github" / "workflows" / "pr-hygiene.yml"
        make_directories(workflow.parent)
        _write_shared_bytes(
            project_path,
            workflow,
            files.read_text(core / "templates" / "ci" / "pr-hygiene.yml").encode("utf-8"),
            mode=0o644,
        )
    if {"js", "ts"} & set(stack.clean_langs):
        eslint_src = (
            project_path
            / ".specify"
            / "presets"
            / stack.stack_preset_id
            / "templates"
            / "eslint.clean.config.mjs"
        )
        eslint_text = files.read_text(eslint_src)
        _write_shared_bytes(
            project_path,
            project_path / "eslint.clean.config.mjs",
            eslint_text.encode("utf-8"),
            mode=0o644,
        )
    semgrep_src = core / "semgrep"
    semgrep_dst = project_path / ".specify" / "semgrep"
    make_directories(semgrep_dst)
    selected = {"mas-hygiene.yml", *stack.semgrep_rules}
    for rule in files.iterdir(semgrep_src):
        if rule.suffix != ".yml":
            continue
        stale = semgrep_dst / rule.name
        if rule.name not in selected:
            # Another stack's rules (older kits copied them all) are kit-owned: drop them.
            if stale.is_file():
                stale.unlink()
            continue
        payload = files.read_text(rule)
        _write_shared_bytes(project_path, semgrep_dst / rule.name, payload.encode("utf-8"), mode=0o644)
    if integration != "none" and stack.id != "nestjs-react":
        # nestjs-react ships its own security.yml in the reference skeleton.
        _install_security_workflow(files, project_path, core, previous_security, report)
    hygiene_path = project_path / ".specify" / "hygiene.yml"
    try:
        existing_hygiene = files.read_text(hygiene_path)
    except FileNotFoundError:
        existing_hygiene = None
    write_text(
        hygiene_path,
        merge_hygiene_yml(
            render_hygiene_yml(stack),
            existing_hygiene,
            previous_stack=previous_stack,
        ),
    )
    _install_components_registry(project_path, stack)
    _install_pr_agent_rule(project_path, integration, files)
    if stack.id == "nestjs-react" and integration == "cursor-agent":
        _install_ci_minutes_rule(project_path)
    gitignore = project_path / ".gitignore"
    marker = "# mas-hygiene-denylist"
    block = files.read_text(core / "templates" / "gitignore-base")
    try:
        current = files.read_text(gitignore)
    except FileNotFoundError:
        current = None
    if current is None:
        write_text(gitignore, block)
    elif marker not in current:
        sep = "" if current.endswith("\n") or current == "" else "\n"
        write_text(gitignore, f"{current}{sep}{block}")


def _install_components_registry(project_path: Path, stack: MasStack) -> None:
    """Write `.specify/components.json` from the components.yml registries (kit-owned, regenerated)."""
    from .integrations._file_changes import write_text
    from .mas_components import INSTALLED_JSON, load_for_project, render_components_json

    registry = load_for_project(project_path, stack.id)
    if registry is not None:
        write_text(project_path / INSTALLED_JSON, render_components_json(registry))


def _install_security_workflow(
    files: object, project_path: Path, core: Path, previous: bytes | None, report: object | None
) -> None:
    """Install .github/workflows/security.yml when missing; refresh it only when unmodified."""
    from .integrations._file_changes import make_directories
    from .kit_refresh import refresh_root_file
    from .shared_infra import _write_shared_bytes

    rel = ".github/workflows/security.yml"
    payload = files.read_text(core / "templates" / "ci" / "security.yml").encode("utf-8")  # type: ignore[attr-defined]
    dest = project_path / rel
    if dest.exists() or dest.is_symlink():
        refresh_root_file(
            project_path, rel, payload, previous, report,  # type: ignore[arg-type]
            source_hint=".specify/templates/ci/security.yml",
        )
        return
    make_directories(dest.parent)
    _write_shared_bytes(project_path, dest, payload, mode=0o644)


def _stack_phpmd_ruleset(files: object, project_path: Path, core: Path, stack: MasStack) -> Path:
    """The stack's tuned PHPMD ruleset when it ships one, else the mas-core default."""
    stack_rules = project_path / ".specify" / "presets" / stack.stack_preset_id / "templates" / "phpmd.xml"
    try:
        files.read_text(stack_rules)  # type: ignore[attr-defined]
    except FileNotFoundError:
        return core / "templates" / "phpmd.xml"
    return stack_rules


def _install_codeowners(files: object, project_path: Path, core: Path, stack: MasStack) -> None:
    """Merge the reference CODEOWNERS into the project file. Never replace it."""
    from .file_helper import FileHelper
    from .shared_infra import _write_shared_bytes

    helper = files if isinstance(files, FileHelper) else FileHelper(project_path)
    template = helper.read_text(core / "templates" / "github" / "CODEOWNERS")
    reference = project_path / ".specify" / "reference" / ".github" / "CODEOWNERS"
    existing = ""
    if stack.id == "nestjs-react":
        try:
            existing = helper.read_text(reference)
        except FileNotFoundError:
            existing = ""
    lines: list[str] = []
    seen: set[str] = set()
    for chunk in (existing, template):
        for line in chunk.splitlines():
            key = line.strip()
            if not key or key in seen:
                continue
            seen.add(key)
            lines.append(line)
    from .integrations._file_changes import make_directories

    dest = project_path / ".github" / "CODEOWNERS"
    make_directories(dest.parent)
    _write_shared_bytes(project_path, dest, ("\n".join(lines) + "\n").encode("utf-8"), mode=0o644)


def install_conventional_commit_assets(
    project_path: Path,
    stack: MasStack | None = None,
    report: object | None = None,
) -> None:
    """Copy the shared commit validator, hook, and CI template into the project.

    With a stack and an integration other than ``none``, the CI template is also
    installed as the active ``.github/workflows/conventional-commits.yml`` (pull
    requests to testing, master and main). nestjs-react does not get it: its
    ``lint-gates.yml`` already runs commitlint on the PR title and every commit.
    """
    core = project_path / ".specify" / "presets" / "mas-core"
    kit_template = project_path / ".specify" / "templates" / "ci" / "conventional-commits.yml"
    previous_template = kit_template.read_bytes() if kit_template.is_file() else None
    # Validators are shared-infra scripts. Refresh rewrites that copy. Writing
    # them again here changes newlines on Windows and leaves the file behind
    # when init rolls back.
    pairs = (
        (
            core / "templates" / "githooks" / "commit-msg",
            project_path / ".specify" / "templates" / "githooks" / "commit-msg",
            True,
        ),
        (
            core / "templates" / "ci" / "conventional-commits.yml",
            project_path / ".specify" / "templates" / "ci" / "conventional-commits.yml",
            False,
        ),
    )
    from .file_helper import FileHelper
    from .shared_infra import _write_shared_bytes

    files = FileHelper(project_path)
    for source, dest, executable in pairs:
        try:
            content = files.read_text(source)
        except FileNotFoundError as exc:
            raise RuntimeError(f"MAS commit asset missing: {source}") from exc
        files.mkdir(dest.parent, parents=True, exist_ok=True)
        _write_shared_bytes(
            project_path,
            dest,
            content.encode("utf-8"),
            mode=0o755 if executable else 0o644,
        )
    if stack is None or stack.id == "nestjs-react" or _project_integration(files, project_path) == "none":
        return
    _install_root_workflow(
        files,
        project_path,
        core / "templates" / "ci" / "conventional-commits.yml",
        ".github/workflows/conventional-commits.yml",
        previous_template,
        report,
        source_hint=".specify/templates/ci/conventional-commits.yml",
    )


def _project_integration(files: object, project_path: Path) -> str:
    """The integration recorded in .specify/init-options.json, or "" when unknown."""
    import json

    try:
        return json.loads(files.read_text(project_path / ".specify" / "init-options.json")).get("integration") or ""  # type: ignore[attr-defined]
    except (FileNotFoundError, ValueError):
        return ""


def _install_root_workflow(
    files: object,
    project_path: Path,
    source: Path,
    rel: str,
    previous: bytes | None,
    report: object | None,
    *,
    source_hint: str,
) -> None:
    """Install a kit workflow under .github/workflows when missing; refresh it only when unmodified."""
    from .integrations._file_changes import make_directories
    from .kit_refresh import refresh_root_file
    from .shared_infra import _write_shared_bytes

    payload = files.read_text(source).encode("utf-8")  # type: ignore[attr-defined]
    dest = project_path / rel
    if dest.exists() or dest.is_symlink():
        refresh_root_file(project_path, rel, payload, previous, report, source_hint=source_hint)  # type: ignore[arg-type]
        return
    make_directories(dest.parent)
    _write_shared_bytes(project_path, dest, payload, mode=0o644)
    if report is not None and getattr(report, "active", False):
        report.mark_updated(rel, "added by the kit")  # type: ignore[attr-defined]


def _conventional_git_config(text: str) -> str:
    updated, init_count = re.subn(
        r'(?m)^init_commit_message:.*$',
        'init_commit_message: "chore: initial commit"',
        text,
        count=1,
    )
    updated, style_count = re.subn(
        r'(?m)^commit_style:.*$',
        "commit_style: conventional",
        updated,
        count=1,
    )
    if init_count != 1 or style_count != 1:
        raise RuntimeError("git-config.yml is missing init_commit_message or commit_style")
    return updated


def apply_mas_git_commit_style(project_path: Path) -> None:
    """When the git extension is installed with a MAS stack, require Conventional Commits."""
    config = project_path / ".specify" / "extensions" / "git" / "git-config.yml"
    from .file_helper import FileHelper, SymlinkDeniedError

    helper = FileHelper(project_path)
    try:
        text = helper.read_text(config)
    except FileNotFoundError:
        return
    except SymlinkDeniedError:
        try:
            text = helper.read_extension_git_config_through_scope_link()
        except FileNotFoundError:
            return
        updated = _conventional_git_config(text)
        if updated != text:
            helper.write_extension_git_config_through_scope_link(updated)
        return
    updated = _conventional_git_config(text)
    if updated != text:
        from .integrations._file_changes import write_text

        write_text(config, updated)


def _stack_preset_conventions(project_root: Path, stack: MasStack) -> str:
    """Return the convention sections of the stack preset's marker template.

    The constitution points to sections such as "Testing automático" in
    ``.specify/memory/stack.md``. Those sections live in
    ``mas-stack-<id>/templates/mas-stack-<id>.md``. Prefer the copy installed in
    the project, fall back to the bundled preset, and keep only the ``## ``
    sections (the title and maintainer intro are not agent context).
    """
    name = f"{stack.stack_preset_id}.md"
    candidates = [
        project_root / ".specify" / "presets" / stack.stack_preset_id / "templates" / name,
    ]
    from ._assets import _locate_bundled_preset

    bundled = _locate_bundled_preset(stack.stack_preset_id)
    if bundled is not None:
        candidates.append(bundled / "templates" / name)
    for path in candidates:
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            if line.startswith("## "):
                return "\n".join(lines[index:]).rstrip() + "\n"
        return ""
    return ""


def render_stack_memory_md(project_root: Path, stack: MasStack) -> str:
    """Render ``stack.md``: catalog metadata plus the preset's stack conventions."""
    from .mas_components import load_for_project, render_stack_section

    content = stack.render_stack_md()
    conventions = _stack_preset_conventions(project_root, stack)
    if conventions:
        content = "\n".join([
            content.rstrip("\n"),
            "",
            "# Stack Conventions",
            "",
            f"Copied from the `{stack.stack_preset_id}` preset by `specify init`. "
            "The constitution refers to these sections by name.",
            "",
            conventions,
        ])
    registry = load_for_project(project_root, stack.id)
    if registry is None:
        return content
    return "\n".join([content.rstrip("\n"), "", render_stack_section(registry)])


def write_stack_memory_files(project_root: Path, stack: MasStack) -> None:
    """Write MAS stack memory files for agent-readable project context."""
    memory_dir = project_root / ".specify" / "memory"
    memory_dir.mkdir(parents=True, exist_ok=True)
    product_locale = stack.default_product_locale or DEFAULT_PRODUCT_LOCALE
    files = {
        "stack.md": render_stack_memory_md(project_root, stack),
        "security-guidelines.md": stack.render_security_guidelines_md(),
        "stack-context.md": stack.render_stack_context_md(),
        "language-policy.md": render_language_policy_md(product_locale=product_locale),
    }
    from .integrations._file_changes import write_text

    for filename, content in files.items():
        write_text(memory_dir / filename, content)


def valid_stack_ids() -> tuple[str, ...]:
    """Return canonical MAS stack IDs in display order."""
    return tuple(MAS_STACKS)


def get_mas_stack(stack_id: str | None) -> MasStack | None:
    """Return stack metadata for an exact canonical stack ID."""
    if stack_id is None:
        return None
    return MAS_STACKS.get(stack_id)


def format_valid_stack_ids() -> str:
    """Return valid stack IDs for CLI diagnostics."""
    return ", ".join(valid_stack_ids())


def example_stack_init_command() -> str:
    """Return a stable MAS init example for CLI diagnostics."""
    return "specify init . --integration codex --stack moodle5-plugin"

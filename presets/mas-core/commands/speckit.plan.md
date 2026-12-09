---
description: Execute MAS stack-aware implementation planning.
strategy: wrap
---

## MAS Feature Branch Check

Before planning, run the branch gate and stop when it exits 1. Do not plan on
`main` or `master`, and do not create a branch here.

- Bash: `.specify/scripts/bash/ensure-feature-branch.sh`
- PowerShell: `.specify/scripts/powershell/ensure-feature-branch.ps1`

The script exits 1 when HEAD is `main`, `master`, detached, or not a
`NNN-short-name` feature branch, and when `.specify/feature.json` names a
directory whose basename is not HEAD. That exit is `HARD_FAIL`.

Do not create `main` and do not merge. Planning commits stay on the feature
branch. The local merge is `finish-feature` during `/speckit.implement`.

## Phase commit (mandatory)

After `plan.md` and the design artifacts are written, commit them on the
current feature branch. Do not rely on `.specify/extensions.yml` or
`speckit.git.commit`. Do not create `main`. Do not run `git branch`.

1. `git symbolic-ref --short HEAD` must be the feature branch (`NNN-short-name`).
2. If `git status --porcelain` is empty, stop this section.
3. Otherwise write the subject to `.git/COMMIT_MSG` with the file-editing tool,
   then validate that file and commit it. Require exit code 0. The subject is
   `docs(plan): plan <feature>`. `<feature>` is the feature short name and
   must match `^[a-z0-9-]+$` before it is written. The message MUST match
   Conventional Commits 1.0.0. Do not place the subject, `<feature>`, or any
   other workspace text inside a shell command. Do not use `git commit -m`.

Bash:

```bash
git add -A
.specify/scripts/bash/check-commit-msg.sh .git/COMMIT_MSG
git commit -F .git/COMMIT_MSG
```

PowerShell:

```powershell
git add -A
.specify/scripts/powershell/check-commit-msg.ps1 .git/COMMIT_MSG
git commit -F .git/COMMIT_MSG
```

## MAS Stack-Aware Planning Requirements

Before executing the core planning workflow, read these required project memory
files:

- `.specify/memory/constitution.md`
- `.specify/memory/stack.md`
- `.specify/memory/security-guidelines.md`
- `.specify/memory/stack-context.md`
- `.specify/memory/language-policy.md`

If `stack.md`, `security-guidelines.md`, or `stack-context.md` is missing,
return `HARD_FAIL` and stop planning. Do not infer a stack, ask the user to pick
a stack, or continue with a generic plan. Tell the user to repair MAS
stack-aware initialization.

The stack in `.specify/memory/stack.md` is fixed project context selected during
`specify init --stack`. Planning must validate against that stack instead of
choosing a new one.

When filling the implementation plan:

- Ground Technical Context in the selected stack memory.
- Fill the `MAS Stack Validation` section in the plan artifact.
- Use validation severities exactly as: `PASS`, `WARNING`,
  `DEVIATION_REQUIRED`, `HARD_FAIL`.
- Validate stack alignment, stack constraints, security guideline alignment,
  expected artifact coverage, and compatibility / anti-pattern checks.
- Document deviations explicitly with reason, mitigation, and approval status.
- Treat the constitution as the highest-level governance source.
- Map failure modes from the feature spec and Constitution section VII into the
  plan's `Failure Modes & Error Handling` section.
- Complete `Native Capability Reuse Review` before proposing custom persistence,
  services, or duplicated stack functionality; use stack memory for stack-specific
  native capability expectations.
- Fill the plan's `Design & Code Quality` section (REQUIRED, Constitution VII,
  VIII, XIII): the native API per concern, the i18n API for user-visible text,
  and, for each business rule, its single source, every other copy (for
  example a front-end re-implementation) and how it stays in sync, the layer
  that enforces its invariants, and its error path; plus the inherited
  problems (starter kit or existing debt) seen and left untouched under
  principle XII, with the reason. Take the stack examples
  from `.specify/memory/stack.md` (section "APIs nativas y código limpio").
  A plan without this section is not complete.
- Fill the plan's `Security Controls` table (REQUIRED, Constitution I): one
  row per entry point the feature adds or changes and one row per baseline
  control 1–9 of principle I (access with deny by default, CSRF and safe
  methods, input validation, output escaping, secrets and flags from the
  environment, session cookies, login throttling, no error leakage, security
  logging). Each row names the native mechanism from `.specify/memory/stack.md`
  (section "Controles de seguridad nativos") and the automated test that
  proves the denied or rejected path, or is `N/A` with the reason. List
  security debt you see in existing or starter-kit code (committed salts or
  keys, debug on, missing CSRF, insecure cookies, GET logout) in "Inherited
  problems left untouched" with category `security` and status `Inherited`.
  Review the existing entry points the feature does not touch against
  control 1 and list each failing one there; it is not fixed in this
  feature. Login throttling (control 7) is never `N/A`: when the platform
  owns the login, the row names the platform setting and the test that
  proves it is enforced.
  Do not write `PASS` for security, or "Deviations: none", while the table is
  empty, misses a baseline control, has a row without a test or reason, or
  known security debt is unlisted.

## MAS Language Policy Requirements

Read `.specify/memory/language-policy.md` and honor `artifact_language` /
`product_locale` from `.specify/init-options.json` when present.

- **Conversation**: Match the user's language for questions and summaries.
- **Persisted artifacts**: Write `plan.md` and related design artifacts in English only.
- **User-facing copy**: Fill the plan's `Language Strings & User-Facing Copy` section;
  cross-reference the spec's `## User-Facing Copy`. Quote product-locale strings
  literally — do not translate them into English inside English requirement text.
- **Moodle stacks**: List new/changed strings with keys and `lang/en` + product-locale files.

{CORE_TEMPLATE}

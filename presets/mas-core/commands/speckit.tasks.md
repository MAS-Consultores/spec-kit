---
description: Generate MAS stack-aware implementation tasks.
strategy: wrap
---

## MAS Feature Branch Check

Before generating tasks, run the branch gate and stop when it exits 1. Do not
generate tasks on `main` or `master`, and do not create a branch here.

- Bash: `.specify/scripts/bash/ensure-feature-branch.sh`
- PowerShell: `.specify/scripts/powershell/ensure-feature-branch.ps1`

The script exits 1 when HEAD is `main`, `master`, detached, or not a
`NNN-short-name` feature branch, and when `.specify/feature.json` names a
directory whose basename is not HEAD. That exit is `HARD_FAIL`.

Do not create `main` and do not merge. Task generation commits stay on the
feature branch. The local merge is `finish-feature` during `/speckit.implement`.

## Phase commit (mandatory)

After `tasks.md` is written, commit it on the current feature branch. Do not
rely on `.specify/extensions.yml` or `speckit.git.commit`. Do not create
`main`. Do not run `git branch`.

1. `git symbolic-ref --short HEAD` must be the feature branch (`NNN-short-name`).
2. If `git status --porcelain` is empty, stop this section.
3. Otherwise write the subject to `.git/COMMIT_MSG` with the file-editing tool,
   then validate that file and commit it. Require exit code 0. The subject is
   `docs(tasks): generate tasks <feature>`. `<feature>` is the feature short
   name and must match `^[a-z0-9-]+$` before it is written. The message MUST
   match Conventional Commits 1.0.0. Do not place the subject, `<feature>`, or
   any other workspace text inside a shell command. Do not use `git commit -m`.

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

## MAS Stack-Aware Task Generation Requirements

Before executing core task generation, read and treat the following files as required MAS context:

- `.specify/memory/constitution.md`
- `.specify/memory/stack.md`
- `.specify/memory/security-guidelines.md`
- `.specify/memory/stack-context.md`
- `.specify/memory/language-policy.md`
- The generated `plan.md`, especially its `MAS Stack Validation` section

For MAS-initialized projects, the stack is fixed project context selected during `specify init --stack <stack-id>`. Do not choose, infer, or substitute a different stack during task generation.

If any required MAS memory file is missing, stop normal task generation and report `HARD_FAIL` with the missing file names. The project must repair initialization or restore the missing memory before implementation tasks are generated.

Use the MAS validation severity values from `plan.md` as follows:

- `PASS`: Do not create extra remediation tasks for that validation item unless the implementation plan already requires concrete work.
- `WARNING`: Add targeted verification, follow-up, or risk-reduction tasks where the warning affects implementation.
- `DEVIATION_REQUIRED`: Add explicit remediation, approval, mitigation, and documentation tasks before or inside the affected user story.
- `HARD_FAIL`: Do not generate normal implementation tasks. Generate only plan-repair tasks that explain what must be corrected before implementation can proceed.

When generating tasks, translate MAS context into practical work items where relevant:

- permissions, roles, visibility boundaries, and access-control checks
- stack-specific security guidelines and sensitive data handling
- audit, traceability, logging, and export/report review points
- expected stack artifacts from `.specify/memory/stack-context.md`
- compatibility constraints and anti-pattern mitigation
- admin/coordinator workflows, pagination, bulk operations, operational load, and rollback readiness
- security (REQUIRED, Constitution I): for each story, one task per row of the plan's `Security Controls` table that the story touches (`S1`, `S2`, ...), naming the control, its native mechanism, the file, and the denied-path test that proves it; shared controls (cookies, secrets from the environment, debug off, login throttling) go in the Foundational phase, together with a REQUIRED task that reviews the existing entry points the feature does not touch and lists the failing ones as security debt without fixing them; in the final phase, a security review task that checks every row against the code and its passing test and lists remaining security debt in the plan's inherited problems table. A plan whose `Security Controls` table is missing or empty is a `HARD_FAIL` for task generation: generate the plan-repair task instead
- design and code quality (REQUIRED, Constitution VII, VIII, XII, XIII): for each story, a task to use the native API and the i18n API named in the plan's `Design & Code Quality` table and to update every copy of a business rule the story changes (or unify them); in the final phase, a task to remove production code that only tests call, test-only parameters or exports, and history / `FR-xxx` / "used by tests" comments from production code (tests keep their `FR-xxx` references for requirement mapping; history comments go from tests too), and a task to review the diff against VII, VIII, XII, and XIII before done

Preserve the Spec Kit task model: phases, user-story grouping, independent delivery, `[P]` parallelization cues, MVP-first sequencing, and exact file paths.

## MAS Language Policy Requirements

Read `.specify/memory/language-policy.md`. Write `tasks.md` in English. When tasks
touch user-visible text, reference the spec's `## User-Facing Copy` and the plan's
`Language Strings & User-Facing Copy` section; include tasks for Moodle `lang/` files
or equivalent when applicable.

{CORE_TEMPLATE}

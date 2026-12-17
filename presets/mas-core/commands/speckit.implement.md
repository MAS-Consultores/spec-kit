---
description: Execute MAS implementation on the feature branch, then merge locally to main.
strategy: wrap
---

## MAS Feature Branch Check

Before implementing, run the branch gate and stop when it exits 1. Do not
implement on `main` or `master`, and do not create a branch here.

- Bash: `.specify/scripts/bash/ensure-feature-branch.sh`
- PowerShell: `.specify/scripts/powershell/ensure-feature-branch.ps1`

The script exits 1 when HEAD is `main`, `master`, detached, or not a
`NNN-short-name` feature branch, and when `.specify/feature.json` names a
directory whose basename is not HEAD. That exit is `HARD_FAIL`.

## MAS Local Merge To Main

After every task in `tasks.md` is done and the project's checks pass, finish on
`main` with a local merge. Do not create a tag. Do not push and do not open a
pull request unless the developer accepts the recommendation below. Do not run
`git branch`, `git checkout`, or `git merge` yourself.

Run the bundled script from the feature branch and require exit code 0. On
Windows PowerShell use the `.ps1` script; otherwise use Bash. Stop on any
failure and show stderr.

- Bash: `.specify/scripts/bash/finish-feature.sh`
- PowerShell: `.specify/scripts/powershell/finish-feature.ps1`

The script reads the branch with `git symbolic-ref --short HEAD`. Do not use
`git rev-parse --abbrev-ref HEAD` (exit 128 when the repository has no commits).
When `main` does not exist yet, the script points `main` at the first commit of
the feature (`git rev-list --max-parents=0 HEAD`, the specify commit when that
commit is the root) and then runs `git checkout main` and
`git merge --no-ff`. When `main` already exists, it leaves that branch where it
is and runs the same `git merge --no-ff`. The script exits 1 when the working
tree is dirty or when the merge does not create a merge commit. Do not use
`--force` or reset.

## Design and code quality before done

Before marking the last task done, review the diff against Constitution VII,
VIII, XII, and XIII and the plan's `Design & Code Quality` table. Fix every
finding; do not defer it:

- a homemade implementation where the stack has a native API (transliteration,
  slugs, permissions, validation), or user-visible text outside the i18n API;
- a business rule changed in one place while another copy (for example the
  front end) keeps the old behavior;
- production code that only tests call (delete it unless the current feature
  needs it in production; do not invent a caller), or a parameter, flag,
  branch, or export that exists only for tests;
- a needed behavior deleted instead of moved to the native API, or code that
  exists only to satisfy a lint rule (fix the lint configuration instead);
- comments with bug history, `FR-xxx` references, or "used by
  Behat/Playwright" in production code (that belongs in the commit message,
  changelog, or spec). Tests may name the `FR-xxx` they cover; that is the
  requirement mapping XIII asks for. History comments are wrong in tests too;
- a fallback on invalid input (`?? ''`, `?: []`, a `catch` that returns a
  default) that neither fails explicitly nor logs the cause, even when the
  plan documents it, or a validation message that does not state the real
  cause;
- an inherited problem you saw and left untouched that is missing from the
  plan's "Inherited problems left untouched" table.

## Security before done

Before marking the last task done, review the diff against Constitution I and
the plan's `Security Controls` table. Fix every finding; do not defer it:

- an entry point without authentication and a server-side authorization
  check, or a public entry point that is not on the explicit allow-list;
- a state-changing request without CSRF protection, or one reachable by GET
  (logout included);
- input used before boundary validation, or output rendered without the
  stack's escaping;
- a salt, key, password, token, or debug flag with a real value in committed
  configuration;
- a session or auth cookie without `HttpOnly` or `SameSite`, or, in
  production, without `Secure` and the `__Host-` prefix (principle I
  control 6);
- a login or credential endpoint without throttling, or a platform-owned
  login whose lockout setting is not enabled and tested;
- an untouched existing entry point that fails control 1 and is missing from
  the inherited problems table (list it; do not fix it in this feature);
- a production error response that shows a trace, SQL, or a path, or a
  security event (login failure, denial, throttling) that is not logged;
- a Security Controls row without its passing denied-path test, or security
  debt you saw that is missing from the inherited problems table.

## Pull request

When the work is ready for review, recommend that the developer open a pull
request. Tell them the body will follow `.github/pull_request_template.md`
(the project's established format). Apply judgment («recomendado; aplica
criterio»). Until the developer accepts, do not push and do not open the pull
request.

When the developer accepts, create and publish the pull request yourself. The
developer does not assemble it by hand. The agent never merges it.

- Base: the project's integration branch. Use `testing` when that branch
  exists; otherwise use the integration ref from `.specify/hygiene.yml`.
- Title: Conventional Commits 1.0.0.
- **Qué y por qué** and **Fuera de alcance** come from `spec.md`.
- **Spec/tarea** names the feature directory and the completed tasks in
  `tasks.md`.
- **Riesgos/rollback** comes from `plan.md`.
- **Cómo se validó** includes the output of `check-hygiene`
  (`.specify/scripts/bash/check-hygiene.sh`, or the PowerShell variant).

`check-pr-body` only warns. A missing body does not fail CI. The same steps
apply whenever the developer asks to create a pull request.

## Conventional Commits during implementation

Commit after each task or logical group on the feature branch. Every message
MUST follow Conventional Commits 1.0.0
(https://www.conventionalcommits.org/en/v1.0.0/):
`<type>[optional scope][!]: <description>`. Allowed types: `feat`, `fix`,
`docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.
The description is imperative, has no trailing period, and the header is at
most 100 characters. Write that subject to `.git/COMMIT_MSG` with the
file-editing tool. Do not place `<message>`, the feature name, or any other
workspace text inside a shell command, and do not use `git commit -m`.
Before `git commit`, require exit code 0 from the validator on that file, then
commit the file:

- Bash: `.specify/scripts/bash/check-commit-msg.sh .git/COMMIT_MSG` and `git commit -F .git/COMMIT_MSG`
- PowerShell: `.specify/scripts/powershell/check-commit-msg.ps1 .git/COMMIT_MSG` and `git commit -F .git/COMMIT_MSG`

Examples: `feat(auth): add login form`, `test(api): cover refresh token reuse`.
Do not use `speckit.implement` or `[Spec Kit]` as the commit message.

{CORE_TEMPLATE}

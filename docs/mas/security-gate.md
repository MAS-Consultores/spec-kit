# Security gate: Semgrep + gitleaks (Constitution principle I)

`check-security.sh` / `check-security.ps1` (in `.specify/scripts/`, mirrored in `scripts/`) are the gate. CI runs the same script, so a local run gives the same answer.

| Mode | How | Blocks |
| --- | --- | --- |
| Diff (PR, push) | `--base <merge-base>`: Semgrep `--baseline-commit`, gitleaks `git --log-opts=<base>..HEAD` | Always, on new Semgrep `ERROR`/`HIGH`/`CRITICAL` findings or any new secret |
| Full | no `--base`: Semgrep on the tree, `gitleaks dir` | When `security_full_mode: block` in `.specify/hygiene.yml`. With `report` (cakephp2-mysql, moodle3) it lists findings and exits 0 |

Inherited code never blocks a PR. In full mode, a finding whose `path<TAB>rule` pair is listed in `.specify/security-baseline.txt` is printed as `HEREDADO` and does not count; `--write-baseline` writes the current full-scan ERROR pairs there (run it once when the kit is adopted on an existing tree and commit the file). On a pull request the workflows also pass `--changed <file>` with the PR's changed paths, so a full-scan finding in a file the PR does not touch is `HEREDADO` too. Neither applies to the diff scan: a new finding, including one added to a baselined file, still blocks. The rules themselves are not weakened (K4/K5).

Other flags: `--report-only`, `--skip semgrep|gitleaks`, `--offline` (or `MAS_SEMGREP_OFFLINE=1`) to skip registry packs. A missing tool, a tool crash, or a Semgrep parse error fails in every mode, because a tree that was not scanned is not clean.

The mandatory components behind each control (package, rule, test and the check that proves it in a project) are listed in [components.md](components.md), generated from the `components.yml` registries.

## Configuration

- Rules: `.specify/semgrep/mas-hygiene.yml` plus the stack file (`MasStack.semgrep_rules`), plus the project's `.semgrep.yml` if it has one. Re-init removes another stack's `mas-*.yml` from `.specify/semgrep`.
- Registry packs: `semgrep_packs` in `hygiene.yml` (PHP stacks `p/php` and `p/owasp-top-ten`; Laravel also `p/typescript` and `p/react`; NestJS `p/typescript`, `p/react`, `p/owasp-top-ten`).
- Excluded paths: `security_excludes` (`.specify`, `node_modules`, `vendor`, `moodle-core`, `storage`, `bootstrap/cache`, `public/build`, `dist`, `coverage`, `*.min.js`).
- gitleaks: the project's `.gitleaks.toml` if present, else `.specify/templates/gitleaks.toml` (default rules; allowlist only for test fixtures, `*.spec.ts`/`*.test.ts`, `.env.example`, `.specify/`, `node_modules/`, `vendor/`, `moodle-core/`).
- Workflow: `.github/workflows/security.yml` for every stack except nestjs-react, whose reference skeleton ships `security.yml` (pnpm audit + this script with `--skip gitleaks`) and `gitleaks.yml`. `security.yml` runs on pull requests to `testing`, `master` and `main`, and on a manual dispatch (`workflow_dispatch`), which is where the full scan with `security_full_mode: block` runs without a base to compare. `gitleaks.yml` is manual only: on pull requests gitleaks runs inside `lint-gates.yml`. There is no `push` trigger, so a finding that reaches `main` is not flagged until the next pull request or a manual run.

## Rules per stack

| File | Rule | Severity | Control |
| --- | --- | --- | --- |
| mas-security-moodle.yml | `mas-moodle-entry-without-require-login` | ERROR | 1 |
| | `mas-moodle-entry-without-capability` | ERROR | 1 |
| | `mas-moodle-raw-superglobal` (`$_GET`, `$_POST`, `$_REQUEST`, `$_COOKIE`) | ERROR | 3 |
| | `mas-moodle-param-raw` | WARNING | 3 |
| | `mas-moodle-echo-unescaped` | ERROR | 4 |
| | `mas-moodle-sql-concat` | ERROR | 3 |
| | `mas-moodle-state-change-without-sesskey` | ERROR | 2 |
| | `mas-moodle-debug-forced` | ERROR | 5, 8 |
| mas-security-laravel.yml | `mas-laravel-raw-sql-concat`, `mas-laravel-db-facade-concat` | ERROR | 3 |
| | `mas-laravel-blade-unescaped` | ERROR | 4 |
| | `mas-laravel-env-outside-config` | ERROR | 5 |
| | `mas-laravel-mass-assignment-request-all`, `mas-laravel-model-without-fillable` | ERROR | 3 |
| | `mas-laravel-route-without-auth` (`bootstrap/app.php` does not append `auth` to the `web` group) | ERROR | 1 |
| | `mas-laravel-public-route-without-reason` (`withoutMiddleware('auth')` without `// public: <reason>` on the line) | ERROR | 1 |
| | `mas-laravel-public-route-review` (lists each public route) | WARNING | 1 |
| mas-security-cake.yml | `mas-cake-auth-allow` | ERROR | 1 |
| | `mas-cake-password-overwrite` | ERROR | 3 |
| | `mas-cake-query-concat` | ERROR | 3 |
| | `mas-cake-view-echo-without-h` | ERROR | 4 |
| | `mas-cake-hardcoded-security-salt` | ERROR | 5 |
| | `mas-cake-debug-enabled` | ERROR | 5, 8 |
| | `mas-cake-logout-without-post` | ERROR | 2 |
| | `mas-cake-no-security-component` | ERROR | 2 |
| | `mas-cake-security-check-disabled` (`csrfCheck`/`validatePost` set to `false`, as a property or in the `Security` settings array) | ERROR | 2 |
| | `mas-cake-security-component-unloaded` (`$this->Components->unload('Security')`) | ERROR | 2 |
| | `mas-cake-unlocked-actions` (any `unlockedActions`; a machine endpoint with its own auth carries `nosemgrep` with the reason) | ERROR | 2 |
| mas-security-nest.yml | `mas-nest-handler-without-access-metadata` | ERROR | 1 |
| | `mas-nest-public-endpoint` (lists each `@Public()` handler or controller so the PR says why) | WARNING | 1 |
| | `mas-nest-cookie-without-flags` | ERROR | 6 |
| | `mas-nest-dangerously-set-inner-html` | ERROR | 4 |
| | `mas-nest-stack-in-response` | ERROR | 8 |
| | `mas-nest-no-eval` | ERROR | 3 |
| mas-hygiene.yml (all) | `mas-hardcoded-email`, `mas-hardcoded-id-list` | WARNING | — |
| | `mas-user-id-permission` | ERROR | 1 |

## False-positive tuning (measured on the v5 test projects)

- Moodle `echo-unescaped` only matches a plain variable, array item, or property (`metavariable-regex`), so `echo $OUTPUT->header()` and other renderer calls do not match. Before: renderer calls in every page; after: 0.
- Moodle path excludes are bare names (`classes`, `db`, `db/upgrade.php`), which match at any depth. The earlier `*/classes/*` form missed `classes/` when the plugin is the repository root (moodle5-plugin), so the plugin's own classes were flagged as entry points (K4).
- The old `mas-moodle-public-entry` (`$_GET` as ERROR everywhere) is replaced by `raw-superglobal` plus the entry-point rules.
- Cake `auth-allow` ignores `allow('login')`; `query-concat` ignores `app/Test/` and `.github/` (kit CI scripts); `view-echo-without-h` ignores text email templates and `View/Errors/` (Cake 2.10 `ExceptionRenderer` already passes `$name`, `$message` and `$url` through `h()`, so a second `h()` would double-escape), `$cakeDescription`, `$cakeVersion`, `$this->…` helpers, `__()`, `h()`, and `json_encode`; `password-overwrite` ignores `app/Model` (hashing lives there).
- Nest `dangerously-set-inner-html` ignores `lint-fixtures/` and `fixtures/`, which exist to prove the lint fails.
- Laravel `model-without-fillable` dropped the `#[Fillable]` attribute pattern (Semgrep cannot parse it). Routes are private by default (global `auth` on the `web` group in `bootstrap/app.php`); a public route opts out with `->withoutMiddleware('auth') // public: <reason>`, so each public route is a visible, justified decision in the diff. This replaced the earlier per-route rule, which needed a `nosemgrep` marker on every public route and could not see routes registered from other files.
- The kit's `.github/scripts/report.py` reads JUnit XML written by its own job; that `use-defused-xml-parse` finding is suppressed at the source with a reason.
- Registry WARNINGs that stay as warnings: `github-actions-mutable-action-tag` (every `uses:` in the kit workflows is pinned to a full commit SHA with the version in a comment, so a fresh init has 0; the rule only warns when a project adds a tag), cake `tainted-filename` in the stock `app/webroot/index.php` (known framework code: the CakePHP 2 front controller checks `$_SERVER['PHP_SELF']` against a file under `WWW_ROOT` for PHP's built-in server; the project does not edit that file, so it stays a WARNING with no `nosemgrep`), nest pnpm workspace hardening.

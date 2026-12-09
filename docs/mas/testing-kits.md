# Testing Kits

`specify init --stack <stack-id>` installs an automated testing kit for the
selected stack. The kits live in `presets/mas-core/testing/` and are rendered by
`src/specify_cli/mas_testing.py`.

## Fixed rules

| Rule | Value | Source of truth |
| --- | --- | --- |
| Node.js | `26.13.1` exact, major `26` in ranges | `NODE_VERSION` |
| GitHub runner | `ubuntu-latest` for every job | `GITHUB_RUNNER` |
| Playwright | `@playwright/test ^1.65.1`; `screenshot`, `video`, `trace` = `'off'` | `PLAYWRIGHT_VERSION`, `PLAYWRIGHT_ARTIFACTS` |
| TypeScript (e2e typecheck) | `^7.0.2` | `TYPESCRIPT_VERSION` |
| Zero tests | a required layer with no tests fails the job | `.github/scripts/report.py` |
| Skipped without reason, flaky | warning in the summary and a `::warning::` annotation; exit code unchanged | `.github/scripts/report.py` |

## Constitution

Principle V of the shared constitution template (since version 1.3.0) sets the test
rules that the kits enforce: every acceptance criterion maps to at least one
automated test, the plan's `Test Strategy` table picks the layer, CI never turns
green by skipping tests, and Playwright never records screenshots, video or
traces. Each stack's `Testing automático` section in
`presets/mas-stack-<stack>/templates/` adds the concrete rules for its layers.
`specify init --stack` copies those sections into `.specify/memory/stack.md`
under `# Stack Conventions`, where the constitution points. Moodle stacks also
explain there how to cover a `require_capability()` denial, which Behat cannot
assert (Playwright on the error page). The Moodle kit does not run core PHPUnit
(`advanced_testcase` with a database): its layers are isolated PHPUnit, Behat
and Playwright, and Behat runs without `$CFG->behat_faildump_path` or `--dump`,
so no failure screenshots are saved.

## Report warnings

`report.py` keeps its exit code rules (runner failure, missing JUnit, zero
tests). It adds a `### Avisos (no cambian el resultado)` section, and one
`::warning::` annotation per kind when `GITHUB_ACTIONS=true`, for:

- skipped tests with no visible reason. The reason comes from the `<skipped>`
  message, from Playwright's `skip` or `fixme` annotation, or from the PHPUnit
  text output passed with `--log` (`There were N skipped tests:` blocks, printed
  with `--display-skipped` or `--verbose`). PHPUnit's JUnit file never carries
  the reason, so without `--log` every PHPUnit skip is reported as having none;
- tests Playwright marks flaky. The kit's `playwright.config.ts` sets
  `includeRetries: true` on the JUnit reporter, so a test that passed on retry
  has `<flakyFailure>` or `<flakyError>` entries.

## Stack mapping

| Stack | Kit | Main values |
| --- | --- | --- |
| `moodle5-portal`, `moodle5-plugin` | `moodle` | `MOODLE_503_STABLE` (Moodle 5.3), PHP 8.3, MySQL 8.4, PHPUnit `^12`, `moodle-plugin-ci ^4.5.12` |
| `moodle3` | `moodle` | `MOODLE_311_STABLE`, PHP 7.4, MySQL 8.0, PHPUnit `^9.6` |
| `laravel-inertia-react` | `laravel` | PHP 8.3, MySQL 8.4 |
| `cakephp2-mysql` | `cakephp2` | PHP 7.1, MySQL 5.7 with `--ulimit nofile=65536:65536` |
| `nestjs-react` | none | Uses its reference skeleton gates; only the checker is installed |

## GitHub Actions versions

Checked on 2026-11-26 against each action's releases, changelog and `action.yml`.
Every action below runs on `node24` and needs runner 2.327.1 or newer, which hosted
`ubuntu-latest` already has. The Node 26.13.1 that `setup-node` installs is the
project toolchain; it is separate from the runtime the action itself uses.

| Action | Version | Notes |
| --- | --- | --- |
| `actions/checkout` | `v7` | Blocks checking out fork PR code under `pull_request_target` / `workflow_run`. The kits only use `pull_request` and `push`. |
| `actions/setup-node` | `v7` | ESM build; no longer writes a dummy `NODE_AUTH_TOKEN`. `cache: npm` still needs a lockfile. |
| `actions/cache` | `v6` | ESM build; same inputs. |
| `actions/upload-artifact` | `v7` | ESM build and direct uploads; same inputs. |
| `shivammathur/setup-php` | `v2` | Already the latest major. |
| `browser-actions/setup-chrome` | `v2` | Already the latest major. |
| `nanasess/setup-chromedriver` | `v3` | TypeScript rewrite; same inputs and install path. |

The nestjs-react reference pins SHAs: `actions/setup-node` v7.1.0 and
`actions/cache` v6.1.0. Node 25 and later ship without Corepack, so the reference
jobs that run pnpm install `corepack@latest` under `$HOME/.local` first. The
checker warns when a workflow uses an older major of one of these actions.

The nestjs-react skeleton keeps TypeScript `6.0.3`. Its Playwright suite lives in
`apps/web` and shares the workspace compiler with the NestJS API, so moving it to
TypeScript 7 is a separate upgrade of the whole skeleton, not of the e2e kit.

## Moodle plugin layout

When the repository is a single plugin (`version.php` with `$plugin->component`
at the root), `.github/scripts/plugin-ci-install.sh` copies the plugin to
`$RUNNER_TEMP/moodle-ci/plugin-src` and installs `moodle-plugin-ci`, Moodle and
moodledata under `$RUNNER_TEMP/moodle-ci`, outside the checkout, with
`--no-init`; it deletes the `behat_faildump_path` line from moodle-plugin-ci's
`config.php` and initializes Behat only. Unit tests use the root
`tests/phpunit.xml` (isolated). Behat runs Moodle's
`admin/tool/behat/cli/run.php --format=junit`, because `moodle-plugin-ci behat`
has no JUnit output. The script removes `NODE_VERSION` from the
`moodle-plugin-ci install` environment. Moodle's `npx grunt ignorefiles` needs
the Node in Moodle's `.nvmrc` (Moodle 5.3: `>=22.11 <23`), and `moodle-plugin-ci`
installs that version with the runner's nvm.

Moodle 5.3 pins PHPUnit 12 for the isolated suite, which requires each test
class name to match its file name. Plugin tests use the plugin namespace and a short class name, such as
`namespace local_x; final class greeter_test extends \advanced_testcase`.

## Install behavior

1. Render `shared/project/` and `<kit>/project/` (kit files win) with the stack
   values. Unknown `@@TOKEN@@` markers abort init. A line that is only an empty
   marker is dropped.
2. Write the rendered files, examples, guides, the checker, and `kit.json` under
   `.specify/testing/`.
3. When the integration is not `none`, write each project file at the root only
   if it does not exist. Existing files are never replaced; `kit.json` records
   `written` and `skipped_existing`.
4. In the same case, add the kit's local artifacts to the root `.gitignore`:
   `/reports/` (JUnit files) for every kit and `/moodle-core/` (cloned Moodle)
   for the Moodle stacks. An existing `.gitignore` only gets the lines it lacks,
   under `# Artefactos locales del kit de testing MAS`, with its line endings
   kept; `reports`, `reports/` and `/reports` count as present. A missing
   `.gitignore` is created. `kit.json` records `gitignore` and
   `gitignore_added`. `render --out` applies the same rule.

All writes go through the init file-change journal, so a failed init rolls them
back.

## Checker and skill

- `python3 .specify/testing/check_testing_config.py [--root DIR] [--json]`
  reports Node pins, runners, Playwright artifact flags, screenshot calls, kit
  completeness, and leftover markers. Exit code 1 means at least one `ERROR`.
  It warns (`WARN`, check `gitignore`) when `.gitignore` lacks a line from
  `kit.json` `gitignore`; without `kit.json` it expects `/reports/` when
  `.github/` writes `reports/` and `/moodle-core/` when it mentions `moodle-core`.
- The `mas-testing-config` skill
  (`presets/mas-core/skills/mas-testing-config/SKILL.md`) tells an agent how to
  fix each finding and adapt the kit to another project.
- `python -m specify_cli.mas_testing render --stack <id> --out <dir>` renders a
  kit for a project that was not created with `specify init`.

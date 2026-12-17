# Clean-Code Gate

`check-clean-diff.sh` (and its PowerShell twin `check-clean-diff.ps1`) measures
the files a pull request changes and counts findings on added lines only. It
runs from `check-hygiene.sh` locally and from `.github/workflows/pr-hygiene.yml`
in CI. Constitution principle XIII (template 1.6.0) makes it mandatory.

## Tools per stack

| Stack | PHP | JS/TS | Duplication | Findings |
| --- | --- | --- | --- | --- |
| cakephp2-mysql | PHPMD, stack ruleset | – | jscpd | inform |
| moodle3 | PHPMD, stack ruleset | – | jscpd | inform |
| moodle5-plugin | PHPMD, stack ruleset | – | jscpd | block (baseline aware) |
| moodle5-portal | PHPMD, stack ruleset | – | jscpd | block (baseline aware) |
| laravel-inertia-react | PHPMD, stack ruleset | ESLint + sonarjs + typescript-eslint | jscpd | block (baseline aware) |
| nestjs-react | – | ESLint with the project's `eslint.config.js` | jscpd | block (baseline aware) |

A required tool that is missing, crashes, or cannot load its configuration fails
the gate in every mode. `.specify/clean-baseline.txt` lists accepted findings,
one per line, exactly as the gate prints them after the `clean-code:` prefix.

## PHPMD rulesets

Each PHP stack ships `presets/mas-stack-<id>/templates/phpmd.xml`. `specify init`
installs it as `.specify/templates/phpmd.xml`. All rulesets use cleancode,
codesize, design, naming, and unusedcode with these thresholds: cyclomatic
complexity 10, NPath 200, 60 lines per method, 400 lines per class, 5
parameters, 15 public methods, 25 methods, class complexity 50, and variable
names from 3 to 30 characters. `ElseExpression` is off in every stack.

| Stack | Also excluded | Why |
| --- | --- | --- |
| Moodle (3 stacks) | `StaticAccess`, `MissingImport`, `UndefinedVariable`, `LongClassName`; `$DB`, `$CFG`, `$USER`, `$PAGE`, `$OUTPUT`, `$SITE`, `$COURSE` allowed as short names | Moodle's static core API, global classes, variables filled by `config.php`, `lang/`, `db/`, and `version.php`, and frankenstyle names |
| Laravel | `StaticAccess` | facades and Eloquent |
| CakePHP 2 | `StaticAccess`, `MissingImport`, `UnusedFormalParameter` | static registries, no namespaces, fixed callback signatures |

## Static analysis gates (check-static)

`check-static.sh` / `check-static.ps1` run the gates listed in `static_gates` of
`.specify/hygiene.yml`, from `check-hygiene.sh` locally and from a step of
`pr-hygiene.yml` in CI. They block in every stack, legacy ones too, because they
cannot drown a legacy project: phpcs counts only added lines, and Larastan keeps
inherited code in a baseline. A gate whose tool is missing or cannot run fails.

| Stack | Gates | Configuration |
| --- | --- | --- |
| cakephp2-mysql | phpcs | `.specify/templates/phpcs.xml` (MAS-CakePHP2) |
| moodle3, moodle5-plugin, moodle5-portal | phpcs | `.specify/templates/phpcs.xml` (moodle-extra plus MAS additions) |
| laravel-inertia-react | larastan, tsc | `phpstan.neon.dist` (level 6) and `phpstan-baseline.neon`; `tsc_projects` (`tsconfig.json`) |
| nestjs-react | none here | the skeleton's own `pnpm typecheck` and `pnpm lint` gates |

A project may override the phpcs ruleset with `phpcs.xml.dist` at its root.

**phpcs and PHPMD split the work.** PHPMD owns size and complexity (the
thresholds above). phpcs owns format, naming, docblocks and forbidden constructs
(`var_dump`, `print_r`, `eval`, backticks, `@`), plus a nesting limit of 4
(absolute 5) that PHPMD does not measure. Neither repeats the other's rules.

**Moodle: moodle-extra plus MAS additions.** The base is `moodle-extra` from
`moodlehq/moodle-cs` 3.9: the `moodle` standard that `moodle-plugin-ci phpcs`
runs, plus constant visibility and PHPUnit data-provider checks. MAS adds the
forbidden debug functions not already in moodle-cs, `eval`, backticks, silenced
errors and the nesting limit.

**CakePHP 2: MAS-CakePHP2, not plain PSR-12 nor the CakePHP standard.** Plain
PSR-12 fights CakePHP 2's own conventions (tabs, opening braces on the same
line, no namespaces, `_` for protected members, docblocks at column 0, `(int)$x`)
and would flag almost every line, so it would be switched off. The CakePHP
standard does not fit either: `cakephp/cakephp-codesniffer` 5.x targets
CakePHP 4/5 (namespaces, PHP 8.1 types), and the 1.x line for CakePHP 2 needs
phpcs 1.x/2.x and is unmaintained. MAS-CakePHP2 keeps PSR-12's language-level
rules that do not conflict (lowercase keywords, constants and types, visibility
on every method and property, one statement per line, `elseif`, no closing tag,
Unix line endings, operator spacing) and writes CakePHP 2's conventions as phpcs
3 sniffs. Views (`.ctp`) are templates: PHPMD measures them, phpcs does not.
Stock framework files (`app/webroot`, `app/Console/cake.php`, `app/Config/Schema`)
are excluded.

**Larastan: level 6, the baseline only shrinks.** `specify init` writes
`phpstan.neon.dist` and an empty `phpstan-baseline.neon` when they are missing
(project-owned, never overwritten). With a diff, the gate fails when a change
adds `message:`, `path:` or `identifier:` entries or raises a `count:` in an
existing baseline. Only the change that first adds the baseline file may fill
it, and even then not for files that change adds.

**tsc.** `tsc --noEmit -p <project>` for each `tsc_projects` entry; any `error TS`
fails.

## What is never measured

The gate never measures `.specify/`, `moodle-core/`, the paths in
`size_excludes` (vendor directories and Moodle core directories), or Blade
templates. In Moodle stacks, `check-debug-leftovers` accepts the exact line
`defined('MOODLE_INTERNAL') || die();`. Any other `die()` still fails.

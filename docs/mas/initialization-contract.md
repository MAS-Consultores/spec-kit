# Stack-Aware Initialization Contract

This document defines the future MAS behavior for:

```bash
specify init . --stack <stack-id>
```

The contract applies equally to `specify init <project-name> --stack <stack-id>`
unless a later implementation explicitly limits stack-aware initialization to
existing directories.

In the MAS fork, `--stack` is required for normal project initialization.
Stack-less initialization is not a supported path for MAS delivery projects. If
maintainers keep a stack-less path for upstream compatibility, testing, or preset
development, it must be explicitly framed as maintainer/dev-only and must not
write MAS stack memory.

## Concept

`--stack` is a first-class selector of bundled MAS company presets. It is not a
free-form technology description and it is not a replacement for the existing
Spec Kit integration selector.

Selecting a stack must:

- validate the stack ID against the MAS stack catalog;
- install the shared company preset `mas-core`;
- install exactly one stack-specific preset;
- write project memory files that persist the selected stack and its security
  context;
- keep later workflow commands aligned with the selected stack.

## Difference From Upstream Behavior

Current upstream behavior supports `specify init --preset <preset-id>`, which
installs at most one explicitly named preset after shared infrastructure,
integration state, and the constitution file are initialized.

MAS stack-aware initialization changes the meaning of this entry point:

- upstream: presets are user-selected optional customizations;
- MAS fork: `--stack` is the approved company stack selector and installs a
  prescribed preset composition;
- upstream: planning may ask for or infer a technology stack;
- MAS fork: planning validates against the stack selected during init.

The existing `--integration`, `--script`, `--here`, `--force`,
`--branch-numbering`, and agent-specific options should remain user-configurable
unless they conflict with a documented MAS policy.

`--preset` is mutually exclusive with `--stack` in the initial MAS
implementation. Additive preset composition may be designed later, but Phase 2
must reject commands that provide both options.

## Missing Stack Flow

If a normal MAS project initialization omits `--stack`, init must fail before
writing project files or installing presets. The error should explain that MAS
projects require an approved stack and list the valid stack IDs.

Any retained stack-less mode must be opt-in, maintainer/dev-only, and outside the
normal MAS project contract.

## Accepted Values

Only the following stack IDs are valid:

- `cakephp2-mysql`
- `moodle3`
- `moodle5-plugin`
- `moodle5-portal`
- `laravel-inertia-react`
- `nestjs-react`

Validation must be exact, case-sensitive, and based on the canonical catalog in
[Stack Catalog](stack-catalog.md). If a user supplies an invalid value, init must
fail before writing project files or installing presets.

The error should include:

- the invalid value;
- the list of valid stack IDs;
- an example command.

## Preset Mapping

The implementation must map each stack ID to this preset composition:

| Stack ID | Installed Presets |
| --- | --- |
| `cakephp2-mysql` | `mas-core` + `mas-stack-cakephp2-mysql` |
| `moodle3` | `mas-core` + `mas-stack-moodle3` |
| `moodle5-plugin` | `mas-core` + `mas-stack-moodle5-plugin` |
| `moodle5-portal` | `mas-core` + `mas-stack-moodle5-portal` |
| `laravel-inertia-react` | `mas-core` + `mas-stack-laravel-inertia-react` |
| `nestjs-react` | `mas-core` + `mas-stack-nestjs-react` |

The exact preset IDs above are the Phase 2 implementation contract. They are
explicit, namespaced, and do not conflict with the shorter stack IDs used by
`--stack`.

## Valid Stack Flow

When `--stack` is valid, init should execute this conceptual flow:

1. Parse and validate the normal init options.
2. Validate `--stack` against the MAS stack catalog.
3. Reject `--preset` if it was also supplied.
4. Resolve the selected integration and script type using existing Spec Kit
   behavior.
5. Install the selected integration.
6. Install shared Spec Kit infrastructure into `.specify/scripts/` and
   `.specify/templates/`.
7. Install bundled preset `mas-core`.
8. Install the stack-specific bundled preset for the selected stack.
9. Install external agent skills declared in `stack-skills.yml` manifests
   (`mas-core` shared skills plus stack-specific skills) via `npx skills add`,
   when the selected integration uses skills mode and network tooling is
   available. Skills are installed without the `speckit-` prefix (for example
   `find-skills`, `vercel-react-best-practices`). Use `--skip-external-skills`
   to skip this step or `--strict-external-skills` to fail init when a required
   skill cannot be installed.
10. Initialize `.specify/memory/constitution.md` from the MAS source of truth.
   The implementation must install the selected MAS presets early enough that
   constitution initialization uses the `mas-core` constitution content, not the
   upstream generic default followed by ad hoc replacement.
11. Persist normal init options in `.specify/init-options.json`, extended with
   stack metadata and `external_skills` install results.
12. Write MAS project memory files:
    - `.specify/memory/stack.md`
    - `.specify/memory/security-guidelines.md`
    - `.specify/memory/stack-context.md`
13. Install the bundled `speckit` workflow and any default extensions using
    existing behavior.
14. Print next steps that show the selected stack and remind the user that
    `speckit-plan` will validate against it. Do not recommend running
    `speckit.constitution` or `speckit-constitution`: the constitution is
    already written from the stack during init. The follow-up list for a
    caller without a stack still starts with `constitution`. This fork
    rejects `specify init` without `--stack` before that panel, so upstream
    tests that omit `--stack` fail at validation and do not exercise the
    panel. That rejection is intentional; those inherited tests are not
    rewritten.

## Invalid Stack Flow

If `--stack` is invalid:

- no presets should be installed;
- no MAS memory files should be written;
- the command should exit non-zero;
- any failure must happen before partial stack-aware setup occurs.

If normal upstream initialization has already created files before the invalid
stack is detected, the implementation is incorrectly ordered.

## Artifacts Written During Init

Future stack-aware init must produce the normal upstream artifacts plus these MAS
artifacts:

| Artifact | Purpose |
| --- | --- |
| `.specify/presets/mas-core/` | Shared MAS governance, templates, and command adjustments |
| `.specify/presets/mas-stack-<stack-id>/` | Selected stack-specific preset |
| `.specify/memory/stack.md` | Human-readable selected stack contract |
| `.specify/memory/security-guidelines.md` | Stack-specific security guidance copied from the selected preset |
| `.specify/memory/stack-context.md` | Expanded constraints, anti-patterns, expected artifacts, and validation notes |
| `.specify/init-options.json` | Existing init state extended with `stack` metadata |
| `.specify/testing/` | Rendered testing kit, examples, checker, and `kit.json` (see [testing-kits.md](testing-kits.md)) |
| `.github/workflows/tests.yml`, `.github/scripts/`, `e2e/` | Testing kit project files, written only when missing and when the integration is not `none` |
| `.github/workflows/pr-hygiene.yml` (PHP stacks), `security.yml`, `conventional-commits.yml` | MAS gates that run on pull requests to `testing`, `master` and `main`; every stack except nestjs-react, and only when the integration is not `none` (nestjs-react validates commits inside `lint-gates.yml`) |

The stack metadata in `.specify/init-options.json` should be machine-readable.
A recommended shape is:

```json
{
  "stack": "cakephp2-mysql",
  "stack_display_name": "CakePHP 2.x + MySQL",
  "mas_presets": ["mas-core", "mas-stack-cakephp2-mysql"],
  "external_skills": [
    {
      "source": "vercel-labs/skills",
      "skill": "find-skills",
      "status": "installed",
      "reason": ""
    }
  ]
}
```

The Markdown files remain the primary agent-readable memory surface.

## Integration command files

`--integration cursor-agent` installs Spec Kit commands as
`.cursor/skills/speckit-*/SKILL.md`. It does not install `.cursor/commands`.
Other skills-mode integrations use their own skills directory (for example
`.agents/skills/` for Codex and `.claude/skills/` for Claude).

## User-Configurable At Init

Users may configure:

- target directory or `--here`;
- integration through `--integration`;
- integration-specific options;
- shell script type through `--script`;
- branch numbering;
- normal `--force` behavior for merging into directories that already contain project files. A directory whose only entry is `.git` (the usual `git init` then `specify init .` flow) does not require `--force`;
- `--skip-external-skills` to skip `npx skills` installation during init;
- `--strict-external-skills` to require every declared external skill to
  install successfully (default is fail-soft when `npx` or the network is
  unavailable).

External skills need Node.js (`npx` on PATH). On Windows, Specify resolves the
full `npx` path before spawning the install subprocess to avoid `[WinError 2]`.

Users must not configure:

- arbitrary stack IDs;
- stack-less initialization for normal MAS delivery projects;
- `--preset` together with `--stack`;
- more than one stack preset through `--stack`;
- stack-specific security files independently of the selected stack;
- a stack preset that does not match the selected stack.

The first MAS implementation must reject `--preset` together with `--stack`.
Users who need additional preset composition require a later, explicit design.

## Kit refresh: `specify init --here --force` over an existing project

Running `specify init --here --force --stack <id> --integration <key>` in a
project that already has `.specify/` refreshes what the kit owns and keeps what
the project owns. Init prints a **Kit refresh** panel with three lists
(updated, kept, already current) and, when something is still behind the kit,
a **Not up to date** list. It only prints `Project ready.` when nothing is
behind; otherwise it prints `Project initialized, but NOT up to date with the
kit.`

| What | Owner | On re-init |
| --- | --- | --- |
| `.specify/presets/mas-core`, `.specify/presets/mas-stack-<id>` | kit | Reinstalled (whole plan, in plan order) when the installed content differs from the bundled preset. Agent commands and skills are re-registered. |
| `.specify/scripts`, `.specify/templates`, `.specify/reference`, `.specify/testing`, `.specify/semgrep`, `.specify/hygiene.yml`, `.specify/memory/{stack,stack-context,security-guidelines,language-policy}.md` | kit | Rewritten. |
| `eslint.clean.config.mjs`, `.github/workflows/pr-hygiene.yml`, PR templates | kit | Rewritten; listed when they change. `CODEOWNERS` and `.gitignore` are merged, never replaced. |
| `.github/workflows/security.yml` and `.github/workflows/conventional-commits.yml` (every stack except nestjs-react, whose skeleton ships its own; only when the integration is not `none`) | project after install | Written when missing. Updated only when it is still identical (CRLF ignored) to the previous kit copy in `.specify/templates/ci/security.yml` or `.specify/templates/ci/conventional-commits.yml`; otherwise kept and listed. |
| `.specify/memory/constitution.md` | kit until amended | Replaced when it is an unmodified kit copy: its sha256 matches `.specify/memory/.constitution-template.json` or a known kit release (1.3.0 to 1.6.0). If the project amended it and its `**Version**` is lower than the kit's, it is kept, the kit's proposal is written to `.specify/memory/constitution.kit-<version>.md`, and init reports it as not up to date. Merge the proposal, set `**Version**` to the kit's version or higher, and run init again. An amended constitution whose version is already ≥ the kit's is kept without a warning. |
| Testing-kit root files (`.github/workflows/*.yml`, `e2e/…`, `phpunit*.xml`, …) | project after install | Updated only when the file is still byte-identical (CRLF ignored) to the previous kit copy in `.specify/testing/project/`. Otherwise kept and listed with the path of the new kit version. Missing files are written, as before. |
| nestjs-react skeleton tooling at the root (`eslint/`, `scripts/`, `.github/workflows/`, `.githooks/`, `templates/`, `eslint.config.js`, `knip*.json`, `quality-gates.json`, `.dependency-cruiser*.cjs`, `.oxlintrc.json`, `commitlint.config.mjs`, `tsconfig.base.json`, …) | project after copy | Same three-way rule against the previous `.specify/reference/`. New skeleton files are not copied. |
| `specs/`, application code (`apps/`, `packages/`, `app/`, `classes/`, …), `package.json`, lockfiles, `quality-baseline.json`, `README.md`, `AGENTS.md` | project | Never touched. |

Example (a v4 project created with the 1.5.0 kit):

```text
├── ● Install MAS presets (mas-core + mas-stack-nestjs-react (updated: mas-core, mas-stack-nestjs-react))
├── ● Constitution setup (updated 1.5.0 → 1.6.0)
└── ● Finalize (project ready)

╭──── Kit refresh — specify 1.4.4+mas.5, constitution 1.6.0 ────╮
│  Updated from the kit:                                         │
│    • .specify/presets/mas-core (content differed from the kit) │
│    • eslint/modularity.js (unmodified kit copy)                │
│    • .specify/memory/constitution.md (1.5.0 → 1.6.0, ...)      │
│  Kept (changed by the project):                                │
│    • eslint.config.js — differs from the kit; the kit version  │
│      is in .specify/reference/eslint.config.js                 │
╰────────────────────────────────────────────────────────────────╯

Project ready.
```

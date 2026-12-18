---
name: brain:init
description: Use when a project has no brain section yet (no brain set, or its section CLAUDE.md is missing), or when its brain's DREAM.md is missing, lacks a config block, fails uruk dream config, blocks brain:dream, or project sources of truth changed
---

# Brain Init & Dream Configuration

Scaffold the project's **section** in its brain and create or update `<brain>/DREAM.md` (schema: `dream-md-schema.md` in the `brain:dream` skill's directory).

A project's brain is a section (`projects/<key>/`) inside the shared brain repo, `main` — never a separate repo.

**Strict scope:** scaffolding is non-destructive and additive only (never overwrite existing brain files). All writes go strictly under `<brain>` — never write project-specific details into any skill or repository file.

## Project rules

Before anything else, load the user's rules for this skill in this project:

1. Run `git rev-parse --path-format=absolute --git-common-dir`. `<project>` is the name of the folder that contains the path it prints (the main checkout, so worktrees share rules). Outside a git repo there are no project rules.
2. If `~/.config/skillz/directives/<project>/brain:init/` exists, read every `*.md` file in it, in name order. If it does not exist there are no project rules; carry on without mentioning it.
3. Follow them for the whole skill, alongside the repo's `CLAUDE.md` / `AGENTS.md`. Where one conflicts with a default in this skill, the project rule wins.

## Resolve Paths & Tools

- `<key>` is the project key passed in `$ARGUMENTS`, else the cwd's project; ask the user if neither resolves. An unregistered project is fine — Part 1 registers it.
- `uruk project show [<key>] --output json` gives `data.brain_dir` → `<section>`, `data.brain` → `<brain-name>`, and `data.brain_section` → the section's brain-relative path.
- `<brain>` (the brain root: git repo, `DREAM.md`, `.dream/`) is `uruk dream path --brain <brain-name>`.
- **Brain choice:** every project belongs in the `main` brain (at `~/.uruk/brain`). `uruk project init` picks it by default (see `uruk brain list`). Use another brain only when the user names one, and confirm it.
- Pass `--brain <brain-name>` to every `uruk dream` command. Run every `git` command from inside `<brain>` (`cd <brain>` first).

## Part 1: Scaffold the Project Section

Only create what is missing; never overwrite. Record created vs `"already present"`.

1. **Preferred — `uruk project init`:** from the project root run `uruk project init <key>` (add `--brain <name>` only if the user picked a brain other than the root's default). It is idempotent and prints each step's status: git repo, project registration, brain, sparse set, brain section (`<section>/CLAUDE.md`, `reference/CLAUDE.md`, `working/CLAUDE.md` where missing), pointer in `<brain>/CLAUDE.md`, commit `brain: add project <key>`, and push if the brain has a remote.
   - Push failed → retry with `uruk brain sync <brain-name>`; report a conflict instead of resolving it.
   - Stopped on an uncommitted `<brain>/CLAUDE.md` → report it to the user; never commit or revert their edit.
2. **No brain:** if the brain step is `skipped` ("no brain for this root") or `uruk brain list` is empty, stop and ask the user which brain to use. Registering or cloning a brain (`uruk brain add`, `uruk brain clone`; both default `--path` to `~/.uruk/brain`, where the main brain lives) is the user's call.
3. **Fallback** (custom `brain_section`, or the user declines `project init`):
   - Create only the missing `<section>/CLAUDE.md` (orientation + links to `reference/CLAUDE.md` and `working/CLAUDE.md`), `<section>/reference/CLAUDE.md` and `<section>/working/CLAUDE.md` (one-line pointer index stubs: `- [Title](file.md) — one-line hook`). If `<section>/CLAUDE.md` already exists, skip the two index stubs (respect existing conventions).
   - Add `- [<key>](<brain_section>/CLAUDE.md)` to `<brain>/CLAUDE.md` if absent.
   - `cd <brain>`, stage only those files, commit `"brain: add project <key>"` with the user's normal git config (never `--no-gpg-sign` or an author override; stop and show the error on failure).
4. **Never** `git init` a section or create a new brain repo. `<brain>` must already be a git repo; if `<brain>/.git` is absent, stop and report.
5. Report created vs already-present paths and any commit made.

## Part 2: Configure or Update `<brain>/DREAM.md`

`DREAM.md` is one per brain, shared by all its sections. Run this part automatically if it is missing or lacks a ```` ```toml ```` config block, or whenever invoked to update dream config.

1. **Read existing files:** `<brain>/DREAM.md` (if already configured, show exact proposed diffs before changing; if legacy table-only or stub, carry values over and confirm), `<brain>/CLAUDE.md`, `<section>/CLAUDE.md`, and their indexes.
2. **Inspect before asking:**
   - Top-level folders of each section (`shared/`, `projects/<key>/`) → draft `[[folders]]` (paths are section-relative, e.g. `reference`, `working`; `role`, and `promote_to` for scratch). A new section with only `reference/` and `working/` usually needs no change.
   - Scan brain text for ref-like strings (issue keys, PR refs/URLs, branch names, ticket IDs); group and count candidates. uruk tickets use the ref kind `ticket` with patterns only and no `check` — `uruk dream` checks them natively.
   - Check which CLI tools actually exist (`command -v`, or `test -x` for absolute paths). Propose only existing read-only check commands; keep uncheckable kinds without `check` so they record as `unknown`.
   - Repos from workspace remotes + cited refs (mark missing local clones `—`).
   - Generated/vendored files → draft `off_limits`.
   - Harvest sources: matching `~/.claude/projects/` dirs (local clones, and temporary clones under `~/projects/__clones__/` → `-…-projects---clones---<project>-*`; legacy ur pool-slot and transcript dirs only if they already exist) and the project memory dir; default `since` = 30 days ago. Add the new project's dirs to the brain's existing `[harvest]` lists — never replace other projects' entries.
3. **Confirm one topic at a time** (leading with your draft):
   - Ref kinds: patterns, canonical `id`, read-only argv `check`, state regex, `done` / `not_done` sets.
   - Discovery allowed, sources, and call budget.
   - `[harvest]` directories and `since` (note that `/brain:dream` writes harvested learnings into the brain).
   - `quiet_days` and durable doc review cadence (default 1/run, 30d initial, 7–180d bounds).
   - `off_limits` paths.
4. **Write `<brain>/DREAM.md`:** `## Config` TOML block (per `dream-md-schema.md`) plus prose `Repos` and `Discovery sources` sections. Omit unconfirmed keys rather than guessing.
5. **Validate (mandatory):**
   - `uruk dream config --brain <brain-name>` must succeed.
   - For **every** ref kind with `check`, and `ticket`, run BOTH `uruk dream try --brain <brain-name> <kind> <real-ref>` (must come out done or not done) AND `uruk dream try --brain <brain-name> <kind> <made-up-ref>` (must come out `unknown` / `done: null`, NOT not done; for `ticket` a made-up ID reads `missing`, which counts as done) and show both outputs before accepting.
6. **Frontmatter rule:** add the scratch-stream frontmatter rule (`status`, `refs` using `DREAM.md` kinds, `last-verified`) to `<section>/CLAUDE.md` if absent.
7. **Commit:** `cd <brain>`, stage ONLY modified files (e.g. `git add DREAM.md <brain_section>/CLAUDE.md`), commit `"brain:init: configure dream"`, then `uruk brain sync <brain-name>` if a remote exists (never add one).
8. **Report:** summarize what was written, mention noticed brain issues, and suggest running `/brain:dream` (do not fix brain content or backfill frontmatter here).

## Guardrails

- Never overwrite existing brain files or create index stubs when `<section>/CLAUDE.md` already exists.
- Never create a separate brain repo, `git init` a section, or register/clone a brain without the user's say-so.
- Never write a project's section into a brain other than `main` unless the user named it.
- Never accept a ref kind without showing `uruk dream try` outputs for BOTH a real and a made-up ID.
- Never configure a `check` command that writes, comments, or mutates state.
- Never write helper scripts into `<brain>` (mechanical logic belongs in `uruk dream`) or leak project specifics outside `<brain>`.
- Never ignore `.dream/` in `.gitignore`, never add a remote, never force-push or pass `--no-gpg-sign`.

$ARGUMENTS
<!-- compiled-from: specs/brain:init.md@39b72aa4996c profile:local@38d1341a1946 -->

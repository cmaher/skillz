# brain:init

- **Trigger:** A project has no brain section (no brain set, or `<section>/CLAUDE.md` missing), or `<brain>/DREAM.md` is missing, has no config block, fails `uruk dream config`, blocks `brain:dream`, or project sources of truth changed.
- **Merges:** `brain:init` + `brain:dream-init`
- **Assets:** references `dream-md-schema.md` (stored alongside `brain:dream`)

## Core
- **Strict scope:** non-destructive and additive for scaffolding; writes **only** under `<brain>` (never project-specific info into any skill or repo file). A project's brain is a **section** (`projects/<key>/`) inside the shared brain (`main`) — never a separate repo.
- **Part 1 — Scaffold the project section (only create what is missing; never overwrite):**
  - Preferred: from the project root run `uruk project init <key>` (add `--brain <name>` only if the user picked a brain other than the default for the root). It is idempotent and reports each step: registers the project, sets its brain, adds the section to the sparse checkout, creates `<section>/CLAUDE.md`, `reference/CLAUDE.md` and `working/CLAUDE.md` where missing, adds a pointer to `<brain>/CLAUDE.md`, commits `brain: add project <key>`, and pushes if the brain has a remote (if the push fails, retry with `uruk brain sync <brain-name>`). If it stops on an uncommitted `<brain>/CLAUDE.md`, report that to the user — never commit or revert their edit.
  - If `uruk project init` skips the brain step ("no brain for this root"), or no brain is registered (`uruk brain list` is empty), stop and ask the user which brain to use; registering or cloning a brain (`uruk brain add`, `uruk brain clone`; both default `--path` to `~/.uruk/brain`, where the main brain lives) is the user's call.
  - Fallback (custom `brain_section`, or the user declines `project init`): create only the missing `<section>/CLAUDE.md` (orientation + links to `reference/CLAUDE.md` and `working/CLAUDE.md`), `reference/CLAUDE.md` and `working/CLAUDE.md` (one-line pointer index stubs); skip the two index stubs if `<section>/CLAUDE.md` already exists (respect existing index conventions). Add a `- [<key>](<brain_section>/CLAUDE.md)` pointer to `<brain>/CLAUDE.md` if absent; `cd <brain>`, stage only those files, commit `"brain: add project <key>"` using normal git config (no `--no-gpg-sign` or author override; stop on error).
  - Never `git init` a section or create a new brain repo; `<brain>` must already be a git repo (else stop and report).
  - Report created vs already-present paths and any commit made.
- **Part 2 — Configure or update `<brain>/DREAM.md` (one per brain, shared by all its sections; run automatically if it has no `toml` config block, or whenever invoked to update dream config):**
  - Read `<brain>/DREAM.md` (if already configured, show diffs before changing; if legacy table-only or stub, migrate values and confirm), `<brain>/CLAUDE.md`, `<section>/CLAUDE.md`, and their indexes.
  - **Inspect before asking:**
    - Top-level folders of each section (`shared/`, `projects/<key>/`) → draft `[[folders]]` (paths are section-relative, e.g. `reference`, `working`; `role`, `promote_to` for scratch). A new section with only `reference/` and `working/` usually needs no change.
    - Scan brain text for ref-like patterns (issue keys, PR refs/URLs, branches, ticket IDs), group & count candidates. uruk tickets use the ref kind `ticket` (patterns only, no `check`: `uruk dream` checks them natively).
    - Check which CLI tools actually exist (`command -v` / `test -x`); only propose existing read-only check commands (keep uncheckable kinds without `check` so they record as `unknown`).
    - Repos from workspace remotes + cited refs (mark missing local clones `—`).
    - Generated/vendored files → draft `off_limits`.
    - Harvest sources: matching `~/.claude/projects/` dirs (local clones + temporary clones under `~/projects/__clones__/`; legacy ur pool-slot and transcript dirs only if they already exist) and the project memory dir; default `since` = 30 days ago. Add the new project's dirs to the brain's existing `[harvest]` lists rather than replacing them.
  - **Confirm with user one topic at a time** (with draft defaults): ref kinds (patterns, canonical `id`, read-only argv `check`, state extraction, done/not_done sets), discovery sources & call budget, `[harvest]` dirs & `since` (noting dream writes harvested learnings into brain), `quiet_days` & review cadence (default 1/run, 30d initial, 7–180d bounds), `off_limits`.
  - Write `<brain>/DREAM.md` (`## Config` TOML per `dream-md-schema.md` + prose `Repos` / `Discovery sources`; omit unconfirmed keys rather than guessing).
  - **Mandatory validation:**
    1. `uruk dream config --brain <brain-name>` must succeed.
    2. For EVERY ref kind with `check` (and `ticket`), run `uruk dream try --brain <brain-name> <kind> <real-ref>` (must be done or not_done) AND `uruk dream try --brain <brain-name> <kind> <made-up-ref>` (must be `unknown` / `done: null`, NOT not_done; a missing uruk ticket reads `missing`, done) and show both outputs before accepting.
  - Add frontmatter rule (`status`, `refs`, `last-verified`) to `<section>/CLAUDE.md` if absent.
  - `cd <brain>`, stage only modified files (e.g. `git add DREAM.md <brain_section>/CLAUDE.md`), commit `"brain:init: configure dream"`, then `uruk brain sync <brain-name>` if a remote exists.
  - Report what was written, mention noticed brain issues, and suggest running `brain:dream` (do not fix brain content or backfill frontmatter here).

## Local
- Resolve paths with `uruk project show [<key>] --output json`, where `<key>` is the skill argument or the cwd's project (ask if neither resolves; an unregistered project is what Part 1 registers): `data.brain_dir` is `<section>`, `data.brain` is `<brain-name>`, `data.brain_section` its brain-relative path. `<brain>` (the brain root: git repo, `DREAM.md`, `.dream/`) is `uruk dream path --brain <brain-name>`.
- Brain choice: every project goes in the `main` brain (at `~/.uruk/brain`) (`uruk project init` picks it by default; check with `uruk brain list`). Use another brain only when the user names one, and confirm it.
- Pass `--brain <brain-name>` to every `uruk dream` command; run git via `cd <brain>`.

## Guardrails
- Never overwrite existing brain files or create index stubs when `<section>/CLAUDE.md` already exists.
- Never create a separate brain repo, `git init` a section, or register/clone a brain without the user's say-so.
- Never write a project's section into a brain other than `main` unless the user named it.
- Never accept a ref kind without showing `uruk dream try` output for BOTH a real and a made-up ID.
- Never configure a `check` command that mutates state, comments, or writes.
- Never write helper scripts into `<brain>` (mechanical logic belongs in `uruk dream`) or leak project specifics into skill/repo files.
- Never ignore `.dream/` in `.gitignore`, never add a remote, never force-push or bypass git signing.

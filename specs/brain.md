# brain

- **Trigger:** Loading durable project knowledge (architecture, decisions, domain facts) or transient in-progress working context stored outside the repo in the project's brain.

## Core
- **Purpose:** read-oriented access to the project's section of a user-managed brain outside the repo (`<section>/reference/` for durable knowledge, `<section>/working/` for transient streams; cross-project knowledge lives in the brain's `shared/` section). Content is user-owned — never restructure or delete brain content here (`/brain:init` scaffolds, `/brain:dream` consolidates).
- **Reading workflow:**
  1. If the project has no brain or `<section>/CLAUDE.md` is missing, report that the brain section is empty, suggest `/brain:init`, and stop.
  2. Search first: `uruk brain search "<words>" --project <key>` (all words must match; `word*` matches a prefix; `--shared` searches `shared/`; `--brain <brain-name>` alone searches the whole brain). Open the relevant hits.
  3. Only when search misses, read `<section>/CLAUDE.md` and follow its table-of-contents pointers (`reference/CLAUDE.md`, `working/CLAUDE.md`, one-line pointer indexes).
  4. Load **only** the entries relevant to the current task — never dump the whole brain indiscriminately.
- **Writing rules (when adding notes/streams):**
  - Write only inside `<section>` (or `<brain>/shared/` for genuinely cross-project knowledge) — never into another project's section or another brain.
  - New working stream (`<section>/working/<stream>/README.md` or single file) gets YAML frontmatter: `status: active`, `refs:` (using ref kinds from `<brain>/DREAM.md` when present), `last-verified: YYYY-MM-DD`.
  - **Code-that-runs check:** before recording a code fact, verify call sites and the flag/config enabling it per environment. Unused code or off-by-default features must be labeled as such.
  - Cite code by **path and symbol**, never `file:line` (line numbers rot).
  - **Git hygiene:** `cd <brain>` (the brain root is the git repo; sections are not repos), stage ONLY the files you changed, commit with `"brain: <what changed>"`. If `git remote` shows a remote, run `uruk brain sync <brain-name>` (pull --rebase, push, reindex) so other machines get it; if it stops on a conflict, report the conflicted files and leave them. With no remote, stop after commit. Never add a remote or force-push.

## Local
- Resolve paths with `uruk project show [<key>] --output json`, where `<key>` is the skill argument or the cwd's project (ask if neither resolves): `data.brain_dir` is `<section>` (absolute), `data.brain` is `<brain-name>` (`main`), `data.brain_section` is its brain-relative path (default `projects/<key>`). `<brain>` (the brain root) is `uruk dream path --brain <brain-name>`. A null `brain` means no brain is set up: suggest `/brain:init`.
- These rules replace any older `$UR_BRAIN` or per-project brain repo resolution.

## Guardrails
- Never read the whole brain when only specific pointers apply; search before walking indexes.
- Never write into another project's section or the wrong brain — always resolve `<section>` from `uruk project show` first.
- Never restructure or delete existing brain files from this skill.
- Never cite `file:line` or record unverified/dead code as live behavior.
- Never stage untouched files, add remotes, force-push, or resolve a sync conflict yourself.

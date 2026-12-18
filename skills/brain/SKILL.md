---
name: brain
description: Use when loading durable project knowledge (architecture, decisions, domain facts) or transient in-progress working context stored outside the repo in the project's brain
---

# Brain

A **brain** is a user-managed git repo of markdown outside the project repos (`main`, for every project). Each project has its own **section** in it (`projects/<key>/`: `reference/` for durable knowledge, `working/` for transient streams); cross-project knowledge lives in the brain's `shared/` section. Content is user-owned — this skill is read-oriented and never restructures or deletes brain content (`/brain:init` scaffolds; `/brain:dream` consolidates).

## Project rules

Before anything else, load the user's rules for this skill in this project:

1. Run `git rev-parse --path-format=absolute --git-common-dir`. `<project>` is the name of the folder that contains the path it prints (the main checkout, so worktrees share rules). Outside a git repo there are no project rules.
2. If `~/.config/skillz/directives/<project>/brain/` exists, read every `*.md` file in it, in name order. If it does not exist there are no project rules; carry on without mentioning it.
3. Follow them for the whole skill, alongside the repo's `CLAUDE.md` / `AGENTS.md`. Where one conflicts with a default in this skill, the project rule wins.

## Resolve Paths

1. `<key>` is the project key passed in `$ARGUMENTS`, else the cwd's project. Ask the user if neither resolves.
2. Run `uruk project show [<key>] --output json`:
   - `data.brain_dir` → `<section>` (absolute path of the project's section).
   - `data.brain` → `<brain-name>`; `data.brain_section` → the section's brain-relative path (default `projects/<key>`).
   - `data.brain` null → no brain is set up: report it, suggest `/brain:init`, and stop.
3. `<brain>` (the brain root, the git repo) is `uruk dream path --brain <brain-name>`.

Never fall back to `$UR_BRAIN` or a per-project brain repo — those are retired.

## Reading the Brain

1. If `<section>/CLAUDE.md` does not exist, report that the brain section is empty, suggest `/brain:init`, and stop.
2. **Search first:** `uruk brain search "<words>" --project <key>`. All words must match; `word*` matches a prefix. Use `--shared` for the `shared/` section, or `--brain <brain-name>` alone for the whole brain. Open the relevant hits.
3. **Only if search misses,** read `<section>/CLAUDE.md` and follow its table-of-contents pointers:
   - `<section>/reference/CLAUDE.md` — durable knowledge (architecture, decisions, domain facts).
   - `<section>/working/CLAUDE.md` — transient, in-progress context (investigations, scratch streams).
4. **Load only what applies to the current task.** Never read the whole brain indiscriminately.

## Writing Notes or Streams

- **Where:** only inside `<section>`, or `<brain>/shared/` for genuinely cross-project knowledge. Never write into another project's section or another brain.
- **New working stream** (`<section>/working/<stream>/README.md` or a single file) must carry YAML frontmatter:
  ```yaml
  ---
  status: active          # active | done | archived
  refs:                   # tickets, PRs, branches; use ref kinds from <brain>/DREAM.md when present
    - ticket: EXAMPLE-123
  last-verified: YYYY-MM-DD
  ---
  ```
- **Verify code actually runs:** before recording a code fact, check its call sites and the flag/config that enables it per environment. Unused code or off-by-default features must be labeled as such, never as live behavior.
- **Cite by path and symbol, never `file:line`** (line numbers go stale).
- **Git hygiene:**
  1. `cd <brain>` — the brain root is the git repo; sections are not repos.
  2. Stage **only** the files you changed (`git add <files>`) and commit with `"brain: <what changed>"`.
  3. If `git remote` lists a remote, run `uruk brain sync <brain-name>` (pull --rebase, push, reindex) so other machines get it. If it stops on a conflict, report the conflicted files to the user and leave them. With no remote, stop after committing.
  4. Never add a remote or force-push.

## Guardrails

- Never dump the whole brain when only specific entries are relevant; search before walking indexes.
- Never write into another project's section or the wrong brain — always resolve `<section>` from `uruk project show` first.
- Never restructure or delete existing brain files here.
- Never cite `file:line` or record unverified/dead code as live behavior.
- Never stage untouched files, add remotes, force-push, or resolve a sync conflict yourself.

$ARGUMENTS
<!-- compiled-from: specs/brain.md@8934331cb615 profile:local@38d1341a1946 -->

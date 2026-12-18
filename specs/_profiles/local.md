# Profile: Local Host (`local`)

Shared rules applied to every skill compiled into `skills/` of the skillz repo (installed into the Claude Code, Codex, and AGY skill directories by `uv run skillz.py install`).

## Environment & Runtime
- Runs interactively on the user's host machine across **Claude Code, AGY, and Codex**.
- Use agent-agnostic phrasing: avoid Claude-only syntax (`@file` includes, Claude-specific tool names when generic phrasing works).
- Rely on the repo's `CLAUDE.md` / `AGENTS.md` / `Makefile` or explicit user instructions for verification commands and project rules, plus the machine-local project rules below.

## Project Rules
- Every compiled skill has a `## Project rules` section placed before its first other `##` section, telling the agent to load the user's machine-local rules for this skill and project before doing anything else:
  1. Run `git rev-parse --path-format=absolute --git-common-dir`. `<project>` is the name of the folder that contains the path it prints (the main checkout, so worktrees share rules). Outside a git repo there are no project rules.
  2. If `~/.config/skillz/directives/<project>/<skill-name>/` exists (with the skill's own name written out), read every `*.md` file in it, in name order. If it does not exist there are no project rules; carry on without mentioning it.
  3. Follow them for the whole skill, alongside the repo's `CLAUDE.md` / `AGENTS.md`. Where one conflicts with a default in this skill, the project rule wins.
- Skills that gather rule sources list these files among them.

## Interaction & Stopping
- A human is present in the session: report outcomes, ask clarifying questions, and escalate blockers directly in chat.
- Respect explicit autonomy when invoked (e.g., `auto` still avoids interrupting except on Hard stops, then reports in chat when finished).

## Tickets & Scope
- Tickets are uruk tickets (`uruk ticket ...`; see the `uruk` skill). Pass `--output json` when parsing results, and `-p <key>` when the cwd is outside the project's registered root.
- Do not require tickets unless the user passed a ticket ID or explicitly asked to use them; work equally well from a prompt, design doc, plan, or git branch.
- uruk has no lifecycle, workflow, or dispatch machinery: status is only `open` / `in_progress` / `closed`, and "what's next" under a parent is `uruk ticket ready <parent-id>` (skipping entries that still have open children — those are sub-epics).
- Do not push or open PRs unless asked.

## Project Brain
- A project's brain is a section (`projects/<key>/` by default) inside the brain git repo (`main`, for every project), not a repo of its own.
- `<key>` is the skill argument if given, else the cwd's project; ask if neither resolves.
- `uruk project show [<key>] --output json` gives `data.brain_dir` (`<section>`, absolute), `data.brain` (`<brain-name>`; null means no brain is set up) and `data.brain_section`.
- `<brain>` (the brain root: git repo, `DREAM.md`, `.dream/`) is `uruk dream path --brain <brain-name>`. Pass `--brain <brain-name>` to `uruk dream` commands.
- Search with `uruk brain search` before walking indexes; share commits across machines with `uruk brain sync <brain-name>`.
- Run brain git commands from inside `<brain>` (`cd <brain>` first).

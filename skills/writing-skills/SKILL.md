---
name: writing-skills
description: Use when creating, editing, renaming, or removing a skill in the skillz repo, or checking that a skill works
---

# Writing Skills

## Project rules

Before anything else, load the user's rules for this skill in this project:

1. Run `git rev-parse --path-format=absolute --git-common-dir`. `<project>` is the name of the folder that contains the path it prints (the main checkout, so worktrees share rules). Outside a git repo there are no project rules.
2. If `~/.config/skillz/directives/<project>/writing-skills/` exists, read every `*.md` file in it, in name order. If it does not exist there are no project rules; carry on without mentioning it.
3. Follow them for the whole skill, alongside the repo's `CLAUDE.md` / `AGENTS.md`. Where one conflicts with a default in this skill, the project rule wins.

## Where Skills Live

All skills are in `skills/<name>/` in the skillz repo (`~/projects/skillz`). Never edit installed copies under `~/.claude/skills`, `~/.agents/skills` — those are symlinks.

| Kind | How to tell | Edit |
| --- | --- | --- |
| Compiled | `SKILL.md` ends in a `compiled-from` footer | `specs/<name>.md` (or `specs/_profiles/local.md`), then recompile per `COMPILE.md`; supporting files go in `specs/_assets/<name>/` |
| Hand-written | No footer | `SKILL.md` directly |
| `uruk`, `project:new` | In `~/projects/uruk/skills/`, linked via `external_roots` in `~/.config/skillz/config.toml` | Edit them in the uruk repo |

New skills are specs by default.

## When to Write One

For a technique or workflow you would reuse across projects. Project-specific rules belong in that project's `CLAUDE.md`, or, when they are machine-local and for one skill, in `~/.config/skillz/directives/<project>/<skill>/*.md` (every compiled skill reads them); anything a script or check can enforce should be automated instead.

## Frontmatter

Only `name` (letters, digits, `-`, `:`) and `description`, together ≤ 1024 characters. The description starts with "Use when…", lists concrete triggers and symptoms in third person, and never summarizes the workflow — agents follow the summary instead of reading the skill.

## Body

- Keep it short: say each rule once, plainly. Current models follow plain instructions; CAPS, "MUST", iron laws and long rationalization tables make them overreact.
- Say what to do, and why when the reason is not obvious. Prefer numbered steps, short tables and a short red-flags list to narrative.
- One good example beats several; skip examples the rule makes obvious.
- Point to tools' `--help` and to other skills by name instead of repeating them. Never use `@file` includes.
- Use agent-neutral wording: skills are shared with Codex and Gemini.
- Put heavy reference (100+ lines) or reusable scripts in separate files; keep everything else in `SKILL.md`.

## Testing

When the skill is meant to change behavior, give a fresh subagent a realistic task that should trigger it, with and without the skill, and check it does the right thing. Tighten only the wording that failed.

## After Any Change

1. `uv run skillz.py check` passes.
2. Run `uv run skillz.py install`, then `uv run skillz.py status` shows every path current.
<!-- compiled-from: specs/writing-skills.md@61f6f0e48467 profile:local@38d1341a1946 -->

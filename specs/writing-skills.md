# writing-skills

- **Trigger:** Creating, editing, renaming or removing a skill in the skillz repo, or checking that a skill works.

## Core
- **Where skills live:** all skills are in `skills/<name>/` in the skillz repo (`~/projects/skillz`); never edit installed copies under `~/.claude/skills`, `~/.agents/skills` (symlinks).
  - **Compiled skills** end in a `compiled-from` footer. Edit `specs/<name>.md` (or `specs/_profiles/local.md`) and recompile per `COMPILE.md`. Supporting files go in `specs/_assets/<name>/`.
  - **Hand-written skills** have no footer; edit `SKILL.md` directly.
  - New skills are specs by default.
  - `uruk` and `project:new` live in the uruk repo (`~/projects/uruk/skills/`); edit them there. skillz links them through `external_roots` in `~/.config/skillz/config.toml`.
- **When to write one:** a technique or workflow you would reuse across projects. Project-specific rules belong in that project's `CLAUDE.md`, or, when they are machine-local and for one skill, in `~/.config/skillz/directives/<project>/<skill>/*.md` (every compiled skill reads them); anything a script or check can enforce should be automated instead.
- **Frontmatter:** only `name` (letters, digits, `-`, `:`) and `description`, together ≤ 1024 characters. The description starts with "Use when…", lists concrete triggers and symptoms in third person, and never summarizes the workflow (agents follow the summary instead of reading the skill).
- **Body:**
  - Keep it short: say each rule once, plainly. Current models follow plain instructions; CAPS, "MUST", iron laws and long rationalization tables make them overreact.
  - Write what to do and why when the reason is not obvious. Prefer numbered steps, short tables and a short red-flags list to narrative.
  - One good example beats several; skip examples the rule makes obvious.
  - Point to tools' `--help` and to other skills by name instead of repeating them. Never use `@file` includes.
  - Use agent-neutral wording: skills are shared with Codex and Gemini.
  - Put heavy reference (100+ lines) or reusable scripts in separate files; keep everything else in `SKILL.md`.
- **Testing:** when the skill is meant to change behavior, give a fresh subagent a realistic task that should trigger it, with and without the skill, and check it does the right thing. Tighten only the wording that failed.
- **After any change:**
  1. `uv run skillz.py check` passes.
  2. Run `uv run skillz.py install`, then `uv run skillz.py status` shows every path current.

# skillz

Compiles and installs agent skills for Claude Code, Codex and AGY.

- `specs/<name>.md`: skill specs, the source of truth. An agent compiles them into `skills/<name>/SKILL.md` by following [COMPILE.md](COMPILE.md).
- `skills/<name>/`: compiled and hand-written skills, committed.
- `skillz.py`: a single [uv](https://docs.astral.sh/uv/) script (standard library only) that checks and installs them.

## Usage

```sh
uv run skillz.py check              # specs and compiled skills agree
uv run skillz.py install --dry-run  # print every create, update and delete
uv run skillz.py install            # link every skill into every agent skill folder
uv run skillz.py status             # current, stale, missing or unmanaged, per installed path; unread rules folders
```

## Where skills go

- Global folders get a symlink to `skills/<name>/`: `~/.claude/skills`, `~/.agents/skills` (Codex), `~/.gemini/config/skills` (AGY), and each folder in the config's `extra_skill_dirs`.
- Hand-written skills owned by other repos (e.g. uruk's `uruk` and `project:new`) are linked globally from each folder in `external_roots`, under the `name` in their frontmatter. skillz does not check them.

## Project rules

No project needs configuring. Every compiled skill starts by loading the user's rules for itself in the current project, if there are any:

- `~/.config/skillz/directives/<project>/<skill>/*.md`, read in name order.
- `<project>` is the folder name of the repo's main checkout (from `git rev-parse --path-format=absolute --git-common-dir`), so worktrees share their main checkout's rules.
- A project with no folder simply has no rules. The step comes from `specs/_profiles/local.md`, and `skillz check` fails a compiled skill without it.
- Hand-written and external skills don't read rules. `skillz install` warns about, and `skillz status` fails on, a rules folder that no compiled skill reads (e.g. a misspelled skill name).

Earlier versions copied skills with rules into each configured project. `skillz install` removes those copies and their `.git/info/exclude` block from the projects the last such install recorded, and a config with `[projects]` tables is an error that says where to move the files.

## Machine config

Optional: `~/.config/skillz/config.toml` (override with `--config`) holds `legacy_roots` and `external_roots`. See [config.example.toml](config.example.toml). Nothing project-specific belongs in this repo.

## Tests

```sh
uv run --with pytest pytest tests
```

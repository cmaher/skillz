# Compiling Skill Specs

How to compile `specs/<name>.md` into `skills/<name>/SKILL.md`. Specs are authoritative: never hand-edit a compiled `SKILL.md` — change the spec (or the profile) and recompile.

## Inputs & Outputs
- **Spec:** `specs/<name>.md` (sections: `## Core`, optional `## Local`, `## Guardrails`).
- **Profile:** `specs/_profiles/local.md` — shared rules folded into every compiled skill where relevant.
- **Output:** `skills/<name>/SKILL.md`.
- **Assets:** if the spec has an `- **Assets:**` line listing backticked files, copy each from `specs/_assets/<name>/<asset>` to `skills/<name>/<asset>` unchanged. An `Assets:` line starting with `references` points at another skill's asset and copies nothing.

## Authoring Rules
1. **Frontmatter:** YAML with ONLY `name` (matching `<name>`) and `description` (≤ 1024 chars total).
   - `description` starts with `"Use when ..."` in third person, listing concrete triggering symptoms/contexts.
   - **Never summarize the skill's workflow in `description`** (prevents agents from shortcutting the skill body).
2. **No stale ur leakage:** compiled skills must never mention ur workers or orchestration — `ur-workertools`, `@%UR_SKILL_HOOKS%`, `step-complete`, `request-human`, `pause-nudge`, `ur host-exec`, `ur ticket`, `dispatchable`, `--wip`, `--activity-author`, `ur dream`, or unattended-worker boilerplate. Tickets are `uruk ticket` (see the `uruk` skill); brain skills use `uruk project show`, `uruk brain` and `uruk dream`.
3. **Preserve every invariant:** every bullet in `## Core`, `## Local`, and `## Guardrails` must appear in the compiled skill as concrete, unambiguous instructions. Drop `<!-- REVIEW: ... -->` notes from compiled outputs.
4. **Tight & scannable:** prefer numbered steps, short tables, and explicit red-flag lists over narrative prose. Keep word counts lean while keeping discipline rules bulletproof against rationalization.
5. **Preserve `$ARGUMENTS`** at the bottom only when the skill parses invocation arguments.
6. **Provenance footer:** end every compiled `SKILL.md` with (as its last line):
   ```html
   <!-- compiled-from: specs/<name>.md@<spec-sha12> profile:local@<profile-sha12> -->
   ```
   where `<sha12>` is the first 12 hex chars of `shasum -a 256` of the spec and of `_profiles/local.md`.

## Verification After Compiling
- Run `uv run skillz.py check` (footer hashes match, every spec has an output, assets match, no compiled skill without a spec, no ur-worker leakage).
- Run `uv run skillz.py install` to link new skills into every agent skill folder (changed skills are live already: the links point at `skills/`).

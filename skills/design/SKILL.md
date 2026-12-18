---
name: design
description: Use when starting any creative work — new features, components, behavior changes, or architectural design — or when asked how to build something. Do not use for bug fixes, debugging, pure refactors, code questions, or when told to skip design.
---

# Design

Turn ideas into clear, approved designs through collaborative dialogue before any code is written.

<HARD-GATE>
Do NOT write or scaffold source code, invoke implementation skills, or transition to implementation during design. Exception: writing or saving a documentation file the user explicitly requested.
</HARD-GATE>

No task is "too simple" to design — small changes get a brief design (a few sentences) and explicit approval before implementation.

## Project rules

Before anything else, load the user's rules for this skill in this project:

1. Run `git rev-parse --path-format=absolute --git-common-dir`. `<project>` is the name of the folder that contains the path it prints (the main checkout, so worktrees share rules). Outside a git repo there are no project rules.
2. If `~/.config/skillz/directives/<project>/design/` exists, read every `*.md` file in it, in name order. If it does not exist there are no project rules; carry on without mentioning it.
3. Follow them for the whole skill, alongside the repo's `CLAUDE.md` / `AGENTS.md`. Where one conflicts with a default in this skill, the project rule wins.

## Process

Follow these steps in order:

1. **Explore context (targeted):** read relevant `CLAUDE.md`/`AGENTS.md` files, codeflows, and directly related code. If invoked on a ticket, read it (`uruk ticket show <id> --output json`) and its place in the hierarchy (`uruk ticket list --tree <id> --output json`). Never bulk-fetch unrelated ticket lists or dump unrelated files — fetch a specific ticket when you need it.
2. **Check scope:** if the ask spans multiple independent subsystems, flag it immediately and decompose into sub-projects (what the pieces are, how they relate, build order), then design one at a time. When filing tickets, the set is a uruk roadmap: one feature per sub-project, and a parent ticket for each sub-project as it is designed (see Filing a uruk Roadmap).
3. **Clarify — one question at a time:** ask **one** focused question per message (prefer multiple choice when helpful) targeting purpose, constraints, and success criteria.
4. **Propose 2–3 approaches:** concrete alternatives with trade-offs, leading with your recommended option and why.
5. **Present the design incrementally:** scale each section to complexity (a few sentences up to ~300 words) covering architecture, components/interfaces, data flow, error handling, and testing. Confirm approval after each section before moving on; go back and revise when something doesn't fit.

## Design Quality Bar

- **Isolation and clarity:** small, single-purpose units with clear interfaces — understandable without reading internals, changeable without breaking consumers.
- **Fit the existing codebase:** follow established patterns; include targeted cleanup only where existing code directly impedes the feature (no unrelated refactors).
- **Ruthless YAGNI:** drop unrequested features and speculative abstractions.
- **Resolve judgment calls now:** settle architectural and behavioral choices in the design — never defer them to the implementer.

## Output (After Design Approval)

Produce the artifact that fits the user's workflow:
- A concise approved design summary in chat, **or**
- A design/plan doc under `docs/plans/` if requested, **or**
- uruk tickets — when the project is tracked in uruk and the user asked to file tickets, or the design was invoked on a ticket.

### Filing uruk Tickets (an Epic)

1. **Parent:** create a NEW parent ticket holding the full approved design document (architecture, components, data flow, error handling, testing strategy, and every decision made):
   `uruk ticket create "Title" --body "..." --output json`
2. **Children:** one ticket per discrete task, using the body template below:
   `uruk ticket create "Task title" --parent <parent-id> --body "..." --output json`
   Children are created `open`; `uruk ticket ready <parent-id>` surfaces each one as soon as its blockers close. Pass `-p <key>` if the cwd isn't inside the project's registered root.
3. **Sub-epics:** for large designs, group tasks under sub-epics (children of the parent that themselves have children).
4. **Order:** `uruk ticket add-block <id> <blocker-id>` for hard dependencies; `uruk ticket add-link <id> <other-id>` for related, non-blocking work.
5. **Design ticket:** if invoked on an existing `design`-type ticket, link it to the new parent (`uruk ticket add-link <design-ticket-id> <parent-id>`) and close it (`uruk ticket close <design-ticket-id>`) once children exist — never leave the `design` ticket as the epic parent.

### Filing a uruk Roadmap (Several Sub-Projects)

When the design decomposed into several sub-projects; a single-project design needs no roadmap.

1. **Roadmap:** one for the whole vision:
   `uruk roadmap create "Title" --output json`
2. **Features:** one per sub-project in it:
   `uruk feature create "Title" --roadmap R-n [--status planned|backlog] --output json`
3. **Build order:** `uruk feature rank F-a --before F-b` (or `--after`).
4. **Tickets:** file the epic only for the sub-project being designed now, passing `--feature F-n` on its parent and child tickets. Sub-projects not yet designed stay features with no tickets.

### Calibrate Tickets for Implementer Subagents

Tickets are usually executed by implementer subagents (often Sonnet, via `implement` or `auto`), which have a smaller context budget and improvise less:
- **Explicit over implicit:** name exact files and patterns, never "the relevant module".
- **List what to read first:** similar existing code, crate/package `CLAUDE.md` files, relevant codeflows.
- **Small, coherent scope:** typically 1–3 files, one concern per ticket. Split cross-layer work (e.g. proto + server + client + migration). When in doubt, split.
- **Spell out what NOT to touch** in `Out of scope` — implementers over-refactor when scope is ambiguous.
- **No deferred judgment calls.**

Every child ticket body:
```
## Description
What to build and why.

## Context
How this component interacts with its neighbors — inputs, outputs, shared interfaces.

## Files to read first
- path/to/existing_similar.rs — pattern to follow
- crates/foo/CLAUDE.md — conventions

## Files to change
- path/to/file.rs (create/modify)

## Out of scope
- Things NOT to change

## Acceptance Criteria
- [ ] Concrete conditions for done
```

Stop cleanly once the design artifact or tickets are approved — no suggested next steps, no invoking implementation skills, no coding.

## Guardrails

- Never skip design because a task "looks simple".
- Never ask multiple questions in one message during discovery.
- Never jump straight to one solution without proposing 2–3 alternatives and trade-offs.
- Never write source code or start implementing during design.
- Never file child tickets without the body template, or that leave a judgment call to the implementer.
<!-- compiled-from: specs/design.md@c2bf04990956 profile:local@38d1341a1946 -->

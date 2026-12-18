# design

- **Trigger:** Creative work — new features, components, behavior changes, architecture/system design, or "how should we build X". Do NOT trigger for bug fixes, debugging, pure refactors, code questions, or when user says to skip design.
- **Assets:** `LICENSE`

## Core
- **No implementation during design:** hard gate against writing/scaffolding source code or transitioning to implementation. Exception: writing a documentation file the user explicitly asked to save/create.
- **No project is "too simple":** even small changes get a brief design + user approval before implementation.
- **Ordered collaborative process:**
  1. **Explore context:** read relevant `CLAUDE.md`/`AGENTS.md`, codeflows, and targeted code (no speculative bulk dumps). If invoked on a ticket, read it (`uruk ticket show <id> --output json`) and its place in the hierarchy (`uruk ticket list --tree <id> --output json`); never bulk-fetch unrelated ticket lists — fetch a specific ticket when you need it.
  2. **Scope check:** if the ask spans multiple independent subsystems, decompose into sub-projects first and design one at a time (when filing tickets, the set is a uruk roadmap: one feature per sub-project, and a parent ticket for each sub-project as it is designed).
  3. **Clarify one question at a time:** prefer multiple choice when helpful; focus on purpose, constraints, and success criteria. Never overwhelm with a wall of questions.
  4. **Propose 2–3 approaches:** include trade-offs and lead with a clear recommendation.
  5. **Present design incrementally:** scale each section to complexity (a few sentences up to ~300 words), covering architecture, components/boundaries, data flow, error handling, and testing; get approval after each section.
- **Design quality:**
  - Isolate small, single-purpose units with clear interfaces (understandable without reading internals; internals changeable without breaking consumers).
  - Follow existing repo patterns; include targeted cleanup only where existing code directly impedes the feature (no unrelated refactors).
  - Apply YAGNI ruthlessly.
  - Resolve all judgment calls in the design — never defer architectural choices to the implementer.
- **Calibrate tickets for implementer subagents (often Sonnet, via `implement` or `auto`) — smaller context budget, less able to improvise:**
  - Explicit file paths and patterns (never "the relevant module").
  - `Files to read first` points at similar existing code, crate/package `CLAUDE.md` files, and relevant codeflows so the implementer doesn't have to discover context.
  - Small coherent scope: typically 1–3 files, one concern per ticket; split cross-layer work (e.g. proto + server + client + migration). When in doubt, split.
  - Spell out what NOT to touch in `Out of scope` (implementers over-refactor when scope is ambiguous).
  - Required child ticket body template, in order: `## Description` (what and why), `## Context` (interaction with neighbors — inputs, outputs, shared interfaces), `## Files to read first`, `## Files to change` (create/modify), `## Out of scope`, `## Acceptance Criteria` (checklist).

## Local
- Same collaborative exploration → 1-question-at-a-time → 2–3 approaches → incremental design approval flow.
- Output matches what the user wants: chat design summary, a design doc under `docs/plans/`, or uruk tickets (when the project is tracked in uruk and the user asked to file tickets, or the design was invoked on a ticket).
- **Filing uruk tickets (an epic):**
  1. Create a NEW parent ticket holding the full approved design document (architecture, components, data flow, error handling, testing strategy, and every decision made): `uruk ticket create "Title" --body "..." --output json`.
  2. Create one child ticket per discrete task under it (`uruk ticket create "Task title" --parent <parent-id> --body "..." --output json`), using the body template. Children are created `open`; `uruk ticket ready <parent-id>` surfaces each one as soon as its blockers close. Pass `-p <key>` if the cwd isn't inside the project's registered root.
  3. For large designs, group tasks under sub-epics (children of the parent that themselves have children).
  4. Order with `uruk ticket add-block <id> <blocker-id>` (hard dependencies) and `uruk ticket add-link <id> <other-id>` (related, non-blocking).
  5. If invoked on an existing `design`-type ticket: link it to the new parent (`uruk ticket add-link <design-ticket-id> <parent-id>`) and close it (`uruk ticket close <design-ticket-id>`) once children are created — never leave the `design` ticket as the epic parent.
- **Filing a roadmap (the design decomposed into several sub-projects):** a single-project design needs no roadmap.
  1. Create one roadmap for the whole vision: `uruk roadmap create "Title" --output json`.
  2. Create one feature per sub-project in it: `uruk feature create "Title" --roadmap R-n [--status planned|backlog] --output json`.
  3. Put the features in build order: `uruk feature rank F-a --before F-b` (or `--after`).
  4. File the epic only for the sub-project being designed now, passing `--feature F-n` on its parent and child tickets. Sub-projects not yet designed stay features with no tickets.
- Never jump into coding before design approval; stop cleanly once the design artifact/tickets are approved (no suggested next steps, no invoking implementation skills).

## Guardrails
- Never skip design because a task "looks simple".
- Never ask multiple questions in one message during discovery.
- Never jump straight to one solution without presenting alternatives and trade-offs.
- Never leak implementation code or transition straight into coding from the design phase.
- Never file child tickets without the body template, or that leave a judgment call to the implementer.

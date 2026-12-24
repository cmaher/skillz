# implement

- **Trigger:** Implementing a designed ticket, epic (ticket with open descendants), or well-defined task/plan where design is already settled.
- **Merges:** `implement` + `implement-agents`

## Core
- **Design is already done:** execute the existing design and acceptance criteria; do not restart design or ask for design approval. Resolve routine implementation details as you go.
- **Scope discipline:**
  - Read every file in `Files to read first` before editing anything.
  - Scope edits to `Files to change` (small consequential edits like import sites or adjacent types are fine).
  - Treat `Out of scope` as a hard boundary.
  - Escalate if acceptance criteria are ambiguous/contradictory, genuine scope expansion is needed, or context is insufficient — never guess. Subagents cannot ask the user: they return `BLOCKED: <what's missing>` (without closing their ticket) and the parent asks.
- **Single unit vs multi-unit (epic) mode:**
  - Detect mode from open descendants / subtasks (runtime check, not ticket type).
  - **Single unit:** read spec/ticket → claim → read context files → implement → verify → commit → close (or `to_verify`, see Local), recording `pr_summary` either way.
  - **Multi-unit (epic) — two execution modes:**
    - **Direct (default):** work ready units sequentially in one context, committing and closing each before re-querying newly unblocked units.
    - **Subagent dispatch (opt-in, or when epic has independent parallelizable subtasks):** parent orchestrates only (never explores code inline); dispatches unblocked units as subagents (parallel by default when files don't overlap; sequential when heavy file overlap). The parent claims each ticket for its subagent (see Workers below); subagents implement, verify (minimum tests for their change, not full CI), commit, close, and return only a 1–2 sentence summary (plus key values/paths the next unit needs). Re-query ready units after each wave.
    - Subagent prompt must carry: the ticket ID and how to read it (`uruk ticket --output json show <id>`), the meaning of each body section (`Description`, `Context`, `Files to read first`, `Files to change`, `Out of scope`, `Acceptance Criteria`), that the parent already claimed the ticket (the subagent does not claim), a 1–2 sentence summary of the previous unit when relevant, the scope/`BLOCKED:` rule, that sibling agents may touch the same files concurrently, commit-only-on-the-working-branch (`git add <files>` + `git commit`, no branch switch, no push, no ticket IDs in messages), and the close (or `to_verify`) command.
    - Honor caller overrides (e.g., `auto` instructing "do not dispatch subagents").
  - After all units finish, resolve any `BLOCKED:` returns (ask the user, then re-dispatch), run the project's full verification, fix integration issues, and report a short summary.
- **Git discipline:** commit after each unit on the working branch; never switch branches mid-work; do not put ticket IDs in commit messages; do not push or open PRs unless asked.

## Local
- Accept either a uruk ticket/epic ID, a plan/spec file, or a direct task description. Without tickets, track subtasks directly.
- **With uruk tickets:**
  - **Branch setup:** `git fetch origin`; if not already on a working branch for this ticket, `git checkout -B <branch-name> origin/master`; record it with `uruk ticket update <id> --branch <branch-name>`.
  - **Previous attempts:** skim `uruk ticket list-activities <id>` (oldest first — read the most recent at the bottom) for notes from an earlier attempt (failures, blockers, decisions); if one describes an unfixed problem, address it before other work. For epics, check the epic itself before starting children.
  - **Detect epic:** `uruk ticket list --tree <id> --status open,in_progress --output json` — any open descendant means epic mode.
  - **Claim / close:** `uruk ticket --output json update <id> --status in_progress` before work; `uruk ticket --output json update <id> --status closed` when done (set `pr_summary` for a `to_verify` ticket too).
  - **Needs a human check (`to_verify`):** when a unit's acceptance criteria need a person to check the result (visual/UX, a deploy, an external system, anything you cannot verify yourself), finish the work and commit, then set `uruk ticket --output json update <id> --status to_verify` instead of closing. It releases your claim. Never close a `to_verify` ticket and never reopen or rework one unless asked; the human closes it or sends it back to `open`. List them in your final summary.
  - **Workers (subagent dispatch):** when you dispatch a subagent for a ticket, right after the Agent tool returns, claim the ticket for it: `uruk ticket update <id> --status in_progress --worker <agentId>` (agentId from the Agent tool result). The subagent does not claim; with Claude's uruk subagent hooks its context also names its worker (`wN`), which is the same worker. Check on helpers with `uruk ticket list -q 'status:in_progress worker:none'` (claimed, no worker) and `worker:quiet` (no beat for 10 minutes).
  - **Next units:** `uruk ticket --output json ready <epic-id>` — open, unblocked descendants. Skip entries with open children (`children_closed < children_total`): they are sub-epics and their children are already in the list. Close a sub-epic once all its children are closed. Repeat until no ready leaf tickets remain.
  - **Working from a queue:** only when the user gave you a queue (or said "work the queue"/your session is bound to one) and the epic has no ready leaves left, run `uruk queue next`: it names the first queued item with ready work and lists its ready tickets, then "Skipped:" items with why. Continue with that item's ready tickets as the new epic. Tell the user about skipped `to_verify` items. `next` claims nothing; claim tickets as usual. Without a queue, stop when the epic is done.
  - **Summary:** `uruk ticket set-meta <id> pr_summary "<1–2 sentence summary>" --output json` on the single ticket or the epic when done.
- Verify using the project's documented build/lint/test commands (`CLAUDE.md` / `AGENTS.md` / `Makefile`).
- When blocked or scope is unclear, ask the user directly in chat; report summary when done.

## Guardrails
- Never restart design on an already-designed task.
- Never switch branches mid-work, push, or open PRs unless asked.
- Never skip re-querying ready units after closing one (dependencies may have unblocked).
- Never dispatch or work a sub-epic directly — only ready entries with no open children.
- Never close a `to_verify` ticket; never close a unit that still needs a human check.
- Never ignore notes from a previous attempt; never leave a finished ticket open or an epic without `pr_summary`.
- In subagent mode: never let two parallel agents work an unclaimed ticket (the parent claims it for the subagent's worker first); never dump full subagent transcripts into parent context.

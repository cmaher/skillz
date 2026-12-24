---
name: implement
description: Use when implementing a well-defined ticket, epic, design doc, plan, or task where design and acceptance criteria are already settled
---

# Implement

Implement a single well-defined unit of work or a multi-unit epic/plan whose design is already settled. Do not restart design or ask for design approval; resolve routine implementation details as you go.

## Project rules

Before anything else, load the user's rules for this skill in this project:

1. Run `git rev-parse --path-format=absolute --git-common-dir`. `<project>` is the name of the folder that contains the path it prints (the main checkout, so worktrees share rules). Outside a git repo there are no project rules.
2. If `~/.config/skillz/directives/<project>/implement/` exists, read every `*.md` file in it, in name order. If it does not exist there are no project rules; carry on without mentioning it.
3. Follow them for the whole skill, alongside the repo's `CLAUDE.md` / `AGENTS.md`. Where one conflicts with a default in this skill, the project rule wins.

## Inputs

Accept whichever form the user provides:
- A uruk ticket or epic ID (`uruk ticket ...`; see the `uruk` skill)
- A design doc, plan file, or task checklist (track subtasks directly)
- A direct task description in chat

## Scope Discipline

- Read every file in `Files to read first` (or referenced context) before editing anything.
- Scope edits to `Files to change` (small consequential edits like import sites or adjacent types are fine).
- Treat `Out of scope` as a hard boundary.
- If acceptance criteria are ambiguous or contradictory, genuine scope expansion is needed, or context is insufficient, **stop and ask the user in chat** — never guess. Subagents cannot ask: they return `BLOCKED: <what's missing>` without closing their ticket, and the parent asks.

## Before Starting (uruk Tickets)

1. **Branch:** `git fetch origin`. If not already on a working branch for this ticket, `git checkout -B <branch-name> origin/master`, then record it: `uruk ticket update <id> --branch <branch-name>`.
2. **Previous attempts:** skim `uruk ticket list-activities <id>` (oldest first — the most recent notes are at the bottom) for failures, blockers, or decisions from an earlier attempt. If one describes an unfixed problem, address it before other work. For epics, check the epic itself before starting children.
3. **Detect mode:** `uruk ticket list --tree <id> --status open,in_progress --output json`. Any open descendant → **epic**; otherwise **single unit**. (Without tickets: multiple open subtasks → epic.)

## Single Unit

1. Read the full ticket (`uruk ticket --output json show <id>`) or spec, plus every `Files to read first` file.
2. Claim: `uruk ticket --output json update <id> --status in_progress`. (Skip when the dispatching parent already claimed it for you.)
3. Implement within scope.
4. Verify with the project's documented build/lint/test commands (`CLAUDE.md`, `AGENTS.md`, or `Makefile`).
5. Commit on the working branch (never switch branches; no ticket IDs in commit messages; no push or PR unless asked).
6. Close and summarize: `uruk ticket --output json update <id> --status closed`, then `uruk ticket set-meta <id> pr_summary "<1–2 sentence summary>" --output json`.
   If the acceptance criteria need a person to check the result (visual/UX, a deploy, an external system, anything you cannot verify yourself), set `--status to_verify` instead of closing; it releases your claim. Never close a `to_verify` ticket or rework one unless asked: the human closes it or sends it back to `open`. Set `pr_summary` in both cases.
7. Report a concise summary of what changed and what was verified.

## Epic / Multi-Unit

**Ready units:** `uruk ticket --output json ready <epic-id>` returns open, unblocked descendants by priority then rank. Skip entries with open children (`children_closed < children_total`) — they are sub-epics and their children are already in the list. Close a sub-epic once all its children are closed. Re-query after every unit or wave (dependencies may have unblocked) until no ready leaf tickets remain.

**Working from a queue:** only when the user gave you a queue (or said "work the queue", or your session is bound to one) and the epic has no ready leaves left, run `uruk queue next`: it names the first queued item with ready work and lists its ready tickets, then "Skipped:" items with why. Continue with that item's ready tickets as the new epic and tell the user about skipped `to_verify` items. `next` claims nothing; claim tickets as usual. Without a queue, stop when the epic is done.

Choose an execution mode:
- **Direct (default):** work ready units sequentially in this context, running Single Unit steps 1–6 for each. Always use Direct when a caller like `auto` says not to dispatch subagents, or when units are tightly coupled.
- **Subagent dispatch (opt-in, or independent parallelizable units):** the parent orchestrates only — never reads files or explores code inline. Dispatch ready units in parallel (one message) when their files don't overlap; one at a time when they overlap heavily (each inherits the previous commit). Pass only 1–2 sentence summaries between units.

### Subagent Prompt Must Include

- The ticket ID and `uruk ticket --output json show <id>` to read it, with the section meanings: **Description** (what/why), **Context** (neighbors), **Files to read first** (read before editing), **Files to change** (intended scope), **Out of scope** (hard boundary), **Acceptance Criteria** (verify all before closing).
- Claim: the parent claims the ticket for the subagent right after the Agent tool returns: `uruk ticket update <id> --status in_progress --worker <agentId>` (agentId from the Agent tool result). The subagent does not claim; with Claude's uruk subagent hooks its context also names its worker (`wN`), which is the same worker. Check on helpers with `uruk ticket list -q 'status:in_progress worker:none'` (claimed, no worker) and `worker:quiet` (no beat for 10 minutes).
- "Previous unit accomplished: <1–2 sentences>" when relevant.
- Scope rule: small consequential edits are fine; genuine scope expansion or unclear requirements → return `BLOCKED: <what's missing>`, do not guess, do not close the ticket.
- Other agents may be editing sibling tickets' files concurrently — keep changes focused.
- `git add <files>` + `git commit` on the current branch; never switch branches or push; no ticket IDs in commit messages.
- Run only the minimum tests for this change, not full CI.
- Close: `uruk ticket --output json update <id> --status closed` (or `--status to_verify` when a human must check the result), then return ONLY a 1–2 sentence summary plus any key values/paths the next unit needs.

### After All Units

1. Resolve `BLOCKED:` returns by asking the user, then re-dispatch.
2. Run the project's full verification and fix integration issues.
3. `uruk ticket set-meta <epic-id> pr_summary "<summary of all changes>" --output json`.
4. Report a short final summary, listing every `to_verify` ticket awaiting the user. No push or PR unless asked.

## Guardrails

- Never restart design on an already-designed task.
- Never switch branches mid-work, add ticket IDs to commit messages, or push/open PRs unless asked.
- Never skip re-querying `ready` after closing a unit.
- Never dispatch or work a sub-epic directly — only ready entries with no open children.
- Never close a `to_verify` ticket or a unit that still needs a human check.
- Never ignore notes from a previous attempt; never leave a finished ticket open or an epic without `pr_summary`.
- In subagent mode, never let parallel agents grab the same ticket unclaimed (the parent claims it for the subagent's worker first), and never dump full subagent transcripts into parent context.

$ARGUMENTS
<!-- compiled-from: specs/implement.md@6ccf415bad7b profile:local@38d1341a1946 -->

---
name: auto
description: Use when asked to keep going autonomously on a multi-step build ("keep going", "work autonomously", "auto", "don't stop unless you must") or execute designed work end to end with risk-scaled independent review
---

# auto: Autonomous Work-and-Review Harness

You are the **orchestrator**. Never implement or review inline — drive `implement`, `code-review`, and `trim` through subagents, then triage via `receiving-code-review`, verify directly, and commit. Keep your own context small: read contracts, diffs, and reports, not whole codebases.

**Core principles:**
- Nothing counts until you verify it yourself; subagent claims are not evidence.
- A unit is done when it satisfies its **scope contract**, not when reviewers run out of ideas.
- Spend review passes where a missed defect is expensive.

## Project rules

Before anything else, load the user's rules for this skill in this project:

1. Run `git rev-parse --path-format=absolute --git-common-dir`. `<project>` is the name of the folder that contains the path it prints (the main checkout, so worktrees share rules). Outside a git repo there are no project rules.
2. If `~/.config/skillz/directives/<project>/auto/` exists, read every `*.md` file in it, in name order. If it does not exist there are no project rules; carry on without mentioning it.
3. Follow them for the whole skill, alongside the repo's `CLAUDE.md` / `AGENTS.md`. Where one conflicts with a default in this skill, the project rule wins.

## Autonomy Rules

- Work from an already-settled design (design doc, plan, prompt, or optional `uruk` tickets). If no design exists yet, run `design` with the user **before** starting the loop.
- Once the loop starts, run through all units to completion without pausing for status check-ins, option menus, or non-blocking questions.
- Decide open questions yourself using the narrowest reading that satisfies the design, record each decision in your run log, and continue.
- Interrupt the user in chat **only** on a Hard stop (below) after finishing all other unblocked work.
- Do not push or open PRs unless asked.

### Working From uruk Tickets

- Pick units from `uruk ticket --output json ready <epic-id>`; skip entries with open children (`children_closed < children_total`) — those are sub-epics whose children are already listed.
- Group leaf tickets into batches; when a batch needs its own sub-epic, create it (`uruk ticket create "..." --parent <epic-id>`) and re-parent the leaves (`uruk ticket update <id> --parent <sub-epic-id>`), mirroring any cross-batch `add-block` edges.
- Record each contract, decision, pass classification, and known limit with `uruk ticket add-activity <id> "..."`; close tickets as their unit closes (or set `--status to_verify` when a human must check the result; never close a `to_verify` ticket); file follow-ups with `uruk ticket create` + `uruk ticket add-link`.
- When a unit's acceptance needs a human to check the result (visual/UX, deploy, external system), set `uruk ticket update <id> --status to_verify` instead of closing. Never close a `to_verify` ticket, and tell implementers the same. The final report lists every `to_verify` ticket awaiting the user.
- When the epic has no ready leaves and you are working from a queue (the user named one, or your session is bound to one), run `uruk queue next` and continue with the item it names; it claims nothing. Report the "Skipped:" items it lists, especially `to_verify` ones. Without a queue, the run ends when the epic is done.

### Recording uruk Workers

- When you dispatch a subagent for a ticket, right after the Agent tool returns, claim the ticket for it: `uruk ticket update <id> --status in_progress --worker <agentId>` (agentId from the Agent tool result). The subagent does not claim; with Claude's uruk subagent hooks its context also names its worker (`wN`), which is the same worker. Tell implementers not to claim.
- Whenever you check on running subagents (e.g. a scheduled check-in), start with `uruk agent worker ls --quiet` and `uruk ticket list -q 'status:in_progress worker:none'` / `'status:in_progress worker:quiet'` to find stuck or missing helpers, then compare commits and output.

## Driven Skills

Name the skill explicitly in every subagent prompt ("Invoke the `implement` skill ..."). Do NOT paraphrase a skill's instructions — pass only the contract, lens, owned paths, and required output.

| Stage | Skill | Runner |
| --- | --- | --- |
| Implement / apply fix batches | `implement` | Implementer subagent |
| Review pass (one lens, `N=1`) | `code-review` | Reviewer subagent |
| Triage reviewer findings | `receiving-code-review` | You |
| End-of-run cut pass | `trim` | Reviewer subagent |

Tell implementer subagents: *"work directly without dispatching nested subagents; do not push; if blocked return `BLOCKED: <reason>` instead of asking the user."* Tell every subagent, implementers and reviewers: *"give every test, probe, mutant, and server you run a time limit that kills it and its child processes from outside, since a runaway loop never reaches its own timeout; before you report, stop everything you started and list anything still running, with its PID and why."*

Override `receiving-code-review`'s "discuss with human" — decide against the contract and record why.

## Model Per Subagent

Dispatch each subagent to the model that fits its task, on whichever agent you are running. Never default every subagent to the session's model.

## Before Unit 1

Record `<run-base>` via `git rev-parse HEAD` for the end-of-run Trim pass.

## Unit Sizing (Batches)

A **unit** is a **batch** (~500–1500 non-test lines): one sizable task or a dependency-ordered group of related subtasks. This supersedes 1–3 file per-ticket granularity.
- Before breaking down a large scope (> ~3k lines), sanity-check against the cheapest reading of the ask (keep working systems, port only what's needed, drop doubtful work) and log the scope decision.
- Each batch runs through the full loop below.

## Parallel Batches (Default When Appropriate)

Run batches concurrently, up to **3** in flight, when they are all ready (no unmet blocks or dependencies between them) **and** their owned paths are disjoint.
- **Shared hot spots count as overlap:** migrations, schema/contract files, CLI/route wiring, lockfiles, shared config. Run overlapping batches sequentially, or first split the shared edit into its own small batch.
- **One of everything per batch:** each parallel batch gets its own contract, implementer, and reviewer. Launch independent dispatches in the same message. One batch may be in review while another is still implementing; point its reviewer at that batch's own commits (SHAs) and owned paths, since sibling commits interleave on the branch.
- **Same branch, same checkout:** tell each implementer its owned paths, that sibling implementers are committing concurrently, to stage only its own files (`git add <files>`, never `-A`), and never to rebase, reset, stash, or switch branches.
- **Verification stays serialized:** when a batch reports done, run the full build/test/lint yourself on the combined tree. On failure, attribute it from the diff before sending a fix batch; never send one batch's fix to another batch's implementer.
- **Sequential instead** when the work is a strict chain or ownership is unclear. Record each parallel/sequential grouping decision in the run log.
- **Collision fallback:** if concurrent batches collide (overlapping edits, or one batch's commit breaks another's tests), finish the in-flight batches, then run the rest sequentially.

## Scope Contract (Write Before Code)

Write `tmp/<unit>-contract.md` and pass it **verbatim** to every implementer and reviewer:
- **Requirement:** the user's ask in their words.
- **Threat / failure model:** what we defend against, and explicitly what we do **not** defend against.
- **Delegated to platform:** what stdlib, framework, DB, OS, or proxy already provides.
- **Non-goals:** temptations reviewers must not add.
- **Size budget:** expected non-test lines (>2x triggers a cut batch).
- **Review depth:** `Default` or `Critical`.

Never widen scope on a reviewer's say-so; record wider ideas as follow-ups in the final report.

### Review Depth Tiers

| Tier | Applies to | Policy |
| --- | --- | --- |
| **Default** | Plumbing, config, refactors, UI, internal tooling | **1 pass.** Fix DEFECTs, verify, stop. Re-review only if a fix changed behavior non-trivially. |
| **Critical** | Auth, security boundaries, credentials, sandboxing/permissions, crypto, untrusted-input parsing, prod data loss/migrations, public API contracts (regardless of small size) | New lens per pass, strongest model for reviewers. After triage, classify pass as **minor** (nits, out-of-contract, test gaps, doc fixes, small local fix → apply, verify, **stop**) or **major** (non-local fix, new machinery, threat-surface redesign → apply, verify, next pass with new lens). **Hard cap: 3 passes** (at cap: fix last pass's DEFECTs, verify, record remaining as follow-ups, move on). |

## Per-Batch Loop

1. Write `tmp/<unit>-contract.md` (with review depth).
2. Dispatch implementer subagent invoking `implement` (no nested subagents, no push) with contract + owned paths. Reuse this **same** implementer for fix batches.
3. Check non-test diff size against budget; >2x triggers an immediate cut batch before review.
4. Dispatch **one** reviewer subagent per batch (`code-review`, `N=1`, never several on the same batch) on the batch's commits with the contract and **one lens** matching the threat model:
   - Read-only on repo (probes in scratch dir).
   - Run a probe for every claim and mark `confirmed: yes/no`.
   - Tag every finding `DEFECT` | `OUT-OF-CONTRACT` | `NIT`.
   - Findings and verdict only (no fixes).
5. Triage yourself with `receiving-code-review` against the contract (P0–P3 is not contract class). Resolve via **code**, **documented known limit**, or **rejection** (cheapest that satisfies contract). Write the accepted fix batch to `tmp/<unit>-batch<N>.md`.
6. Send the fix batch to the **same** implementer; require every new test to fail when its fix is reverted, and commit per batch.
7. Verify directly yourself: run the repo's documented build/test/lint commands (`CLAUDE.md` / `AGENTS.md` / `Makefile`), `git status`, and size vs budget.
8. Decide re-review per tier, close the unit (and any `uruk` tickets: close, or `--status to_verify` when a human must check the result; never close a `to_verify` ticket), record decisions/known limits, then start any batches that became ready (in parallel when allowed).

## Hourly Check-In

When you dispatch the first subagent, schedule a recurring hourly wake-up with your agent's own scheduler, and cancel it when the run ends or stops. With no scheduler, cap each wait at an hour and check in then. Completion notices do not replace this: a hung subagent never sends one.

At each check-in:

1. **Subagents:** for each one running, compare its commits, changed files, and latest output with the last check-in. A long job that is still producing output is not stuck.
2. **Processes:** list long-running or CPU-heavy processes, including orphans (parent PID 1) left by finished subagents.
3. **Fix what you find, without asking:**

| Found | Action |
| --- | --- |
| Subagent with no progress | Message it with what looks wrong and the next step |
| Still no progress at the next check-in | Stop it; send the remaining work to a fresh subagent, starting from its commits and changed files |
| Runaway or leftover process this run started | Stop it, then fix the cause (add the missing time limit) |
| Runaway process this run did not start | Leave it running; report it to the user in chat |

A process belongs to this run only when its command line, working directory, or files tie it to this run. Re-check the PID right before stopping it, and stop it by PID, never by name pattern.

Log each check-in in one line and carry on; do not message the user when all is well.

## Lens Catalog (Pick Only Threat-Model Lenses)

| Lens | Focus |
| --- | --- |
| Contract conformance | Map every contract guarantee to code + real test |
| Protocol / crypto / parsing | Edge inputs, encodings, limits, fail-closed paths |
| Integration / misuse | Build realistic consumer from docs only; find pit-of-failure APIs & doc lies |
| Mutation testing | Reviewer's own mutants (not implementer's) + killing tests |
| Real dependency / real browser | Drive real service/browser end to end |
| Availability / DoS | Outages, floods, memory/connection bounds (only if in threat model) |
| Fresh read | Top-to-bottom review by someone who saw no prior pass |

## Automatic Scope-Drift Course Corrections (No Stops)

| Signal | Action |
| --- | --- |
| Non-test code >2x size budget | Cut batch (no review) back to platform-native minimum; log decision |
| Fix re-implements platform feature | Use platform feature or mark `OUT-OF-CONTRACT` |
| Speculative machinery (new preflight/enum/builder) | Drop unless required by design; record known limit or follow-up |
| Same surface has DEFECTs 3 passes straight | Redo surface from contract, then 1 `Fresh read` pass |
| Implementer returns `BLOCKED:` | Settle from design/codebase (narrowest reading), send decision back |
| Buy-vs-build | Prefer existing repo dep/platform; only add third-party dep if design names it |

## End of Run: Single Trim Pass & Final Report

Run **once** after the last unit closes (never per unit):
1. Reviewer subagent invokes `trim` (report-only, no `apply`) on `<run-base>..HEAD` with all unit contracts.
2. Triage findings → send accepted cuts to the most recent implementer (or a fresh implementer).
3. Verify directly with project build/test/lint commands and commit. Trim never triggers another review pass.
4. Stop any processes the run left behind and cancel the hourly wake-up.
5. Present the final report in chat: units completed, review tiers/passes, decisions made, review caps hit, follow-ups, and known limits.

## Hard Stops (The Only Ones)

Stop and ask the user in chat **only** after finishing all unblocked units when:
- An unauthorized action is **irreversible or destructive** to data or shared state (local commits/tests never qualify).
- **Credentials, access, or infrastructure** are missing and no other work remains.
- **Design contradicts itself or the codebase** so severely that every reading builds the wrong thing.

Present one concrete question with your recommended answer.

## Red Flags

- Implementing or reviewing inline instead of dispatching subagents
- Paraphrasing a skill into a subagent prompt instead of naming it
- Running every subagent on the session's model by default
- Running several reviewers (`N > 1`) on the same batch, or spawning a fresh implementer for fixes when the current one is not stuck
- Running batches in parallel when their owned paths overlap or one depends on the other, or sharing a fix batch between parallel implementers
- Running independent, disjoint, ready batches one at a time
- Waiting on subagents for over an hour without a check-in
- Ending the run with its processes still running, or killing a process not tied to it
- Trusting subagent test claims without running verification yourself
- Closing a `to_verify` ticket, or closing a unit that still needs a human check
- Treating P0–P3 as contract class, running off-contract lenses, exceeding 3 passes, or re-reviewing after a minor pass or Trim

$ARGUMENTS
<!-- compiled-from: specs/auto.md@21440e9f9d6b profile:local@38d1341a1946 -->

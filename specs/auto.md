# auto

- **Trigger:** Asked to build/work autonomously to completion ("keep going", "work autonomously", "auto", "don't stop unless you must"), unattended implementation of designed work, or contract-bounded implement → review → trim execution with risk-scaled review depth.

## Core
- **Role — orchestrator only:** never implement or review inline. Drive `implement`, `code-review`, `receiving-code-review`, and `trim` through subagents, then triage, verify, and commit. Keep orchestrator context small (read diffs and reports, not whole codebases).
- **Model per subagent:** dispatch each subagent to the model that fits its task, on whichever agent you are running; never default every subagent to the session's model.
- **Core principles:** nothing counts until the orchestrator verifies it directly; a unit is done when it satisfies its **scope contract**, not when reviewers run out of ideas; spend review time where defects are expensive.
- **Unit sizing = batches (~500–1500 non-test lines):**
  - Supersedes `design`'s 1–3 file granularity — group related small tasks/leaves into coherent batches (dependency-ordered DAG) so each loop pays for itself.
  - Each batch goes through the full loop (contract → implement → review → fix → verify → close).
- **Parallel batches (default when appropriate):**
  - Run batches concurrently when they are all ready (no unmet blocks/dependencies between them) and their owned paths are disjoint. Up to **3** batches in flight.
  - Shared hot spots count as overlap: migrations, schema/contract files, CLI/route wiring, lockfiles, shared config. Overlapping batches run sequentially (or split the shared edit into its own small batch first).
  - Each parallel batch gets its own contract, its own implementer, and its own reviewer; launch independent dispatches in the same message. Review of one batch may run while another batch is still implementing; point its reviewer at that batch's own commits (SHAs) and owned paths, since commits from sibling batches interleave on the branch.
  - All batches work on the same branch and checkout; tell each implementer its owned paths, that sibling implementers are committing concurrently, to stage only its own files (`git add <files>`, never `-A`), and never to rebase, reset, stash, or switch branches.
  - Verification stays serialized: when a batch reports done, run the full build/test/lint yourself on the combined tree. If it fails, attribute the failure from the diff before sending a fix batch; never send one batch's fix to another batch's implementer.
  - When work is a strict chain, or ownership is unclear, run sequentially. Record each parallel/sequential grouping decision in the run log.
  - If concurrent batches collide (overlapping edits or one batch's commit breaks another's tests), finish the in-flight batches, then continue the rest sequentially.
  - Before breaking down a large scope (> ~3k lines), sanity-check against the cheapest reading of the ask (keep working systems, port only what's needed, drop doubtful work).
- **Scope contract (written to disk before code, e.g. `tmp/<unit>-contract.md`):**
  - Given **verbatim** to every implementer and reviewer.
  - Fields: `Requirement`, `Threat/failure model` (explicitly naming what we do NOT defend against), `Delegated to platform`, `Non-goals`, `Size budget` (expected non-test lines; >2x triggers cut), `Review depth` (`Default` or `Critical`).
  - Ambiguous open questions: pick the narrowest reading that satisfies the design, record the decision, and continue. Never widen scope on a reviewer's say-so (log as follow-up).
- **Review depth tiers:**
  - **Default** (plumbing, config, refactors, UI, internal tooling): **1 pass**. Fix DEFECTs, verify, stop. Re-review only if a fix changed behavior non-trivially.
  - **Critical** (auth, security boundaries, credentials, sandboxing/permissions, crypto, untrusted-input parsing, prod data loss/migrations, public API contracts — regardless of small size): new lens per pass, strongest model for reviewers. After triage, classify pass as **minor** (nits, out-of-contract, test gaps, doc fixes, small local defect fix → apply, verify, **stop reviewing**) or **major** (non-local fix / new machinery / threat-surface redesign → apply, verify, next pass with new lens). **Hard cap: 3 passes** (at cap: fix last pass's DEFECTs, verify, file remaining as follow-ups, note in report, move on).
- **Per-batch loop:**
  1. Write scope contract (including review depth).
  2. Dispatch implementer subagent invoking `implement` (no nested subagents) with contract + owned paths + "do not push". Reuse the **same** implementer for fix batches.
  3. Check non-test line count vs size budget (>2x → cut batch before review).
  4. Dispatch **one** reviewer subagent per batch (`code-review`, `N=1`, never several on the same batch) with contract + one lens from catalog: read-only on repo (probes in scratch dir), run a probe for every claim (`confirmed yes/no`), tag each finding `DEFECT` | `OUT-OF-CONTRACT` | `NIT`, findings + verdict only (no fixes).
  5. Triage findings yourself via `receiving-code-review` against the contract (P0–P3 ≠ contract class). Resolve via **code**, **documented known limit**, or **rejection** (prefer cheapest that satisfies contract). Write fix batch to disk (`tmp/<unit>-batch<N>.md`).
  6. Send fix batch to the SAME implementer; require every new test to fail when its fix is reverted; commit per batch.
  7. Verify directly yourself (tests/lint/`git status`/size budget — subagent claims are not evidence).
  8. Decide re-review per tier, close the unit (and any `uruk` tickets: close, or `--status to_verify` when a human must check the result; never close a `to_verify` ticket), then start any batches that became ready (in parallel when the rules above allow).
- **Process limits (tell every subagent, implementers and reviewers):** give every test, probe, mutant, and server a time limit that kills it and its child processes from outside (a runaway loop never reaches its own timeout); before reporting, stop everything it started and list anything still running, with PID and why.
- **Hourly check-in (while any subagent is running):**
  - When the first subagent is dispatched, schedule a recurring hourly wake-up with the agent's own scheduler; cancel it when the run ends or stops. With no scheduler, cap each wait at an hour and check in then. Completion notices do not replace it: a hung subagent never sends one.
  - Each check-in: (1) for each running subagent, compare commits, changed files, and latest output with the last check-in; (2) list long-running or CPU-heavy processes, including orphans (parent PID 1) left by finished subagents.
  - Fix what is found, without asking: message a stuck subagent with what looks wrong and the next step; if it has still made no progress at the next check-in, stop it and send the remaining work to a fresh one, starting from its commits and changed files. Stop runaway or leftover processes this run started, then fix the cause (add the missing time limit).
  - Ownership before killing: stop a process only when its command line, working directory, or files tie it to this run; re-check the PID right before, and stop it by PID, never by name pattern. Report anyone else's to the user in chat and leave it running.
  - A long job that is still producing output is not stuck. Log each check-in in one line and carry on; do not message the user when all is well.
- **Lens catalog (choose only lenses matching the threat model):**
  - `Contract conformance`, `Protocol / crypto / parsing`, `Integration / misuse`, `Mutation testing` (reviewer's own mutants), `Real dependency / real browser`, `Availability / DoS` (only if in threat model), `Fresh read`.
- **Automatic scope-drift course corrections (decide, record, continue — do not stop):**
  - >2x size budget → cut batch to platform-native minimum (no review pass).
  - Fix re-implements platform feature → use platform or mark `OUT-OF-CONTRACT`.
  - Unit sprouts speculative machinery → drop unless required; record known limit/follow-up.
  - Same surface has DEFECTs 3 passes in a row → redo surface from contract + one `Fresh read` pass.
  - Implementer returns `BLOCKED:` → settle from design/codebase (narrowest reading), send decision back.
  - Buy-vs-build → prefer existing repo dep/platform; only add third-party dep if design names it.
- **End-of-run Trim pass (once per run, never per unit):**
  - Record `<run-base>` (`git rev-parse HEAD`) before unit 1.
  - After last unit closes, run reviewer subagent invoking `trim` (report-only) on `<run-base>..HEAD` with all contracts → triage → apply accepted cuts via implementer → verify & commit. Trim never triggers another review pass.
  - Before the final report, stop any processes the run left behind and cancel the hourly wake-up.
- **Hard stops (the ONLY valid reasons to interrupt/stop early):**
  - Unauthorized irreversible/destructive action on data or shared state (never local commits/tests).
  - Missing credentials/access/infra with no other unblocked work remaining.
  - Design contradicts itself or codebase so badly every reading builds the wrong thing (finish all unblocked units first).

## Local
- Input can be a design doc, plan, branch prompt, or optional `uruk` tickets. If no design exists yet, run `design` with the user *before* starting the autonomous loop.
- Verify directly with the repo's documented build/test/lint commands (`CLAUDE.md` / `AGENTS.md` / `Makefile`).
- When working from uruk tickets: pick units from `uruk ticket ready <epic-id>` (skip entries with open children — sub-epics), group leaves into batches (re-parent with `uruk ticket update <id> --parent <sub-epic-id>` when a batch needs its own sub-epic), record contracts/decisions/known limits with `uruk ticket add-activity`, close tickets as their unit closes (or set `--status to_verify` when a human must check the result; never close a `to_verify` ticket), and file follow-ups with `uruk ticket create` + `add-link`.
- **uruk statuses and queues:**
  - When a unit's acceptance needs a human to check the result (visual/UX, deploy, external system), set `uruk ticket update <id> --status to_verify` instead of closing; never close a `to_verify` ticket, and tell implementers the same. The final report lists every `to_verify` ticket awaiting the user.
  - When the epic has no ready leaves and you are working from a queue (the user named one, or your session is bound to one), run `uruk queue next` and continue with the item it names; it claims nothing. Report the "Skipped:" items it lists, especially `to_verify` ones. Without a queue, the run ends when the epic is done.
- **uruk workers:**
  - When you dispatch a subagent for a ticket, right after the Agent tool returns, claim the ticket for it: `uruk ticket update <id> --status in_progress --worker <agentId>` (agentId from the Agent tool result). The subagent does not claim; with Claude's uruk subagent hooks its context also names its worker (`wN`), which is the same worker. Tell implementers not to claim.
  - Whenever you check on running subagents (e.g. a scheduled check-in), start with `uruk agent worker ls --quiet` and `uruk ticket list -q 'status:in_progress worker:none'` / `'status:in_progress worker:quiet'` to find stuck or missing helpers, then compare commits and output.
- Record contracts and fix batches under `tmp/`; keep a concise decision & known-limits log and present the full final report in chat when finished (units completed, review tiers/passes, decisions, follow-ups, known limits).
- On a Hard stop, finish all unblocked units first, then present the single concrete question + recommended answer in chat.

## Guardrails
- Never implement or review inline; never paraphrase driven skills into subagent prompts (name the skill + pass only contract/lens/paths/output requirements).
- Never run every subagent on the session's model by default.
- Never run parallel reviewers (`N > 1`) on the same batch (false agreement, shared blind spots); one reviewer per batch, though different batches may be reviewed concurrently.
- Never run batches in parallel when their owned paths overlap or one depends on the other; never let parallel implementers share a fix batch.
- Never spawn a fresh implementer for fix batches when the batch's implementer can be messaged and is not stuck.
- Never close a `to_verify` ticket or a unit that still needs a human check.
- Never wait on subagents for over an hour without a check-in; never end a run with its processes still running; never kill a process not tied to this run.
- Never trust subagent test claims without verifying directly; never skip writing fix batches to disk.
- Never treat severity (P0–P3) as contract class, never run lenses outside the threat model, never re-review after a minor pass or after Trim, never exceed 3 review passes.

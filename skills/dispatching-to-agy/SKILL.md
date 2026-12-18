---
name: dispatching-to-agy
description: Use when the user asks to dispatch, delegate or hand implementation work to agy, Antigravity, Gemini or Hydrogen instead of a Claude subagent, or when an agy run returns an empty response, "auto-denied", "Operation not permitted", NEEDS_COMMAND, or RESOURCE_EXHAUSTED / quota errors
---

# Dispatching to agy

## Overview

`agy` is a separate coding-agent CLI (Gemini models). Run headless, it stands in for a subagent, but it has none of your skills, its own sandbox, and its own permission system. **You are its prompt, its security layer and its verifier.** Its reports are claims until you check them.

## Dispatch

1. Write the task to a file in the repo's `./tmp/` (self-contained: tickets or steps to read, files owned, files off-limits, verification commands, commit rules, final-report format). It has no `implement` or `code-review` skill: spell the process out.
2. Copy `agy-rules.md` from this skill's directory into `./tmp/` and have the prompt say to read it first.
   - Tickets: agy can run a ticket CLI itself only if that prefix is allow-listed (for `ur`, with sandbox bypass); otherwise paste the ticket text into the prompt file.
   - Make sure `tmp/` is gitignored. Edit the prefix list in the copied rules file to match the `command(...)` rules actually present in agy's settings file.
3. Launch as a background shell command (Bash `run_in_background`), one short prompt pointing at the file. Carry on with other work; you are notified when it exits:

```bash
agy -p "Read tmp/<task>-prompt.md and carry out the task it describes, completely and exactly." \
  --model gemini-4-hydrogen-high --output-format json --log-file <scratchpad>/agy-<task>.log
```

4. When it exits, read the small JSON on stdout: `response`, `status`, `denied_actions`, `usage`, `conversation_id`. Never read or broadly grep the log file (it is huge); grep it for one narrow pattern only.
5. Follow-ups and fix batches go to the same conversation: `--conversation <id>`. A resume prompt states what changed (rule added, request refused, or a new batch file to read), the current repo state (what is committed, what is uncommitted, what others changed since), and what to do next. If the output was lost, find the id with `grep -m1 -o "conversation [0-9a-f-]\{36\}" <log>`.

`<scratchpad>` is your session scratch directory, outside the repo.

`agy models` lists model ids. Do not pass `--mode auto` (already the default; passing it prints "not available"). Do not pass allow-rules through `--settings`, and do not use `--dangerously-skip-permissions` unless the user says so.

## Permissions: you are the gatekeeper

Headless agy cannot prompt. Any command its own monitors do not approve is soft-denied and **ends the whole turn with an empty response and nothing saved**.

- Allow-rules live in `~/.gemini/antigravity-cli/settings.json` under `permissions.allow`, as `command(<prefix>)` or `read_file(<absolute dir>)`. A bare `read_file` is invalid and silently ignored. Edit this file only when the user has asked you to manage agy's permissions; if they have not, ask before the first edit. Rules are read at launch, so a new rule applies to the next run or resume, not one in progress.
- `denied_actions` names only the tool, not the command. To see where it stopped: `grep -n -B 12 "soft-denying" <log>` (the lines before it show the monitors' description of the last calls). If that does not identify it, resume and tell agy to state the command it was about to run using the NEEDS_COMMAND format.
- agy runs commands in a sandbox where `ur` (needs `~/.ur`), `git commit` (needs the user's git config), `npm run` and local browser connections fail with "Operation not permitted". It must be allowed to retry **pre-approved prefixes** with sandbox bypass. Forbidding bypass makes it unable to do anything.
- For anything not pre-approved, agy must stop and return `NEEDS_COMMAND` with exact command lines and reasons (the rules file tells it so). Approve a request only if it stays inside the project, is not destructive, sends nothing out, and touches no credentials; then add the rule and resume the conversation. Otherwise refuse and tell it to proceed another way. Use the narrowest prefix that works (`command(docker compose up)`, not `command(docker)`), and read what a command would run (a compose file, a script) before approving it. Log each decision where the user tracks work (the ticket, or your final report), and tell the user directly about any request that would have sent data out or touched credentials.

## Running alongside other work

- One writer per area. If anything else is editing the tree, give agy an explicit owned-paths list and require path-scoped commits: `git commit -m "..." -- <paths>`. Never `git add -A`.
- A path-scoped commit still takes the whole file. For a file several workers edit (an entry point, a wiring file), tell each to stage only its own hunks (`git diff <file>`, cut the patch down, `git apply --cached`) and commit from the index; otherwise one worker's commit carries another's half-finished lines and that commit will not build on its own.
- If a run dies mid-batch, `git restore --staged .` before resuming so a later commit cannot sweep in someone else's staged files.
- It should commit locally and leave pushing and ticket status to you.

## Verify, then review

- Run build and tests yourself. Look at screenshots yourself.
- Its code is usually solid and near budget; its reports overstate what was measured (numbers its own code cannot produce, vsync-capped frame times presented as headroom). Require "report only what you observed" and keep an independent Claude review pass on each batch.
- Leftover debug instrumentation: check it was removed.

## Failure signatures

| Symptom | Cause | Action |
|---|---|---|
| Empty `response`, `denied_actions` lists ReadFile or Bash | Soft-denied tool | Add the specific allow-rule, resume the conversation |
| "Operation not permitted", "failed to load config" | Sandbox | Allow bypass for that pre-approved prefix |
| `NEEDS_COMMAND` | Working as designed | Judge, add rule or refuse, resume |
| `RESOURCE_EXHAUSTED` / 429 "Individual quota reached" | Quota; message gives reset time | Do not wait: check the working tree, commit what verifies, hand the rest (uncommitted partial work included, described in the handoff prompt along with the batch file) to a Claude subagent or do it yourself. Keep the conversation id; it can take new batches after the reset |
| Host session closed | Background runs die with it | Unstage, resume each conversation with a state summary |

## Cost check

Each JSON reports `usage.total_tokens` (cumulative per conversation). Your own cost per dispatch is one prompt file plus one short report, about the same as a subagent. Long conversations reach a million tokens and can exhaust the user's quota mid-batch: prefer several medium batches over one long conversation, and tell the user the running total.

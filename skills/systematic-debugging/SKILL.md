---
name: systematic-debugging
description: Use when encountering a bug, test failure, build failure, flaky test, or unexpected behavior, before proposing a fix
---

# Systematic Debugging

Find the root cause before changing code. A fix for a symptom is not a fix.

## Project rules

Before anything else, load the user's rules for this skill in this project:

1. Run `git rev-parse --path-format=absolute --git-common-dir`. `<project>` is the name of the folder that contains the path it prints (the main checkout, so worktrees share rules). Outside a git repo there are no project rules.
2. If `~/.config/skillz/directives/<project>/systematic-debugging/` exists, read every `*.md` file in it, in name order. If it does not exist there are no project rules; carry on without mentioning it.
3. Follow them for the whole skill, alongside the repo's `CLAUDE.md` / `AGENTS.md`. Where one conflicts with a default in this skill, the project rule wins.

## 1. Investigate

- Read the whole error and stack trace; note files, lines and codes.
- Reproduce it reliably. If you cannot, gather more data instead of guessing.
- Check what changed: diff, recent commits, dependencies, config, environment.
- **Across components** (CI → build → deploy, API → service → DB): log what enters and leaves each boundary and run once, to see which layer breaks.
- **Deep in a call stack:** trace the bad value backward through its callers to where it originates, and fix it there.

## 2. Compare

Find similar code that works and list every difference from the broken code. Read a reference implementation fully before copying its pattern.

## 3. Hypothesize

State one hypothesis ("X is the cause because Y") and test it with the smallest change, one variable at a time. If it fails, form a new hypothesis; do not stack fixes. If you do not understand something, say so.

## 4. Fix

1. Reproduce the bug with a failing test (or a one-off script when there is no framework) before fixing.
2. Make one change at the root cause — no bundled refactors or "while I'm here" edits.
3. Verify: the reproduction passes, other tests still pass, the reported symptom is gone. Do not claim it is fixed without running it.

**After 3 failed fixes, stop.** When each fix exposes a new problem somewhere else, the design is wrong, not the hypothesis. Bring it to the user before a fourth attempt.

## Techniques

| Situation | Do |
| --- | --- |
| Flaky or timing-dependent test | Wait for the condition you need (poll with a timeout), never a fixed sleep |
| A test leaves state behind (files, env, DB rows) | Bisect the test files — run each alone and check for the state — to find the polluter |
| Bug caused by bad data | After fixing, validate where the data enters the system so it cannot recur by another path |
| Truly environmental or external cause | Record what was ruled out; add handling (retry, timeout, clear error) and logging for next time |

## Red Flags — Go Back to Step 1

- "Quick fix now, investigate later" / "try X and see"
- Several changes in one run
- Listing fixes before tracing the data
- "One more attempt" after 2 failures
- The user says "stop guessing", "is that actually happening?" or "will it show us…?" — you skipped investigation
<!-- compiled-from: specs/systematic-debugging.md@b388875cb038 profile:local@38d1341a1946 -->

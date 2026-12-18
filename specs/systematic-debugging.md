# systematic-debugging

- **Trigger:** A bug, test failure, build failure, flaky test or unexpected behavior, before proposing a fix.

## Core
- **Rule:** find the root cause before changing code. A fix for a symptom is not a fix.
- **1 — Investigate:**
  - Read the whole error and stack trace; note files, lines and codes.
  - Reproduce it reliably. If you cannot, gather more data instead of guessing.
  - Check what changed: diff, recent commits, dependencies, config, environment.
  - Across component boundaries (CI → build → deploy, API → service → DB), log what enters and leaves each boundary and run once, to see which layer breaks.
  - When the error is deep in a call stack, trace the bad value backward through its callers to where it originates and fix it there.
- **2 — Compare:** find similar code that works and list every difference from the broken code. Read a reference implementation fully before copying its pattern.
- **3 — Hypothesize:** state one hypothesis ("X is the cause because Y") and test it with the smallest change, one variable at a time. If it fails, form a new hypothesis; do not stack fixes. If you do not understand something, say so.
- **4 — Fix:**
  - Reproduce the bug with a failing test (or a one-off script when there is no framework) before fixing.
  - Make one change at the root cause; no bundled refactors or "while I'm here" edits.
  - Verify: the reproduction passes, other tests still pass, the reported symptom is gone. Do not claim it is fixed without running it.
- **3 failed fixes:** stop. When each fix exposes a new problem somewhere else, the design is wrong, not the hypothesis. Bring it to the user before a fourth attempt.
- **Techniques:**
  - Flaky or timing-dependent tests: wait for the condition you need (poll with a timeout), never a fixed sleep.
  - A test that leaves state behind (files, env, DB rows): bisect the test files, running each alone and checking for the state, to find the polluter.
  - After fixing bad-data bugs, validate where the data enters the system so the same bug cannot recur by another path.
- **Truly environmental or external causes:** record what was ruled out, add handling (retry, timeout, clear error) and logging for next time.

## Guardrails
- Red flags that mean return to step 1: "quick fix now, investigate later"; "try X and see"; several changes in one run; listing fixes before tracing the data; "one more attempt" after 2 failures.
- User redirections such as "stop guessing", "is that actually happening?" or "will it show us…?" mean you skipped investigation: go back to step 1.

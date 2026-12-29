# receiving-code-review

- **Trigger:** Receiving code review feedback (from the user, a reviewer subagent, or a PR), before acting on it — especially feedback that is unclear or looks wrong.

## Core
- **Rule:** review comments are claims to check against the code, not orders. Verify, then act or push back.
- **Steps:**
  1. Read all of the feedback first. If any item is unclear, ask about it before implementing any item — items are often related.
  2. Check each item against the codebase: is it correct here, does it break anything, is there a reason for the current code (compatibility, platform, prior decision), does the reviewer have the full context?
  3. For "do it properly" suggestions, check the code is actually used (search for callers). If nothing uses it, propose removing it instead.
  4. Implement in order: blocking issues (breakage, security), then simple fixes, then complex ones. Test each, then check for regressions. If `.agora/skills/review-priorities.md` exists on the default branch, judge each finding's priority by it, whatever label it came with. P3 findings are optional: say which ones you leave, unless the user asked for them.
- **From the user:** trusted; implement once understood, asking only if scope is unclear.
- **From other reviewers:** be skeptical. If you cannot verify a claim, say what you would need to check it. If it conflicts with a decision the user made, raise it with the user first.
- **Pushing back:** give the technical reason (failing case, code reference, constraint) and ask specific questions.
- **Responding:** state what changed ("Fixed: …") or just show the fix. No praise or thanks for the feedback. If you pushed back and were wrong, say so in one line and fix it.
- **PR threads:** reply inside the inline comment thread (see the `pr:reply` skill), not as a top-level PR comment.

---
name: receiving-code-review
description: Use when receiving code review feedback from the user, a reviewer subagent, or a pull request, before acting on it, especially when feedback is unclear or looks technically wrong
---

# Receiving Code Review

Review comments are claims to check against the code, not orders. Verify, then act or push back.

## Project rules

Before anything else, load the user's rules for this skill in this project:

1. Run `git rev-parse --path-format=absolute --git-common-dir`. `<project>` is the name of the folder that contains the path it prints (the main checkout, so worktrees share rules). Outside a git repo there are no project rules.
2. If `~/.config/skillz/directives/<project>/receiving-code-review/` exists, read every `*.md` file in it, in name order. If it does not exist there are no project rules; carry on without mentioning it.
3. Follow them for the whole skill, alongside the repo's `CLAUDE.md` / `AGENTS.md`. Where one conflicts with a default in this skill, the project rule wins.

## Steps

1. Read all of the feedback first. If any item is unclear, ask about it before implementing any item — items are often related.
2. Check each item against the codebase: is it correct here, does it break anything, is there a reason for the current code (compatibility, platform, prior decision), does the reviewer have the full context?
3. For "do it properly" suggestions, search for callers. If nothing uses the code, propose removing it instead.
4. Implement in order: blocking issues (breakage, security), then simple fixes, then complex ones. Test each, then check for regressions. If `.agora/skills/review-priorities.md` exists on the default branch, judge each finding's priority by it, whatever label it came with. P3 findings are optional: say which ones you leave, unless the user asked for them.

## Sources

- **The user:** trusted. Implement once understood; ask only if scope is unclear.
- **Other reviewers:** be skeptical. If you cannot verify a claim, say what you would need to check it. If it conflicts with a decision the user made, raise it with the user first.

## Responding

- **Pushing back:** give the technical reason (failing case, code reference, constraint) and ask specific questions.
- **Accepting:** state what changed ("Fixed: …") or just show the fix. No praise or thanks for the feedback.
- **Wrong pushback:** say so in one line and fix it.
- **PR threads:** reply inside the inline comment thread (see the `pr:reply` skill), not as a top-level PR comment.
<!-- compiled-from: specs/receiving-code-review.md@96c068d612d4 profile:local@38d1341a1946 -->

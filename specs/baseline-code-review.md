# baseline-code-review

- **Trigger:** Asked for a "baseline review", or a plain code review of a change (PR or branch) meant to be compared against the `code-review` skill.

## Core
- **Goal:** review the code; find what the author would want to fix or decide before merge.
- **Baseline isolation:** MUST NOT invoke, load, read or copy from the `code-review` skill. Never call a skill tool for `code-review`; never dispatch sub-agents that use it. Use your own judgment plus the project rules from Step 1 only.
- **Step 1 — Read the project's rules (before looking at the diff):** read every source below that exists. They are the only checklists this review uses.
  - `CLAUDE.md` and `AGENTS.md` at the repo root and in every directory on the path to a changed file.
  - `docs/standards/overview.md`, then the standards it links that cover the changed files.
  - `.github/instructions/*.instructions.md`: each has an `applyTo` glob in its front matter; apply it to the changed files it matches.
  - `.hoplites/reviewers/*.md`: apply the reviewers whose scope matches the change.
  - The project rules files loaded in this skill's `## Project rules` section. Apply them like the other sources.
  - When a sub-agent does part of the review, give it the absolute paths of the rule files found.
- **Step 2 — Review the change:**
  - Get the diff: the PR (`repotools pr <n>`), or the branch against origin's default branch (after `git fetch origin`).
  - Read the PR description and existing review comments; never repeat a finding an existing comment already raises.
  - Read whatever code is needed to judge the diff.
  - Report bugs and design problems the author would fix, and every violation of a Step 1 project rule, naming the rule's file.
  - Never report a pre-existing problem the diff does not touch.
- **Step 3 — Finding classes:** each finding gets exactly one class:
  - `bug`, `data-integrity`, `concurrency`, `security`, `compatibility`, `error-handling`, `missing-validation`, `performance`, `design`, `inconsistency`, `duplicate-code`, `potential-duplicate`, `dead-code`, `simplification`, `missing-test`, `weak-test`, `redundant-test`, `stale-doc`, `comment`, `todo`.
  - Only `bug`, `data-integrity`, `concurrency`, `security`, `compatibility` can make the verdict `incorrect`.
  - Priorities: after `git fetch origin`, use the definitions in `.agora/skills/review-priorities.md` at the tip of `origin`'s default branch, never the change's own copy. Only when that branch has no such file, or the repo has no `origin`: P0 drop everything, P1 urgent, P2 normal, P3 nice to have.
- **Step 4 — Formatting:**
  - Valid GitHub-flavored markdown.
  - No paragraphs: everything below the headline is bullets, one fact per bullet, at most two short sentences each.
  - Blank line before and after every heading, table, blockquote, list and fenced block.
  - Code in inline backticks or a fenced block of at most three lines.
  - More than one fix: write `Fix options:` and give each option its own bullet.
- **Step 5 — Output, in order:**
  1. Title: `# <repo>#<num>: <PR title>` (branch name when there is no PR).
  2. One line: ``<PR URL> · reviewed at `<short sha>` · **Verdict: correct|incorrect** (<counts by priority>, <blocking or not>)``.
  3. Summary table `| # | Pri | Class | Issue |`, one row per finding.
  4. Findings, most severe first, separated by `---`. Each finding: header ``### #1 · P2 · weak-test · `path:lines` ``; optional ``- Also: `path:lines` `` bullet; one bold sentence naming the problem; blockquote `> **Impact:** what breaks, for whom, under what conditions, and whether a path reaches it today.`; `- Evidence:` the code, definition or project rule (with its file) that proves it; `- Fix:` the change to make.
  5. `## Verdict: correct` or `## Verdict: incorrect`, with one to three bullets, one of them on what existing PR comments already cover.
- **Closing order (state as an imperative in the Report section):** "Do not write a fix to the code, and do not post anything to GitHub."

## Local
- Rule sources are the repo files above plus the project rules files from this skill's `## Project rules` section; nothing else.

## Guardrails
- Never invoke, load, read or copy from `code-review`, directly or through a sub-agent.
- Never look at the diff before reading the project rules.
- Never repeat a finding already raised in an existing PR comment; never report pre-existing problems the diff does not touch.
- Never write a fix to the code; never post anything to GitHub.
- Never let a class other than `bug`, `data-integrity`, `concurrency`, `security`, `compatibility` make the verdict `incorrect`.

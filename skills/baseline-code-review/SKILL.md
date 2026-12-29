---
name: baseline-code-review
description: Use when asked for a "baseline review", or for a plain code review of a PR or branch that will be compared against the code-review skill.
---

# Baseline code review

Review the code. Find what the author would want to fix or decide before merge.

This skill is a baseline. It MUST NOT invoke, load, read or copy from the `code-review` skill. Do not call a skill tool for `code-review`, and do not dispatch sub-agents that use it. Use your own judgment plus the project rules from step 1 only.

## Project rules

Before anything else, load the user's rules for this skill in this project:

1. Run `git rev-parse --path-format=absolute --git-common-dir`. `<project>` is the name of the folder that contains the path it prints (the main checkout, so worktrees share rules). Outside a git repo there are no project rules.
2. If `~/.config/skillz/directives/<project>/baseline-code-review/` exists, read every `*.md` file in it, in name order. If it does not exist there are no project rules; carry on without mentioning it.
3. Follow them for the whole skill, alongside the repo's `CLAUDE.md` / `AGENTS.md`. Where one conflicts with a default in this skill, the project rule wins.

## 1. Read the project's rules

Read every source below that exists, before looking at the diff. These are the only checklists this review uses.

- `CLAUDE.md` and `AGENTS.md` at the repo root, and in every directory on the path to a changed file.
- `docs/standards/overview.md`, then the standards it links that cover the changed files.
- `.github/instructions/*.instructions.md`. Each one has an `applyTo` glob in its front matter. Apply it to the changed files it matches.
- `.hoplites/reviewers/*.md`. Apply the reviewers whose scope matches the change.
- The project rules files loaded in **Project rules** above. Apply them like the other sources.

No other source is a rule source. When a sub-agent does part of the review, give it the absolute paths of the files found.

## 2. Review the change

- Get the diff: the PR (`repotools pr <n>`), or the branch against origin's default branch (after `git fetch origin`).
- Read the PR description and the existing review comments. Do not repeat a finding an existing comment already raises.
- Read whatever code is needed to judge the diff.
- Report bugs and design problems the author would fix, and every violation of a project rule from step 1. Name the rule's file when citing one.
- Do not report a pre-existing problem the diff does not touch.

## 3. Report

### Finding classes

Give each finding exactly one class:

`bug`, `data-integrity`, `concurrency`, `security`, `compatibility`, `error-handling`, `missing-validation`, `performance`, `design`, `inconsistency`, `duplicate-code`, `potential-duplicate`, `dead-code`, `simplification`, `missing-test`, `weak-test`, `redundant-test`, `stale-doc`, `comment`, `todo`.

- Only `bug`, `data-integrity`, `concurrency`, `security` and `compatibility` can make the verdict `incorrect`.
- Priorities: after `git fetch origin`, use the definitions in `.agora/skills/review-priorities.md` at the tip of `origin`'s default branch, never the change's own copy. Only when that branch has no such file, or the repo has no `origin`: P0 drop everything, P1 urgent, P2 normal, P3 nice to have.

### Formatting

- Write valid GitHub-flavored markdown.
- No paragraphs. Everything below the headline is bullets, one fact per bullet, at most two short sentences each.
- Put a blank line before and after every heading, table, blockquote, list and fenced block.
- Code goes in inline backticks or a fenced block of at most three lines.
- When there is more than one fix, write `Fix options:` and give each option its own bullet.

### Output

1. Title: `# <repo>#<num>: <PR title>` (or the branch name when there is no PR).
2. One line: ``<PR URL> · reviewed at `<short sha>` · **Verdict: correct|incorrect** (<counts by priority>, <blocking or not>)``.
3. A summary table: `| # | Pri | Class | Issue |`, one row per finding.
4. The findings, most severe first, separated by `---`. Each finding is:

```
### #1 · P2 · weak-test · `path/to/file_test.go:92-95`

- Also: `path/to/file_test.go:114-116`

**One bold sentence that names the problem.**

> **Impact:** what breaks, for whom, under what conditions, and whether a path reaches it today.

- Evidence: the code, definition or project rule (with its file) that proves it.
- Fix: the change to make.
```

5. `## Verdict: correct` or `## Verdict: incorrect`, with one to three bullets. Include one bullet on what existing PR comments already cover.

Do not write a fix to the code, and do not post anything to GitHub.

## Red flags

- Opening the diff before reading the project rules.
- Reaching for `code-review` (skill tool, file read, or sub-agent) "just for the format".
- Repeating a finding an existing PR comment already raises, or reporting a pre-existing problem the diff does not touch.
- Writing a fix to the code, or posting anything to GitHub.
- Marking the verdict `incorrect` from a class other than the five blocking ones.

<!-- compiled-from: specs/baseline-code-review.md@a540261a78aa profile:local@38d1341a1946 -->

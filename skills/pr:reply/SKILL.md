---
name: pr:reply
description: Use when replying to an inline PR review comment after addressing it — posts a threaded reply naming the fixing commit, or the reason a finding was rejected or deferred.
---

# pr:reply: reply to a PR review comment

Post one threaded reply under an existing inline review comment. Use it once a finding is fixed and pushed, or once
you decide to reject or defer it.

## Inputs

- **Comment:** the review comment's numeric ID (from `repotools pr <n> --only review-comments` or
  `gh api repos/{owner}/{repo}/pulls/{n}/comments`). Reply to the thread's root comment, not to an earlier reply.
- **Outcome:** one of
  - **Fixed:** the commit SHA that fixes it, plus a one-line summary of the change.
  - **Rejected / deferred:** the reason, in one or two sentences (e.g. "out of contract: the edge proxy enforces body
    limits", "deferred to `ur-1234`").

## Steps

1. **Check it is pushed** (Fixed only): `git branch -r --contains <sha>` must list the PR's remote branch. Push first
   if it doesn't; a reply naming an unpushed SHA links nowhere.
2. **Resolve the repo and PR:** `gh repo view --json nameWithOwner -q .nameWithOwner` and
   `gh pr view --json number -q .number`.
3. **Post the reply:**

   ```
   gh api repos/{owner}/{repo}/pulls/{number}/comments/{comment_id}/replies -f body='<body>'
   ```

   Body formats:
   - Fixed: `Fixed in <short-sha>: <one-line summary>.`
   - Rejected: `Not changing: <reason>.`
   - Deferred: `Deferred: <reason / ticket>.`
4. **Confirm:** the command returns the new comment's JSON; report its `html_url`.

## Rules

- One reply per finding; never reply twice to the same thread for the same outcome.
- Never post a reply that says you don't know the answer. Ask the user instead.
- Don't resolve or dismiss the thread; the reviewer decides that.
- Plain statements only; no thanks, apologies, or restating the reviewer's comment.

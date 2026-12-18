# Shell rules for this session (read before running anything)

You are running headless. Any shell command that is not pre-approved ends your whole turn with nothing saved, so follow these rules exactly.

## Pre-approved command prefixes

git status, git diff, git log, git show, git ls-tree, git ls-files, git add, git commit, git branch, git rev-parse, git worktree,
npm run, npm test, npm install, npm ci, npx vitest, npx tsc, npx vite, npx playwright, node,
ur, ls, cat, head, tail, grep, rg, find, wc, which, file, echo, mkdir, make, mise

(The orchestrator edits this list to match the allow-rules actually present in the agy settings file.)

## How to run commands

- One plain command per tool call. No `&&`, `;`, `|`, `>` redirects, subshells or backticks.
- Start the command with the approved prefix itself. Do not prefix with `PATH=...`, `env`, `cd ... &&`, `sudo`, or an absolute path to the binary.
- Sandbox: try a command inside the sandbox first. If it fails there for a sandbox reason (for example "Operation not permitted", "failed to load config", or a blocked local connection), you MAY re-run that same command with sandbox bypass, but only if it starts with one of the pre-approved prefixes above. Never use sandbox bypass for anything else.
- Use your file tools (not shell) to create, edit, move or delete files.
- Read files only inside the project directory.

## Git

- Stage and commit only your own paths: `git add <paths>` then `git commit -m "<subject>" -m "<trailer>" -- <paths>`. Never `git add -A` or `git add .`.
- Never push. Never create, switch or delete branches. Never stash, reset or check out files you do not own.

## If you need a command that is not on the list

Do NOT run it. Finish every other part of the task you can without it, commit that work, then end your turn with a final message whose first line is exactly:

NEEDS_COMMAND

followed by, for each command: the exact command line you want to run, why it is needed, and what you would do after it. The orchestrator reviews the request, may approve it, and will resume you. Never try a different unlisted command as a substitute.

## Reporting

Report only what you observed. Never state a number, a pass, or a visual result you did not see yourself; if something could not be run, say so plainly.

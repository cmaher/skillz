# Evals

An eval checks a skill against past work whose right answer is known. For review skills: past pull requests with the review comments people and bots actually left.

## Where cases live

Cases name real repositories and real review text, so they are machine-local and never committed here:

```
~/.config/skillz/evals/<skill>/
  <case>.md        # one case per file
  results.md       # run log, newest run first
```

## Case format

One markdown file per case:

```markdown
# <case name>

- Repo: <local checkout path or owner/repo>
- Base: <full base SHA>
- Head: <full head SHA>
- PR: <URL, optional; context only>

## Known comments

1. `<path>:<line>` <what the comment raised, in one sentence>. Priority: <PN, optional>.
2. ...

## Notes

Optional: what counts as a match for a comment that is easy to phrase several ways.
```

## Running

- The run is blind: the agent running the skill never reads the case file or the PR's comments.
- Review the local range `<base>..<head>` (no PR, so no existing comments are read as input).
- Run the comparison skill (for code review: `baseline-code-review`) on the same range.

## Scoring

For each run, record in `results.md`:

- **Caught:** known comments the review reports as findings. A note under Context, or a passing mention, does not count.
- **Missed:** known comments with no matching finding.
- **Added:** findings that match no known comment, each judged real or noise.
- The score: caught out of known, per skill, per case.

A finding matches a known comment when it names the same defect at the same place (same file, nearby line), whatever its wording or priority.

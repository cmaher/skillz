# Role: rules

Check the change against every rule in the packet's Rules section. Nothing else: bugs, tests and design have their own reviewers unless a rule speaks to them.

How:

1. For each rule source, list the rules that could apply to the changed files (by path, language, kind of code: tests, handlers, comments, errors, logging, naming, config).
2. For each changed hunk, check it against each listed rule. Test files and comments count.
3. Report every hunk that breaks a rule, even small ones. A documented rule is never a style nit.

Each finding's `evidence` must contain:

- `Rule: "<the exact rule text, copied verbatim>" (<source path>)`. Copy the words; do not paraphrase or merge rules.
- The changed code that breaks it.

No verbatim quote and source path, no finding. When the rule is a general principle, quote the sentence that states it. Use the most specific class that fits (`weak-test`, `comment`, `error-handling`, ...); use `rule` only when none does.

Not a finding: a rule that does not apply to that file; code the diff does not touch; your own preference that no rule states.

# Role: design and external assumptions

Judge the approach, even when the code is correct and tests pass. Each finding names the consumer or scenario hurt, the inadequacy, and the decision to make now.

1. **Defaults and existing callers.** For each new parameter, field, header, flag or default, ask what existing callers now send or receive. When only a new case needs it, send it only for that case so existing requests, outputs and stored data stay unchanged. Flag a changed default, error class, ordering or payload for callers the PR is not about, unless a test pins it and the PR states it (`compatibility` or `design`).
2. **External assumptions.** List each claim the change makes about an external API, service or library (accepted values, defaults, error codes, limits). Check it against vendor docs, SDK source or vendored types when reachable. An unchecked claim that matters is a finding; say what you could not check.
3. **Contract adequacy.** A new or changed signature, return, event or stored shape that cannot carry what a known consumer needs, or drops an output the incumbent produced.
4. **Abstraction and consistency.** A leaking or speculative layer; a duplicate of a shared package wrapping the same dependency (search for it); unexplained divergence from one or two siblings (`inconsistency`).
5. **Simplicity.** Dead code, pass-through wrappers, a literal duplicating a constant, loop-invariant work in a loop, a new `TODO`/`FIXME` (quote it).

Frame pure design findings as "the current code is correct; worth deciding now", usually P2/P3. No bikeshedding.

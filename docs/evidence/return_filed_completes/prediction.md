# Prediction, written before the code (SEL-328, 2026-12-26)

**Read first:** `returns.completion_refusal` on squiddy's three held tasks, read-only against the live graphs, answers "filed" for
SQ-180, SQ-183 and SQ-267.

- **All three complete.** SQ-267 on its scoped `gate_run`; SQ-180 and SQ-183 on their declared pass records scoped by
  `tree_paths`. Each merge commit is on squiddy's main, and no block follows any of the three finishes.
- **No other task in the nine dispatched stores changes state.** They are the only blocks that name `return_unfiled`.
- **What would refute it:** one of the three refused by the rule, or a task that any ruled exclusion names (a deferred
  gate, a missing Part, a commit not on main, a later block) admitted.

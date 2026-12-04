# Filing from squiddy: a project whose merge gate is a declared pass record has no route to complete a held task under R41

**Kind:** filing
**Filed by:** squiddy
**Date:** 2026-12-04. **Authored by:** Claude Code, squiddy SQ-195 Part A step 5. A report, not a fix: nothing in seldon was changed.

## What squiddy found

- squiddy SQ-180 (`3f38eaec`) and SQ-183 (`7939522d`) merged and were then blocked `return_unfiled (merged)`. Their
  returns are filed (critical-thinking-ai CTAI-073 and CTAI-074, by squiddy SQ-190 and SQ-191). What is left is
  `seldon cc complete` on each, so that `seldon cc return` closes their filings (SQ-180's is `1fd5bf30`). Both are
  refused by AD-034-R41 as amended by ADDENDUM 27 (SEL-125), and squiddy has no route that R41 reads.
- **The merge route is closed.** `gate_plan.full_pass_evidence` admits a `gate_record` only when it is not `scoped`,
  and `dispatch_worktree.py` (line 1819) sets `scoped` to `dispatch.gate_record.tree_paths` whenever any are
  declared. squiddy must declare them: the ledger its pass appends (`kit/ledger/passes.jsonl`) is in the tree, and
  task records (`cc_tasks/`, `seldon_events.jsonl`) change after a pass without changing anything tested (squiddy
  DN-057 R-252). So no squiddy merge's evidence is ever full. SEL-125's RESULT, step 4, recorded this for SQ-180
  (merge `114c977c`, 18 `tree_paths`).
- **The gate route is closed.** `gate_plan.completion_evidence` reads only `gate_run` events of tier `full`, and
  `seldon gate main` cannot write one: `dispatch_gate.run_scheduled` (line 96 to 97) raises "the scheduled run needs
  dispatch.gate_command, the full tier" before it checks anything out. `seldon gate run --full` fails the same way in
  `gate_plan._steps` (line 641 to 642). squiddy declares no `dispatch.gate_command`; its event store holds no
  `gate_run` at all. Yet `blocked_completion`'s refusal names `seldon gate main` as the route.
- **The evidence exists.** `python -m squiddy.kitpass status --checkout .` on squiddy main `7c3b100d`: covered by the
  pass recorded on `90a0c2a8`, same package tree `f5cfa75f`, 3615 passed, 0 failed, 0 errors, 3648.2 s, finished
  2026-12-04T22:47:05Z. That is the kit's whole suite on main's tested tree, read the way your
  `gate_record.coverage` reads it.
- squiddy did not use `--ungated` (the operator's override, AD-034-R26) and redrove nothing. Full reading:
  squiddy `docs/evidence/sq180_sq183_completion/gate_main_plan.md`.

## What squiddy asks for

One of these, seldon's choice:

1. **R41 counts a passing declared pass record that covers main's tip.** When a project declares
   `dispatch.gate_record`, `completion_evidence` (or `blocked_completion` beside it) admits a passing pass record
   whose coverage, as `gate_record.coverage` already reads it for the merge, includes the dispatch branch's tip
   commit. `tree_paths` is the project's declaration of what the suite tests; a pass that covers every declared path
   at the tip is the project's full gate.
2. **`seldon gate main` runs the declared `gate_record.command` when there is no `gate_command`**, in its fresh
   detached checkout of main, and records a `gate_run` of tier `full` on its pass. (For squiddy the command already
   writes nothing when main's tip is covered (R-352), so the run would cost one coverage read; a `gate_run` from
   that would need to say it read a pass rather than ran one.)

Either way, `blocked_completion`'s refusal should name a route the project can actually take.

## Instances

- squiddy SQ-180 (`3f38eaec`), filing `1fd5bf30`, return CTAI-073.
- squiddy SQ-183 (`7939522d`), return CTAI-074.

Both complete with `seldon cc complete` then `seldon cc return` once a route exists; squiddy will register that task
on seldon's answer.

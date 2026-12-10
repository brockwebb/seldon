# RESULT: SEL-210, factory's tick writes and commits under seldon's locks; the filing is closed, and seldon now has a check for the one thing FAC-330 depends on

**Date:** 2026-12-09. **Returns:** factory FAC-330 (`e4a13d0e`), which answered seldon's filing `43fd9c4a`.
**Addenda read:** none exist (`ls cc_tasks | grep SEL-210` lists only the task file).
**Spend:** no model calls of its own. 81,260 agent tokens at `part_complete` Part A (est. 0.1M), wall 193 s.
**Network:** none beyond local git and the local Neo4j.
**Not done, per the dispatcher's launch instructions:** merge, push, `seldon cc complete`.

Recall used: none

The hits describe SEL-149's finding that raised the filing, the return's frame (AD-036-R16, AD-036-R11), the lock and
lease rules (AD-038-R20, R40) and the merge's evidence (AD-034-R26). They matched the task file and FAC-330's RESULT,
and changed nothing here.

## Part A: apply it

I read FAC-330's RESULT in full. The readings are in `docs/evidence/sel210/applied.md`.

1. **factory's change is on its main.** Commit `8206fd13` is an ancestor of factory's `main`.
2. **The filing is closed.** In `seldon-factory`, `43fd9c4a` is `completed`, with `closed_by_return` set to this task
   and `closed_by_task: factory:e4a13d0e` (`filing_state.txt`). `cc return` closed it (AD-036-R17).
3. **The dependency holds, and seldon can now check it.** FAC-330 relies on `seldon commit-governed` taking neither the
   pass lease nor the filing lock. In this checkout, `core/desktop_commit.py`, `commands/commit_governed.py` and the
   registration they can reach (`commands/cc.py` `register_task_file`) take neither one. Only `cc file`, `cc return`
   and the pass take the filing lock. `docs/evidence/sel210/commit_governed_takes_no_lock.py` runs this checkout's
   `commit_governed` on a `bank/` path, scanned as factory's config scans it. It holds the pass lease and then the
   filing lock while it does, which is what the tick does.
   - Green on this branch: committed in 0.21 s, clean tree, `EXIT 0` (`run.txt`).
   - Control: a second take of either held lock is refused within 1 s, so a commit that took one would be caught.
   - Planted red: `planted_lock_taking_commit.py` swaps in a `commit_governed` that takes the filing lock. The check
     reports `filing_lock_timeout` and `EXIT 1` (`planted_run.txt`).

## What was not applied

- No seldon code, test or decision changed, and the return asks for none. Turning the probe into a standing test
  would mean writing to `tests/`, which is outside Touches. No change has proposed a lock in `commit_governed`, so
  for now the probe is the check, kept where factory's return points: "if that changes".
- No recurrence count. FAC-330 merged a few hours before this task, which is too few tick writes to read. factory's
  logs hold that reading.
- The full suite was not run. This branch adds only evidence and two scripts that each create their own temporary
  repository. The dispatcher's gate is the merge evidence (AD-034-R26).

## Checks

- `PYTHONPATH=. python docs/evidence/sel210/commit_governed_takes_no_lock.py`: `EXIT 0`.
- `PYTHONPATH=. python docs/evidence/sel210/planted_lock_taking_commit.py`: `EXIT 1`, as intended.
- `python docs/evidence/sel164/tools/filing_state.py seldon-factory 43fd9c4a e4a13d0e`: both `completed`, closure
  fields as above.

**Failure class:** kind:refused:dirty_tree | seen before: 2 (seldon:SEL-149, factory:FAC-330) | cause: factory's tick wrote and committed `bank/grants/` with no seldon lock held, so a pass read the write before its commit | change: removes the cause (in factory, FAC-330); seldon adds the check for the dependency | sfv: unclassed

# RESULT: SEL-313, a finish gives the lock back before it removes the merged tree

**Done: Part A.** A build that finishes now gives the dispatch lock back first, asks for the next pass, and only then deletes its tree and its scratch folder. The
next task can launch while the deletions run.

**It is not running yet.** It starts with the first seldon release that holds this change.

**Seldon itself gains little.** A merge that changes `seldon/` still leaves its tree to the next pass, which deletes it under the lock (AD-037-R29). Factory is where the wait was.

**Date:** 2026-12-26. **Task:** `cc_tasks/2026-12-25_SEL-313_a_finish_gives_the_dispatch_lock_back_before_it_removes_the_merged_tre.md`. No addendum.
**Failure class:** factory:queue | seen before: 6 (seldon:SEL-217, seldon:SEL-218, factory:FAC-373, factory:FAC-397, seldon:SEL-237, factory:FAC-407) | cause: a finish removed the merged tree and its scratch folder while it still held the one lock every pass needs, so the slot it had just freed could not be filled until the deletions ended (record: seldon/commands/dispatch_worktree.py `_finish_merged`, `sweep_after_merge`; docs/evidence/lock_back_before_removal/red.txt; docs/evidence/diag014/segments_per_day.txt) | change: removes the cause | sfv: none (a deterministic rule in the dispatcher's code; no state of the pipeline was lost, invented or superseded)
Recall used: seldon:AD-037-R29, seldon:2026-12-23_SEL-276_filing_cee8e866_is_answered_no_merge_gate_runs_while_a_pass_holds_the_RESULT, seldon:2026-12-23_SEL-283_filings_22a2f64a_and_36081464_are_answered_a_tasks_scratch_has_an_owner_RESULT, seldon:2026-12-24_SEL-296_the_next_task_launches_when_one_finishes_not_at_the_next_five_minute_tick_RESULT
**Decision:** AD-034-R76, in `docs/design/AD-034_ADDENDUM_57_a_finish_gives_the_lock_back_before_it_removes_its_tree.md`. Its register record is pending.

## Which lines of the prediction held

| Prediction | Reading |
|---|---|
| The hold is shorter by at least the time the removal takes | Held in the trial: median 38.4 s before, 15.5 s after, with a removal of at least 20 s (`trial.md`) |
| A pass that comes while the tree stands launches the next task, into another tree, and does not count the old one as running | Held, by test |
| That pass and the finish do not collide, and one removal is recorded | Held, by test. The pass leaves the tree to its finish |
| A finish that dies after the release leaves a tree and a folder that the next pass removes | Held, by test |
| 147 s and 257 s fall to 33 s and 58 s on a day like 2026-12-25 | Not read yet. It needs the release and a day of factory's work |

## What changed

- **The finish claims the two removals** while it still holds the lock: one small file for the launch beside the leases. A pass that meets the claim leaves the tree and the
  folder alone. If the finish dies, the claim ends with it.
- **The next pass is asked for before the deletions.** After them, the wait would have stayed.
- **The worktree's own lease goes back first too.** It holds a check-in's slot and blocks a second launch of the same task.
- **A finish deletes only its own tree and folder.** Anything else left on disk is a pass's.
- **A pass that finishes a session itself works as before.** The lock is its own until it ends.
- No setting was added.

## Found on the way

Where a project keeps its event store in the tree (arnold and critical-thinking-ai run two lanes that way), the removal's records came after the finish's commit. The tree
read as dirty, and `status` showed nothing eligible. An existing test caught it. The finish now commits those lines when nobody holds the lock, and never takes the lock
to do it. If a pass holds it, that pass or the next commits them.

## The number to read afterwards

`merge_lock` holds in each project's `.seldon/lock_journal.jsonl`, median and 80th percentile per day, read with `docs/evidence/diag014/tools/lease_holds.py` and
`segments.py`. Predicted for factory on a day loaded like 2026-12-25: 33 s and 58 s. A median that stays near 147 s refutes this.

## Tests

- **Red first:** the lock was still held when the removal began (`red.txt`).
- **Acceptance file:** 10 passed.
- **27 neighbouring files on the final code** (parallel and serial passes, lanes, sweeps, scratch folders, merges, releases, dead supervisors, the serial transcript):
  339 passed, 1 skipped.
- **The whole suite was not run.** The merge gate selects its own.
- `seldon prior-art verify` on AD-034 with its addenda: pass (event `e00b5301`).

**Files outside Touches:** `tests/test_dispatch_parallel.py` (its wait now also waits for the removals, and it allows their records to be pushed later),
`docs/design/AD-034_ADDENDUM_57_...md`, `state/prior_art_queries.jsonl` and the search receipts. `seldon/commands/dispatch.py` and `seldon/core/lane.py` needed no change.

## Still open

- **A finish killed in the middle of deleting a tree** leaves a half-deleted tree that every sweep then keeps, because the missing files read as changes. That was so before.
- **For the minutes a deletion takes, the disk check counts one more tree.** A refusal there is recorded, and the next pass reads the disk again.
- **No published source was read.** The rule about short lock holds is from memory, and the task has no network.

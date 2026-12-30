# RESULT: SEL-368, one bad setting, one odd path and one held task each stop only themselves

**Date:** 2026-12-30. **Outcome:** done, Part A. There were no addenda.

- **F-01.** A `cadence` on main that does not load no longer ends a finished session's merge round. The gate runs under the
  session's settings, as AD-034-R79 says, and the sweep after the merge leaves the tree to the next pass.
- **F-02.** A changed path that is not UTF-8 no longer ends the step for the other tasks. The task that holds it is blocked
  `uncommitted_changes`, with the path spelled out (`caf\xe9.txt`).
- **F-05.** When a person holds one task during the automatic redrive, or while a redriven branch is taken up, that task is named
  and the ones after it still go on.

What a hold stops and which settings a gate runs under are unchanged.

Recall used: seldon:AD-034-R79, seldon:2026-12-27_SEL-349_filing_78169979_is_answered_a_kept_branch_whose_diff_is_not_utf8_no_longer_stops_redrive_and_regate_RESULT, seldon:LESSON-003

**Failure class:** none (no class holds seldon/core/cadence.py, regate_unreadable or automatic_redrive) | seen before: first | cause: an error or a refusal that belongs to one item is raised past the loop or the reader that handles the others' (record: docs/evidence/one_bad_item/red.txt) | change: removes the cause | sfv: unclassed

## F-01: the settings loader

- `load_dispatch_config` raises `DispatchConfigError` for a bad `cadence`, with the same words. No caller caught
  `CadenceConfigError` from it.
- **The other loaders it calls:** I set each setting to nine odd values, in seldon's own file (1,854 loads) and in the nested blocks
  of factory's and ai-readiness-kg's. Only `cadence` let its own error through. A test now holds 20 blocks to this.
- **Found beside it, and fixed:**
  - A cadence rule key that is not text ended in a `TypeError`. YAML reads `on:` as true, so a person could write one.
  - A `seldon.yaml` that is itself a list also stopped the sweep after a merge. REVIEW-026 had left that traceback alone; it is now
    refused in words.

## F-02: where a path becomes a record

`worktree.spelled` is the one helper. The reading still carries the bytes, so a path still opens. Error messages use it too, so they
now spell the byte git printed (`\xf6`) and not its stand-in (`\udcf6`); one older test's expected text changed with that.

| Record | What such a path did before | Now |
|---|---|---|
| `dispatch_regated` | ended the re-gate for every task | spelled, tested |
| merge round, `uncommitted_changes` and the Issue | the step was reported NOT done and no finish was written | spelled, tested |
| `stop_gate` | the Stop hook crashed, so the session was never told | spelled, tested |
| `worktree_removed`, both sweeps | the tree was removed and its record was lost | spelled, tested |
| `gate_run` | the gate ran and its record was lost | spelled, tested |
| `tests_removed_unsaid` (the stop gate and the finish) | the removed test's file name went in raw | spelled, tested |
| the merged finish's own lists, `kept_registrations` | not tried | spelled, not tested |

The review named the first two. The others are what I found by looking for more.

## Limits

- A `seldon.yaml` that is not UTF-8 still stops everything, because the event store's own place is read from that file.
- With git's `core.quotePath` turned off, a committed path that is not UTF-8 still stops the gate planner, where it hashes the
  change set (by reading, not tried). It is on by default, and no repository in `~/GitHub` turns it off.
- macOS refuses such file names on disk, so the tests stage the path in git instead. For the sweeps the reading is given by hand.

## Tests

- `tests/test_sel368_one_bad_item_stops_only_itself.py`: 33 passed. On the code before the change 14 of them failed
  (`docs/evidence/one_bad_item/red.txt`); the 19 that passed are the blocks whose loaders already answered well.
- 46 files that read what changed, with the four the task names: 885 passed and 23 failed. All 23 were in `tests/test_cadence.py`, which
  still expected the old error type. After I updated it, and added the case for a key that is not text, its 64 tests pass.
- After that last change I ran again only the new file, `test_cadence.py` and the two files on kept branches and on main's gate
  settings: all pass.

The whole suite was not run; the merge gate selects for this change.

## The review's record

F-01, F-02 and F-05 are `fixed` in `findings.yaml`, their Issues are updated and linked to their tests, and the script rewrote the table
in `review.md`. `red_tests_queued.py` is gone; `red.txt` there still names it, as the record of that day.

## Outside Touches

- `seldon/commands/dispatch_stations.py`, `seldon/core/gate_plan.py`, `seldon/core/removed_tests.py`: one call each to the helper,
  because item 2 asks for it at every place a path list becomes record data.
- `seldon/core/cadence.py`: the key that is not text.
- `tests/test_cadence.py`: it expected the old error type; it now expects the loader's, with the messages still checked.
- `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py`: it passed whether or not the refusal escaped; it no longer allows that.
- `tests/test_a_kept_branch_with_bytes_that_are_not_utf8_is_read.py`: the changed spelling.
- `docs/evidence/one_bad_item/red.txt`: the red run.

# RESULT: SEL-319, squiddy can run two tasks at once, once its dispatcher runs this change and its count is set to two

**Done: Part A.** Seldon now accepts two lanes for a project whose full gate is its scheduled record. Squiddy's own settings load at two.

**Before it runs two:** this merges, squiddy moves to a seldon release that holds it, and the return below sets the count. Nothing of squiddy's was changed here.

**One thing had to be fixed that the filing did not name.** Two finished tasks that each carry a line for the kit ledger blocked: the second could not be rebased.
Squiddy's sessions write such lines on most kit changes, so the second lane would have met this early.

**Date:** 2026-12-26. **Task:** `cc_tasks/2026-12-26_SEL-319_filing_247702c1_is_answered_a_project_whose_full_gate_is_its_scheduled.md`. No addendum.
**Failure class:** none (no class holds a refused dispatch.max_parallel) | seen before: first | cause: the loader's check for a re-gate reads `gate_command` alone and was not moved to `full_tier` when SEL-266 made the scheduled record a full tier (record: seldon seldon/core/dispatch.py:1812; seldon seldon/commands/dispatch_worktree.py:2837) | change: removes the cause | sfv: unclassed

Recall used: seldon:AD-034-R5, squiddy:2026-12-25_SQ-277_squiddy_opens_a_second_lane_on_his_word_for_work_whose_files_do_not_overlap_RESULT, seldon:2026-12-18_SEL-266_filings_e4bb351d_and_12f7057b_are_answered_a_gate_record_project_can_be_scoped_and_a_new_top_level_entry_plans_full_RESULT, seldon:LESSON-004

## What the trial showed

The hypothesis stands: every rebased tip had a gate to run, and none blocked for want of one (`docs/evidence/two_lanes_on_a_record/replay.md`).

| Two tasks finished side by side | Before | Now |
|---|---|---|
| no shared file | both merged | both merged |
| main changed a file the second changed | gated again, merged | the same |
| both gates full, each with its ledger line | **second blocked** | both merged, second recorded again |
| each session committed its own ledger line | **second blocked** | both merged, second recorded once |

These ran real passes, supervisors and git with stub sessions. No real kit pass ran, and two kit passes at once on this machine were not measured.

## What changed

- **The loader** refuses two lanes only where a project has no full gate of either kind (AD-034-R77). It still refuses one that declares two. A malformed `gate_record` still gives its own error.
- **The status line** asks the loader whether the project's block would load at two and gives the refusal, whatever else holds the project. It keeps no second copy of the rule.
- **The merge round** keeps main's ledger when the ledger is all that conflicts, saves the branch's lines whole in an event, and runs the full gate again on the new tip (AD-034-R78).
  This departs from AD-034-R5 (the dispatcher resolves nothing) for that one file, and is recorded as an amendment of it. The cost is one more kit pass for the second task, 35 to 90 minutes by squiddy's recent runs.

Every registered repository's block still loads, and each would load at two (`every_block_loads.txt`).

## Found and not fixed

- **F-01, Issue `0eb1a382`:** when a branch's ledger line lands while main's scheduled run is going, the run's own line is added after it and breaks squiddy's hash chain. The kit then refuses the whole ledger.
  Shown in a scratch repository. It can already happen at one lane; two lanes make it likelier.

## Tests

- The acceptance command passes: 49 tests. The two evidence files are there.
- The scoped gate passes (66 tests), and so do 201 tests in 15 other files on lanes, records and merges. The whole suite was not run, as asked.

**Files outside Touches:** `seldon/commands/dispatch_worktree.py`, `seldon/core/worktree.py` and `seldon/core/gate_record.py`, for the ledger fix. The addendum is number 58, because 57 was taken.

## For squiddy

**Needs seldon:** SEL-319
**Lands:** d17c952c
**Exclusive:** no
**Touches:** seldon.yaml, tests/test_a_second_lane_is_open.py, docs/evidence/second_lane/

Filing `247702c1` is answered: two lanes load beside `gate_record.at: scheduled`. This task opens the lane. It finishes SQ-277 (`d17c952c`), whose merge stands and whose Part A is not finished.

1. In `seldon.yaml`, set `dispatch.max_parallel` to 2 and drop the comment's "Held at one" sentence.
2. In `tests/test_a_second_lane_is_open.py`, remove the `xfail` mark. The whole file passes.
3. File `docs/evidence/second_lane/reading_task_draft.md` as its own task, in seldon's current premise form, due seven days after the count goes to two.
4. Bring "Not open yet" in `docs/evidence/second_lane/opt_in.md` up to date.
5. Close SQ-277: `seldon task supersede d17c952c` with this task as its successor, once the count of two is committed. Do not redrive SQ-277.

Three facts for `opt_in.md` and the reading:

- Two tasks that each carry a kit ledger line both merge. The second is recorded again on main's last line, as DN-057 R-252 asks, at the cost of one more kit pass.
- On 2026-12-26, still at one lane, squiddy's last seven days read 58 merged and 3 merge-blocked. The recorded baseline is 0 of 45, so a block in the first week is not by itself the second lane's doing.
- Seldon Issue `0eb1a382` is open: a branch's line that lands during main's scheduled kit pass breaks the ledger's chain. If `squiddy kit check` reports a broken chain, that is the likely cause.

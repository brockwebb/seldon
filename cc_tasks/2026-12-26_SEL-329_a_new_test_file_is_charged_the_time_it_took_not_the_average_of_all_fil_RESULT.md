# RESULT: SEL-329, a new test file is charged what it took

**FAC-668's merge gate would now run the guard test, and the merge would have been refused.** I replayed that gate with the new
rule and the guard is in the plan. Run alone on that gate's commit, the guard fails.

**New tests mostly fit now.** Over the same 21 gates, new files left out fall from 334 of 447 to 60.

**Gates will take longer.** The budget is still 250 test-seconds, but it now holds more real work. By each file's newest recorded
time, the median replayed gate goes from 52 s of tests to 222 s.

**Done: Part A.** It takes effect in factory once the release that holds it is `current` there.

**Date:** 2026-12-26. **Task:** `cc_tasks/2026-12-26_SEL-329_a_new_test_file_is_charged_the_time_it_took_not_the_average_of_all_fil.md`. No addendum.
**Failure class:** test:factory:tests/test_a_repository_that_enters_needs_no_row.py | seen before: 3 (factory:OODA-606, factory:FAC-671, factory:FAC-670) | cause: `Costs` gave a test file with no table row and no whole-run time the mean of all files, 37.8 test-seconds in factory, so FAC-668's merge gate left out a test of about 2 s (record: docs/evidence/new_test_cost/replay.md) | change: removes the cause | sfv: none (a deterministic rule in code)
Recall used: seldon:AD-034-R56, seldon:AD-034-R58, seldon:2026-12-24_SEL-293_no_merge_gate_falls_back_to_the_whole_suite_what_the_planner_cannot_judge_runs_a_bounded_set_RESULT, seldon:LESSON-004

## The rule

AD-034-R56 is amended by ADDENDUM 60. The reach table comes first, then the newest whole run, as before. After those:

| Question | Before | Now | Why |
|---|---|---|---|
| A file with recorded gates | the mean of all files | its newest scoped gate that ran to its end | Over 32,791 forecasts in five projects, the newest run's total is 0.97 to 1.07 of the actual. Medians fall short and the largest overshoots. |
| A file never timed | the mean of all files | the median of the other new files | Smallest typical error in all four projects that have new files. Its total falls short, until the first run times it. |
| No table and no whole run | `file_cost_s` | the same for untimed files | A few quick files should not price a whole suite. |
| Order among new files | shuffled | those declared as readers of a changed path first, then shuffled | The change names them. They still stop at the budget. |

A gate that timed out, was interrupted or has an incomplete record is not read. Nor is a file's time from a gate it failed in.

## The replay

The old code makes all 21 recorded plans exactly, so the comparison is sound. The planned total hardly moves: 5,530 test-seconds
before, 5,510 after. The one gate of 612 still leaves out 19 of its 21 new files, because files that must run whatever they cost
fill its budget first.

**Two clocks.** The reach table's seconds include the recorder and a process start per file. In factory they add up to about 12
times what the same files take in a gate. New files are now charged in gate seconds and tabled files are not. That is why gates
grow, and I did not reconcile the two: it would change what 250 means for every plan.

## What to watch

- **`gate_budget_escape` events whose file was new.** Before: 0 in the six projects read, though seldon has 69 escape records of
  other files. This number could not have shown FAC-668, because an escape is written only from a red scheduled run and a release
  trial found this one. After: expected 0.
- **New files left out per budgeted gate** is the number that can move. Before: 334 of 447, or 75%. Expected: under 13% over
  factory's first 20 budgeted gates on the new release. No task is filed to read it.

## Tests

- The new file has 15 tests. 13 failed before the change; the other two check limits that already held. All pass now.
- The task's three test files: 71 passed.
- The 54 test files that name the planner, the budget or the reach code: 1,023 passed. The serial transcript and the gate record
  files: 24 passed.
- The whole suite was not run; the merge gate selects its own tests.

## Limits

- **Prior art:** the held library has nothing on forecasting a test's time, and the task allows no network. Tsafrir and others 2007
  and pytest-split are cited from memory and marked as needing verification.
- **Files outside Touches:** only the two ledgers the prior-art commands write under `state/`.

Evidence: `docs/evidence/new_test_cost/` (`times.md`, `estimators.md`, `replay.md`, `red.txt` and the scripts).

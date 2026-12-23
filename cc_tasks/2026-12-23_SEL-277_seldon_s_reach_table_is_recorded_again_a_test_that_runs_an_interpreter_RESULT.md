# RESULT: SEL-277, a recording made inside a recorded unit no longer spoils it, so seldon's reach table can be recorded again

**The cause is fixed.** All 31 units that start the recorder or a stand-in interpreter now give rows the table accepts.
No table has been written yet: the next scheduled run on main does that.

**The next run would have failed on two test files, not one.** SEL-274's new test file spoiled its own row the same way,
with 7 hook errors. It joined main after the last recording, so no scheduled run had met it yet.

Recall used: seldon:2026-12-18_SEL-267_filing_38940c97_is_answered_the_recorder_runs_under_the_projects_declared_interpreter_and_fails_without_coverage_RESULT, seldon:2026-12-22_SEL-274_a_gate_counts_only_what_ran_and_a_record_accepts_only_what_was_read_RESULT, seldon:LESSON-003

**Failure class:** coverage_unavailable | seen before: first | cause: a recorder run inside a recorded unit inherited the outer unit's measurement variables, so its coverage probe wrote `no_coverage` (SEL-267's test file) or `hook_error` (SEL-274's) to the outer unit's log, and `table_from_checkpoint` refused the whole table (record: seldon .git/seldon/events.jsonl gate_reach_recorded of 2026-12-19T07:21, 2026-12-20T09:23, 2026-12-21T11:00 and 2026-12-22T15:47; docs/evidence/nested_recording/before.txt) | change: removes the cause | sfv: unclassed

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What was found

The path the task read in the code is right. Both `no_coverage` lines came from `coverage_probe`'s own process, shown by
its command line and working directory (`before.txt`).

There was a second leak. coverage.py's `patch = subprocess` exports `COVERAGE_PROCESS_CONFIG`, and its
`process_startup` prefers that to the `COVERAGE_PROCESS_START` the recorder sets (coverage 7.13.4, read in the installed
source). So a nested recording's units were measured by the outer unit's settings, and the nested rows lost their reach.
That is why SEL-175's and SEL-268's tests failed only while being recorded.

## What changed

Only `seldon/core/gate_reach.py`:

- A unit's environment starts without any outer recording's variables (`MEASURE_ENV`), then gets its own.
- The coverage probe unsets them inside its own process. Leaving them out is not enough, because the outer hook gives
  missing ones back to every child.

No test file is exempt, and `table_from_checkpoint` is unchanged. The hook is unchanged too, so the recorder's version
stays the same. The fix works as soon as it is on main, even if the dispatcher runs an older release (`after.md`).

## Evidence

| Unit | Before (main at 9f6f123f) | After |
|---|---|---|
| SEL-267's tests | refused: `no_coverage`; 3 tests failed | accepted, 6 passed |
| SEL-274's tests | refused: 7 hook errors; 2 failed, 2 errors | accepted, 85 passed |
| SEL-175's tests | accepted, 8 failed | accepted, 18 passed |
| SEL-268's tests | accepted, 5 failed | accepted, 5 passed |
| All 31 units (`after.md`) | not recorded as a set | 0 refused, 2 with failing tests (below) |

- New test file: 3 failed and 2 passed before the fix (`red.txt`). The two that passed are the cases that must still be
  refused: a unit whose own process, or own child, ran without coverage.py. A sixth case, an interpreter that cannot be
  started, was added with the fix.
- After: that file with the SEL-267, SEL-175, SEL-268, SEL-274 and SEL-218 files, 122 passed (`green.txt`).
- The full suite was not run here; the merge gate selects its own tests.

## The three files that failed only while being recorded (step 5)

| File | Why | Was its row short? |
|---|---|---|
| `test_sel175_...` | the same leak (`COVERAGE_PROCESS_CONFIG`); fixed | yes: `Table.readers` was missing on 2026-12-22 |
| `test_sel268_...` | the same leak; fixed | not shown: it gained 7 functions, but the code also changed in between |
| `test_dispatch_first_article.py` | **not the leak, not fixed** | no: 227 functions whether it fails or passes |

`test_dispatch_first_article.py` has a race of its own, and recording is not needed to see it. Its inspector looks once,
0.3 s after the session thread starts. In a fresh process the session has not written its record by then, so the file's
first test fails. It failed with a 1 s head start and passed with 2 s (`first_article.txt`).

## Also found, not fixed

- **Two tests of `test_a_false_shell_check_is_a_failure.py` (SEL-278) fail when that file runs alone**, on main without
  this change too. They import `dispatch_stations` before `dispatch`, which is a circular import. They do not block the
  table, but a merge gate that runs that file on its own would be red. This and the first-article race each need a small
  test fix.
- **Nested units no longer add to the outer row.** SEL-267's and SEL-268's rows lose two helper functions of
  `tests/sel172_child_tree/sitecustomize.py`, and SEL-175's loses one. A change to those functions alone would no longer
  select these files through them; on 2026-12-22, 204 and 80 of 398 files reached them.

## What tells anyone that a re-record failed (step 6)

Nothing sends a message. The failure is in the `gate_reach_recorded` event and one line of the pass's stderr. Its effect
shows only as the table's age in `seldon dispatch status` and as `coverage_map_stale` in each full plan. The scheduled
run itself counts as passed.

The smallest existing route is the notifier call that `run_scheduled` already makes for `main_red`, in
`seldon/commands/dispatch_gate.py`. It could also ring when the re-record's outcome is `not_recorded`. Not built here,
as the task says.

## What to watch

The next `gate_reach_recorded` event after this merges reads `recorded`. If it reads `not_recorded`, its `reason` names
the unit. This is not proven yet: 31 units were recorded on the fixed tree, and the others rest on the 2026-12-22 run,
where only SEL-267's row was refused.

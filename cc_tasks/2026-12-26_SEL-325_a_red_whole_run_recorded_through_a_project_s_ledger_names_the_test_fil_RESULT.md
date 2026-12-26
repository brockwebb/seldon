# RESULT: SEL-325, a red whole run recorded through a project's ledger names the test files that failed

**Date:** 2026-12-26. **Outcome:** done, Part A.

A red run that a project records through its own ledger now names the test files that failed, once the project says where its
ledger keeps the names. The new key is `dispatch.gate_record.failed_field`, and it is optional. squiddy has to declare it before
any of this reaches squiddy; that task is filed (SQ-288).

Recall used: seldon:AD-034-R39, seldon:AD-034-R37, seldon:2026-12-24_SEL-293_no_merge_gate_falls_back_to_the_whole_suite_what_the_planner_cannot_judge_runs_a_bounded_set_RESULT, seldon:LESSON-004

**Failure class:** test:squiddy:tests/test_a_served_work_carries_its_notices.py | seen before: 4 (squiddy:REVIEW-019, squiddy:SQ-282, squiddy:SQ-283, squiddy:SQ-284) | cause: a whole run recorded through `dispatch.gate_record` writes `failed_files: []` whatever failed, because the reader of the ledger line keeps the commit and the pass flag only, so squiddy's red main of 2026-12-26T12:06Z "named no failed file" while the ledger line named the one test, and nothing showed which test to fix (record: seldon seldon/commands/dispatch_gate.py:396; seldon seldon/commands/dispatch_worktree.py:2514; seldon seldon/core/gate_record.py:228; squiddy seldon_events.jsonl event 4a0bc12b; squiddy kit/ledger/passes.jsonl, the `kit_suite_fail` line for 8f3f6f4cd5bf, `failing`; factory docs/evidence/diag044/README.md) | change: catches its effects | sfv: none (a field the reader does not take; no state of the pipeline was lost, invented or superseded)

## The replay

| | Predicted | Actual |
|---|---|---|
| squiddy's ledger line for `8f3f6f4cd5bf` | `tests/test_sq269_a_batch_build_writes_the_authors_openalex_gave.py` and nothing else | that file and nothing else |
| the four merge gates that met that red main, planned again | `applied: failed_files` with the one file | the same, in all four; before, `bounded` |

The hypothesis stands. The bounded set already held the red file in those four gates, so the gain is that the record names it, not
that it now runs. The rows are in `docs/evidence/red_record_names_failed_files/replay.md`.

**The task's count was off.** It counted three red runs that named no file: 12-20, 12-22 and 12-26. The first two had no failing
ledger line at all (`no_line`, the fault SEL-275 fixed), so there was nothing to read. squiddy has had two more reds on 12-26,
and both of their lines name the same test. So the number to watch starts at three, all on 2026-12-26.

## What changed

- **The reader** (`seldon/core/gate_record.py`). An entry may be a test file or a pytest summary line. The path is taken as
  written, else by its longest tail that is a file.
- **Both records use it:** the scheduled run on main and the merge round's record, under either `branch_line`.
- **An entry that is no test file is kept, but not in `failed_files`.** It goes in a new field of the record,
  `failed_reading.unresolved`. squiddy's ledger often holds "ENVIRONMENT CHANGED during the run" there. In `failed_files`, such
  an entry alone would have replaced the bounded set with nothing to run.
- **When no file is named, the record says why,** in `failed_reading.reason`, and so do the run's output and the notice. That
  includes "declares no failed_field".
- **The decision:** `docs/design/AD-034_ADDENDUM_61_a_red_record_names_what_failed.md` amends AD-034-R16, which lists the keys.

`failed_files` also feeds the class of a red merge (R42), the files the last gate failed (R31) and the budget's escape record
(R58). Those now read these names too, as they already did for a project gated by pytest.

## The squiddy task

`/Users/brock/GitHub/squiddy/cc_tasks/2026-12-26_SQ-288_the_dispatch_block_says_where_the_kit_ledger_names_a_failed_test.md`
(task d7e22994, commit 72eeadcc). `touches_lint.py` passed it. A release without this change refuses the new key and with it
squiddy's whole dispatch block, so the task carries `Needs seldon: SEL-325` and waits for the release.

## Tests

- `tests/test_a_red_record_run_names_its_failed_files.py`: 27 failed before the change, 27 pass after it.
- The 56 test files that name the gate record, the scheduled run or `failed_files`: 1,168 passed.
- `prior-art verify` on the decision note passed.
- The whole suite was not run; the merge gate chooses its own tests.

## Files outside Touches

`seldon/core/gate_plan.py` (one field in the `gate_run` record), the decision note, its pending register record, and the
prior-art log in `state/`.

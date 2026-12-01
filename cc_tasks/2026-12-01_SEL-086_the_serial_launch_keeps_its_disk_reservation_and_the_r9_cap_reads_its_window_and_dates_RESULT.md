# RESULT: SEL-086, the serial launch keeps its disk reservation, and the R9 cap reads its window and dates

**Task:** `cc_tasks/2026-12-01_SEL-086_the_serial_launch_keeps_its_disk_reservation_and_the_r9_cap_reads_its_window_and_dates.md`.
**Branch:** `worktree-eventual-popping-kite`, base `f1430f54`; fix commit `209ac7f5`. Not merged or completed here:
the dispatcher merges on green and completes.
**Addenda:** none exist (`*SEL-086*ADDENDUM*.md` matched nothing).

Recall used: none

The hits (AD-037-R9, SEL-075's, REVIEW-006's and QC-001's RESULTs, squiddy R-218, R-254 and R-302) were read for
context. The task file and REVIEW-007's record already fixed the approach, so none of them changed it.

**Spend:** this session only. Code made no model or network calls. Tokens are recorded by `seldon dispatch
part-complete --part A`.

## What changed, by finding

| Finding | Issue | Fix | Test(s), `tests/test_sel086_part_a.py` |
|---|---|---|---|
| F-01 | `a62f9652` | `D.pass_lease_task` (`seldon/core/dispatch.py`) returns the task the pass lease names, but only while its holder is alive. Liveness is the status view's rule (`seldon go`): a holder plus a live PID, never age (DD-022). `live_launches` adds that task. | `..._a_serial_launch_named_by_a_live_pass_lease_reserves_its_need_and_is_not_stale`; control: `..._a_pass_lease_whose_holder_is_gone_keeps_nothing_live` |
| F-03 | `c60c9312` | The `first_max` hold line now starts "held: the pass launches nothing until max_parallel is at most 2 or a comparison record exists; ". The rest of the line is unchanged. | `..._above_the_first_max_with_only_an_opt_in_the_pass_launches_nothing_and_says_so` drives `_pass` at `max_parallel: 3`: no parallel pass runs, one `parallel_not_opted_in` refusal (`held_by: first_max`), and stderr says so |
| F-04 | `37cec73d` | `parallel_readings` gives each reading a `problem`. A baseline whose `days` is not `PARALLEL_BASELINE_DAYS` gets `window`. It opts nothing in, is no comparison, and `parallel_findings` names it with both windows. `parse_baseline_words` still reads the line, and the reader judges the window. | `..._a_baseline_over_another_window_opts_nothing_in_and_is_named`, `..._a_comparison_over_another_window_does_not_lift_the_cap` |
| F-05 | `87ea92c0` | A reading whose date does not parse as ISO gets `undated`. It is sorted last (no longer first on `""`), left out of `stated`, and named. `parallel_cap` works on parsed days, so it needs no `try`. | `..._an_undated_record_beside_an_opt_in_and_a_comparison_leaves_the_cap_lifted_and_is_named` (both a missing date and `"last tuesday"`), `..._an_undated_record_alone_opts_nothing_in` |
| F-06 | `34c7478c` | `test_sel083_the_unfiled_block_is_written_with_the_prefix_constant`, which read `inspect.getsource`, is removed. A comment in its place points to the replacement. | `..._the_unfiled_block_reason_stored_starts_with_the_prefix_and_return_unfiled` drives `_finish_merged_unreturned` and reads the reason passed to `_block` |
| F-07 | `02660bcc` | `scripts/sel083_measure_read_events.py` uses `events.EVENTS_FILENAME`. SEL-081 pins `event_store.path` to that name at config load. | `..._the_measurement_script_reads_the_stores_name_from_seldon_core_events` runs the script on a temporary store |

Each Issue now carries `disposition: fixed` and its `VERIFIED_BY` tests. The `REMEDIATED_BY` SEL-086 edge was already
there from REVIEW-007's `issues` run, so it was not passed again (SEL-085). `seldon issue orphans` lists the six only
as "fix task not completed (in_progress)". That clears when the dispatcher completes this task.

**Outside the rule.** The R9 rule is unchanged: the 7-day window, the cap of 2 and the comparison. No property sits
beside `block_reason`, and no other repository was touched. The three named reasons (`READING_NO_BASELINE`,
`READING_WINDOW`, `READING_UNDATED`) are records that do not say what R9 asks them to say. None of them is a new
condition.

**Three partial test configs gained `lease_file`.** `live_launches` now reads the pass lease through
`cfg["lease_file"]`. `load_dispatch_config` always sets that key (it is required at `seldon/core/dispatch.py:982`). But
`CFG` in `tests/test_sel083_held_reservation_remedy.py` and two configs in `tests/test_sel075_parallel_ruling.py` were
hand-built and lacked it. Each now names `.seldon/dispatch.lock`. With no lease file there, these tests reserve the
same as before.

## Red first

`docs/evidence/sel086/red_on_base.txt`: the new file on the base code gave 7 failed and 2 passed.

- The 7 failures were each for the finding's reason: `'serial' in set()`, the hold line with no "launches nothing",
  `{'proj'}` opted in by a 1-day or an undated line, a cap of None from a 3-day comparison, a cap of 2 pinned by the
  undated record, and the literal store name.
- The 2 that passed:
  - The dead-holder control, by design.
  - The F-06 replacement. The behaviour it pins was already right. F-06 asked for a behaviour test in place of a
    source-text one, not for a code fix.

## Checks

- Acceptance: `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel086 or sel083"` gave 27 passed.
- Full suite at `-n 6` on the uncommitted tree: 4,314 passed, 8 skipped, 1 failed, in 26 min. The failure was
  `test_dispatch_stuck_and_journal.py::test_a_project_with_no_dispatch_block_is_left_alone`, which asserts
  "committed" is absent and fails on any tree with uncommitted changes under `seldon/`. After the fix was committed
  (`209ac7f5`), it passed alone.
- `pyflakes` on the changed files reports only the two `noqa`-coded hits in `seldon/commands/dispatch.py:3108,3110`.
  Those predate this task (REVIEW-007, SEL-081).

## Next

Nothing is open for this task. SEL-087 (F-02, the guard's bare and wrapped `cd`) is a separate filing.

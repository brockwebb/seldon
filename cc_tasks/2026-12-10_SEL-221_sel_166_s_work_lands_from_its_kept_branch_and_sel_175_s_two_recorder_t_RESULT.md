# RESULT: SEL-221, SEL-166's work lands from its kept branch, and SEL-175's two recorder tests assert on what the recorder did, not on a bound in seconds

**Done.** SEL-166's four commits cherry-picked onto this branch with no conflict. The two SEL-175 tests were made red
on purpose the way factory DIAG-021 did, then changed by AD-034 ADDENDUM 39's draft D3: the wall-ceiling test reads an
injected clock, and the retry test's erroring unit errors by a crash the test raises, not by a timeout. Both are green
under the same perturbations. The changed file passed 20 of 20 runs in a row and 5 of 5 under four CPU burners.
`seldon/core/gate_reach.py` is unchanged and no bound was widened. SEL-166 (`21c38a01`) is superseded by this task.

**Date:** 2026-12-10. **Task:** `cc_tasks/2026-12-10_SEL-221_sel_166_s_work_lands_from_its_kept_branch_and_sel_175_s_two_recorder_t.md`
(`2b98947e`). No addenda. No earlier launch of this task had left commits (step 1's `git log` was empty).
Recall used: none

## What landed

From `worktree-wondrous-imagining-spindle` (base `03fa52ad`, tip `406e3585`), cherry-picked in order onto `84c7fc21`:

| SEL-166 commit | here |
|---|---|
| `daa34d78` private basetemp outside pytest's shared numbered root | `d413bce2` |
| `ffb43f71` a killed session's private root is pruned at the next start | `f2840d2f` |
| `591fe8ae` SEL-166's RESULT | `ca5355ce` |
| `406e3585` its For factory section | `a537ec08` |

SEL-221's own: `a8a340d1` (the two tests; `red.py`, `perturb_plugin.py`, `red.txt`), `06d77e81` (`repeat.py`,
`runs.md`, the two run logs).

## Each test's change, red then green

Record: `docs/evidence/sel166_landing/red.txt` and `runs.md` section 1. The "old" file is the one at `84c7fc21`.

- **`test_the_wall_ceiling_starts_no_new_unit_and_keeps_the_rows`.** Red on purpose: with `say` sleeping 0.2 s
  between the recorder's clock start and its first unit (DIAG-021 A1), the old test fails with
  `assert (True and 0 == 1)` at line 263, as the gate logs of SEL-191 and SEL-166 did. Change: the test sets
  `gate_reach.time` to a `_Clock` whose `monotonic` moves only when the test moves it. A wrapper around
  `gate_reach._run_unit` moves it 1 s past the 0.1 s ceiling once the first unit's run returns, so the ceiling is
  crossed only after the first unit has started. Green under the same 0.2 s delay. The ceiling is still 0.1 s.
- **`test_a_unit_that_errors_is_a_row_retried_in_the_same_call_a_bounded_number_of_times_and_blocks_the_table`.**
  Red on purpose: with every unit's start slowed by 16 s, past the 15 s timeout the old test shared among all three
  units (DIAG-021 B1, given as a slow start), the old test fails with `assert (6 == 4)` at line 212, as SEL-194's
  gate log did. Change: a wrapper around `_run_unit` raises `RuntimeError("test_c crashed")` for `test_c`, so the
  error comes from the recorder's other error path, a unit whose run raised. The test no longer lowers the unit
  timeout: `test_a` and `test_b` run under the file's own `unit_timeout_s` (60 s), the bound every other recording
  test in the file runs under, and no bound is set so that a different unit fails it. The assertions are the same
  except the error text. Green under the same 16 s slow start.
- `SLOW_S` (15 s) is unchanged. The timeout path is still exercised by
  `test_a_recording_that_cannot_make_a_whole_table_commits_nothing_and_says_why`. That test's assertions name only
  `test_c` and the outcome, so they hold even when the passing units also time out. Its comment says so now.

Not done: the task allowed the injected clock "or" a condition the test sees. I used the injected clock. It replaces
the module attribute `gate_reach.time` through `monkeypatch`. The recorder has no clock argument (AD-041-R1 would
want one), and the stop condition in step 4 did not apply because this seam needed no change to the recorder.

## Runs (`docs/evidence/sel166_landing/runs.md`)

- 20 runs in a row of `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py`: **20/20 passed**,
  18/18 tests each, 128.0 to 222.4 s per run, load1 6.46 to 44.52 (`repeat20.log`).
- 5 runs with four `python -c "while True: pass"` burners: **5/5 passed**, 163.2 to 178.0 s per run, load1 11.68 to
  20.50 (`repeat5_loaded.log`).
- SEL-166's two test files once: **7 passed** in 5.55 s. Its `tests/conftest.py` and `tests/pytest_basetemp.py` were
  loaded by all 25 runs above.

## Supersession

`seldon task supersede 21c38a01 --superseded-by 2b98947e --reason "landed by SEL-221 with the cause of its red
removed"`: blocked → superseded. Before that, no open task in any `~/GitHub/*/cc_tasks/` had an `**After:**`
line naming SEL-166, and `seldon task show 21c38a01` listed `Blocks: none`. So nothing was moved by
`seldon task precede`.

**Failure class:** test:seldon:tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py | seen before: 3 (seldon:SEL-191, seldon:SEL-194, seldon:SEL-166) | cause: confirmed. Two tests asserted a count that held only while real processes met a bound in seconds. The 0.1 s wall ceiling passed before the recorder's first unit started (`ran 0`), and the two units meant to pass missed the 15 s timeout meant for the third (`ran 6`). Both were made on purpose against the old file and do not occur against the new one (record: seldon docs/evidence/sel166_landing/runs.md, red.txt; factory docs/evidence/diag021/evidence.md sections 2 to 4) | change: removes the cause | sfv: none (a bound in seconds in a test of child processes: no pipeline state was lost, invented or superseded)

## For factory

The filing `2026-12-09_filing_from_factory_two_recorder_tests_of_sel175_fail_a_bound_in_seconds_when_the_machine_is_slow`
is answered. Both assertions DIAG-021 made on purpose are reproduced from the test file at `84c7fc21`
(`docs/evidence/sel166_landing/red.txt`). Neither occurs against the changed tests, which read an injected clock
and a crash the test raises. SEL-166's work lands with this task's merge, and SEL-166 is superseded, not redriven.
Nothing for factory to apply.

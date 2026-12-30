# RESULT: SEL-381, the check for unused imports has its own file and is taken early in the gate of a change to a module

1. **It would now run on both of SEL-363's gates,** within the 1,000 test-seconds, and on all eight gates of the seven changes after it. Before, all ten left it out.
2. **That is likely, not certain.** My first replay refuted the prediction on SEL-363's second gate, the one it merged on. I had charged the check 52 s, its cost on a machine at load 70. At its usual cost, about 17 s, it fits. There were 22.8 s left.
3. **It can still be left out** when a change's own test files nearly fill the budget. The gate then names a declared check left out in `owed`, so main's whole run is due sooner.
4. **The check finds the fault:** on SEL-363's commit it fails on the one unused import.

**Task:** `cc_tasks/2026-12-30_SEL-381_the_check_for_unused_imports_runs_at_every_merge_that_changes_seldon_s.md`, with ADDENDUM 01 (seven later gates, not thirteen).
**Branch:** `worktree-fuzzy-roaming-turtle`.
Recall used: seldon:AD-034-R56, seldon:2026-12-15_SEL-260_filing_17c131ea_is_answered_a_budgeted_gate_runs_the_checks_of_records_its_change_must_update_RESULT, seldon:2026-12-22_SEL-274_a_gate_counts_only_what_ran_and_a_record_accepts_only_what_was_read_RESULT, seldon:2026-12-28_SEL-363_a_finish_names_the_tests_a_branch_removed_or_newly_skips_when_neither_RESULT

## Part A

- **The moved test.** `test_sel081_no_pyflakes_message_in_the_package` left `tests/test_sel081_store_lock_and_reconcile.py`. It is now `test_no_pyflakes_message_in_the_package` in `tests/test_no_unused_import_or_undefined_name_in_the_package.py`, asserting the same.
- **The changed test.** `test_seldons_own_configuration_declares_the_two_record_checks` is now `test_seldons_own_configuration_declares_the_two_record_checks_and_the_check_over_all_source`. It pins three entries. A new test beside it shows a changed module keeps the check under seldon's own configuration.
- **The declaration** is in `seldon.yaml` under `must_run`, for `seldon/**/*.py`.
- **The ruling** is AD-034 ADDENDUM 70, Amendment 70.1 of R56. It says why two other places are worse: a slice that runs pyflakes would take every module away from the reach table, and "runs whatever it costs" would pass the budget.
- **Until main's next recording** the new file is a candidate of every plan, as any test file with no row is. A changed module then puts it with the declared checks.

## Two corrections to the task

- **Gate `ccf24913` is SEL-361's,** not SEL-363's. SEL-363's two gates are store lines 31984 and 31988. Both show the same fault, so the task's reasoning stands.
- **"It takes 4.4 seconds" is not what the budget charges.** The table's seconds include the recorder, about 17 s for this file.

## Evidence

| Check | Result |
|---|---|
| New tests before the declaration (`red.txt`) | 4 failed, 21 passed |
| The task's first check | 26 passed |
| Seven test files: the moved check, the file it left, the budget, the planner and the recorder | 192 passed |
| Replay: SEL-363's two gates, first run | kept on one, left out on the other |
| Replay: the same at the usual cost (row at 17.6 s, or timed by a gate at 14.8 s) | kept on both, at most 998.7 s |
| Replay: eight later gates | kept on all eight at every charge; on none if not declared |

I chose the second run's two charges after reading the first. The reasons are in `replay.md`, section 1.

The whole suite was not run.

**The number to watch:** `gate_budget_escape` events that name the new file. Before, 14 from one fault; expected 0. If one comes, read the file's seconds in the reach table first.

## Where to look

- `docs/evidence/unused_import_check/replay.md`: every charge, and which files lose their place (one to five per gate).
- `docs/design/AD-034_ADDENDUM_70_the_check_over_all_source_runs_first.md`: the ruling.

## Outside Touches

- `tests/test_sel274_a_gate_counts_only_what_ran.py`: its recorder test names the file that holds the check.
- `README.md`: it named the old file.
- `seldon/core/gate_budget.py`: comments only, on what a `must_run` entry is for.

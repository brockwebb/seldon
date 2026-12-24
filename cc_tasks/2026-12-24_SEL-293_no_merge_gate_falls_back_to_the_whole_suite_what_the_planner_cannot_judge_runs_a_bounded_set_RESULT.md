# RESULT: SEL-293, no merge gate falls back to the whole suite

**A merge gate now runs a bounded set of tests, even when the planner cannot judge the change.** The gate's record names
what it could not judge in a field called `owed`, and main runs the whole suite soon after. The whole suite runs before
a merge only when the task's header says `**Gate:** full`, or when a project's gate command gives nothing to choose from.

I planned the 172 whole-suite merge gates of four repositories since 2026-12-12 again with the new code. **All 172 come
out bounded: 8.9 hours predicted, against 72.7 measured.** The price is on the same record: of 24 red gates, 14 would no
longer be stopped before the merge. Main's whole run would find them after it.

Recall used: seldon:2026-12-23_SEL-289_one_test_file_whose_recording_is_refused_no_longer_throws_away_the_oth_RESULT, seldon:AD-034-R32, seldon:AD-034-R38, seldon:AD-034-R56, seldon:2026-12-09_SEL-208_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_a_due_run_is_not_starved_by_sessions_in_flight_RESULT, seldon:LESSON-002, seldon:LESSON-003, seldon:LESSON-004

**Failure class:** kind:gate_full:coverage_map_stale | seen before: 5 (seldon:SEL-208, seldon:SEL-209, seldon:SEL-209R, seldon:SEL-209R2, seldon:SEL-289) | cause: AD-034-R32 made the merge gate whole whenever the planner could not judge a change (record: docs/evidence/bounded_gate/paths.md) | change: removes the cause | sfv: none (a rule whose reason ended when AD-034-R38 put the whole suite on main; a decided design, not a lost state)

**Addenda read:** ADDENDUM_01. Its two corrections are followed. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`. This branch's own merge runs the whole
suite once, under the old rule.

## Predicted beside actual

| Repository | Gates | Measured median, longest, total | Budget | Predicted median, longest, total | New planner median, longest, total | Red gates; a failing file still planned |
|---|---:|---|---:|---|---|---|
| seldon | 40 | 2,298 s, 4,975 s, 27.5 h | 1,000 | 114 s, 204 s, 1.4 h | the same | 9; 3 |
| factory | 66 | 1,085 s, 1,567 s, 19.6 h | 250 | 75 s, 125 s, 1.3 h | the same | 9; 5 |
| critical-thinking-ai | 58 | 1,209 s, 3,014 s, 23.9 h | 250 | 260 s, 1,080 s, 6.0 h | the same | 6; 2 |
| squiddy | 8 | not given, 3,799 s, 1.7 h | 250 | 81 s, 239 s, 0.2 h | the same | 0; 0 |

The match shows the code does what the prediction assumed. It is not proof that real gates will take these times, because
both use the same recorded costs. The first 40 merges are the test: `docs/evidence/bounded_gate/prediction.md` section 3
gives the limits that would refute it, and expects 1 to 2 escapes. The full account is in `replay.md` beside it.

## What changed

- **The ruling:** AD-034 ADDENDUM 51 amends R26, R31, R32, R37, R38, R39, R56, R57 and R58. A release trial stays whole.
  Its prior-art verify passed. The nine amendments are pending decision records, numbered at merge.
- **A stale table is still used** to choose tests and give their costs. With no usable table, costs come from the newest
  whole run's per-test record, and the order is Elbaum's.
- **The order inside the budget:** changed test files, then recent failures, both whatever they cost. Then `must_run`,
  files outside the table, files not run within two days, the rest of the selection, and the rest of the suite.
- **Main's whole run** comes due when a change lands with `owed`: on the first pass with nothing else to launch, and
  within a day at the latest. One run covers every change that landed before it started.
- **The hold on launches for a stale table is gone.** I found no reason for it that survives.
- **Defaults** for every key are in `seldon/core/gate_defaults.yaml`, each with its basis. `full_overdue_s` has no
  measured basis, and the file says so. Seldon's own budget of 1,000 is unchanged.
- **`seldon dispatch adopt` and `seldon project new`** write a `gate` block whenever a test command can be derived. Both
  go through `seldon/core/adopt.py`, so `project.py` needed no change.
- **The Stop gate:** if it could not make a plan, the merge round makes a bounded one, and the session's own checks do not
  stand in for it.

How the repositories load today: aacps-ai-policy gets a derived test command and is bounded. icsp_notebook and
ai-readiness-kg still run their whole gate command, and `seldon verify` now warns of it.

## For factory

FAC-604 reads `gate_run` events in each repository's store.

- **Whole-suite gates before a merge that no header asked for (should be 0):** `payload.tier == "full"`, and
  `payload.call_site` is `merge_gate` or `regate`, and `payload.reason` starts with neither `requested` nor `unbounded`.
- **Unbounded gates:** the same `tier` and `call_site`, with `payload.unbounded` present. Its value is the reason.
- **Bounded gates that could not judge the change:** `payload.owed`, a list of causes. It is absent when there are none.
  The part before the first colon is the kind: `coverage_map_stale`, `coverage_map_missing`, `coverage_map_unreadable`,
  `no_slices`, `unmatched`, `full_path`, `conftest`, `conftest_imports_deleted`, `coverage_forced`,
  `gate_config_changed`, `slice_tests_missing`, `main_red`, `plan_failed`, `budget`.
- **Escapes:** `gate_budget_escape` events. Count distinct pairs of `payload.scheduled_run` and `payload.test`, because one
  escaped file writes a record for each change that may have caused it. `payload.attributed` is true when only one could.
- **An owed run on main:** `call_site == "scheduled"`, with a reason that holds `owed:`.
- **Ended:** `dispatch_refused` with reason `scheduled_run_held` is no longer written.
- Records from before this release have neither `owed` nor `unbounded`.

## For critical-thinking-ai

Your CTAI-154 block works as it is; nothing has to change.

- **Keep** `slices`, `coverage_map`, `must_run`, and `failure_window_s: 0`. The default window is a day, and your one red
  gate of 16 files is what makes the longest gates in the table above.
- **May drop, because they equal the defaults:** `full_every_s`, `full_overdue_s`, `test_command`. The five main `budget`
  keys go together: a declared budget must state them all.
- **Correct the comments** that say a table over two days old, or a change to `conftest.py` or the gate's settings, runs
  the whole suite. They no longer do.
- **`must_run` now stops at the budget.** The seven of your eight files that have a time in the table add up to 245 of
  your 250 test-seconds. If a change selects all of them, the eighth and everything after it is likely to be left out
  and owed to main. Raise `seconds` or trim the list if that matters.
- This also answers the cause in your filing `3a88eccc` (files that always run cost more than the budget). Only changed
  test files and recent failures can now pass it. I did not close that filing.

## Tests that pinned the old rule

Each now pins the bounded plan and its cause. "Bounded" is the ruling's *"A merge gate runs a bounded set, always."*
"Named" is *"its record names what it could not judge, and main owes a whole run."* "Header" is *"The whole suite runs
before a merge only when the task's own header asks for it."* Names below are the new ones.

| File | Tests | Sentence |
|---|---|---|
| test_sel041_gate_plan | `what_selection_cannot_vouch_for_is_bounded_and_owed_with_the_reason` (3 cases), `a_change_to_the_gates_own_configuration_is_bounded_and_owed`, `a_slice_whose_tests_match_nothing_is_bounded_and_owed`, `a_project_without_slices_plans_a_bounded_set` | Bounded, Named |
| test_sel041_gate_plan | `a_malformed_gate_block_is_refused_at_load` (first case), `the_warnings`: both now use a gate command nothing can be derived from | Bounded (Part C step 2) |
| test_sel041_gate_call_sites | `an_unmatched_path_with_no_test_file_to_choose_runs_the_gate_command_and_says_why`, `a_project_without_slices_runs_its_gate_command_and_records_it` | Named, as `unbounded` |
| test_sel171 | `a_path_in_the_forced_set_plans_a_bounded_set` (2 cases), `a_table_older_than_the_code_it_describes_still_selects`, `a_table_recorded_with_other_copies_still_selects`, `a_table_recorded_on_a_commit_outside_the_branchs_history_plans_a_bounded_set`, `without_a_coverage_map_an_unmatched_code_path_is_bounded_and_owed`, `a_missing_table_plans_a_bounded_set` | Bounded, Named |
| test_sel171 | `a_coverage_map_without_slices_is_planned` (it was refused at load) | Bounded |
| test_sel209 | `b_a_stale_table_…_owed`, `c_a_missing_table_…_owed`, `c_a_table_off_the_branchs_history_…_owed`, `a_plan_owed_by_conftest_does_not_gain_the_tables_reason` | Bounded, Named |
| test_sel209 | `a_plan_that_never_reads_the_untrusted_table_adds_no_not_held_files`: the budget is on every plan | Bounded |
| test_sel266_a_new_top_level_entry | the five `…_is_owed…` tests and `the_rule_names_each_new_entry_once`. Three more now look for the entry in `owed`, where it would be | Bounded, Named |
| test_sel266_a_gate_record_project | the three `a_full_plan_…` tests ask for the full tier (`full=True`) | Header |
| test_sel132 | the deferred plan's reason is now `requested: **Gate:** full` | Header |
| test_sel055 | `a_red_run_that_named_no_failed_file_bounds_a_selecting_plan_and_is_owed` | Bounded, Named |
| test_sel274 | `a_table_another_recorder_made_is_owed` | Bounded, Named |
| test_a_deleted_test_file | `a_conftest_that_imports_the_deleted_module_is_owed` | Bounded, Named |
| test_sel174 | `a_selected_file_no_gate_ran_within_we_comes_first_inside_the_budget`, `with_no_record_every_selected_file_is_unrun_and_stops_at_the_budget`, `no_budget_declared_is_the_default_budget`, `the_budget_has_a_default_and_a_declared_one_needs_every_key`, `a_budget_needs_no_reach_table` | Bounded |
| test_a_budgeted_gate | `a_selected_must_run_file_runs_…`: budget 60, not 10, because `must_run` now stops at the budget | Bounded |
| test_sel208 | `b_past_max_age_s_launches_go_on` replaces the two tests of the hold; `b_a_table_the_planner_cannot_read_is_due_as_a_stale_one`. Assertions on the hold are removed from four others | Named (Part B step 6) |
| test_sel273 | one stand-in and one assertion on the hold removed | Named (Part B step 6) |
| test_dispatch_serial_transcript | the fixture is recorded again: `no_slices` became `unbounded: …`, and nothing else differs | Named |

## Evidence

- **Red first:** 44 of the 46 tests written then failed on the base code (`red.txt`); each of the listed causes gave a
  whole gate there.
- **Acceptance checks:** both `pytest` checks pass, in one run with 21 other files (488 passed, 1 skipped). The four
  `test -f` checks pass.
- **Related tests:** 60 files that name the gate planner or adoption, and 129 that read gate records or files I changed.
  One of those failed, `test_sel098_kept_hold` (a merge that waits on a held path), when a lease timed out at a machine
  load of 60 to 100. It passed alone.
- **`seldon verify` exits 2,** for 3 changed file hashes and 1,133 governed documents never cataloged. None of it is from
  this task.

## Not verified

- **No real merge has run under this rule yet.** The derived command was tried on critical-thinking-ai as far as collecting
  10 tests, not running them.
- **The whole suite was not run in this session.** The merge gate runs it.
- **The first whole run on main in a repository that never had one** (aacps-ai-policy) starts in a fresh checkout. If its
  suite needs files git does not hold, that run will be red.
- ADDENDUM_01's list of seven table repairs matches the titles of their RESULTs. I did not read each one through.

## Outside the task's Touches

- `seldon/commands/dispatch.py` (the hold lived there), `seldon/commands/gate.py` (passes the primary checkout, for costs)
  and `pyproject.toml` (ships the defaults file with the package).
- Comments only: `seldon.yaml`, `seldon/core/gate_reach.py`, `seldon/core/gate_record_rule.py`. The recorder's version is
  unchanged, so no table goes stale for this.
- `state/prior_art_queries.jsonl` (written by the prior-art verify), and six test files from the table above:
  test_sel055, test_sel174, test_sel273, test_sel274, test_a_budgeted_gate, test_a_deleted_test_file.

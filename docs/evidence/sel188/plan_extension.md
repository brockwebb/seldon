# Plan extension: the rule seams for every stage, in order of measured seconds (SEL-188R Part B step 2)

**For:** `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`. This task does not edit
that file; the coordinator appends this text. **Date:** 2026-12-08. **By:** SEL-188R (task `76140824`).
**From:** `classification_all.md` (1,579 scaffold tests, each classed), `by_stage.md`, `data/size.json`
(`tools/size.py`) and a copy of the reach table (`data/reach_table_copy_38a53fb0.json.gz`, recorded at `38a53fb0`).
**Seconds:** from SEL-186's merge-gate JUnit. That was a whole-suite run, after seam 1 landed: 5,592 tests,
10,194 test-seconds, 1,773 s wall, an effective parallelism of 5.75. "In SEL-186's terms" means test-seconds in that
JUnit. Wall time is about test-seconds ÷ 5.75.

## What this changes in the plan

1. **The rule seams cover 17 stage groups, not 8.** Items 4 to 7 and 9 to 12 are re-measured below as R4, R5, R7, R6
   (finish classification and launch planning swap places), R2, R3, R8 and R10. Nine are new: controls and limits,
   registration and filing, check-in (stations), completion and returns, desktop commit, event store, hooks, release
   and promotion, and a residue (`other`, 67 tests in ~30 small concerns).
2. **The rule seams save little unless the two-claim tests give up their pass.** Of the 1,579 scaffold tests, 1,084
   move. Only 1,286 s of 7,181 s move with them, and 800 of those tests already run in under 0.5 s (26 s between them).
   The other 495 tests stay, holding 5,894 s. 340 of the staying tests are *two-claim* tests: a rule claim plus a
   wiring claim. They hold 3,669 s.
   AD-041-R5 keeps wiring in "one or two whole-pass tests per stage". So each two-claim test's wiring half is either
   the stage's one wiring test or a repeat of one. The seconds are in those repeats. Every item below therefore gives
   its saving as a range:
   - the low end: only the tests that move;
   - the high end: every two-claim test of the stage gives up its pass.
   Where a seam lands in that range depends on a per-test reading no one has made yet. The seam makes it (step 3
   below).
3. **Item 4's prediction does not hold as written.** Item 4 predicted 99 to 180 test-seconds for launch planning
   (SEL-183 `prediction.md`). The four tests it moves are all two-claim: each asserts the planner's decision *and* the
   ordering of a real run. So moving their rule claims saves about 4 s. The 99 to 180 s comes only if three of the
   four are retired as whole-pass tests, which item 4 allows ("the stage keeps one or two of them whole-pass").
   Its hypothesis should be re-read on that basis before it is filed.
4. **Every seam task adds one step** to the plan's list "Every seam task does the following":
   - **Decide each two-claim test.** For each two-claim test of the stage, read whether its wiring claim is made by
     another whole-pass test of the stage.
   - **If it is,** the test becomes a rule test (its rule half) and the wiring half is retired. Name the test that
     carries the claim in the retired test's place.
   - **If it is not,** the test stays whole-pass, and its docstring names the wiring claim (AD-041-R5's docstring
     rule).
   - **Record** the count retired and kept in the RESULT.
   This is a reading of tests, not a change of behaviour: AD-041-R8 is untouched.

## The order, with the port seams

Seam 1 landed (SEL-184). Seam 2 (SEL-187) is filed and not landed. Its prediction is used here: 1,700 to 1,900
test-seconds, or 1.09 to 1.22 s a scaffold test. Ports 3 and 8 come before the rule seams they make cheaper, as the plan
already orders. The rule seams follow, ordered by the high end of their range: the measured seconds of the stage's
tests whose rule claims move, after seam 2.

| order | seam | tests rewritten | functions to extract | saving, test-seconds (low–high) | size |
|---|---|---:|---:|---:|---|
| 2 | one scaffold project per test (port; SEL-187, in flight) | – | – | 1,700–1,900 (its prediction) | S |
| 3 | the tree read once per pass state (port; measure first) | – | – | ≥ 7 % of the five files, if step 1 finds repeats | M |
| 8 | seldon's register read through the workspace port (port) | – | – | 2 s a read; count first | S |
| R1 | controls and limits | 267 | 10 | 212–786 | L |
| R2 | eligibility (plan item 9) | 71 | 6 | 86–462 | M |
| R3 | sweep and reconcile (plan item 10) | 106 | 24 | 112–461 | L |
| R4 | finish classification (plan item 7) | 54 | 12 | 16–415 | M |
| R5 | merge decision (plan item 5) | 185 | 16 | 64–356 | L |
| R6 | launch planning (plan item 4) | 55 | 5 | 4–350 | M |
| R7 | gate plan and record (plan item 6) | 178 | 10 | 48–273 | L |
| R8 | standing conditions and streaks (plan item 11) | 46 | 16 | 78–248 | L |
| R9 | registration and filing | 98 | 19 | 21–164 | L |
| R10 | launch (plan item 12) | 23 | 1 | 22–161 | S |
| R11 | check-in (stations) | 38 | 11 | 61–132 | M |
| R12 | completion and returns | 108 | 10 | 52–124 | M |
| R13 | the residue (`other`) | 49 | 18 | 21–118 | L |
| R14 | desktop commit | 34 | 5 | 60–98 | S |
| R15 | event store | 35 | 8 | 18–57 | M |
| R16 | hooks | 39 | 6 | 29–44 | M |
| R17 | release and promotion | 37 | 13 | 16–40 | M |
| | **the 17 rule seams together** | | | **919–4,288** | |

"Tests rewritten" counts the tests that move plus the two-claim tests the seam must decide. "Functions to extract"
counts the distinct functions cited by R2 rows, where the decision sits inline with an effect.

**Size** (`tools/gen_plan.py`): S extracts at most 5 functions and rewrites at most 40 tests; M at most 15 and 120;
L above that. An L seam is a candidate for two tasks: its part a, then its part b.

**R1 only.** No stage is R1 only: every stage has some R2 tests. Each item's **part a** is R1 only. Its tests move to
rule tests that call an existing pure function, and no production code changes, so part a can be filed and merged on
its own. **Part b** extracts the R2 decisions and moves their tests.

**Seeds.** Five SEL-169 seeds fail files in every stage: S04 (`read_stuck_state`), S13 to S15 (the three commit hooks;
run each alone, since they mask each other) and S21 (`install_commit_gate`). Every seam re-runs them. Each item lists
its other seeds: those whose failing files, in `docs/evidence/sel163/data/seeds_judged.json`, include a file the seam
changes.

**Refuted if** (every item). The low end is the bar. It is refuted if the stage's files fall by less than the low end
between two gate JUnits of the same kind, one before and one after. It is also refuted if any hand-made break of a
moved claim is caught only by a whole-pass test. The second condition is not hypothetical: the SEL-183 trial found
one (`test_status_renders_a_non_candidate_without_a_criteria_vector` passed with `evaluate` broken;
`side_findings.md` F-03).

## The items

### R1. Controls and limits (rule seam). Size: L. New: not in the plan.

- **Measured** (SEL-186's gate JUnit): 282 scaffold tests, 1371 s. 238 move (264 s); 29 are two-claim tests that keep a pass (584 s); 6 are wiring (305 s) and 9 adapter tests (218 s).
- **Part a, R1 only (tests move, no production code changes):** 219 tests (90 s) call these pure functions directly: `commands/dispatch.py:_read_egress_of`, `commands/dispatch.py:_session_settings`, `commands/dispatch.py:egress_outside`, `commands/dispatch.py:guard_paths`, `core/controls.py:_expand`, `core/controls.py:_home_write`, `core/controls.py:_line_home_change`, `core/controls.py:_record_network_refused`, `core/controls.py:_resolve_literal`, `core/controls.py:_stack_move` and 39 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 19 tests (174 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch.py:_controls_gate`, `commands/dispatch.py:_pass`, `commands/dispatch.py:_read_egress`, `commands/dispatch.py:_record_limits`, `commands/dispatch.py:dispatch_once`, `commands/dispatch_stations.py:inspect_in_flight`, `commands/dispatch_stations.py:tool_gate_command`, `core/controls.py:spend_look_control`, `core/qc.py:repository_name`, `core/stations.py:inspect`. Lines cited: 18 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel120_home_writers.py` 29, `test_sel070_part_b.py` 21, `test_sel062_part_a.py` 20, `test_sel128_evidence_env_and_task.py` 18, `test_sel054_identity_and_controls.py` 16, `test_sel073_part_a.py` 16, `test_sel080_part_a.py` 14, `test_sel065_seven_filings.py` 13, and 19 more files.
- **Whole-pass tests that stay:** wiring `test_sel054_identity_and_controls.py` 3, `test_sel158_a_passed_estimate_is_a_look_not_a_stop.py` 2, `test_sel062_part_a.py` 1; adapter `test_sel094_lock_times.py` 4, `test_sel184_the_probes_stand_in_gives_the_real_probes_result.py` 3, `test_sel054_identity_and_controls.py` 1, `test_sel070_part_b.py` 1; two-claim (each kept or retired by this seam under AD-041-R5) `test_sel080_part_a.py` 5, `test_sel115_network_gate.py` 5, `test_sel120_home_writers.py` 5, `test_sel101_part_a.py` 4, `test_sel087_part_a.py` 3, `test_sel062_part_a.py` 2, and 5 more files.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S01, S05, S11, S16, S17, S18, S22 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **212 to 786 test-seconds** in SEL-186's terms: 212–217 from the tests that move (after seam 2), up to 780–786 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 5425 s today, predicted 4368 s (two-claim tests keep their pass) to 1870 s (they do not).
- **Refuted if** the stage's files fall by less than 212 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R2. Eligibility (rule seam). Size: M. Plan item 9, re-measured.

- **Measured** (SEL-186's gate JUnit): 83 scaffold tests, 647 s. 51 move (105 s); 20 are two-claim tests that keep a pass (398 s); 7 are wiring (126 s) and 5 adapter tests (19 s).
- **Part a, R1 only (tests move, no production code changes):** 43 tests (74 s) call these pure functions directly: `commands/dispatch.py:_dirty_paths`, `commands/dispatch.py:_refusal_lines`, `commands/dispatch.py:disk_state`, `commands/dispatch_stations.py:premise_holds`, `core/dispatch.py:c2_criterion`, `core/dispatch.py:evaluate`, `core/dispatch.py:first_refusal_reason`, `core/dispatch.py:network_declared_none`, `core/dispatch.py:parse_concurrency`, `core/dispatch.py:parse_dispatch` and 19 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 8 tests (30 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch.py:_launch_holds`, `commands/dispatch.py:_open_premise_issue`, `commands/dispatch_worktree.py:_merge`, `core/dispatch.py:disk_state`, `core/dispatch.py:free_bytes`, `core/dispatch.py:union_state`. Lines cited: 11 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel023_filing_kind_hand_dispatch_file_and_push.py` 16, `test_dispatch_disk.py` 6, `test_sel043_environment_window.py` 6, `test_sel054_launch_path.py` 4, `test_sel065_seven_filings.py` 4, `test_dispatch_launch.py` 3, `test_sel070_part_a.py` 3, `test_attr001_union_attribute.py` 2, and 6 more files.
- **Whole-pass tests that stay:** wiring `test_dispatch_parallel.py` 5, `test_dispatch_disk.py` 2; adapter `test_dispatch_parallel.py` 2, `test_dispatch_disk.py` 1, `test_sel043_environment_window.py` 1, `test_sel070_part_a.py` 1; two-claim (each kept or retired by this seam under AD-041-R5) `test_dispatch_parallel.py` 6, `test_sel023_filing_kind_hand_dispatch_file_and_push.py` 3, `test_sel070_part_a.py` 2, `test_cadence_pass.py` 1, `test_disp001_launch.py` 1, `test_dispatch_disk.py` 1, and 6 more files.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S08, S11, S17, S18, S22 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **86 to 462 test-seconds** in SEL-186's terms: 86–87 from the tests that move (after seam 2), up to 458–462 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 4463 s today, predicted 3684 s (two-claim tests keep their pass) to 1594 s (they do not).
- **Refuted if** the stage's files fall by less than 86 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R3. Sweep and reconcile (rule seam). Size: L. Plan item 10, re-measured.

- **Measured** (SEL-186's gate JUnit): 121 scaffold tests, 851 s. 58 move (150 s); 48 are two-claim tests that keep a pass (396 s); 15 are wiring (305 s) and 0 adapter tests (0 s).
- **Part a, R1 only (tests move, no production code changes):** 25 tests (25 s) call these pure functions directly: `commands/dispatch.py:_refusal_lines`, `commands/dispatch_worktree.py:_why_it_stays`, `commands/dispatch_worktree.py:own_code_moved`, `core/filing.py:git_index_waiting`, `core/filing.py:settings`, `core/interruption.py:probe`, `core/kept_events.py:plan_compensations`, `core/optimistic.py:kept_candidates`, `core/reconcile.py:_event_store_message`, `core/reconcile.py:_filing_groups` and 10 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 33 tests (125 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch.py:_declare_union`, `commands/dispatch.py:_reconcile`, `commands/dispatch.py:_unreconciled`, `commands/dispatch.py:dirty_entries`, `commands/dispatch_worktree.py:_commit_shared`, `commands/dispatch_worktree.py:_file_return_at_merge`, `commands/dispatch_worktree.py:_group_alive`, `commands/dispatch_worktree.py:_live_trees`, `commands/dispatch_worktree.py:_reap_stale`, `commands/dispatch_worktree.py:_withdraw_in_store` and 14 more (`by_stage.md`). Lines cited: 39 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel073_part_b.py` 13, `test_sel112_sweep_keeps_the_branch.py` 12, `test_sel069_r50_desktop_write_reconciled.py` 11, `test_dispatch_launch.py` 5, `test_friction001_reconcile.py` 2, `test_friction001_redrive.py` 2, `test_sel025_dispatcher_cannot_dirty_its_own_tree.py` 2, `test_sel114_promotion.py` 2, and 8 more files.
- **Whole-pass tests that stay:** wiring `test_dispatch_launch.py` 3, `test_dispatch_own_record.py` 3, `test_sel081_store_lock_and_reconcile.py` 2, `test_attr001_union_attribute.py` 1, `test_desk004r_tool_commits_what_it_writes.py` 1, `test_disp002_allow.py` 1, and 4 more files; adapter none; two-claim (each kept or retired by this seam under AD-041-R5) `test_sel112_sweep_keeps_the_branch.py` 7, `test_dispatch_own_record.py` 5, `test_friction001_reconcile.py` 5, `test_sel034_kept_worktree_events.py` 4, `test_sel069_r50_desktop_write_reconciled.py` 4, `test_sel153_the_dispatchers_record_commits_wait_for_a_held_index.py` 4, and 12 more files.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S02 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **112 to 461 test-seconds** in SEL-186's terms: 112–115 from the tests that move (after seam 2), up to 453–461 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 2760 s today, predicted 2206 s (two-claim tests keep their pass) to 961 s (they do not).
- **Refuted if** the stage's files fall by less than 112 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R4. Finish classification (rule seam). Size: M. Plan item 7, re-measured.

- **Measured** (SEL-186's gate JUnit): 54 scaffold tests, 446 s. 30 move (21 s); 24 are two-claim tests that keep a pass (425 s); 0 are wiring (0 s) and 0 adapter tests (0 s).
- **Part a, R1 only (tests move, no production code changes):** 18 tests (0 s) call these pure functions directly: `commands/dispatch_worktree.py:is_green`, `core/interruption.py:classify`, `core/interruption.py:host_sleeps`, `core/interruption.py:launch_prior_tokens`, `core/interruption.py:read_tail`, `core/stations.py:finish_landed`, `core/stations.py:finish_spend`, `core/stations.py:parts_in_merge`, `core/stations.py:spend_measure`, `core/stations.py:task_class` and 2 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 12 tests (21 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch.py:_classifier_reading`, `commands/dispatch_worktree.py:_file_return_at_merge`, `commands/dispatch_worktree.py:_finish_launch_failed`, `commands/dispatch_worktree.py:_finish_merged_unreturned`, `commands/dispatch_worktree.py:dispatch`, `commands/dispatch_worktree.py:file_return_at_merge`, `commands/dispatch_worktree.py:finish`, `commands/dispatch_worktree.py:finish_session`, `commands/dispatch_worktree.py:launch_andon_stops`, `commands/dispatch_worktree.py:lost_landing` and 2 more (`by_stage.md`). Lines cited: 16 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel040_interrupted_session_resumed.py` 12, `test_sel070_part_b.py` 5, `test_sel072_part_b.py` 3, `test_sel135_landed_sweep_and_finish_path.py` 3, `test_dispatch_launch.py` 2, `test_sel158_a_passed_estimate_is_a_look_not_a_stop.py` 2, `test_disp002_breaker.py` 1, `test_sel065_seven_filings.py` 1, and 1 more files.
- **Whole-pass tests that stay:** wiring none; adapter none; two-claim (each kept or retired by this seam under AD-041-R5) `test_sel040_interrupted_session_resumed.py` 3, `test_sel111_completion_reads_the_merged_launch.py` 3, `test_sel114_supervisor_lost.py` 3, `test_disp002_breaker.py` 2, `test_friction002_auto_mode.py` 2, `test_friction002_stop_hook_gate.py` 2, and 9 more files.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S01, S11, S17 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **16 to 415 test-seconds** in SEL-186's terms: 16–16 from the tests that move (after seam 2), up to 412–415 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 1270 s today, predicted 926 s (two-claim tests keep their pass) to 500 s (they do not).
- **Refuted if** the stage's files fall by less than 16 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R5. Merge decision (rule seam). Size: L. Plan item 5, re-measured.

- **Measured** (SEL-186's gate JUnit): 205 scaffold tests, 813 s. 155 move (88 s); 30 are two-claim tests that keep a pass (320 s); 17 are wiring (400 s) and 3 adapter tests (5 s).
- **Part a, R1 only (tests move, no production code changes):** 136 tests (64 s) call these pure functions directly: `commands/dispatch.py:OwnCodeMerged`, `commands/dispatch.py:_record_pending`, `commands/dispatch_worktree.py:_gate_reading`, `commands/dispatch_worktree.py:_r26_evidence`, `commands/dispatch_worktree.py:_shell_string`, `commands/dispatch_worktree.py:deferred_full_tier`, `commands/dispatch_worktree.py:evidential_check`, `commands/dispatch_worktree.py:executed_command`, `commands/dispatch_worktree.py:gate_evidence`, `commands/dispatch_worktree.py:load_evidence_commands` and 34 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 19 tests (24 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch.py:_gate_reading`, `commands/dispatch.py:evidential_check`, `commands/dispatch_worktree.py:_merge`, `commands/dispatch_worktree.py:parts_reading`, `commands/dispatch_worktree.py:regate`, `commands/dispatch_worktree.py:remerge_breaker_green`, `core/completion_gate.py:blocked_completion`, `core/decisions.py:number`, `core/decisions.py:number_register`, `core/edge_writes.py:measured_writes` and 6 more (`by_stage.md`). Lines cited: 19 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel076_part_a.py` 45, `test_sel066_part_a_filing_governed_commits_and_protected_paths.py` 29, `test_sel070_part_a.py` 18, `test_sel062_part_c.py` 13, `test_sel098_kept_hold.py` 10, `test_sel128_evidence_env_and_task.py` 8, `test_sel132_deferred_full_tier_is_not_merge_evidence.py` 8, `test_sel017_links_hook_parts.py` 6, and 13 more files.
- **Whole-pass tests that stay:** wiring `test_sel145_own_code_merged_routes.py` 4, `test_sel038_journals_and_held_releases.py` 2, `test_sel042_stopped_session_never_merges.py` 2, `test_sel098_kept_hold.py` 2, `test_disp003_regate.py` 1, `test_loop001_register_seq.py` 1, and 5 more files; adapter `test_attr001_union_attribute.py` 1, `test_sel017_links_hook_parts.py` 1, `test_sel098_kept_hold.py` 1; two-claim (each kept or retired by this seam under AD-041-R5) `test_sel076_part_a.py` 6, `test_sel055_scheduled_gate.py` 3, `test_sel066_part_a_filing_governed_commits_and_protected_paths.py` 3, `test_sel132_deferred_full_tier_is_not_merge_evidence.py` 3, `test_sel042_stopped_session_never_merges.py` 2, `test_sel128_evidence_env_and_task.py` 2, and 11 more files.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S01, S02, S03, S08 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **64 to 356 test-seconds** in SEL-186's terms: 64–65 from the tests that move (after seam 2), up to 352–356 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 967 s today, predicted 790 s (two-claim tests keep their pass) to 226 s (they do not).
- **Refuted if** the stage's files fall by less than 64 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R6. Launch planning (rule seam). Size: M. Plan item 4, re-measured.

- **Measured** (SEL-186's gate JUnit): 56 scaffold tests, 407 s. 42 move (15 s); 13 are two-claim tests that keep a pass (360 s); 1 are wiring (33 s) and 0 adapter tests (0 s).
- **Part a, R1 only (tests move, no production code changes):** 39 tests (11 s) call these pure functions directly: `commands/dispatch.py:_held_line`, `commands/dispatch.py:parallel_hold`, `commands/dispatch_stations.py:premise_review`, `core/dispatch.py:c2_criterion`, `core/dispatch.py:fifo`, `core/dispatch.py:plan_launches`, `core/dispatch.py:repo_push_targets`, `core/dispatch.py:spend_tokens`, `core/lane.py:load_premises`, `core/optimistic.py:load_settings` and 2 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 3 tests (4 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch.py:parallel_findings`, `commands/dispatch.py:review_launches`, `commands/dispatch_worktree.py:_record_outcome`, `commands/dispatch_worktree.py:disk_recheck`, `commands/dispatch_worktree.py:pass_parallel`. Lines cited: 4 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel097_writes_edge_dispatch.py` 11, `test_sel054_launch_path.py` 8, `test_disp004r_cross_repo_push.py` 7, `test_sel098_optimistic_launch.py` 6, `test_sel070_part_a.py` 3, `test_sel065_seven_filings.py` 2, `test_sel113_held_to_one_lane.py` 2, `test_dispatch_premises.py` 1, and 2 more files.
- **Whole-pass tests that stay:** wiring `test_sel054_launch_path.py` 1; adapter none; two-claim (each kept or retired by this seam under AD-041-R5) `test_sel097_writes_edge_dispatch.py` 5, `test_premise_wait_releases_parallel_slot.py` 3, `test_sel098_optimistic_launch.py` 2, `test_dispatch_disk.py` 1, `test_dispatch_premises.py` 1, `test_sel040_addendum_files_and_launch_premises.py` 1.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S08, S11, S17 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **4 to 350 test-seconds** in SEL-186's terms: 4–4 from the tests that move (after seam 2), up to 348–350 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 5153 s today, predicted 4239 s (two-claim tests keep their pass) to 1806 s (they do not).
- **Refuted if** the stage's files fall by less than 4 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R7. Gate plan and record (rule seam). Size: L. Plan item 6, re-measured.

- **Measured** (SEL-186's gate JUnit): 187 scaffold tests, 414 s. 146 move (76 s); 32 are two-claim tests that keep a pass (260 s); 4 are wiring (67 s) and 5 adapter tests (11 s).
- **Part a, R1 only (tests move, no production code changes):** 126 tests (22 s) call these pure functions directly: `commands/dispatch_worktree.py:evidential_check`, `core/check_limits.py:limit_for`, `core/gate_plan.py:lane_uncovered`, `core/gate_plan.py:main_red`, `core/gate_plan.py:record_payload`, `core/gate_plan.py:scheduled_due`, `core/gate_record.py:limit_for`, `core/gate_record.py:load_dispatch_config`, `core/gate_record.py:parse`, `core/gate_record.py:pass_limit` and 4 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 20 tests (54 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch_gate.py:_refused_streak`, `commands/dispatch_gate.py:maybe_run`, `commands/dispatch_stations.py:_session_merges`, `commands/dispatch_worktree.py:_ensure_record`, `commands/dispatch_worktree.py:plan`, `core/gate_plan.py:plan`, `core/gate_record.py:coverage`, `core/gate_record.py:run`, `core/gate_record.py:run_check`, `core/stations.py:_session_merges`. Lines cited: 23 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel076_part_a.py` 83, `test_sel128_evidence_env_and_task.py` 20, `test_sel024_gate_record.py` 19, `test_sel055_scheduled_gate.py` 11, `test_friction002_stop_hook_gate.py` 3, `test_gate_record_computed_limit.py` 3, `test_merge_commit_refused_at_finish.py` 2, `test_sel158_a_passed_estimate_is_a_look_not_a_stop.py` 2, and 3 more files.
- **Whole-pass tests that stay:** wiring `test_sel024_gate_record.py` 3, `test_sel055_scheduled_gate.py` 1; adapter `test_gate_record_computed_limit.py` 4, `test_sel055_scheduled_gate.py` 1; two-claim (each kept or retired by this seam under AD-041-R5) `test_sel076_part_a.py` 19, `test_sel041_gate_call_sites.py` 5, `test_gate_record_computed_limit.py` 4, `test_sel024_gate_record.py` 2, `test_merge_commit_refused_at_finish.py` 1, `test_sel055_scheduled_gate.py` 1.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S06, S11, S17 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **48 to 273 test-seconds** in SEL-186's terms: 48–50 from the tests that move (after seam 2), up to 267–273 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 371 s today, predicted 252 s (two-claim tests keep their pass) to 114 s (they do not).
- **Refuted if** the stage's files fall by less than 48 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R8. Standing conditions and streaks (rule seam). Size: L. Plan item 11, re-measured.

- **Measured** (SEL-186's gate JUnit): 50 scaffold tests, 311 s. 30 move (96 s); 16 are two-claim tests that keep a pass (187 s); 2 are wiring (23 s) and 2 adapter tests (6 s).
- **Part a, R1 only (tests move, no production code changes):** 15 tests (42 s) call these pure functions directly: `commands/dispatch.py:OwnCodeMerged`, `commands/dispatch.py:_record_outcome`, `core/dispatch.py:_api_key_present`, `core/dispatch.py:_lease_acquisition_already_refused`, `core/dispatch.py:_lease_holder_streak`, `core/dispatch.py:_standing_cleared`, `core/dispatch.py:_standing_streak`, `core/dispatch.py:advance_stuck`, `core/dispatch.py:api_key_present`, `core/dispatch.py:c7_reason` and 7 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 15 tests (53 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch.py:_api_key_present`, `commands/dispatch.py:_database_unavailable`, `commands/dispatch.py:_filing_guard`, `commands/dispatch.py:_held`, `commands/dispatch.py:_held_to_one_lane`, `commands/dispatch.py:_lease_acquisition_already_refused`, `commands/dispatch.py:_lease_holder_streak`, `commands/dispatch.py:_pass`, `commands/dispatch.py:_premise_outcome`, `commands/dispatch.py:_project_premise_gate` and 6 more (`by_stage.md`). Lines cited: 19 spans (`classification_all.md`).
- **Test files that move** (tests): `test_dispatch_launch.py` 6, `test_sel055_scheduled_gate.py` 4, `test_dispatch_stuck_and_journal.py` 3, `test_sel022_standing_pre_lease_refusals.py` 3, `test_sel113_held_to_one_lane.py` 3, `test_sel043_environment_window.py` 2, `test_cadence_pass.py` 1, `test_friction001_registration_premises.py` 1, and 7 more files.
- **Whole-pass tests that stay:** wiring `test_dispatch_own_record.py` 1, `test_sel043_environment_window.py` 1; adapter `test_dispatch_launch.py` 2; two-claim (each kept or retired by this seam under AD-041-R5) `test_dispatch_stuck_and_journal.py` 5, `test_sel022_standing_pre_lease_refusals.py` 3, `test_premise_wait_releases_parallel_slot.py` 2, `test_dispatch_disk.py` 1, `test_dispatch_launch.py` 1, `test_friction001_registration_premises.py` 1, and 3 more files.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S02, S05, S08, S11, S18, S22 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **78 to 248 test-seconds** in SEL-186's terms: 78–80 from the tests that move (after seam 2), up to 244–248 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 1069 s today, predicted 791 s (two-claim tests keep their pass) to 496 s (they do not).
- **Refuted if** the stage's files fall by less than 78 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R9. Other: registration and filing (rule seam). Size: L. New: not in the plan.

- **Measured** (SEL-186's gate JUnit): 105 scaffold tests, 271 s. 65 move (40 s); 33 are two-claim tests that keep a pass (169 s); 5 are wiring (61 s) and 2 adapter tests (1 s).
- **Part a, R1 only (tests move, no production code changes):** 53 tests (16 s) call these pure functions directly: `commands/cc.py:stem_room_warning`, `core/cadence.py:is_due`, `core/decisions.py:imports_fingerprint`, `core/dispatch.py:addendum_header_refusal`, `core/dispatch.py:parse_answers`, `core/dispatch.py:static_checks`, `core/filing.py:_commit_registered_file`, `core/filing.py:addendum_base_stem`, `core/filing.py:addendum_slug_room`, `core/filing.py:designs_fix_refusal` and 23 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 12 tests (24 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/cc.py:_commit_registration_lines`, `commands/cc.py:register_task_file`, `commands/dispatch.py:_cadence`, `commands/dispatch.py:_create_instance`, `commands/dispatch.py:_filing_guard`, `commands/dispatch.py:_reconcile`, `commands/dispatch.py:dispatch_status`, `commands/dispatch.py:existing_instance`, `commands/dispatch_worktree.py:project_imports`, `core/decisions.py:create` and 9 more (`by_stage.md`). Lines cited: 22 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel040_addendum_files_and_launch_premises.py` 13, `test_sel013r_answers_files_its_return.py` 8, `test_sel023_filing_kind_hand_dispatch_file_and_push.py` 8, `test_sel074_four_filings.py` 6, `test_sel038_journals_and_held_releases.py` 5, `test_sel052_filing_answers.py` 5, `test_sel042_verify_pending_and_name_limit.py` 3, `test_sel058_hazbrief_filings.py` 3, and 9 more files.
- **Whole-pass tests that stay:** wiring `test_sel040_addendum_files_and_launch_premises.py` 2, `test_cadence_pass.py` 1, `test_dispatch_launch.py` 1, `test_sel073_part_b.py` 1; adapter `test_sel042_verify_pending_and_name_limit.py` 1, `test_sel149_a_filing_leaves_no_registered_uncommitted_file.py` 1; two-claim (each kept or retired by this seam under AD-041-R5) `test_cadence_pass.py` 6, `test_sel013r_answers_files_its_return.py` 5, `test_sel038_journals_and_held_releases.py` 4, `test_sel149_a_filing_leaves_no_registered_uncommitted_file.py` 4, `test_sel023_filing_kind_hand_dispatch_file_and_push.py` 3, `test_sel052_filing_answers.py` 3, and 6 more files.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S01, S02, S05, S11, S17, S18, S22 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **21 to 164 test-seconds** in SEL-186's terms: 21–23 from the tests that move (after seam 2), up to 160–164 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 426 s today, predicted 370 s (two-claim tests keep their pass) to 179 s (they do not).
- **Refuted if** the stage's files fall by less than 21 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R10. Launch (rule seam). Size: S. Plan item 12, re-measured.

- **Measured** (SEL-186's gate JUnit): 32 scaffold tests, 340 s. 16 move (37 s); 7 are two-claim tests that keep a pass (144 s); 7 are wiring (159 s) and 2 adapter tests (0 s).
- **Part a, R1 only (tests move, no production code changes):** 15 tests (26 s) call these pure functions directly: `commands/dispatch.py:_launch_cmd`, `commands/dispatch.py:_session_settings`, `core/dispatch.py:_load_allow`, `core/dispatch.py:load_dispatch_config`, `core/interruption.py:resume_plan`, `core/stations.py:_holds`, `core/stations.py:_station_fields`, `core/stations.py:review_premises`, `core/stations.py:spend_ceiling`, `models.py:check_task_models` and 1 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 1 tests (12 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch.py:_read_egress`. Lines cited: 3 spans (`classification_all.md`).
- **Test files that move** (tests): `test_disp002_allow.py` 6, `test_friction002_auto_mode.py` 3, `test_sel116_zero_spend_ceiling.py` 2, `test_dispatch_launch.py` 1, `test_friction002_stop_hook_gate.py` 1, `test_friction002_worktree_only.py` 1, `test_sel040_interrupted_session_resumed.py` 1, `test_sel115_network_gate.py` 1.
- **Whole-pass tests that stay:** wiring `test_dispatch_launch.py` 2, `test_dispatch_model_receipt.py` 1, `test_dispatch_own_record.py` 1, `test_friction002_worktree_only.py` 1, `test_sel017_links_hook_parts.py` 1, `test_sel098_optimistic_launch.py` 1; adapter `test_friction002_worktree_only.py` 2; two-claim (each kept or retired by this seam under AD-041-R5) `test_dispatch_premises.py` 2, `test_sel135_landed_sweep_and_finish_path.py` 2, `test_disp001_launch.py` 1, `test_dispatch_model_receipt.py` 1, `test_sel040_interrupted_session_resumed.py` 1.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S17 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **22 to 161 test-seconds** in SEL-186's terms: 22–23 from the tests that move (after seam 2), up to 159–161 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 5311 s today, predicted 4362 s (two-claim tests keep their pass) to 1884 s (they do not).
- **Refuted if** the stage's files fall by less than 22 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R11. Check-in (stations) (rule seam). Size: M. New: not in the plan.

- **Measured** (SEL-186's gate JUnit): 41 scaffold tests, 222 s. 24 move (78 s); 14 are two-claim tests that keep a pass (83 s); 3 are wiring (61 s) and 0 adapter tests (0 s).
- **Part a, R1 only (tests move, no production code changes):** 15 tests (38 s) call these pure functions directly: `core/returns.py:answers_section_reading`, `core/returns.py:section_refusal`, `core/returns.py:stop_gate`, `core/stations.py:DirtWatch`, `core/stations.py:_terminal_gate`, `core/stations.py:merge_commit_refusal`, `core/stations.py:part_complete_command`, `core/stations.py:part_criteria`, `core/stations.py:pending_hard_stop`, `core/stations.py:signal_terminal` and 5 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 9 tests (40 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch_stations.py:_session_dirt`, `commands/dispatch_stations.py:part_complete_command`, `commands/dispatch_stations.py:stop_gate`, `commands/dispatch_worktree.py:recorded_inspector`, `commands/go.py:_get_dispatch_section`, `commands/go.py:_get_store_lock_notice`, `core/returns.py:answering_section`, `core/stations.py:answers_section_reading`, `core/stations.py:gate_reading`, `core/stations.py:inspect` and 1 more (`by_stage.md`). Lines cited: 16 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel124_answering_session_stops_with_its_consumer_section.py` 8, `test_sel034_terminal_task_stops_session.py` 4, `test_friction001_stations_tree.py` 3, `test_sel058_hazbrief_filings.py` 2, `test_sel065_seven_filings.py` 2, `test_friction002_stop_hook_gate.py` 1, `test_merge_commit_refused_at_finish.py` 1, `test_sel052_stop_gate_dirt.py` 1, and 2 more files.
- **Whole-pass tests that stay:** wiring `test_dispatch_own_record.py` 1, `test_dispatch_parallel_held.py` 1, `test_sel065_seven_filings.py` 1; adapter none; two-claim (each kept or retired by this seam under AD-041-R5) `test_stop_gate_dirt_after_checks.py` 6, `test_merge_commit_refused_at_finish.py` 3, `test_dispatch_stuck_and_journal.py` 1, `test_friction001_stations_tree.py` 1, `test_sel034_terminal_task_stops_session.py` 1, `test_sel052_stop_gate_dirt.py` 1, and 1 more files.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S02, S05, S11, S16, S17 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **61 to 132 test-seconds** in SEL-186's terms: 61–63 from the tests that move (after seam 2), up to 128–132 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 448 s today, predicted 304 s (two-claim tests keep their pass) to 140 s (they do not).
- **Refuted if** the stage's files fall by less than 61 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R12. Other: completion and returns (rule seam). Size: M. New: not in the plan.

- **Measured** (SEL-186's gate JUnit): 110 scaffold tests, 191 s. 90 move (82 s); 18 are two-claim tests that keep a pass (85 s); 2 are wiring (24 s) and 0 adapter tests (0 s).
- **Part a, R1 only (tests move, no production code changes):** 71 tests (22 s) call these pure functions directly: `core/completion_gate.py:evidence_refusal`, `core/completion_gate.py:merge_completion`, `core/completion_gate.py:newest_finish`, `core/completion_gate.py:r41_held`, `core/controls.py:_line_home_change`, `core/controls.py:_stack_move`, `core/controls.py:refusal`, `core/dispatch.py:parse_answers`, `core/gate_plan.py:blocked_completion`, `core/gate_plan.py:full_pass_evidence` and 10 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 19 tests (60 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/cc.py:cc_return`, `commands/dispatch_worktree.py:_file_return_at_merge`, `core/completion_gate.py:blocked_completion`, `core/completion_gate.py:guard`, `core/completion_gate.py:merged_finish`, `core/returns.py:_close_or_defer`, `core/returns.py:find_return`, `core/returns.py:resolve_all`, `core/returns.py:resolve_answers`, `core/returns.py:work_on_main`. Lines cited: 23 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel087_part_a.py` 29, `test_sel125_r41_reads_a_merged_finish.py` 16, `test_sel101_part_a.py` 12, `test_sel072_part_b.py` 11, `test_sel013r_answers_files_its_return.py` 6, `test_sel070_part_b.py` 3, `test_sel132_deferred_full_tier_is_not_merge_evidence.py` 3, `test_sel065_seven_filings.py` 2, and 6 more files.
- **Whole-pass tests that stay:** wiring `test_sel023_filing_kind_hand_dispatch_file_and_push.py` 2; adapter none; two-claim (each kept or retired by this seam under AD-041-R5) `test_sel013r_answers_files_its_return.py` 7, `test_sel087_part_a.py` 4, `test_sel058_hazbrief_filings.py` 2, `test_sel074_four_filings.py` 2, `test_sel111_return_closes_at_merge.py` 2, `test_sel062_part_c.py` 1.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S01, S02, S05, S11, S17, S18, S22 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **52 to 124 test-seconds** in SEL-186's terms: 52–55 from the tests that move (after seam 2), up to 119–124 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 435 s today, predicted 314 s (two-claim tests keep their pass) to 128 s (they do not).
- **Refuted if** the stage's files fall by less than 52 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R13. Other (rule seam). Size: L. New: not in the plan.

- **Measured** (SEL-186's gate JUnit): 67 scaffold tests, 257 s. 37 move (42 s); 12 are two-claim tests that keep a pass (108 s); 5 are wiring (84 s) and 12 adapter tests (23 s).
- **Part a, R1 only (tests move, no production code changes):** 23 tests (26 s) call these pure functions directly: `cli.py:list_commands`, `commands/verify.py:_pending_line`, `core/dispatch.py:config_path`, `core/dispatch.py:load_dispatch_config`, `core/dispatch.py:repo_push_targets`, `core/graph.py:create_link`, `core/interruption.py:load_settings`, `core/sessions_port.py:for_project`, `core/sessions_port.py:use_stand_in`, `core/stations.py:classifier_per_launch` and 3 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 14 tests (16 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/dispatch.py:_push`, `commands/dispatch.py:_push_unless_tried`, `commands/dispatch.py:_pushing`, `commands/dispatch.py:push_if_ahead`, `commands/dispatch_worktree.py:held_cross_repo`, `commands/go.py:_get_dispatch_section`, `commands/go.py:_get_store_lock_notice`, `commands/verify.py:check_protected_paths`, `core/dispatch.py:push_cross_repo`, `core/dispatch.py:resolve_standing_band` and 8 more (`by_stage.md`). Lines cited: 20 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel018_relative_dispatch_paths.py` 7, `test_disp004r_cross_repo_push.py` 4, `test_sel074_four_filings.py` 4, `test_sel020_project_new_state_and_commit_paths.py` 3, `test_sel081_store_lock_and_reconcile.py` 3, `test_sel042_verify_pending_and_name_limit.py` 2, `test_sel073_part_b.py` 2, `test_sel101_part_a.py` 2, and 9 more files.
- **Whole-pass tests that stay:** wiring `test_disp004r_cross_repo_push.py` 1, `test_sel020_project_new_state_and_commit_paths.py` 1, `test_sel023_filing_kind_hand_dispatch_file_and_push.py` 1, `test_sel042_verify_pending_and_name_limit.py` 1, `test_sel091_neo4j_tests_start_on_an_empty_graph.py` 1; adapter `test_sel025_dispatcher_cannot_dirty_its_own_tree.py` 5, `test_sel018_relative_dispatch_paths.py` 2, `test_worktree_shared_state.py` 2, `test_merge_commit_refused_at_finish.py` 1, `test_sel020_project_new_state_and_commit_paths.py` 1, `test_sel043_scaffold_task_names.py` 1; two-claim (each kept or retired by this seam under AD-041-R5) `test_disp004r_cross_repo_push.py` 4, `test_dispatch_own_record.py` 2, `test_sel018_relative_dispatch_paths.py` 2, `test_sel023_filing_kind_hand_dispatch_file_and_push.py` 2, `test_friction001_registration_premises.py` 1, `test_sel081_store_lock_and_reconcile.py` 1.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S01, S05, S07, S22 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **21 to 118 test-seconds** in SEL-186's terms: 21–23 from the tests that move (after seam 2), up to 115–118 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 4436 s today, predicted 3657 s (two-claim tests keep their pass) to 1468 s (they do not).
- **Refuted if** the stage's files fall by less than 21 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R14. Other: desktop commit (rule seam). Size: S. New: not in the plan.

- **Measured** (SEL-186's gate JUnit): 35 scaffold tests, 138 s. 26 move (91 s); 8 are two-claim tests that keep a pass (45 s); 0 are wiring (0 s) and 1 adapter tests (2 s).
- **Part a, R1 only (tests move, no production code changes):** 16 tests (49 s) call these pure functions directly: `core/desktop_commit.py:_declared_paths`, `core/desktop_commit.py:_deletable`, `core/desktop_commit.py:is_base_task_file`, `core/desktop_commit.py:kind_of`, `core/desktop_commit.py:message_for`, `core/desktop_commit.py:settings`, `core/dispatch.py:static_checks`.
- **Part b, R2 (extract, then move):** 10 tests (42 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `core/desktop_commit.py:_scan`, `core/desktop_commit.py:commit_governed`, `core/desktop_commit.py:deletion_refusal`, `core/dispatch.py:commit_journal_append`, `mcp_server.py:_commit_append`. Lines cited: 7 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel070_part_b.py` 11, `test_sel020_project_new_state_and_commit_paths.py` 10, `test_dispatch_stuck_and_journal.py` 2, `test_sel066_part_a_filing_governed_commits_and_protected_paths.py` 2, `test_sel073_part_b.py` 1.
- **Whole-pass tests that stay:** wiring none; adapter `test_sel070_part_b.py` 1; two-claim (each kept or retired by this seam under AD-041-R5) `test_sel066_part_a_filing_governed_commits_and_protected_paths.py` 3, `test_sel023_filing_kind_hand_dispatch_file_and_push.py` 2, `test_dispatch_stuck_and_journal.py` 1, `test_sel020_project_new_state_and_commit_paths.py` 1, `test_sel070_part_b.py` 1.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S01, S18, S22 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **60 to 98 test-seconds** in SEL-186's terms: 60–63 from the tests that move (after seam 2), up to 94–98 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 575 s today, predicted 439 s (two-claim tests keep their pass) to 312 s (they do not).
- **Refuted if** the stage's files fall by less than 60 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R15. Other: event store (rule seam). Size: M. New: not in the plan.

- **Measured** (SEL-186's gate JUnit): 47 scaffold tests, 164 s. 25 move (29 s); 10 are two-claim tests that keep a pass (49 s); 3 are wiring (78 s) and 9 adapter tests (9 s).
- **Part a, R1 only (tests move, no production code changes):** 15 tests (0 s) call these pure functions directly: `core/events.py:event_store_refusal`, `core/events.py:lock_wait_s`, `core/events.py:store_relpath`, `core/stations.py:asleep_seconds`, `core/sync.py:withdrawn_ids`, `core/timestamps.py:parse_ts`, `core/worktree.py:check_union_text`.
- **Part b, R2 (extract, then move):** 10 tests (29 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `commands/go.py:_get_store_lock_notice`, `commands/go.py:store_code`, `core/event_ref.py:_check_ready`, `core/event_ref.py:cut_over`, `core/event_ref.py:cut_over_plan`, `core/event_ref.py:kept_trees`, `core/events.py:append_events`, `core/events.py:holder_of`. Lines cited: 17 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel081_store_lock_and_reconcile.py` 9, `test_sel101_part_a.py` 7, `test_sel103_cut_over.py` 3, `test_sel072_part_b.py` 2, `test_cut_over_accepts_its_own_dirty_store.py` 1, `test_sel096_withdrawn_lines.py` 1, `test_sel115_network_gate.py` 1, `test_worktree_shared_state.py` 1.
- **Whole-pass tests that stay:** wiring `test_sel096_store_placement.py` 1, `test_sel103_cut_over.py` 1, `test_worktree_shared_state.py` 1; adapter `test_sel078_store_lock.py` 3, `test_sel081_store_lock_and_reconcile.py` 3, `test_sel101_part_a.py` 3; two-claim (each kept or retired by this seam under AD-041-R5) `test_cut_over_accepts_its_own_dirty_store.py` 5, `test_sel103_cut_over.py` 5.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S01, S05, S07, S17 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **18 to 57 test-seconds** in SEL-186's terms: 18–20 from the tests that move (after seam 2), up to 55–57 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 181 s today, predicted 163 s (two-claim tests keep their pass) to 101 s (they do not).
- **Refuted if** the stage's files fall by less than 18 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R16. Other: hooks (rule seam). Size: M. New: not in the plan.

- **Measured** (SEL-186's gate JUnit): 46 scaffold tests, 82 s. 30 move (43 s); 9 are two-claim tests that keep a pass (19 s); 5 are wiring (15 s) and 2 adapter tests (5 s).
- **Part a, R1 only (tests move, no production code changes):** 20 tests (6 s) call these pure functions directly: `core/controls.py:_command_reach`, `core/controls.py:_glob_hit`, `core/controls.py:_resolve_literal`, `core/controls.py:command_paths`, `core/controls.py:own_task_refusal`, `core/controls.py:refusal`, `core/returns.py:consumer_section`, `core/returns.py:section_refusal`, `core/stations.py:launch_for_session`.
- **Part b, R2 (extract, then move):** 10 tests (37 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `core/hooks.py:append_only_paths`, `core/hooks.py:declare_union`, `core/hooks.py:ensure_installed`, `core/hooks.py:point_worktree`, `core/hooks.py:uncommitted_hooks`, `core/hooks.py:union_missing`. Lines cited: 10 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel080_part_a.py` 11, `test_attr001_union_attribute.py` 6, `test_sel073_part_a.py` 6, `test_sel038_journals_and_held_releases.py` 3, `test_friction002_stop_hook_gate.py` 1, `test_sel017_links_hook_parts.py` 1, `test_sel070_part_b.py` 1, `test_sel124_answering_session_stops_with_its_consumer_section.py` 1.
- **Whole-pass tests that stay:** wiring `test_desk004r_tool_commits_what_it_writes.py` 4, `test_attr001_union_attribute.py` 1; adapter `test_attr001_union_attribute.py` 1, `test_desk004r_tool_commits_what_it_writes.py` 1; two-claim (each kept or retired by this seam under AD-041-R5) `test_sel073_part_a.py` 4, `test_desk004r_tool_commits_what_it_writes.py` 2, `test_attr001_union_attribute.py` 1, `test_sel017_links_hook_parts.py` 1, `test_sel038_journals_and_held_releases.py` 1.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S01 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **29 to 44 test-seconds** in SEL-186's terms: 29–30 from the tests that move (after seam 2), up to 42–44 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 1215 s today, predicted 964 s (two-claim tests keep their pass) to 841 s (they do not).
- **Refuted if** the stage's files fall by less than 29 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.

### R17. Release and promotion (rule seam). Size: M. New: not in the plan.

- **Measured** (SEL-186's gate JUnit): 48 scaffold tests, 107 s. 20 move (30 s); 17 are two-claim tests that keep a pass (38 s); 4 are wiring (27 s) and 7 adapter tests (12 s).
- **Part a, R1 only (tests move, no production code changes):** 10 tests (7 s) call these pure functions directly: `commands/dispatch.py:_session_settings`, `commands/dispatch.py:session_env`, `commands/dispatch_worktree.py:load_dispatch_config`, `commands/dispatch_worktree.py:own_code_moved`, `commands/dispatch_worktree.py:supervisor_env`, `commands/release.py:registered_repositories`, `commands/release.py:retention_keep`, `core/dispatch.py:unreadable_keys`, `release.py:prune`, `release.py:resolve` and 1 more (`by_stage.md`).
- **Part b, R2 (extract, then move):** 10 tests (22 s), plus the R2 halves of the two-claim tests. Functions whose decision is inline with an effect: `cli.py:LazyGroup`, `cli.py:main`, `commands/dispatch.py:_config_unreadable`, `commands/dispatch.py:_release_step`, `commands/release.py:_build_smoke_promote`, `commands/release.py:leased_releases`, `commands/release.py:promote_if_due`, `commands/release.py:smoke`, `release.py:_assert_imports_release`, `release.py:_build_smoke_promote` and 3 more (`by_stage.md`). Lines cited: 18 spans (`classification_all.md`).
- **Test files that move** (tests): `test_sel114_release_pin.py` 6, `test_sel127_release_pass.py` 6, `test_sel114_promotion.py` 4, `test_sel176_an_unreadable_config_value_does_not_stop_promotion.py` 4.
- **Whole-pass tests that stay:** wiring `test_sel176_an_unreadable_config_value_does_not_stop_promotion.py` 2, `test_sel114_promotion.py` 1, `test_sel127_release_pass.py` 1; adapter `test_sel114_release_pin.py` 5, `test_sel127_release_pass.py` 2; two-claim (each kept or retired by this seam under AD-041-R5) `test_sel114_release_pin.py` 7, `test_sel127_release_pass.py` 4, `test_sel114_promotion.py` 3, `test_sel176_an_unreadable_config_value_does_not_stop_promotion.py` 3.
- **Seeds to re-run:** the common five (S04, S13, S14, S15 each alone, S21) and S01 (SEL-169 seeds that failed a file this seam changes).
- **Hypothesis.** A saving of **16 to 40 test-seconds** in SEL-186's terms: 16–17 from the tests that move (after seam 2), up to 38–40 if every two-claim test of the stage gives up its pass because its wiring claim is made by a test that stays. A change to one of the stage's rule functions selects a median of 73 s today, predicted 45 s (two-claim tests keep their pass) to 32 s (they do not).
- **Refuted if** the stage's files fall by less than 16 test-seconds between two gate JUnits of the same kind before and after, or if any hand-made break of a moved claim is caught only by a whole-pass test.


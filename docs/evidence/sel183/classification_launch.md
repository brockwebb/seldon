# SEL-183 Part B step 2: the 35 tests of `tests/test_dispatch_launch.py`, classified

**Date:** 2026-12-07. **By:** the SEL-183 session, reading each test and the code it reaches (files 2 to 5 are in
`classification_next4.md`, by a subagent). **Seconds:** "alone" is the mean of three serial runs of this file alone in
this worktree (`data/three_runs_per_test.md`); "gate" is the same test in SEL-172's whole-suite gate JUnit
(`data/top5_per_test_seconds_sel172_junit.md`), which ran under the load of six workers.

The file declares 31 test functions; one is parametrized five ways, so it runs 35 tests (the task's "31" counts
functions).

**Classes** (the task's three): **R1** the rule it checks already lives in a function free of effects (named);
**R2** the rule lives inside a command or an effectful function and would need extracting (lines named);
**W** it checks wiring and stays a whole-pass test (**W-adapter**: it checks one adapter's real behaviour, and would
become that adapter's test). A test that asserts several things is classed by the claim its name states; the others
are in the note.

| # | test | alone s | gate s | class | where the rule lives | stage | note |
|---|---|---:|---:|---|---|---|---|
| 1 | `test_a_clean_task_is_claimed_launched_and_finished` | 30.7 | 61.1 | W | the whole pass | wiring | the one end-to-end claim → launch → finish test the stage keeps |
| 2 | `test_the_child_session_id_is_propagated_and_recorded` | 21.3 | 63.2 | W | `commands/dispatch.py:3209-3212` (`_run` builds the child env) | launch | the child's own events carry the id: needs a child |
| 3 | `test_an_allowlist_task_is_launched_with_its_hosts` | 24.8 | 43.9 | R1 + R2 | `core/dispatch.py:1699 parse_network` via `static_checks` :1880-1884, copied into c5 at :3368-3372; child env at `commands/dispatch.py:3209-3213` | eligibility (c5) + launch | trial test 1 covers the R1 half |
| 4 | `test_a_none_task_never_inherits_an_allowlist` | 21.2 | 33.4 | R2 | `commands/dispatch.py:3209-3213` (strip `SELDON_NETWORK_ALLOWLIST` unless the task declared hosts) | launch | becomes `session_env(environ, allowlist, child_id, extra) -> dict` |
| 5 | `test_the_launch_runs_from_the_project_root_so_claude_md_loads` | 16.1 | ~15 | W | `Popen(cwd=project_dir)` in `_run` | launch | a child's cwd is a fact only a child shows |
| 6 | `test_a_failing_session_blocks_the_task_and_is_never_retried` | 19.4 | 57.9 | R2 | `commands/dispatch_worktree.py:1250-1300+` (`finish_session`'s if/return cascade); "never retried" is `core/dispatch.py:3354` (c1 needs a dispatchable state) | finish classification | the cascade becomes `classify_finish(facts) -> outcome` |
| 7 | `test_a_zero_exit_with_no_result_file_still_blocks` | 18.7 | 34.3 | R2 | same cascade | finish classification | |
| 8 | `test_a_result_not_committed_on_the_branch_still_blocks` | 20.2 | 27.0 | R2 | same cascade; "committed" is a repository fact | finish classification | the kept-worktree half is W |
| 9 | `test_disabled_writes_no_event_and_launches_nothing` | 2.1 | 2.7 | R2 | `commands/dispatch.py:1008-1035` (`dispatch_once`'s early refusals) | pass entry | |
| 10 | `test_a_stop_file_is_observed_once_per_appearance` | 1.8 | 3.0 | R2 | `commands/dispatch.py:1030` with `_stop_already_observed` :1857 (reads the store) | standing conditions | becomes a rule over (stop present, last stop event) |
| 11 | `test_a_second_pass_refuses_on_the_lease_and_exits_zero` | 2.7 | ~3 | W-adapter | `core/dispatch.py:2664 Lease` (flock) | ports: lease | |
| 12 | `test_an_api_key_refuses_before_any_claim` | 1.9 | 2.9 | R1 + W | `core/dispatch.py:3598 api_key_present(env)`; "before any claim" is ordering | pass entry | |
| 13 | `test_a_pass_with_nothing_eligible_writes_no_event` | 10.0 | ~10 | R1 + W | `static_checks` (`no_header`) :1855-1862; "writes no event" is the pass | eligibility | the byte-identity half stays whole-pass |
| 14 | `test_a_dirty_tree_refuses_the_candidate_names_the_paths_and_writes_no_event` | 7.6 | 24.2 | R1 | `evaluate` c7 :3377-3381 given the tree facts; `advance_stuck` :2523 | eligibility + streaks | `evaluate` reads git for c1, c11, c12; the tree is already an argument |
| 15 | `test_ten_passes_over_a_dirty_tree_write_one_line_and_then_nothing` | 14.7 | 32.0 | R1 | `core/dispatch.py:2523 advance_stuck`, :2493 `stuck_threshold` | streaks | trial test 2 |
| 16 | `test_status_writes_no_event_and_reports_the_vector` | 6.9 | ~7 | W | `dispatch_status` | status | 4.2 s of its 7 s is seldon's own register, read twice (profile.md) |
| 17 | `test_status_renders_a_non_candidate_without_a_criteria_vector` | 7.5 | 9.8 | R1 | `core/dispatch.py:3294 evaluate` (returns before any git for a non-candidate) | eligibility | trial test 3 |
| 18 | `test_lease_reap_refuses_a_live_holder_through_the_cli` | 2.6 | ~2 | W-adapter | `core/dispatch.py:2911 reap_lease` (file + pid) | ports: lease | |
| 19 | `test_a_held_lease_is_refused_once_per_acquisition_and_not_once_per_pass` | 4.9 | 20.3 | R2 | `commands/dispatch.py:1054-1080` with `_lease_acquisition_already_refused` :1867 (reads the store) | standing conditions | |
| 20 | `test_the_refusal_names_the_acquisition_it_is_about` | 2.5 | 4.6 | R2 | same | standing conditions | |
| 21 | `test_a_second_acquisition_is_refused_again_because_the_condition_changed` | 3.6 | 11.7 | R2 | same | standing conditions | |
| 22-26 | `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[5]` | 13.7 (5) | ~14 | W | the pass's idempotence | wiring | the invariant of a whole pass; kept |
| 27 | `test_the_dispatcher_commits_a_registered_task_file_nobody_committed` | 24.0 | 56.1 | W | `_reconcile` → `core/reconcile.py:459 reconcile` → commit → launch in one pass | reconcile | |
| 28 | `test_an_untracked_addendum_beside_a_registered_task_is_committed_with_it` | 18.5 | 29.8 | R2 | `core/reconcile.py:302 classify` (takes `entries`, but reads file text and mtimes) | reconcile | `classify(entries, registered, texts, now)` would be pure |
| 29 | `test_the_dispatcher_commits_the_registration_record_with_the_file_it_records` | 27.4 | ~25 | W | two commits and c7 true in one pass | reconcile | |
| 30 | `test_the_dispatcher_commits_nothing_else_that_is_lying_in_the_checkout` | 3.7 | 5.6 | R2 | `core/reconcile.py:302 classify` | reconcile | |
| 31 | `test_a_registered_file_that_is_already_tracked_is_not_committed_again` | 2.3 | 6.3 | R2 | `classify` (trigger is `untracked`) | reconcile | |
| 32 | `test_the_dispatcher_does_not_commit_into_a_checkout_a_claim_is_in_flight_in` | 5.2 | 7.5 | R2 | `commands/dispatch.py:466 _reconcile` precondition (no claim in flight) | reconcile | |
| 33 | `test_the_commit_is_reported_on_stdout_where_the_wrapper_log_carries_it` | 17.5 | ~18 | W | output of the pass | reconcile | |
| 34 | `test_the_record_of_a_self_committing_registration_is_committed_by_the_registration` | 22.3 | ~22 | W | `seldon.commands.cc.register_task_file` then a pass | registration | |
| 35 | `test_a_record_is_not_committed_while_a_claim_is_in_flight` | 7.9 | 11.7 | R2 | `_reconcile` precondition | reconcile | |

## Counts

| class | tests | alone s | share of alone |
|---|---:|---:|---:|
| R1 (incl. R1 + W and R1 + R2, classed by their R1 claim) | 6 (3, 12, 13, 14, 15, 17) | 66.5 | 17 % |
| R2 | 14 | 132.0 | 34 % |
| W | 13 (incl. the five parametrized) | 181.9 | 47 % |
| W-adapter | 2 | 5.3 | 1 % |
| total | 35 | 385.7 | |

(Test 3 is counted once, under R1; its child-environment half is R2.)

**By stage (R1 and R2 only, alone seconds):** finish classification 58.3; reconcile 37.6; eligibility 49.9 (3, 13, 14,
17); standing conditions 12.8 (10, 19, 20, 21); streaks 14.7 (15); launch environment 21.2 (4); pass entry 4.0 (9, 12).

**What this file shows that the counts do not.** Every test that launches a session, whatever its claim, pays the
controls' planted probe (13 `dispatch tool-gate` child processes, about 10 s) and the launch; every status or
nothing-eligible test pays two reads of seldon's own decision register (about 4.2 s). Those two costs are the bulk of the
file's time and neither is the rule any test is about (`profile.md`).

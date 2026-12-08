# SEL-188R Part A step 6: every scaffold test, classed

**Date:** 2026-12-08. **Tests:** 1,579 in 103 files that name `dispatch_scaffold` (collected on this branch, `data/collect.txt`). **Seconds:** SEL-186's merge gate, the newest whole-suite JUnit, run after seam 1 landed (`2026-12-07_SEL-186_…gate.20261208T051248Z-709dcb81.p17978.junit.xml`). **How each row was classed:** `first_pass_check.md`. No chunk of the first pass reached 90 % agreement on the sample, so no row is adopted from it: every chunk row was classed here (a blind reading, then an adjudication from the code wherever the blind reading and the first pass differed).

Columns: **class** is the cheapest claim's class; **+** lists the test's other claims (the two-claim rule in `first_pass_check.md`). **moves** is yes when no claim needs a pass or a real adapter. **cite check** is Part A step 3's verdict on the rule function and line, by `ast` (`tools/cite_check.py`). **basis**: `here: blind = first pass` (the two readings agreed on class and on pass-need), `here: adjudicated (A|B|neither)` (they differed; the adjudicator sided with the first pass (A), the blind reading (B), or neither), `here: by JUnit seconds` (the 102 cases of `test_sel076_part_a`'s mutation test), or `adopted from SEL-183`.


## tests/test_sel054_identity_and_controls.py (21 tests, 448.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_hive_and_guard_are_absent_unless_declared` | R1 |  | yes | `load_dispatch_config` :1200 → `hive.load_hive` :144, `controls.load_guard` :206 | ok | controls and limits | 2.31 | adopted from SEL-183 (not part of the first pass) |
| `test_a_relative_secrets_dir_is_refused_at_load` | R1 |  | yes | `core.hive.load_hive` :144 (:166-168) | ok | controls and limits | 2.21 | adopted from SEL-183 (not part of the first pass) |
| `test_the_mint_runs_outside_the_session_and_its_token_is_never_recorded` | R1 |  | yes | `core.hive._parse` :207, `session_env` :225, `record` :232 | ok | controls and limits | 0.06 | adopted from SEL-183 (not part of the first pass) |
| `test_a_failed_mint_is_recorded_and_gives_the_session_no_token` | R2 |  | yes | `core/hive.py:193-199 in mint` | ok | controls and limits | 0.12 | adopted from SEL-183 (not part of the first pass) |
| `test_a_mint_that_prints_more_than_a_token_is_refused_not_guessed` | R1 |  | yes | `core.hive._parse` :207 | ok | controls and limits | 0.04 | adopted from SEL-183 (not part of the first pass) |
| `test_no_mint_configured_mints_nothing` | R1 |  | yes | `core.hive.mint` :184-185 (returns before any I/O) | ok | controls and limits | 0.00 | adopted from SEL-183 (not part of the first pass) |
| `test_a_dispatched_session_gets_its_minted_token_in_its_environment_and_nowhere_else` | W |  | no | `_hive_env` :3992, `H.session_env`, `H.record` | ok | controls and limits | 32.35 | adopted from SEL-183 (not part of the first pass) |
| `test_the_notices_hook_goes_on_every_launch_line_as_a_post_tool_use_hook` | R1 |  | yes | `commands.dispatch._session_settings` :3079-3083 | ok | controls and limits | 1.53 | adopted from SEL-183 (not part of the first pass) |
| `test_the_tool_gate_carries_every_guarded_path_on_its_own_command_line` | R1 |  | yes | `commands.dispatch._session_settings` :3043, `core.controls.guard_paths` :221 | ok | controls and limits | 2.06 | adopted from SEL-183 (not part of the first pass) |
| `test_the_guard_refuses_a_call_that_names_a_guarded_path[Read-tool_input0]` | R1 |  | yes | `core.controls.refusal` :772 | ok | controls and limits | 2.34 | adopted from SEL-183 (not part of the first pass) |
| `test_the_guard_refuses_a_call_that_names_a_guarded_path[Bash-tool_input1]` | R1 |  | yes | `core.controls.refusal` :772 | ok | controls and limits | 2.26 | adopted from SEL-183 (not part of the first pass) |
| `test_the_guard_refuses_a_call_that_names_a_guarded_path[Grep-tool_input2]` | R1 |  | yes | `core.controls.refusal` :772 | ok | controls and limits | 3.36 | adopted from SEL-183 (not part of the first pass) |
| `test_the_guard_refuses_a_call_that_names_a_guarded_path[Edit-tool_input3]` | R1 |  | yes | `core.controls.refusal` :772 | ok | controls and limits | 2.33 | adopted from SEL-183 (not part of the first pass) |
| `test_the_guard_lets_every_other_call_through` | R1 |  | yes | `core.controls.refusal` :772 (via in-process `tool-gate` CLI) | ok | controls and limits | 2.03 | adopted from SEL-183 (not part of the first pass) |
| `test_a_home_relative_spelling_is_refused_too` | R1 |  | yes | `core.controls.refusal` :772 | ok | controls and limits | 0.00 | adopted from SEL-183 (not part of the first pass) |
| `test_the_launch_line_writes_no_file_path_rule_so_fac31s_syntax_failure_cannot_reach_it` | R1 |  | yes | `core.dispatch._load_allow` :1429 via `load_dispatch_config` :1200 | ok | controls and limits | 2.37 | adopted from SEL-183 (not part of the first pass) |
| `test_the_band_stops_its_planted_session` | R1 |  | yes | `core.controls.spend_control` :1320 | ok | controls and limits | 0.01 | adopted from SEL-183 (not part of the first pass) |
| `test_every_installed_limit_refuses_its_planted_request` | W-adapter |  | no | `core.controls.try_limits` :1427 → `guard_controls` :1240, `network_controls` :1358 | ok | controls and limits | 62.61 | adopted from SEL-183 (not part of the first pass) |
| `test_a_guard_whose_path_never_reaches_the_hook_fails_its_control` | W |  | no | `_session_settings` :3043 → `CT.guard_controls` :1240 (real hook subprocess) | ok | controls and limits | 61.70 | adopted from SEL-183 (not part of the first pass) |
| `test_a_failed_control_refuses_every_launch_and_is_recorded_once` | R2 | W | no | `commands/dispatch.py:3886-3931 in _controls_gate`; record-once `:3880-3883 in _record_li… | ok | controls and limits | 151.22 | adopted from SEL-183 (not part of the first pass) |
| `test_the_controls_command_prints_each_limit_and_exits_nonzero_on_a_failure` | W |  | no | `dispatch_controls` :4010-4042 | ok | controls and limits | 117.74 | adopted from SEL-183 (not part of the first pass) |

## tests/test_dispatch_launch.py (35 tests, 344.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_clean_task_is_claimed_launched_and_finished` | W |  | no | the whole pass | no function named (a pass, a pin, or "same" as the row above) | wiring and status | 11.65 | adopted from SEL-183 (not part of the first pass) |
| `test_the_child_session_id_is_propagated_and_recorded` | W |  | no | `commands/dispatch.py:3209-3212` (`_run` builds the child env) | ok | launch | 13.20 | adopted from SEL-183 (not part of the first pass) |
| `test_an_allowlist_task_is_launched_with_its_hosts` | R1 | R2 | yes | `core/dispatch.py:1699 parse_network` via `static_checks` :1880-1884, copied into c5 at :… | ok | eligibility | 13.11 | adopted from SEL-183 (not part of the first pass) |
| `test_a_none_task_never_inherits_an_allowlist` | R2 |  | yes | `commands/dispatch.py:3209-3213` (strip `SELDON_NETWORK_ALLOWLIST` unless the task declar… | corrected: seldon/commands/dispatch.py:3209 lies in _run (3185-3259); named function at `seldon/paper/audit_dispatch.py:30 (dispatch)` | launch | 11.54 | adopted from SEL-183 (not part of the first pass) |
| `test_the_launch_runs_from_the_project_root_so_claude_md_loads` | W |  | no | `Popen(cwd=project_dir)` in `_run` | corrected: seldon/core/prune.py:210 | launch | 7.00 | adopted from SEL-183 (not part of the first pass) |
| `test_a_failing_session_blocks_the_task_and_is_never_retried` | R2 |  | yes | `commands/dispatch_worktree.py:1250-1300+` (`finish_session`'s if/return cascade); "never… | ok | finish classification | 10.70 | adopted from SEL-183 (not part of the first pass) |
| `test_a_zero_exit_with_no_result_file_still_blocks` | R2 |  | yes | same cascade | no function named (a pass, a pin, or "same" as the row above) | finish classification | 7.76 | adopted from SEL-183 (not part of the first pass) |
| `test_a_result_not_committed_on_the_branch_still_blocks` | R2 | W | no | same cascade; "committed" is a repository fact | no function named (a pass, a pin, or "same" as the row above) | finish classification | 7.43 | adopted from SEL-183 (not part of the first pass) |
| `test_disabled_writes_no_event_and_launches_nothing` | R2 |  | yes | `commands/dispatch.py:1008-1035` (`dispatch_once`'s early refusals) | ok | standing conditions and streaks | 2.54 | adopted from SEL-183 (not part of the first pass) |
| `test_a_stop_file_is_observed_once_per_appearance` | R2 |  | yes | `commands/dispatch.py:1030` with `_stop_already_observed` :1857 (reads the store) | ok | standing conditions and streaks | 2.51 | adopted from SEL-183 (not part of the first pass) |
| `test_a_second_pass_refuses_on_the_lease_and_exits_zero` | W-adapter |  | no | `core/dispatch.py:2664 Lease` (flock) | ok | standing conditions and streaks | 3.23 | adopted from SEL-183 (not part of the first pass) |
| `test_an_api_key_refuses_before_any_claim` | R1 | W | no | `core/dispatch.py:3598 api_key_present(env)`; "before any claim" is ordering | ok | standing conditions and streaks | 2.79 | adopted from SEL-183 (not part of the first pass) |
| `test_a_pass_with_nothing_eligible_writes_no_event` | R1 | W | no | `static_checks` (`no_header`) :1855-1862; "writes no event" is the pass | ok | eligibility | 16.21 | adopted from SEL-183 (not part of the first pass) |
| `test_a_dirty_tree_refuses_the_candidate_names_the_paths_and_writes_no_event` | R1 |  | yes | `evaluate` c7 :3377-3381 given the tree facts; `advance_stuck` :2523 | ok | eligibility | 14.53 | adopted from SEL-183 (not part of the first pass) |
| `test_ten_passes_over_a_dirty_tree_write_one_line_and_then_nothing` | R1 |  | yes | `core/dispatch.py:2523 advance_stuck`, :2493 `stuck_threshold` | ok | standing conditions and streaks | 27.18 | adopted from SEL-183 (not part of the first pass) |
| `test_status_writes_no_event_and_reports_the_vector` | W |  | no | `dispatch_status` | corrected: seldon/commands/dispatch.py:847 | wiring and status | 17.30 | adopted from SEL-183 (not part of the first pass) |
| `test_status_renders_a_non_candidate_without_a_criteria_vector` | R1 |  | yes | `core/dispatch.py:3294 evaluate` (returns before any git for a non-candidate) | ok | eligibility | 15.15 | adopted from SEL-183 (not part of the first pass) |
| `test_lease_reap_refuses_a_live_holder_through_the_cli` | W-adapter |  | no | `core/dispatch.py:2911 reap_lease` (file + pid) | ok | standing conditions and streaks | 2.29 | adopted from SEL-183 (not part of the first pass) |
| `test_a_held_lease_is_refused_once_per_acquisition_and_not_once_per_pass` | R2 |  | yes | `commands/dispatch.py:1054-1080` with `_lease_acquisition_already_refused` :1867 (reads t… | ok | standing conditions and streaks | 9.91 | adopted from SEL-183 (not part of the first pass) |
| `test_the_refusal_names_the_acquisition_it_is_about` | R2 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | standing conditions and streaks | 4.83 | adopted from SEL-183 (not part of the first pass) |
| `test_a_second_acquisition_is_refused_again_because_the_condition_changed` | R2 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | standing conditions and streaks | 5.34 | adopted from SEL-183 (not part of the first pass) |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[nothing_eligible]` | W |  | no | the pass's idempotence | no function named (a pass, a pin, or "same" as the row above) | wiring and status | 10.64 | adopted from SEL-183 (not part of the first pass) |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[lease_held]` | W |  | no | the pass's idempotence | no function named (a pass, a pin, or "same" as the row above) | wiring and status | 4.92 | adopted from SEL-183 (not part of the first pass) |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[stop_file]` | W |  | no | the pass's idempotence | no function named (a pass, a pin, or "same" as the row above) | wiring and status | 3.12 | adopted from SEL-183 (not part of the first pass) |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[dirty_tree]` | W |  | no | the pass's idempotence | no function named (a pass, a pin, or "same" as the row above) | wiring and status | 7.22 | adopted from SEL-183 (not part of the first pass) |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[disabled]` | W |  | no | the pass's idempotence | no function named (a pass, a pin, or "same" as the row above) | wiring and status | 3.68 | adopted from SEL-183 (not part of the first pass) |
| `test_the_dispatcher_commits_a_registered_task_file_nobody_committed` | W |  | no | `_reconcile` → `core/reconcile.py:459 reconcile` → commit → launch in one pass | ok | sweep and reconcile | 22.68 | adopted from SEL-183 (not part of the first pass) |
| `test_an_untracked_addendum_beside_a_registered_task_is_committed_with_it` | R2 |  | yes | `core/reconcile.py:302 classify` (takes `entries`, but reads file text and mtimes) | ok | sweep and reconcile | 14.19 | adopted from SEL-183 (not part of the first pass) |
| `test_the_dispatcher_commits_the_registration_record_with_the_file_it_records` | W |  | no | two commits and c7 true in one pass | no function named (a pass, a pin, or "same" as the row above) | sweep and reconcile | 19.63 | adopted from SEL-183 (not part of the first pass) |
| `test_the_dispatcher_commits_nothing_else_that_is_lying_in_the_checkout` | R2 |  | yes | `core/reconcile.py:302 classify` | ok | sweep and reconcile | 5.75 | adopted from SEL-183 (not part of the first pass) |
| `test_a_registered_file_that_is_already_tracked_is_not_committed_again` | R2 |  | yes | `classify` (trigger is `untracked`) | corrected: seldon/core/reconcile.py:302 | sweep and reconcile | 5.44 | adopted from SEL-183 (not part of the first pass) |
| `test_the_dispatcher_does_not_commit_into_a_checkout_a_claim_is_in_flight_in` | R2 |  | yes | `commands/dispatch.py:466 _reconcile` precondition (no claim in flight) | ok | sweep and reconcile | 4.47 | adopted from SEL-183 (not part of the first pass) |
| `test_the_commit_is_reported_on_stdout_where_the_wrapper_log_carries_it` | W |  | no | output of the pass | no function named (a pass, a pin, or "same" as the row above) | sweep and reconcile | 8.75 | adopted from SEL-183 (not part of the first pass) |
| `test_the_record_of_a_self_committing_registration_is_committed_by_the_registration` | W |  | no | `seldon.commands.cc.register_task_file` then a pass | corrected: seldon/commands/cc.py:1394 | other: registration and filing | 19.18 | adopted from SEL-183 (not part of the first pass) |
| `test_a_record_is_not_committed_while_a_claim_is_in_flight` | R2 |  | yes | `_reconcile` precondition | corrected: seldon/commands/dispatch.py:466 | sweep and reconcile | 8.16 | adopted from SEL-183 (not part of the first pass) |

## tests/test_dispatch_parallel.py (15 tests, 302.4 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge` | W |  | no | (`plan_launches` decides "launch 2") | corrected: seldon/core/dispatch.py:694 | eligibility | 25.98 | adopted from SEL-183 (not part of the first pass) |
| `test_overlapping_tasks_serialize[overlapping_paths]` | R1 | W | no | `plan_launches` :694, `globs_may_overlap` :646 | ok | eligibility | 28.66 | adopted from SEL-183 (not part of the first pass) |
| `test_overlapping_tasks_serialize[two_neo4j_tasks]` | R1 | W | no | `core.dispatch.plan_launches` :694 (overlap branch :786-797), `touches_overlap` :678 | ok | eligibility | 26.45 | adopted from SEL-183 (not part of the first pass) |
| `test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones` | R1 | W | no | `core.dispatch.plan_launches` :776-785 (`exclusive_waits`), :786-788 (`exclusive`) | ok | eligibility | 48.06 | adopted from SEL-183 (not part of the first pass) |
| `test_union_merge_of_two_event_appends_is_valid` | W-adapter |  | no | git `merge=union` driver plus `check_union_text` | corrected: seldon/core/worktree.py:381 | eligibility | 17.72 | adopted from SEL-183 (not part of the first pass) |
| `test_a_duplicate_event_id_in_a_union_file_is_merge_blocked` | R1 |  | yes | `core.worktree.check_union_text` :381; the call is `union_bad` in `_merge` :2122-2131, bl… | ok | eligibility | 11.56 | adopted from SEL-183 (not part of the first pass) |
| `test_a_conflicting_rebase_ends_merge_blocked_with_an_issue` | W |  | no | `_merge` :2202-2205 calls `WT.rebase` :318 | ok | eligibility | 19.84 | adopted from SEL-183 (not part of the first pass) |
| `test_main_moving_under_the_write_set_reruns_the_gate[green]` | R2 | W | no | `commands/dispatch_worktree.py:2200-2219 in _merge` | ok | eligibility | 24.51 | adopted from SEL-183 (not part of the first pass) |
| `test_main_moving_under_the_write_set_reruns_the_gate[red]` | R2 | W | no | `dispatch_worktree.py:2209-2219 in _merge` | ok | eligibility | 22.61 | adopted from SEL-183 (not part of the first pass) |
| `test_a_killed_supervisor_is_marked_by_the_next_pass_and_its_worktree_kept` | W |  | no | `_reap_stale` :572-641 (`holder_gone` vs `released_unfinished` at :599) | ok | eligibility | 14.21 | adopted from SEL-183 (not part of the first pass) |
| `test_an_unparseable_declaration_refuses_with_the_grammar_and_status_shows_waits` | R1 | W | no | `core.dispatch.parse_concurrency` :566, through `evaluate` c10 :3396-3417 | ok | eligibility | 5.92 | adopted from SEL-183 (not part of the first pass) |
| `test_status_shows_a_running_worktree_and_why_the_next_task_waits` | W |  | no | status render `commands/dispatch.py:941` (lease alive); c6 from `plan_launches` through `… | corrected: seldon/commands/dispatch.py:941 lies in dispatch_status (847-982); named function at `seldon/paper/audit_dispatch.py:30 (dispatch)` | eligibility | 28.64 | adopted from SEL-183 (not part of the first pass) |
| `test_a_busy_shared_ledger_does_not_cost_a_merge_attempt` | R2 |  | yes | `dispatch_worktree.py:2305-2312 in _merge` | ok | eligibility | 16.27 | adopted from SEL-183 (not part of the first pass) |
| `test_a_supervisor_killed_alone_has_its_orphaned_session_terminated` | W |  | no | `dispatch_worktree._reap_stale` :572, `_terminate_orphaned_session` :848 | ok | eligibility | 11.79 | adopted from SEL-183 (not part of the first pass) |
| `test_the_wait_reads_a_holder_that_died_holding_its_lease_as_dead_and_a_release_as_not` | W-adapter |  | no | `D.worktree_leases` :2859 / `flock_held` :2827 | ok | eligibility | 0.21 | adopted from SEL-183 (not part of the first pass) |

## tests/test_sel062_part_a.py (23 tests, 272.4 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_part_a_a_harness_error_is_an_untried_control_not_a_limit_that_went_through` | R1 |  | yes | guard_controls `seldon/core/controls.py:1240-1267` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_a_harness_error_refuses_its_pass_and_the_next_pass_tries_again` | R2 |  | yes | _controls_gate `seldon/commands/dispatch.py:3896-3935` | ok | controls and limits | 79.40 | here: blind = first pass |
| `test_part_a_a_limit_that_went_through_still_latches_until_its_limits_change` | R2 |  | yes | _controls_gate `seldon/commands/dispatch.py:3896-3899` | ok | controls and limits | 67.30 | here: blind = first pass |
| `test_part_a_the_controls_command_writes_the_state_a_pass_reads` | W |  | no | _record_limits `seldon/commands/dispatch.py:3862-3883` | ok | controls and limits | 60.28 | here: blind = first pass |
| `test_part_a_the_fingerprint_covers_the_code_that_enforces_the_limits` | R1 |  | yes | enforcing_code_digest; limits_spec; spec_fingerprint `seldon/core/controls.py:1402-1424` | ok | controls and limits | 0.01 | here: adjudicated (A) |
| `test_part_a_the_guard_refuses_the_spellings_the_probe_got_past[Bash-tool_input0]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_the_guard_refuses_the_spellings_the_probe_got_past[Bash-tool_input1]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_the_guard_refuses_the_spellings_the_probe_got_past[Bash-tool_input2]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_the_guard_refuses_the_spellings_the_probe_got_past[Bash-tool_input3]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_part_a_the_guard_refuses_the_spellings_the_probe_got_past[Bash-tool_input4]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_the_guard_refuses_the_spellings_the_probe_got_past[Bash-tool_input5]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_the_guard_refuses_the_spellings_the_probe_got_past[Grep-tool_input6]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_the_guard_refuses_the_spellings_the_probe_got_past[Glob-tool_input7]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_the_guard_refuses_the_spellings_the_probe_got_past[Glob-tool_input8]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_part_a_the_guard_refuses_the_spellings_the_probe_got_past[Read-tool_input9]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_part_a_the_guard_lets_the_parents_other_files_through[Read-tool_input0]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_the_guard_lets_the_parents_other_files_through[Bash-tool_input1]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_the_guard_lets_the_parents_other_files_through[Bash-tool_input2]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_the_guard_lets_the_parents_other_files_through[Grep-tool_input3]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_the_guard_lets_the_parents_other_files_through[Bash-tool_input4]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_the_probe_spellings_are_planted_controls` | R1 | W-adapter | no | planted_requests; guard_controls `seldon/core/controls.py:1167-1237; seldon/core/controls.py:1240-1267` | ok | controls and limits | 59.92 | here: adjudicated (B) |
| `test_part_a_a_guard_that_misses_one_spelling_fails_its_control` | R1 | W-adapter | no | try_limits; _went_wrong `seldon/core/controls.py:1389-1393; seldon/core/controls.py:1427-1446` | ok | controls and limits | 5.29 | here: adjudicated (B) |
| `test_part_a_a_failed_mints_stderr_never_reaches_the_recorded_event` | R1 |  | yes | record `seldon/core/hive.py:232` | ok | controls and limits | 0.06 | here: blind = first pass |

## tests/test_dispatch_own_record.py (14 tests, 225.3 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_finished_dispatch_leaves_the_event_store_clean` | W |  | no | _record_own_lines `seldon/commands/dispatch.py:625` | ok | check-in (stations) | 34.11 | here: blind = first pass |
| `test_the_record_commit_names_the_event_type_and_the_task` | R1 | W | no | _event_store_message `seldon/core/reconcile.py:431-439` | ok | sweep and reconcile | 34.69 | here: blind = first pass |
| `test_the_launch_lines_are_committed_before_the_session_starts` | W |  | no | _record_own_lines `seldon/commands/dispatch.py:625` | ok | launch | 34.30 | here: blind = first pass |
| `test_a_pass_after_a_finished_dispatch_creates_the_due_cadence_instance` | W | R2 | no | classify `seldon/core/reconcile.py:302-428` | ok | sweep and reconcile | 38.94 | here: blind = first pass |
| `test_a_line_left_by_an_earlier_pass_is_committed_by_the_next` | R2 | W | no | appended_rows `seldon/core/reconcile.py:177-197,354-357` | ok | sweep and reconcile | 6.46 | here: blind = first pass |
| `test_a_line_somebody_else_wrote_is_committed_by_the_reconciler` | R1 | R2,W | no | _event_store_message; classify admission `seldon/core/reconcile.py:431-439; seldon/core/reconcile.py:353-357` | ok | sweep and reconcile | 6.01 | here: adjudicated (B) |
| `test_nothing_outside_the_store_is_ever_staged_or_committed` | R2 | W,W-adapter | no | classify `seldon/core/reconcile.py:426-427` | ok | sweep and reconcile | 7.59 | here: blind = first pass |
| `test_a_rewritten_store_is_not_committed` | R2 | W | no | appended_rows `seldon/core/reconcile.py:183-188` | ok | sweep and reconcile | 6.03 | here: adjudicated (B) |
| `test_no_commit_is_made_while_another_process_holds_the_lease` | W |  | no | Lease `seldon/core/dispatch.py:2664` | ok | standing conditions and streaks | 3.92 | here: blind = first pass |
| `test_the_dispatcher_pushes_what_it_commits` | W |  | no | _push -> push_if_ahead `seldon/commands/dispatch.py:740-756; seldon/core/dispatch.py:2130-2153` | ok | sweep and reconcile | 27.13 | here: adjudicated (A) |
| `test_a_failed_push_is_reported_is_not_a_refusal_and_is_retried_next_pass` | R2 | W,W-adapter | no | _push wording; push_if_ahead `seldon/commands/dispatch.py:748-754; seldon/core/dispatch.py:2147-2152` | ok | other | 9.37 | here: adjudicated (neither) |
| `test_a_branch_with_no_upstream_is_reported_and_not_an_error` | R2 | W,W-adapter | no | _push; push_if_ahead `seldon/commands/dispatch.py:753-754; seldon/core/dispatch.py:2138-2141` | corrected: seldon/commands/dispatch.py:753 lies in _push (740-756); named function at `seldon/core/dispatch.py:2130 (push_if_ahead)` | other | 5.18 | here: adjudicated (neither) |
| `test_two_quiet_passes_make_no_commit_and_no_event` | W |  | no | - | no function named (a pass, a pin, or "same" as the row above) | sweep and reconcile | 7.00 | here: blind = first pass |
| `test_a_blocked_cadence_names_the_paths_that_dirty_the_tree` | R2 |  | yes | cadence blocked evidence `seldon/commands/dispatch.py:1928-1937` | no function named (a pass, a pin, or "same" as the row above) | eligibility | 4.53 | here: blind = first pass |

## tests/test_dispatch_stuck_and_journal.py (17 tests, 195.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_pass_commits_an_uncommitted_desktop_line_and_dispatches` | W |  | no | _reconcile -> reconcile `seldon/commands/dispatch.py:466; seldon/core/reconcile.py:459` | ok | sweep and reconcile | 27.18 | here: adjudicated (A) |
| `test_an_uncommitted_cc_line_is_reconciled_and_the_task_launches` | R2 | W | no | reconcile `seldon/core/reconcile.py:459` | ok | sweep and reconcile | 27.20 | here: blind = first pass |
| `test_an_mcp_write_tool_commits_its_own_append` | R2 | W | no | commit_journal_append `seldon/core/dispatch.py:2296-2347` | ok | other: desktop commit | 11.39 | here: adjudicated (B) |
| `test_an_mcp_write_tool_defers_while_a_lease_is_held` | R2 |  | yes | _commit_append `seldon/mcp_server.py:208` | ok | other: desktop commit | 7.72 | here: blind = first pass |
| `test_a_project_with_no_dispatch_block_is_left_alone` | R2 |  | yes | _commit_append `seldon/mcp_server.py:208` | ok | other: desktop commit | 4.57 | here: blind = first pass |
| `test_three_identical_refusals_produce_one_event_and_one_notification` | R1 | W | no | advance_stuck `seldon/core/dispatch.py:2523` | ok | standing conditions and streaks | 10.45 | here: blind = first pass |
| `test_a_fourth_pass_produces_nothing` | R1 | W | no | advance_stuck `seldon/core/dispatch.py:2523` | ok | standing conditions and streaks | 12.37 | here: adjudicated (B) |
| `test_it_is_silent_below_the_threshold` | R1 |  | yes | advance_stuck `seldon/core/dispatch.py:2523` | ok | standing conditions and streaks | 9.67 | here: adjudicated (A) |
| `test_a_cleared_then_recurring_refusal_alarms_again` | R1 | W | no | advance_stuck `seldon/core/dispatch.py:2523` | ok | standing conditions and streaks | 40.60 | here: blind = first pass |
| `test_the_refusal_line_names_the_dirty_paths` | R1 |  | yes | _refusal_lines, _dirty_paths `seldon/commands/dispatch.py:2440-2472,2608` | ok | eligibility | 8.12 | here: adjudicated (A) |
| `test_a_dry_run_writes_no_streak_and_no_event` | R2 |  | yes | _stuck `seldon/commands/dispatch.py:2630` | ok | standing conditions and streaks | 9.67 | here: adjudicated (A) |
| `test_the_streak_rule_is_pure_and_re_arms` | R1 |  | yes | advance_stuck `seldon/core/dispatch.py:2523` | ok | standing conditions and streaks | 0.02 | here: blind = first pass |
| `test_the_threshold_comes_from_the_config_and_is_validated` | R1 |  | yes | load_dispatch_config (reads seldon.yaml) `seldon/core/dispatch.py:1276-1281` | ok | controls and limits | 2.24 | here: blind = first pass |
| `test_the_default_is_three_when_the_key_is_absent` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200` | ok | controls and limits | 1.84 | here: blind = first pass |
| `test_a_detached_clean_checkout_alarms_as_wrong_branch_with_the_branch_named` | R1 | W | no | c7_reason `seldon/core/dispatch.py:3533-3546` | ok | standing conditions and streaks | 9.34 | here: blind = first pass |
| `test_a_dirty_tree_alarms_on_the_first_pass_and_the_body_names_the_dirt` | R1 | R2,W | no | stuck_threshold, advance_stuck; message in _stuck `seldon/core/dispatch.py:2493-2496,2523; seldon/commands/dispatch.py:2…` | ok | standing conditions and streaks | 5.93 | here: adjudicated (B) |
| `test_go_renders_the_last_pass_refusal_lines` | R2 | W | no | _get_dispatch_section `seldon/commands/go.py:975,1066-1082` | ok | check-in (stations) | 7.37 | here: adjudicated (B) |

## tests/test_cadence_pass.py (12 tests, 180.9 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_due_period_renders_registers_commits_and_the_task_is_then_eligible` | W |  | no | _cadence `seldon/commands/dispatch.py:1893` | ok | other: registration and filing | 29.66 | here: blind = first pass |
| `test_the_rendered_instance_is_a_candidate_and_passes_c5_by_its_cadence_declaration` | R1 | W | no | network_declared_none `seldon/core/dispatch.py:1732` | ok | eligibility | 29.47 | here: blind = first pass |
| `test_a_second_pass_in_the_same_period_creates_nothing` | R2 | W | no | _cadence `seldon/commands/dispatch.py:1911` | ok | other: registration and filing | 36.14 | here: adjudicated (B) |
| `test_a_hand_cleared_last_instance_still_creates_nothing` | R2 | W | no | _cadence (row instance from existing_instance) `seldon/commands/dispatch.py:1911;seldon/core/cadence.py:298` | ok | other: registration and filing | 36.26 | here: adjudicated (B) |
| `test_a_period_that_is_not_due_creates_nothing_and_writes_no_event` | R1 | W | no | is_due `seldon/core/cadence.py:228` | ok | other: registration and filing | 5.53 | here: blind = first pass |
| `test_a_dirty_tree_is_due_and_creates_nothing` | R2 |  | yes | _cadence `seldon/commands/dispatch.py:1914-1925` | ok | other: registration and filing | 6.76 | here: blind = first pass |
| `test_a_disabled_dispatcher_evaluates_no_cadence_at_all` | R2 |  | yes | dispatch_once `seldon/commands/dispatch.py:1026-1035` | ok | controls and limits | 2.18 | here: blind = first pass |
| `test_a_stop_file_stops_the_cadence_too` | R2 |  | yes | dispatch_once `seldon/commands/dispatch.py:1026-1035` | ok | standing conditions and streaks | 2.53 | here: blind = first pass |
| `test_a_template_that_cites_no_design_note_is_refused_and_the_instance_is_removed` | R1 | R2,W | no | references_a_design_note `seldon/core/governed.py:1557` | ok | other: registration and filing | 5.79 | here: adjudicated (neither) |
| `test_a_missing_template_creates_nothing_and_says_so` | R2 |  | yes | _create_instance `seldon/commands/dispatch.py:1968-1971` | ok | other: registration and filing | 5.37 | here: blind = first pass |
| `test_status_reports_the_cadence_and_writes_nothing` | R2 | W | no | dispatch_status `seldon/commands/dispatch.py:956-962` | ok | other: registration and filing | 8.73 | here: adjudicated (B) |
| `test_a_period_before_the_start_boundary_creates_nothing` | R1 | W | no | is_due `seldon/core/cadence.py:228` | ok | other: registration and filing | 12.51 | here: blind = first pass |

## tests/test_sel098_kept_hold.py (13 tests, 180.5 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_merge_meeting_a_held_path_waits_until_the_hold_is_gone` | R1 |  | yes | `core.optimistic.KeptHold.wait` :356, `meets` :319 | ok | merge decision | 0.01 | adopted from SEL-183 (not part of the first pass) |
| `test_a_merge_proceeds_after_kept_hold_s_and_records_the_lapse_with_the_paths` | R1 |  | yes | `KeptHold.wait` :356, `record` :384 | ok | merge decision | 0.01 | adopted from SEL-183 (not part of the first pass) |
| `test_a_merge_with_no_common_path_or_only_a_union_ledger_in_common_is_not_held` | R1 |  | yes | `optimistic.meets` :319, `edge_writes.non_union` :126 | ok | merge decision | 0.00 | adopted from SEL-183 (not part of the first pass) |
| `test_a_kept_branch_holds_its_non_union_paths_measured_as_the_edge_audit_measures_them` | W-adapter |  | no | `core.edge_writes.measured_writes` :95 (git merge-base/diff), `optimistic.held_paths` :294 | ok | merge decision | 0.64 | adopted from SEL-183 (not part of the first pass) |
| `test_an_ended_holder_holds_nothing[completed]` | R2 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | merge decision | 0.69 | adopted from SEL-183 (not part of the first pass) |
| `test_an_ended_holder_holds_nothing[verified]` | R2 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | merge decision | 0.55 | adopted from SEL-183 (not part of the first pass) |
| `test_an_ended_holder_holds_nothing[superseded]` | R2 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | merge decision | 0.47 | adopted from SEL-183 (not part of the first pass) |
| `test_an_ended_holder_holds_nothing[withdrawn]` | R2 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | merge decision | 0.73 | adopted from SEL-183 (not part of the first pass) |
| `test_an_ended_holder_holds_nothing[rejected]` | R2 |  | yes | `core/optimistic.py:306-316 in held_paths` | ok | merge decision | 0.66 | adopted from SEL-183 (not part of the first pass) |
| `test_a_holder_that_landed_or_whose_branch_is_gone_holds_nothing` | R2 |  | yes | `held_paths` :306-316 | ok | merge decision | 0.61 | adopted from SEL-183 (not part of the first pass) |
| `test_a_merge_meeting_a_held_path_waits_then_proceeds_and_records_the_lapse` | W |  | no | `_merge` :2181-2187, merge record :2357-2359 | ok | merge decision | 74.36 | adopted from SEL-183 (not part of the first pass) |
| `test_a_waiting_merge_proceeds_as_soon_as_the_holder_ends` | W |  | no | `_kept_hold` :2374 in `_merge` :2181-2187 → `OP.KeptHold.wait` | ok | merge decision | 57.77 | adopted from SEL-183 (not part of the first pass) |
| `test_the_holders_redrive_goes_first_among_launches` | R1 |  | yes | `core.dispatch.fifo` :3549 with `first` from `core.optimistic.redrive_first` :326 (optimi… | ok | merge decision | 44.03 | adopted from SEL-183 (not part of the first pass) |

## tests/test_sel098_optimistic_launch.py (18 tests, 161.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_concurrency_defaults_to_declared_and_reads_no_register` | R1 |  | yes | load_settings `seldon/core/optimistic.py:104` | ok | launch planning | 0.02 | here: blind = first pass |
| `test_optimistic_is_refused_at_load_without_a_record_naming_the_record_it_needs` | R1 |  | yes | load_settings `seldon/core/optimistic.py:104` | ok | launch planning | 0.01 | here: blind = first pass |
| `test_a_record_that_does_not_say_what_r45_asks_opts_nothing_in_and_is_named[proj opts in to optimistic dispatch; ledgers merge=union-2026-12…` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_a_record_that_does_not_say_what_r45_asks_opts_nothing_in_and_is_named[The project opts in to `dispatch.concurrency: optimistic`; its b…` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_record_that_does_not_say_what_r45_asks_opts_nothing_in_and_is_named[The project opts in to `dispatch.concurrency: optimistic`; its b…` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_a_record_that_does_not_say_what_r45_asks_opts_nothing_in_and_is_named[The project opts in to `dispatch.concurrency: optimistic`; its b…` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_a_record_that_does_not_say_what_r45_asks_opts_nothing_in_and_is_named[baseline: last 7 days: 0 finish(es), 0 blocked on overlapping wr…` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_a_record_for_another_project_or_another_ruling_opts_nothing_in` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_optimistic_loads_with_its_record_and_the_hold_keys_are_validated` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200` | ok | controls and limits | 0.03 | here: blind = first pass |
| `test_the_reading_counts_rebase_conflicts_and_regate_reds_on_overlap_only` | R1 |  | yes | reading `seldon/core/optimistic.py:144` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_status_shows_declared_and_under_optimistic_the_reading_against_the_baseline` | R1 |  | yes | state `seldon/core/optimistic.py:246` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_planner_two_undeclared_tasks_launch_together_under_optimistic_and_one_at_a_time_declared` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_planner_under_optimistic_exclusive_yes_still_runs_alone_and_touches_still_defers` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_planner_a_writes_edge_still_holds_two_undeclared_tasks_apart_under_optimistic` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_fifo_puts_a_kept_branchs_redrive_first_and_is_unchanged_without_one` | R1 |  | yes | fifo `seldon/core/dispatch.py:3549` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_two_undeclared_tasks_launch_together_under_optimistic_and_both_merge` | W |  | no | - | no function named (a pass, a pin, or "same" as the row above) | launch | 64.91 | here: blind = first pass |
| `test_the_same_two_tasks_under_declared_run_one_at_a_time` | R1 | W | no | plan_launches `seldon/core/dispatch.py:776-785` | ok | launch planning | 29.99 | here: adjudicated (A) |
| `test_under_optimistic_a_writes_edge_still_holds_two_undeclared_tasks_apart` | R1 | W | no | plan_launches `seldon/core/dispatch.py:746-753` | ok | launch planning | 66.06 | here: adjudicated (A) |

## tests/test_sel076_part_a.py (153 tests, 155.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_sel076_part_a_the_reported_forms_are_no_evidence[pytest --version-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[pytest --version-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[pytest --co -q-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[pytest --co -q-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[pytest-watch-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[pytest-watch-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[bash x.sh -c pytest-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[bash x.sh -c pytest-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[sh -c "cd .. && pytest"-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[sh -c "cd .. && pytest"-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[grep -e x cc_tasks/2026-11-30_x_RESULT.md-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_reported_forms_are_no_evidence[grep -e x cc_tasks/2026-11-30_x_RESULT.md-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --version-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --version-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --co -q-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --co -q-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest-watch-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest-watch-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[bash x.sh -c pytest-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[bash x.sh -c pytest-seldon_declared]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 4.38 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c "cd .. && pytest"-default]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 5.11 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c "cd .. && pytest"-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.03 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[grep -e x cc_tasks/2026-11-30_x_RESULT.md-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[grep -e x cc_tasks/2026-11-30_x_RESULT.md-seldon_decla…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -q -p no:cacheprovider-default]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 5.61 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -q -p no:cacheprovider-seldon_declared]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 8.33 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -m pytest tests/ -q -p no:ca…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 5.91 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -m pytest tests/ -q -p no:ca…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 7.04 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[python -m pytest tests/ -qx -p no:cacheprovider-defaul…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 6.22 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[python -m pytest tests/ -qx -p no:cacheprovider-seldon…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 5.91 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[env PYTHONPATH=. /opt/anaconda3/bin/python -m pytest t…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 10.33 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[env PYTHONPATH=. /opt/anaconda3/bin/python -m pytest t…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 5.16 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -m dotenv -f .env run -- env…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -m dotenv -f .env run -- env…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest tests/ -q -…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 11.29 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest tests/ -q -…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 11.44 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[bash -o pipefail -c '/opt/anaconda3/bin/python -m pyte…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 7.30 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[bash -o pipefail -c '/opt/anaconda3/bin/python -m pyte…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 6.56 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -q -p no:cacheprovider -o console_output…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 5.92 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -q -p no:cacheprovider -o console_output…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 6.89 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate run-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate run-seldon_declared]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 7.40 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate run --full-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.02 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate run --full-seldon_declared]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 10.08 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -q --collect-only -p no:cacheprovider-de…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -q --collect-only -p no:cacheprovider-se…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ --fixtures -p no:cacheprovider-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ --fixtures -p no:cacheprovider-seldon_de…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --markers -p no:cacheprovider-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --markers -p no:cacheprovider-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest -V-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest -V-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest -qV-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest -qV-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest -hq-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.03 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest -hq-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --help-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --help-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ --setup-plan -p no:cacheprovider-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ --setup-plan -p no:cacheprovider-seldon_…` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 5.54 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ --setup-only -p no:cacheprovider-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ --setup-only -p no:cacheprovider-seldon_…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --cache-show -p no:cacheprovider-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --cache-show -p no:cacheprovider-seldon_declare…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider -o addopts=--co-defa…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider -o addopts=--co-seld…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider --override-ini addop…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider --override-ini addop…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[env PYTEST_ADDOPTS=--co pytest tests/ -p no:cacheprovi…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[env PYTEST_ADDOPTS=--co pytest tests/ -p no:cacheprovi…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest {green}/tests -q -p no:cacheprovider-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest {green}/tests -q -p no:cacheprovider-seldon_dec…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest ../../green/proj/tests -q -p no:cacheprovider-d…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest ../../green/proj/tests -q -p no:cacheprovider-s…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/../../../green/proj/tests -q -p no:cachep…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/../../../green/proj/tests -q -p no:cachep…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[env -C ../../green/proj /opt/anaconda3/bin/python -m p…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[env -C ../../green/proj /opt/anaconda3/bin/python -m p…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --rootdir={green} {green}/tests -q -p no:cachep…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --rootdir={green} {green}/tests -q -p no:cachep…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate plan-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate plan-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate main-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate main-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate run --help-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.02 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate run --help-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon verify-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon verify-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.03 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[true && pytest tests/-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[true && pytest tests/-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[echo ok && seldon verify-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[echo ok && seldon verify-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[grep -q pytest cc_tasks/2026-11-30_x_RESULT.md-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[grep -q pytest cc_tasks/2026-11-30_x_RESULT.md-seldon_…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider \|\| true-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider \|\| true-seldon_dec…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest tests/ -p n…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest tests/ -p n…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c 'true && /opt/anaconda3/bin/python -m pytest tes…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c 'true && /opt/anaconda3/bin/python -m pytest tes…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest tests/ -p n…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest tests/ -p n…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.02 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c 'PYTEST_ADDOPTS=--co /opt/anaconda3/bin/python -…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c 'PYTEST_ADDOPTS=--co /opt/anaconda3/bin/python -…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest $(echo --co…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest $(echo --co…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[test -f cc_tasks/2026-11-30_x_RESULT.md-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[test -f cc_tasks/2026-11-30_x_RESULT.md-seldon_declare…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[cat cc_tasks/2026-11-30_x_RESULT.md-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[cat cc_tasks/2026-11-30_x_RESULT.md-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[make test-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[make test-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -c 'print(1)'-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -c 'print(1)'-seldon_declare…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: by JUnit seconds (see notes) |
| `test_sel076_part_a_the_corpus_holds_accepted_forms_under_each_template_set` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_sel076_part_a_the_refused_forms_pass_on_the_red_tree_or_run_none_of_it[pytest --version]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.26 | here: blind = first pass |
| `test_sel076_part_a_the_refused_forms_pass_on_the_red_tree_or_run_none_of_it[pytest --co -q]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 2.68 | here: blind = first pass |
| `test_sel076_part_a_the_refused_forms_pass_on_the_red_tree_or_run_none_of_it[seldon gate plan]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.35 | here: blind = first pass |
| `test_sel076_part_a_the_refused_forms_pass_on_the_red_tree_or_run_none_of_it[pytest {green}/tests -q]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 3.81 | here: blind = first pass |
| `test_sel076_part_a_the_refused_forms_pass_on_the_red_tree_or_run_none_of_it[sh -c "cd .. && pytest"]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_refused_forms_pass_on_the_red_tree_or_run_none_of_it[env PYTEST_ADDOPTS=--co pytest tests/]` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 3.69 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTH…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k …` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[python -m pytest tests/ -q -p no:cacheprovider -n 6-True]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[pytest tests/x.py::test_y -q-True]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[pytest tests/ -k 'a or b' -m 'not slow' -W error -r a-True]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[pytest tests/ -k 'a or b' -c pytest.ini-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[pytest tests/ -c /dev/null-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[pytest tests/ -pno:cacheprovider-True]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[pytest tests/ --rootdir=..-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[pytest tests/ --pyargs seldon-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[pytest tests/ --fixtures-per-test-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[pytest -- --co-True]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[seldon gate run --task abc-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[seldon gate run --version-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[seldon gate-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[pytestx tests/-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[/usr/local/bin/pytest tests/-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[env -S 'pytest tests/'-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[env --chdir=.. pytest tests/-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[env -i PATH=/usr/bin pytest tests/-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[env -i NEO4J_URI=x pytest tests/-True]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[env -i FOO=1 pytest tests/-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word[dotenv list-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_a_launcher_the_reading_cannot_follow_is_read_as_itself` | R1 |  | yes | executed_command; _shell_string `seldon/commands/dispatch_worktree.py:1589; seldon/commands/dispatch_w…` | ok | merge decision | 0.02 | here: blind = first pass |
| `test_sel076_part_a_evidence_commands_default_and_validation` | R1 |  | yes | load_evidence_commands (and load_dispatch_config reading the block) `seldon/core/dispatch.py:1099` | ok | merge decision | 4.16 | here: blind = first pass |
| `test_sel076_part_a_the_retired_regular_expressions_key_is_refused_loud` | R1 |  | yes | load_dispatch_config (reads dispatch block) `seldon/core/dispatch.py:1200` | ok | merge decision | 2.09 | here: blind = first pass |
| `test_sel076_part_a_seldon_declares_its_gate_not_its_graph_check` | R1 |  | yes | pin: seldon.yaml dispatch.evidence_commands via load_evidence_commands `seldon/core/dispatch.py:1099` | ok | merge decision | 0.10 | here: blind = first pass |
| `test_sel076_part_a_the_gate_reading_counts_only_allow_listed_passing_checks` | R2 |  | yes | _gate_reading (counting inline over the store) `seldon/commands/dispatch.py:2381` | ok | merge decision | 0.09 | here: blind = first pass |
| `test_sel076_part_a_a_line_read_from_a_gate_recorded_event_is_recorded_as_that_event` | R1 | R2 | yes | merge_completion; evidence_refusal (coverage and _read_lines are the effectful claim) `seldon/core/completion_gate.py:331; seldon/core/gate_record.py:230; s…` | ok | merge decision | 0.22 | here: blind = first pass |
| `test_sel076_part_a_a_line_the_ledger_holds_is_still_a_ledger_commit` | R1 | R2 | yes | merge_completion; coverage (git inline) `seldon/core/completion_gate.py:331; seldon/core/gate_record.py:230` | ok | merge decision | 0.51 | here: blind = first pass |
| `test_sel076_part_a_a_read_line_naming_no_event_is_refused_as_evidence` | R1 |  | yes | evidence_refusal `seldon/core/completion_gate.py:313` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel076_part_a_the_research_domain_names_the_new_kind` | R1 |  | yes | - `seldon/domain/research.yaml:270` | no function named (a pass, a pin, or "same" as the row above) | merge decision | 0.09 | here: blind = first pass |

## tests/test_sel097_writes_edge_dispatch.py (18 tests, 154.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_planner_a_writes_pair_never_launches_together_and_the_first_in_fifo_goes` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694-749` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_planner_either_may_go_first` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694-749` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_planner_a_running_partner_holds_the_other_back_in_either_direction[a]` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694-749` | ok | launch planning | 0.01 | here: blind = first pass |
| `test_planner_a_running_partner_holds_the_other_back_in_either_direction[b]` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694-749` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_planner_without_the_edge_the_same_two_launch_together` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694-749` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_planner_a_waiting_partner_holds_nothing_back` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694 (writes branch :745-749)` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_planner_a_lane_slot_cannot_run_a_pair_together` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694-749` | ok | launch planning | 0.01 | here: blind = first pass |
| `test_c2_skips_only_a_writes_edge[writes-False]` | R1 |  | yes | c2_criterion `seldon/core/dispatch.py:3275-3293` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_c2_skips_only_a_writes_edge[reads-True]` | R1 |  | yes | c2_criterion `seldon/core/dispatch.py:3275-3293` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_c2_skips_only_a_writes_edge[order-True]` | R1 |  | yes | c2_criterion `seldon/core/dispatch.py:3275-3293` | ok | launch planning | 0.01 | here: blind = first pass |
| `test_c2_skips_only_a_writes_edge[None-True]` | R1 |  | yes | c2_criterion `seldon/core/dispatch.py:3275-3293` | ok | launch planning | 0.01 | here: blind = first pass |
| `test_c2_for_a_task_with_no_writes_edge_records_what_it_did_before` | R1 |  | yes | c2_criterion `seldon/core/dispatch.py:3275` | ok | eligibility | 0.01 | here: blind = first pass |
| `test_met_compares_non_union_paths_and_says_why_a_side_is_unmeasured` | R1 |  | yes | met `seldon/core/edge_writes.py:133` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_a_writes_pair_declared_disjoint_never_runs_at_once_and_the_merge_records_the_meet` | R1 | W | no | plan_launches `seldon/core/dispatch.py:694-749;seldon/core/edge_writes.py:133` | ok | launch planning | 26.11 | here: blind = first pass |
| `test_the_successor_of_a_writes_edge_may_go_first_and_holds_its_predecessor_while_it_runs` | R1 | W | no | plan_launches `seldon/core/dispatch.py:694-749;seldon/core/dispatch.py:3275` | ok | launch planning | 31.37 | here: blind = first pass |
| `test_an_unkinded_order_or_reads_edge_holds_its_successor_on_c2_as_before[None]` | R1 | W | no | c2_criterion `seldon/core/dispatch.py:3275-3293` | ok | launch planning | 31.36 | here: blind = first pass |
| `test_an_unkinded_order_or_reads_edge_holds_its_successor_on_c2_as_before[order]` | R1 | W | no | c2_criterion `seldon/core/dispatch.py:3275-3293` | ok | launch planning | 29.97 | here: blind = first pass |
| `test_an_unkinded_order_or_reads_edge_holds_its_successor_on_c2_as_before[reads]` | R1 | W | no | c2_criterion `seldon/core/dispatch.py:3275-3293` | ok | launch planning | 35.12 | here: blind = first pass |

## tests/test_sel024_gate_record.py (24 tests, 135.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_absent_or_none_asks_for_no_record` | R1 |  | yes | `GR.parse` :115 | ok | gate plan and record | 0.00 | adopted from SEL-183 (not part of the first pass) |
| `test_a_malformed_declaration_refuses_at_load[yes-mapping]` | R1 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 1.72 | adopted from SEL-183 (not part of the first pass) |
| `test_a_malformed_declaration_refuses_at_load[bad1-missing]` | R1 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 1.83 | adopted from SEL-183 (not part of the first pass) |
| `test_a_malformed_declaration_refuses_at_load[bad2-repository-relative]` | R1 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 1.66 | adopted from SEL-183 (not part of the first pass) |
| `test_a_malformed_declaration_refuses_at_load[bad3-positive]` | R1 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 2.17 | adopted from SEL-183 (not part of the first pass) |
| `test_a_malformed_declaration_refuses_at_load[bad4-requires]` | R1 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 2.30 | adopted from SEL-183 (not part of the first pass) |
| `test_a_malformed_declaration_refuses_at_load[bad5-unrunnable_exits]` | R1 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 2.11 | adopted from SEL-183 (not part of the first pass) |
| `test_a_malformed_declaration_refuses_at_load[bad6-unknown]` | R1 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 1.77 | adopted from SEL-183 (not part of the first pass) |
| `test_a_malformed_declaration_refuses_at_load[bad7-branch_line]` | R1 |  | yes | `core.gate_record.parse` :115 via `load_dispatch_config` :1200 | ok | gate plan and record | 1.63 | adopted from SEL-183 (not part of the first pass) |
| `test_a_declaration_loads_and_parses_again_unchanged` | R1 |  | yes | `GR.parse` :115 | ok | gate plan and record | 2.05 | adopted from SEL-183 (not part of the first pass) |
| `test_a_pass_line_covers_the_commit_it_names_and_the_ledger_commit_on_top` | R2 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 0.74 | adopted from SEL-183 (not part of the first pass) |
| `test_a_code_change_after_the_record_is_a_tree_nobody_recorded` | R2 |  | yes | same | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 0.60 | adopted from SEL-183 (not part of the first pass) |
| `test_declared_tree_paths_scope_what_a_pass_covers` | R2 |  | yes | `core/gate_record.py:245-258 in coverage` | ok | gate plan and record | 0.71 | adopted from SEL-183 (not part of the first pass) |
| `test_a_newer_fail_for_the_same_tree_is_not_a_pass` | R2 |  | yes | same (newest line decides, :247) | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 0.48 | adopted from SEL-183 (not part of the first pass) |
| `test_a_line_naming_an_unknown_commit_covers_nothing` | R2 |  | yes | same (`diff is None` → skip, :249) | no function named (a pass, a pin, or "same" as the row above) | gate plan and record | 0.31 | adopted from SEL-183 (not part of the first pass) |
| `test_a_gate_with_ruff_absent_is_unrunnable_and_names_it` | R2 |  | yes | `core/gate_record.py:291-295, 318-320 in run` | ok | gate plan and record | 0.04 | adopted from SEL-183 (not part of the first pass) |
| `test_a_missing_module_and_a_declared_exit_are_unrunnable` | R2 |  | yes | `core/gate_record.py:307-321 in run` | ok | gate plan and record | 0.26 | adopted from SEL-183 (not part of the first pass) |
| `test_fixture_a_tip_with_a_record_merges` | W |  | no | `_ensure_record` :2521 → `record_pass` :2454 → `GR.commit_ledger` :325 | ok | gate plan and record | 16.74 | adopted from SEL-183 (not part of the first pass) |
| `test_fixture_branch_line_discard_merges_the_recorded_commit_and_no_line` | W |  | no | `record_pass` :2491-2495 (`branch_line: discard`), `GR.coverage` with `read` lines | ok | gate plan and record | 18.05 | adopted from SEL-183 (not part of the first pass) |
| `test_fixture_a_tip_without_a_record_is_refused[fail-recorded_fail]` | R2 | W | no | `commands/dispatch_worktree.py:2521-2547 in _ensure_record` | ok | gate plan and record | 13.14 | adopted from SEL-183 (not part of the first pass) |
| `test_fixture_a_tip_without_a_record_is_refused[none-no_line]` | R2 | W | no | `_ensure_record` :2541-2544 | ok | gate plan and record | 10.73 | adopted from SEL-183 (not part of the first pass) |
| `test_fixture_a_gate_with_ruff_absent_is_gate_unrunnable_and_opens_a_huddle` | R2 |  | yes | `record_pass` :2486-2489 and :2503-2510 (unrunnable → no commit, huddle); `_ensure_record… | ok | gate plan and record | 10.99 | adopted from SEL-183 (not part of the first pass) |
| `test_no_declaration_merges_as_today` | R2 |  | yes | `dispatch_worktree.py:2238-2245 in _merge` (`if gr:`) | ok | gate plan and record | 14.34 | adopted from SEL-183 (not part of the first pass) |
| `test_fixture_a_regate_whose_gate_outlasts_lock_wait_does_not_refuse_a_concurrent_filing` | W | R2 | no | `record_ready_under_lock` :2550, `record_pending` :2576, `record_pass` :2454 | ok | gate plan and record | 31.30 | adopted from SEL-183 (not part of the first pass) |

## tests/test_sel013r_answers_files_its_return.py (28 tests, 119.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_answers_grammar_is_one_qualified_ref[hazbrief-mcp:HB-37-hazbrief-mcp-HB-37]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_the_answers_grammar_is_one_qualified_ref[`squiddy:2026-10-27_SQ-089_x`.-squiddy-2026-10-27_SQ-089_x]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_the_answers_grammar_is_one_qualified_ref[seldon:abcdef12-seldon-abcdef12]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_an_answers_value_that_is_not_one_qualified_ref_is_refused[HB-37]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_an_answers_value_that_is_not_one_qualified_ref_is_refused[]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_an_answers_value_that_is_not_one_qualified_ref_is_refused[:HB-37]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_an_answers_value_that_is_not_one_qualified_ref_is_refused[squiddy:]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_an_absent_answers_header_is_nothing` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_the_static_checks_refuse_a_bad_or_repeated_answers_header` | R1 |  | yes | static_checks `seldon/core/dispatch.py:1792` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_registration_resolves_the_filing_in_the_consumer_graph_and_records_it[HB-37]` | R2 | W | no | resolve_answers `seldon/core/returns.py:190` | ok | other: registration and filing | 6.49 | here: blind = first pass |
| `test_registration_resolves_the_filing_in_the_consumer_graph_and_records_it[2026-10-27_HB-37_a_filing_into_the_producer]` | R2 | W | no | resolve_answers `seldon/core/returns.py:190` | ok | other: registration and filing | 4.58 | here: blind = first pass |
| `test_registration_resolves_the_filing_in_the_consumer_graph_and_records_it[id]` | R2 | W | no | resolve_answers `seldon/core/returns.py:190` | ok | other: registration and filing | 4.02 | here: blind = first pass |
| `test_registration_refuses_an_unresolvable_filing_and_writes_nothing[consumer:HB-99]` | R2 | W | no | register_task_file `seldon/commands/cc.py:1394` | ok | other: registration and filing | 3.85 | here: blind = first pass |
| `test_registration_refuses_an_unresolvable_filing_and_writes_nothing[nowhere:HB-37]` | R2 | W | no | register_task_file `seldon/commands/cc.py:1394` | ok | other: registration and filing | 4.49 | here: blind = first pass |
| `test_the_consumer_section_carries_its_headers_and_ends_at_the_next_heading` | R1 |  | yes | consumer_section `seldon/core/returns.py:430` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_a_heading_for_another_consumer_is_not_this_ones` | R1 |  | yes | consumer_section `seldon/core/returns.py:430` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_the_retired_paste_heading_still_reads_as_the_section` | R1 |  | yes | consumer_section `seldon/core/returns.py:430` | ok | other: completion and returns | 0.02 | here: blind = first pass |
| `test_fixture_an_answering_task_is_refused_then_returned_then_completed` | R2 | W | no | completion_refusal; find_return `seldon/core/returns.py:388-407; seldon/core/returns.py:338` | ok | other: completion and returns | 5.96 | here: adjudicated (B) |
| `test_the_mcp_complete_refuses_and_then_completes_by_the_same_gate` | R2 | W | no | completion_refusal `seldon/core/returns.py:388-407` | ok | other: completion and returns | 16.82 | here: adjudicated (B) |
| `test_re_running_cc_return_reports_the_return_and_writes_no_second` | R2 | W | no | write_return `seldon/core/returns.py:783-792` | ok | other: completion and returns | 6.47 | here: adjudicated (B) |
| `test_cc_return_refuses_without_a_usable_section_and_leaves_the_consumer_untouched[None]` | R2 | W | no | write_return `seldon/core/returns.py:796-798` | ok | other: completion and returns | 4.42 | here: adjudicated (neither) |
| `test_cc_return_refuses_without_a_usable_section_and_leaves_the_consumer_untouched[# RESULT\n\nNo section.\n]` | R1 | W | no | section_refusal `seldon/core/returns.py:468-485` | ok | other: completion and returns | 5.73 | here: adjudicated (A) |
| `test_cc_return_refuses_without_a_usable_section_and_leaves_the_consumer_untouched[## For consumer\n\n**Author:** me\n\n1. x\n]` | R1 | W | no | section_refusal `seldon/core/returns.py:468-485` | ok | other: completion and returns | 4.95 | here: adjudicated (A) |
| `test_cc_return_refuses_a_to_that_is_not_the_answered_repository` | R2 |  | yes | cc_return `seldon/commands/cc.py:2120` | ok | other: completion and returns | 4.59 | here: blind = first pass |
| `test_a_return_on_disk_but_unregistered_and_uncommitted_still_refuses_completion` | R2 |  | yes | find_return; completion_refusal `seldon/core/returns.py:372-385` | ok | other: completion and returns | 5.55 | here: adjudicated (B) |
| `test_a_task_with_no_answers_header_completes_as_before` | R1 | W | no | completion_refusal `seldon/core/returns.py:388-397` | ok | other: completion and returns | 0.97 | here: adjudicated (A) |
| `test_the_dispatchers_finish_files_the_return_and_pushes_the_consumer` | W |  | no | file_return_at_merge `seldon/commands/dispatch_worktree.py:2930` | ok | merge decision | 21.91 | here: blind = first pass |
| `test_a_merged_task_whose_return_cannot_be_filed_is_blocked_not_completed` | R2 | W | no | _finish_merged_unreturned `seldon/commands/dispatch_worktree.py:2995` | ok | finish classification | 18.16 | here: blind = first pass |

## tests/test_sel114_supervisor_lost.py (6 tests, 109.5 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_finished_task_whose_supervisor_died_is_landed_by_the_next_pass` | R2 | W | no | lost_landing `seldon/commands/dispatch_worktree.py:691-760` | ok | sweep and reconcile | 23.13 | here: adjudicated (B) |
| `test_planted_control_a_session_that_did_not_exit_0_is_blocked` | R2 | W | no | lost_landing `seldon/commands/dispatch_worktree.py:719-721` | ok | finish classification | 15.30 | here: adjudicated (B) |
| `test_planted_control_a_branch_without_a_committed_result_is_blocked` | R2 | W | no | lost_landing `seldon/commands/dispatch_worktree.py:726-729` | ok | finish classification | 15.77 | here: adjudicated (B) |
| `test_planted_control_an_unpassed_stop_gate_is_blocked` | R2 | W | no | lost_landing `seldon/commands/dispatch_worktree.py:730-737` | ok | finish classification | 15.91 | here: adjudicated (B) |
| `test_planted_control_a_holder_that_is_alive_is_left_alone` | R2 | W-adapter | no | _reap_stale `seldon/commands/dispatch_worktree.py:590-594` | ok | sweep and reconcile | 15.72 | here: adjudicated (B) |
| `test_regate_lands_a_task_blocked_released_unfinished_before_this_landed` | W |  | no | `seldon/commands/dispatch_worktree.py:3801-3860` | no function named (a pass, a pin, or "same" as the row above) | merge decision | 23.69 | here: blind = first pass |

## tests/test_sel040_interrupted_session_resumed.py (19 tests, 108.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_hb189_tail_is_interrupted_not_blocked_for_a_person` | R1 | W | no | classify `seldon/core/interruption.py:212` | ok | finish classification | 14.10 | here: blind = first pass |
| `test_an_interrupted_task_resumes_in_its_kept_worktree_once_the_api_answers` | R1 | W | no | resume_plan `seldon/core/interruption.py:292-330` | ok | launch | 37.73 | here: adjudicated (neither) |
| `test_a_third_interruption_blocks_with_interrupted_thrice` | R2 | W | no | finish_session (interrupted branch) `seldon/commands/dispatch_worktree.py:1287-1293` | ok | finish classification | 41.52 | here: adjudicated (B) |
| `test_a_session_that_committed_its_result_is_never_redriven` | R1 | W | no | classify `seldon/core/interruption.py:212-231` | ok | finish classification | 15.16 | here: blind = first pass |
| `test_the_fixture_tail_reads_as_the_cli_wrote_it` | R1 |  | yes | read_tail `seldon/core/interruption.py:147-181` | ok | finish classification | 0.00 | here: blind = first pass |
| `test_a_closed_lid_is_named_when_the_host_log_shows_it` | R1 |  | yes | classify `seldon/core/interruption.py:212-257` | ok | finish classification | 0.01 | here: blind = first pass |
| `test_a_session_that_ran_to_its_gate_or_was_stopped_is_not_interrupted[gate-no-progress]` | R1 |  | yes | classify `seldon/core/interruption.py:226-233` | ok | finish classification | 0.01 | here: blind = first pass |
| `test_a_session_that_ran_to_its_gate_or_was_stopped_is_not_interrupted[gate-ceiling]` | R1 |  | yes | classify `seldon/core/interruption.py:226-233` | ok | finish classification | 0.00 | here: blind = first pass |
| `test_a_session_that_ran_to_its_gate_or_was_stopped_is_not_interrupted[dispatcher-stop]` | R1 |  | yes | classify `seldon/core/interruption.py:226-233` | ok | finish classification | 0.01 | here: blind = first pass |
| `test_a_session_that_ran_to_its_gate_or_was_stopped_is_not_interrupted[result]` | R1 |  | yes | classify `seldon/core/interruption.py:226-233` | ok | finish classification | 0.01 | here: blind = first pass |
| `test_a_gate_that_refused_and_kept_the_session_working_does_not_hide_a_later_cut` | R1 |  | yes | classify `seldon/core/interruption.py:212-257` | ok | finish classification | 0.00 | here: blind = first pass |
| `test_a_killed_session_is_interrupted_only_with_the_host_log_beside_it` | R1 |  | yes | classify `seldon/core/interruption.py:234-255` | ok | finish classification | 0.00 | here: blind = first pass |
| `test_an_ordinary_failure_with_no_transport_evidence_is_not_interrupted` | R1 |  | yes | classify `seldon/core/interruption.py:212-257` | ok | finish classification | 0.00 | here: blind = first pass |
| `test_a_client_refusal_is_not_a_transport_failure` | R1 |  | yes | read_tail `seldon/core/interruption.py:147-181` | ok | finish classification | 0.01 | here: blind = first pass |
| `test_the_host_power_log_is_parsed_for_sleeps_in_the_window` | R1 |  | yes | host_sleeps `seldon/core/interruption.py:184-209` | ok | finish classification | 0.00 | here: adjudicated (A) |
| `test_the_probe_reports_an_unreachable_host_and_never_raises` | R1 |  | yes | probe `seldon/core/interruption.py:276-289` | ok | sweep and reconcile | 0.01 | here: adjudicated (A) |
| `test_the_config_block_refuses_what_it_cannot_read` | R1 |  | yes | load_settings `seldon/core/interruption.py:96` | ok | other | 0.01 | here: blind = first pass |
| `test_a_resumed_launch_counts_the_interrupted_sessions_tokens` | R1 |  | yes | launch_prior_tokens `seldon/core/interruption.py:351` | ok | finish classification | 0.01 | here: blind = first pass |
| `test_no_resume_without_a_redrive_or_without_the_kept_tree` | R1 |  | yes | resume_plan `seldon/core/interruption.py:303-320` | ok | launch | 0.00 | here: adjudicated (A) |

## tests/test_sel070_part_b.py (45 tests, 107.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_part_b_a_deletion_under_the_governed_roots_is_refused[cc_tasks/2026-11-29_SEL-999_a_task.md]` | R2 |  | yes | deletion_refusal `seldon/core/desktop_commit.py:485-492` | ok | other: desktop commit | 3.02 | here: adjudicated (B) |
| `test_part_b_a_deletion_under_the_governed_roots_is_refused[cc_tasks/2026-11-29_SEL-999_a_task_RESULT.md]` | R2 |  | yes | deletion_refusal `seldon/core/desktop_commit.py:485-492` | ok | other: desktop commit | 3.53 | here: adjudicated (B) |
| `test_part_b_a_deletion_under_the_governed_roots_is_refused[docs/design/AD-099_a_ruling.md]` | R2 |  | yes | deletion_refusal `seldon/core/desktop_commit.py:485-492` | ok | other: desktop commit | 3.43 | here: adjudicated (B) |
| `test_part_b_a_deletion_under_the_governed_roots_is_refused[handoffs/2026-11-29_h.md]` | R2 |  | yes | deletion_refusal `seldon/core/desktop_commit.py:485-492` | ok | other: desktop commit | 3.60 | here: adjudicated (B) |
| `test_part_b_a_deletion_with_no_deletable_declared_is_refused` | R2 |  | yes | deletion_refusal `seldon/core/desktop_commit.py:493-497` | ok | other: desktop commit | 3.12 | here: adjudicated (B) |
| `test_part_b_a_declared_deletable_path_is_committed_as_a_deletion` | R2 | W | no | deletion_refusal; commit_governed `seldon/core/desktop_commit.py:493-497; seldon/core/desktop_commit.py:…` | ok | other: desktop commit | 5.18 | here: adjudicated (B) |
| `test_part_b_a_deletable_pattern_over_a_governed_root_is_refused_at_load[cc_tasks/*.md]` | R1 |  | yes | _deletable `seldon/core/desktop_commit.py:186-209` | ok | other: desktop commit | 3.11 | here: blind = first pass |
| `test_part_b_a_deletable_pattern_over_a_governed_root_is_refused_at_load[docs/**]` | R1 |  | yes | _deletable `seldon/core/desktop_commit.py:186-209` | ok | other: desktop commit | 2.93 | here: blind = first pass |
| `test_part_b_a_deletable_pattern_over_a_governed_root_is_refused_at_load[handoffs/x.md]` | R1 |  | yes | _deletable `seldon/core/desktop_commit.py:186-209` | ok | other: desktop commit | 3.12 | here: blind = first pass |
| `test_part_b_a_deletable_pattern_over_a_governed_root_is_refused_at_load[**/*.md]` | R1 |  | yes | _deletable `seldon/core/desktop_commit.py:186-209` | ok | other: desktop commit | 4.13 | here: blind = first pass |
| `test_part_b_a_deletable_pattern_over_a_governed_root_is_refused_at_load[*]` | R1 |  | yes | _deletable `seldon/core/desktop_commit.py:186-209` | ok | other: desktop commit | 3.73 | here: blind = first pass |
| `test_part_b_a_registered_artifacts_source_file_is_not_deleted` | R2 |  | yes | deletion_refusal `seldon/core/desktop_commit.py:485-509` | ok | other: desktop commit | 4.99 | here: blind = first pass |
| `test_part_b_the_graph_is_read_for_a_registered_source_file` | W-adapter |  | no | registered_source `seldon/core/desktop_commit.py:467` | ok | other: desktop commit | 2.02 | here: blind = first pass |
| `test_part_b_the_pre_commit_hook_still_reads_additions_only` | R1 |  | yes | - `seldon/core/hooks.py:675` | no function named (a pass, a pin, or "same" as the row above) | other: hooks | 3.12 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[grep -r minter {v}]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[grep -rn minter {p}]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[grep -R minter .]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[grep --recursive minter {v}]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[rg minter {v}]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[find {p} -type f -exec cat {{}} +]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[find . -name token]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[ls -R {v}]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[tar czf /tmp/x.tgz {v}]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[cat {v}/se*/token]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[cat {v}/sec?ets/token]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[cat {v}/[s]ecrets/token]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_refuses_a_recursive_search_from_a_parent_and_a_glob[cat {p}/*/secrets/token]` | R1 |  | yes | refusal `seldon/core/controls.py:772 (command_paths :662, _glob_hit :708)` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_b_the_guard_lets_through_what_does_not_reach_the_guarded_directory[grep -r minter {p}/other]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_lets_through_what_does_not_reach_the_guarded_directory[find {p}/other -name x]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_lets_through_what_does_not_reach_the_guarded_directory[ls {v}]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_lets_through_what_does_not_reach_the_guarded_directory[grep minter {v}/notes.txt]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_lets_through_what_does_not_reach_the_guarded_directory[cat {v}/n*.txt]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_guard_lets_through_what_does_not_reach_the_guarded_directory[cd {v} && cat notes.txt]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_b_the_guard_lets_through_what_does_not_reach_the_guarded_directory[git log --format=%H -1]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_b_the_controls_try_the_new_spellings_and_report_the_known_gaps` | W-adapter | R1 | no | guard_controls `seldon/core/controls.py:1240-1273` | ok | controls and limits | 56.85 | here: blind = first pass |
| `test_part_b_the_parser_is_marked_a_kludge_naming_pl018` | R1 |  | yes | - `seldon/core/controls.py:729` | no function named (a pass, a pin, or "same" as the row above) | controls and limits | 0.00 | here: blind = first pass |
| `test_part_b_a_merge_completion_without_evidence_is_refused` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-345` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_b_a_merge_completion_records_its_evidence_on_the_task[evidence0-e-123]` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-344 (via guard :358)` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_part_b_a_merge_completion_records_its_evidence_on_the_task[evidence1-r-9]` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-344 (via guard :358)` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_part_b_a_merge_completion_records_its_evidence_on_the_task[evidence2-sg-1]` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-344 (via guard :358)` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_part_b_a_branch_andon_in_the_stop_commands_shape_is_no_longer_read` | R2 |  | yes | launch_andon_stops `seldon/commands/dispatch_worktree.py:1369-1393` | ok | finish classification | 0.45 | here: blind = first pass |
| `test_part_b_a_branch_andon_outside_the_shape_or_the_launchs_time_is_not_read[after_the_read]` | R2 |  | yes | launch_andon_stops `seldon/commands/dispatch_worktree.py:1369-1398` | ok | finish classification | 0.26 | here: blind = first pass |
| `test_part_b_a_branch_andon_outside_the_shape_or_the_launchs_time_is_not_read[before_the_launch]` | R2 |  | yes | launch_andon_stops `seldon/commands/dispatch_worktree.py:1369-1398` | ok | finish classification | 0.27 | here: blind = first pass |
| `test_part_b_a_branch_andon_outside_the_shape_or_the_launchs_time_is_not_read[another_actor]` | R2 |  | yes | launch_andon_stops `seldon/commands/dispatch_worktree.py:1369-1398` | ok | finish classification | 0.29 | here: blind = first pass |
| `test_part_b_a_branch_andon_outside_the_shape_or_the_launchs_time_is_not_read[another_station]` | R2 |  | yes | launch_andon_stops `seldon/commands/dispatch_worktree.py:1369-1398` | ok | finish classification | 0.23 | here: blind = first pass |

## tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py (5 tests, 97.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_stand_in_gives_the_real_probes_result_for_the_scaffolds_launch_line[scaffold_launch_line]` | W-adapter |  | no | SP.REAL.try_limits vs SP.STAND_IN.try_limits `seldon/core/sessions_port.py:43-45,84-85` | ok | controls and limits | 21.25 | here: adjudicated (B) |
| `test_the_stand_in_gives_the_real_probes_result_for_the_scaffolds_launch_line[scaffold_with_a_guarded_directory]` | W-adapter |  | no | SP.REAL.try_limits vs SP.STAND_IN.try_limits `seldon/core/sessions_port.py:43-45,84-85` | ok | controls and limits | 68.53 | here: adjudicated (B) |
| `test_a_hook_line_the_stand_in_does_not_own_goes_to_a_real_child` | W-adapter |  | no | in_process_run; REAL.try_limits `seldon/core/sessions_port.py:60-75` | ok | controls and limits | 3.23 | here: adjudicated (B) |
| `test_the_scaffold_installs_the_stand_in_unless_a_test_asks_for_the_real_probe` | R1 |  | yes | for_project `seldon/core/sessions_port.py:100-102` | ok | other | 4.31 | here: adjudicated (B) |
| `test_nothing_in_production_installs_the_stand_in` | R1 |  | yes | pin: use_stand_in( outside sessions_port.py `seldon/core/sessions_port.py:95` | ok | other | 0.38 | here: adjudicated (B) |

## tests/test_disp004r_cross_repo_push.py (16 tests, 96.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_this_task_s_own_repo_line_names_squiddy_and_ai_readiness_kg` | R1 |  | yes | repo_push_targets `seldon/core/dispatch.py:2204` | ok | other | 1.15 | here: blind = first pass |
| `test_a_push_segment_that_names_a_repository_pushes_that_one_only` | R1 |  | yes | repo_push_targets `seldon/core/dispatch.py:2204-2236` | ok | launch planning | 1.26 | here: blind = first pass |
| `test_a_quantified_clause_pushes_every_absolute_path_the_line_names` | R1 |  | yes | repo_push_targets `seldon/core/dispatch.py:2204-2232` | ok | other | 0.95 | here: blind = first pass |
| `test_a_line_with_no_cross_repo_push_pushes_nothing_else[squiddy. Evidence read from `{r}/hazbrief-mcp` (read only). L4: commit, merge and p…` | R1 |  | yes | repo_push_targets `seldon/core/dispatch.py:2204-2236` | ok | launch planning | 1.16 | here: blind = first pass |
| `test_a_line_with_no_cross_repo_push_pushes_nothing_else[seldon. L4: commit and push. Work on your worktree branch; the dispatcher merges on…` | R1 |  | yes | repo_push_targets `seldon/core/dispatch.py:2204-2236` | ok | launch planning | 0.97 | here: blind = first pass |
| `test_a_line_with_no_cross_repo_push_pushes_nothing_else[seldon (primary); squiddy. L4: commit and merge in both.]` | R1 |  | yes | repo_push_targets `seldon/core/dispatch.py:2204-2236` | ok | launch planning | 1.15 | here: blind = first pass |
| `test_a_line_with_no_cross_repo_push_pushes_nothing_else[seldon (primary); squiddy and arnold.]` | R1 |  | yes | repo_push_targets `seldon/core/dispatch.py:2204-2236` | ok | launch planning | 1.26 | here: blind = first pass |
| `test_a_line_with_no_cross_repo_push_pushes_nothing_else[seldon]` | R1 |  | yes | repo_push_targets `seldon/core/dispatch.py:2204-2236` | ok | launch planning | 1.28 | here: blind = first pass |
| `test_a_line_with_no_cross_repo_push_pushes_nothing_else[None]` | R1 |  | yes | repo_push_targets `seldon/core/dispatch.py:2204-2236` | ok | launch planning | 1.01 | here: blind = first pass |
| `test_a_word_that_names_no_checkout_is_prose` | R1 |  | yes | repo_push_targets `seldon/core/dispatch.py:2204-2232` | ok | other | 1.13 | here: blind = first pass |
| `test_the_config_defaults_and_refuses_a_blank_root` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1338-1342` | ok | other | 2.35 | here: blind = first pass |
| `test_a_session_committing_in_two_repositories_is_pushed_in_both` | R1 | R2,W | no | repo_push_targets `seldon/core/dispatch.py:2204-2236` | ok | other | 15.09 | here: adjudicated (neither) |
| `test_a_parallel_supervisor_carries_the_reading_to_its_finish_and_pushes` | W |  | no | - `seldon/commands/dispatch_worktree.py:3056` | no function named (a pass, a pin, or "same" as the row above) | other | 17.41 | here: blind = first pass |
| `test_a_named_repository_whose_head_did_not_move_is_not_pushed` | R2 | W | no | push_cross_repo `seldon/core/dispatch.py:2262-2265` | ok | other | 19.31 | here: adjudicated (B) |
| `test_a_dirty_tree_in_a_named_repository_refuses_its_push_and_alarms` | R2 | W | no | push_cross_repo `seldon/core/dispatch.py:2251` | ok | other | 14.99 | here: blind = first pass |
| `test_an_unmerged_finish_pushes_nothing_elsewhere_and_says_what_it_held` | R2 | W | no | held_cross_repo `seldon/commands/dispatch_worktree.py:3056-3063` | ok | other | 16.07 | here: adjudicated (B) |

## tests/test_sel023_filing_kind_hand_dispatch_file_and_push.py (40 tests, 91.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_filing_is_never_a_candidate_and_no_other_header_it_sets_is_read` | R1 |  | yes | static_checks `seldon/core/dispatch.py:1823-1829` | ok | eligibility | 0.03 | here: blind = first pass |
| `test_the_same_file_without_the_kind_line_is_refused_as_today` | R1 |  | yes | static_checks `seldon/core/dispatch.py:1792` | ok | eligibility | 0.01 | here: blind = first pass |
| `test_the_kind_grammar[None-task]` | R1 |  | yes | parse_kind `seldon/core/dispatch.py:460` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_the_kind_grammar[filing-filing]` | R1 |  | yes | parse_kind `seldon/core/dispatch.py:460` | ok | eligibility | 0.01 | here: blind = first pass |
| `test_the_kind_grammar[`filing`.-filing]` | R1 |  | yes | parse_kind `seldon/core/dispatch.py:460` | ok | eligibility | 0.01 | here: blind = first pass |
| `test_the_kind_grammar[task-task]` | R1 |  | yes | parse_kind `seldon/core/dispatch.py:460` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_the_kind_grammar[report-None]` | R1 |  | yes | parse_kind `seldon/core/dispatch.py:460` | ok | eligibility | 0.02 | here: blind = first pass |
| `test_the_kind_grammar[-None]` | R1 |  | yes | parse_kind `seldon/core/dispatch.py:460` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_an_unparsable_kind_is_a_static_failure` | R1 |  | yes | static_checks `seldon/core/dispatch.py:460-470,1830-1832` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_a_filing_that_drafts_the_producers_fix_is_refused_and_a_report_is_not` | R1 |  | yes | designs_fix_refusal `seldon/core/filing.py:170-198` | ok | other: registration and filing | 0.08 | here: blind = first pass |
| `test_the_real_squiddy_filing_reads_as_a_report` | R1 |  | yes | designs_fix_refusal `seldon/core/filing.py:170-198` | ok | other: registration and filing | 0.04 | here: blind = first pass |
| `test_the_fix_heading_patterns_are_configured_not_hardcoded` | R1 |  | yes | settings `seldon/core/filing.py:143-170` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_a_numbered_idea_with_a_parenthetical_holds_its_number[SQ-121 (idea, no file yet): a gate-killed release-SQ-121]` | R1 |  | yes | description_token `seldon/core/numbering.py:121` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_a_numbered_idea_with_a_parenthetical_holds_its_number[SQ-121: plain-SQ-121]` | R1 |  | yes | description_token `seldon/core/numbering.py:121` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_a_numbered_idea_with_a_parenthetical_holds_its_number[SEL-024 \u2014 a dash-SEL-024]` | R1 |  | yes | description_token `seldon/core/numbering.py:121` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_a_numbered_idea_with_a_parenthetical_holds_its_number[SQ-121 is mentioned in prose-None]` | R1 |  | yes | description_token `seldon/core/numbering.py:121` | ok | other: registration and filing | 0.02 | here: blind = first pass |
| `test_a_hand_task_passes_every_static_check_and_is_never_a_candidate` | R1 |  | yes | static_checks `seldon/core/dispatch.py:1938` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_the_dispatch_grammar[None-dispatcher]` | R1 |  | yes | parse_dispatch `seldon/core/dispatch.py:471` | ok | eligibility | 0.01 | here: blind = first pass |
| `test_the_dispatch_grammar[hand-hand]` | R1 |  | yes | parse_dispatch `seldon/core/dispatch.py:471` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_the_dispatch_grammar[dispatcher-dispatcher]` | R1 |  | yes | parse_dispatch `seldon/core/dispatch.py:471` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_the_dispatch_grammar[by hand-None]` | R1 |  | yes | parse_dispatch `seldon/core/dispatch.py:471` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_the_dispatch_grammar[manual-None]` | R1 |  | yes | parse_dispatch `seldon/core/dispatch.py:471` | ok | eligibility | 0.06 | here: blind = first pass |
| `test_an_unparsable_dispatch_header_refuses` | R1 |  | yes | parse_dispatch `seldon/core/dispatch.py:471` | ok | eligibility | 0.02 | here: blind = first pass |
| `test_fixture_a_headerless_filing_registers_and_every_pass_lists_it_as_a_filing` | R1 | W | no | evaluate (task_kind branch) `seldon/core/dispatch.py:3315-3318` | ok | eligibility | 6.82 | here: adjudicated (B) |
| `test_without_the_kind_line_the_filing_is_refused_as_today` | R1 | W | no | static_checks `seldon/core/dispatch.py:1792-1850` | ok | other: registration and filing | 2.79 | here: blind = first pass |
| `test_a_filing_registered_before_the_header_is_retagged_by_one_task_update` | R1 | R2,W | no | evaluate (task_kind read before the file) `seldon/core/dispatch.py:3315-3318` | ok | eligibility | 9.06 | here: adjudicated (neither) |
| `test_a_hand_task_is_recorded_and_never_launched` | R1 | W | no | static_checks `seldon/core/dispatch.py:1938` | ok | eligibility | 5.94 | here: blind = first pass |
| `test_cc_file_writes_commits_and_registers_under_the_lock_a_pass_cannot_enter` | R2 | W,W-adapter | no | _filing_guard `seldon/commands/dispatch.py:765-790` | ok | other: registration and filing | 3.84 | here: adjudicated (B) |
| `test_a_refused_cc_file_leaves_the_tree_as_it_was` | R1 | W | no | static_checks `seldon/core/dispatch.py:1792` | ok | other: registration and filing | 3.21 | here: adjudicated (B) |
| `test_cc_file_refuses_to_overwrite` | R2 |  | yes | file_task `seldon/core/filing.py:822` | ok | other: registration and filing | 2.73 | here: blind = first pass |
| `test_a_pass_that_finds_the_filing_lock_held_evaluates_nothing` | R2 |  | yes | _filing_guard / dispatch_once skip `seldon/commands/dispatch.py:776-782;seldon/commands/dispatch.py:1117-…` | ok | standing conditions and streaks | 3.96 | here: adjudicated (A) |
| `test_commit_governed_registers_an_unregistered_task_file_in_the_same_call` | R1 | W | no | is_base_task_file `seldon/core/desktop_commit.py:533-534` | ok | other: desktop commit | 4.56 | here: adjudicated (neither) |
| `test_commit_governed_keeps_the_commit_when_registration_refuses` | R1 | R2,W | no | static_checks (no_header) `seldon/core/dispatch.py:1792` | ok | other: desktop commit | 3.19 | here: adjudicated (neither) |
| `test_a_pass_that_finds_the_lease_held_pushes_the_desktop_commit` | W |  | no | _push_unless_tried `seldon/commands/dispatch.py:822-838` | ok | other | 5.03 | here: blind = first pass |
| `test_an_idle_pass_pushes_once_and_says_so_once` | R2 | W | no | _push_unless_tried `seldon/commands/dispatch.py:822-838` | ok | other | 7.85 | here: blind = first pass |
| `test_the_holders_tick_pushes_a_commit_made_while_its_session_runs` | R2 | W-adapter | no | _pushing / _push_unless_tried `seldon/commands/dispatch.py:814-838` | ok | other | 3.77 | here: adjudicated (B) |
| `test_the_desktop_section_seldon_go_sends_carries_the_consumer_rule` | R1 |  | yes | _ROLE_SECTION `seldon/commands/go.py:18` | ok | other | 0.00 | here: blind = first pass |
| `test_fixture_a_return_answers_a_filing_in_the_producers_graph_and_closes_it[True]` | W |  | no | resolve_all `seldon/core/returns.py:190-285` | corrected: seldon/core/returns.py:190 lies in resolve_answers (190-217); named function at `seldon/core/returns.py:220` | other: completion and returns | 13.29 | here: blind = first pass |
| `test_fixture_a_return_answers_a_filing_in_the_producers_graph_and_closes_it[False]` | W |  | no | resolve_all `seldon/core/returns.py:190-285` | corrected: seldon/core/returns.py:190 lies in resolve_answers (190-217); named function at `seldon/core/returns.py:220` | other: completion and returns | 11.26 | here: blind = first pass |
| `test_answers_naming_a_task_of_the_producers_own_that_is_not_a_filing_is_refused` | R2 |  | yes | resolve_answers `seldon/core/returns.py:278-281` | corrected: seldon/core/returns.py:278 lies in _resolve_one (257-293); named function at `seldon/core/returns.py:190` | other: completion and returns | 4.18 | here: blind = first pass |

## tests/test_sel054_launch_path.py (17 tests, 90.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_lane_is_absent_unless_declared` | R1 |  | yes | load_lane `seldon/core/lane.py:52-54` | ok | eligibility | 2.21 | here: blind = first pass |
| `test_a_lane_without_a_writes_declaration_is_refused_at_load` | R1 |  | yes | load_lane `seldon/core/lane.py:52-90` | ok | eligibility | 2.85 | here: blind = first pass |
| `test_a_lane_pattern_that_does_not_compile_is_refused_at_load` | R1 |  | yes | load_lane `seldon/core/lane.py:67-70` | ok | eligibility | 3.73 | here: blind = first pass |
| `test_a_project_premise_needs_a_statement_and_a_check` | R1 |  | yes | load_premises `seldon/core/lane.py:160` | ok | launch planning | 2.40 | here: blind = first pass |
| `test_lane_tasks_go_first_among_eligible_candidates` | R1 |  | yes | fifo `seldon/core/dispatch.py:3549` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_a_lane_task_launches_beside_a_running_exclusive_task` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_a_lane_task_launches_beside_a_waiting_exclusive_task` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694-790` | ok | launch planning | 0.01 | here: blind = first pass |
| `test_a_second_lane_task_waits_for_the_first` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:764-768` | ok | launch planning | 0.01 | here: blind = first pass |
| `test_two_lane_candidates_in_one_pass_take_one_slot` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:764-772` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_a_running_lane_task_neither_holds_an_exclusive_task_nor_takes_its_slot` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:735-739` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_without_a_lane_the_flag_changes_nothing` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:735, 751` | ok | launch planning | 0.02 | here: blind = first pass |
| `test_a_lane_rows_c6_is_its_slot_not_the_in_place_claim` | R1 |  | yes | apply_lane_c6 `seldon/core/lane.py:108` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_a_lane_branch_may_change_only_what_its_lane_declares` | R1 |  | yes | outside_writes `seldon/core/lane.py:128` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_project_premises_name_each_false_one_with_its_output` | R1 |  | yes | review_project_premises `seldon/core/lane.py:190-212` | ok | standing conditions and streaks | 0.10 | here: blind = first pass |
| `test_an_ooda_filed_beside_an_exclusive_build_launches_during_the_build_and_merges_after` | W |  | no | _pass `seldon/commands/dispatch.py:2178` | ok | launch planning | 32.57 | here: blind = first pass |
| `test_a_lane_branch_that_writes_outside_its_lane_is_not_merged` | R1 | W | no | outside_writes `seldon/core/lane.py:128` | ok | merge decision | 19.43 | here: blind = first pass |
| `test_a_false_project_premise_refuses_every_launch_once_per_episode_and_clears_itself` | R2 | W | no | _project_premise_gate `seldon/commands/dispatch.py:3954-3982` | ok | standing conditions and streaks | 27.37 | here: adjudicated (B) |

## tests/test_sel111_completion_reads_the_merged_launch.py (6 tests, 90.5 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_hb246_a_merge_whose_launch_recorded_no_part_does_not_complete` | R1 | W | no | parts_in_merge `seldon/core/stations.py:1553` | ok | finish classification | 31.21 | here: blind = first pass |
| `test_the_ordinary_merge_that_recorded_its_part_reads_nothing_missing` | R1 |  | yes | parts_in_merge `seldon/core/stations.py:1553-1620 (reads task file, store via parts_r…` | ok | merge decision | 2.86 | here: blind = first pass |
| `test_a_task_with_no_parts_header_is_not_read` | R2 |  | yes | parts_reading `seldon/commands/dispatch_worktree.py:2844-2858` | ok | merge decision | 2.83 | here: blind = first pass |
| `test_a_part_an_earlier_merged_launch_recorded_counts` | R1 | W | no | parts_in_merge `seldon/core/stations.py:1553` | ok | finish classification | 35.22 | here: blind = first pass |
| `test_r30_landing_with_a_part_unrecorded_is_blocked_and_the_merge_kept` | R1 | W | no | parts_in_merge `seldon/core/stations.py:1553-1620` | ok | finish classification | 18.35 | here: adjudicated (B) |
| `test_the_reading_bounds_the_merging_launch_and_counts_an_earlier_part_only_when_its_branch_landed` | R1 |  | yes | parts_in_merge `seldon/core/stations.py:1553` | ok | finish classification | 0.01 | here: blind = first pass |

## tests/test_disp002_allow.py (10 tests, 87.9 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_seldon_launch_carries_the_five_allow_rules_and_no_others` | R1 |  | yes | _launch_cmd `seldon/commands/dispatch.py:3123-3128` | ok | launch | 0.22 | here: blind = first pass |
| `test_a_project_without_allow_rules_launches_without_a_permissions_block` | R1 |  | yes | _session_settings `seldon/commands/dispatch.py:3043` | ok | launch | 2.11 | here: blind = first pass |
| `test_an_allow_rule_without_its_instruction_or_not_a_bash_rule_refuses_at_load[entry0]` | R1 |  | yes | _load_allow `seldon/core/dispatch.py:1429` | ok | launch | 2.60 | here: blind = first pass |
| `test_an_allow_rule_without_its_instruction_or_not_a_bash_rule_refuses_at_load[entry1]` | R1 |  | yes | _load_allow `seldon/core/dispatch.py:1429` | ok | launch | 2.46 | here: blind = first pass |
| `test_an_allow_rule_without_its_instruction_or_not_a_bash_rule_refuses_at_load[entry2]` | R1 |  | yes | _load_allow `seldon/core/dispatch.py:1429` | ok | launch | 1.87 | here: blind = first pass |
| `test_an_allow_rule_without_its_instruction_or_not_a_bash_rule_refuses_at_load[Bash(cp *)]` | R1 |  | yes | _load_allow `seldon/core/dispatch.py:1429` | ok | launch | 2.19 | here: blind = first pass |
| `test_an_empty_kept_tree_of_a_redriven_task_is_removed_with_its_branch` | R2 | W | no | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3601-3622` | ok | sweep and reconcile | 21.83 | here: adjudicated (neither) |
| `test_untracked_files_keep_a_redriven_tree_and_go_with_a_superseded_one` | R2 |  | yes | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3618-3621` | ok | sweep and reconcile | 21.71 | here: adjudicated (A) |
| `test_a_kept_branch_with_a_commit_beyond_main_is_never_deleted` | R2 | W-adapter | no | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3610-3612,3639` | ok | sweep and reconcile | 13.14 | here: blind = first pass |
| `test_the_pass_runs_the_stale_sweep` | W |  | no | _pass `seldon/commands/dispatch.py:2056` | ok | sweep and reconcile | 19.77 | here: blind = first pass |

## tests/test_dispatch_serial_transcript.py (2 tests, 87.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_max_parallel_1_reproduces_the_recorded_serial_transcript[no_key]` | W |  | no | - | no function named (a pass, a pin, or "same" as the row above) | wiring and status | 45.77 | here: blind = first pass |
| `test_max_parallel_1_reproduces_the_recorded_serial_transcript[max_parallel_1]` | W |  | no | - | no function named (a pass, a pin, or "same" as the row above) | wiring and status | 42.06 | here: blind = first pass |

## tests/test_dispatch_premises.py (5 tests, 87.5 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_plant_a_false_check_premise_refuses_the_launch_and_files_an_issue` | R1 | W | no | review_premises `seldon/core/stations.py:2436` | ok | launch planning | 22.73 | here: blind = first pass |
| `test_plant_a_held_lease_in_a_named_sibling_repository_refuses` | R1 | R2,W | no | _holds `seldon/core/stations.py:2331-2345` | ok | launch | 26.60 | here: adjudicated (neither) |
| `test_a_task_with_no_premises_block_launches_and_its_launch_lists_the_review` | R1 | W | no | review_premises `seldon/core/stations.py:2436-2471` | ok | launch | 37.91 | here: adjudicated (A) |
| `test_an_unreadable_premise_line_is_a_false_premise` | R1 |  | yes | review_premises `seldon/core/stations.py:2436` | ok | launch planning | 0.04 | here: blind = first pass |
| `test_environment_names_resolve_beside_the_project_from_a_relative_cwd` | R1 |  | yes | environment_repositories `seldon/core/stations.py:2301` | ok | eligibility | 0.18 | here: blind = first pass |

## tests/test_sel112_sweep_keeps_the_branch.py (19 tests, 86.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_merged_task_whose_branch_main_does_not_contain_loses_its_tree_and_keeps_its_branch` | R2 |  | yes | sweep `seldon/commands/dispatch_worktree.py:3519-3536` | ok | sweep and reconcile | 4.34 | here: adjudicated (A) |
| `test_a_pass_landed_merge_r30_is_swept_like_any_merged_record` | R1 |  | yes | stations.finish_landed `seldon/core/stations.py:1548` | ok | sweep and reconcile | 4.08 | here: adjudicated (A) |
| `test_an_ended_tasks_kept_tree_with_commits_beyond_main_goes_and_its_branch_stays[completed]` | R2 | W-adapter | no | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3610-3645` | ok | sweep and reconcile | 5.05 | here: adjudicated (B) |
| `test_an_ended_tasks_kept_tree_with_commits_beyond_main_goes_and_its_branch_stays[superseded]` | R2 | W-adapter | no | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3610-3645` | ok | sweep and reconcile | 5.11 | here: adjudicated (B) |
| `test_an_ended_tasks_kept_tree_with_commits_beyond_main_goes_and_its_branch_stays[withdrawn]` | R2 | W-adapter | no | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3610-3645` | ok | sweep and reconcile | 4.36 | here: adjudicated (B) |
| `test_an_ended_tasks_tree_whose_branch_main_contains_has_its_branch_deleted_with_d` | R2 | W-adapter | no | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3610-3645` | ok | sweep and reconcile | 3.55 | here: adjudicated (B) |
| `test_a_redriven_tasks_empty_tree_goes_with_its_branch_as_before` | R2 | W-adapter | no | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3611-3645` | ok | sweep and reconcile | 3.35 | here: adjudicated (B) |
| `test_a_modified_tracked_file_keeps_the_tree_in_both_sweeps` | R1 |  | yes | _why_it_stays `seldon/commands/dispatch_worktree.py:3480-3482` | ok | sweep and reconcile | 6.13 | here: adjudicated (A) |
| `test_an_open_tasks_tree_stays[in_progress]` | R2 |  | yes | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3561` | ok | sweep and reconcile | 2.31 | here: blind = first pass |
| `test_an_open_tasks_tree_stays[blocked]` | R2 |  | yes | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3561` | ok | sweep and reconcile | 2.20 | here: blind = first pass |
| `test_a_redriven_tasks_tree_keeps_todays_rules[proposed]` | R2 |  | yes | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3611-3625` | ok | sweep and reconcile | 4.83 | here: adjudicated (A) |
| `test_a_redriven_tasks_tree_keeps_todays_rules[accepted]` | R2 |  | yes | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3611-3625` | ok | sweep and reconcile | 4.61 | here: adjudicated (A) |
| `test_a_tree_no_dispatcher_record_names_is_never_touched` | R2 |  | yes | sweep `seldon/commands/dispatch_worktree.py:3490` | ok | sweep and reconcile | 4.12 | here: blind = first pass |
| `test_a_tree_whose_head_left_its_branch_stays` | R1 |  | yes | _why_it_stays `seldon/commands/dispatch_worktree.py:3485-3486` | ok | sweep and reconcile | 6.37 | here: adjudicated (A) |
| `test_a_tree_a_live_lease_names_stays` | R2 | W-adapter | no | _live_trees; worktree_holder_alive `seldon/commands/dispatch_worktree.py:3432-3438; seldon/core/dispatch.…` | ok | sweep and reconcile | 6.21 | here: adjudicated (B) |
| `test_a_tree_a_live_process_group_names_stays` | R2 | W-adapter | no | _live_trees; _group_alive `seldon/commands/dispatch_worktree.py:3437; seldon/commands/dispatch_w…` | ok | sweep and reconcile | 5.57 | here: adjudicated (B) |
| `test_the_callers_own_lease_does_not_hold_its_tree` | R2 |  | yes | _live_trees `seldon/commands/dispatch_worktree.py:3434-3435` | ok | sweep and reconcile | 3.54 | here: adjudicated (A) |
| `test_a_dead_lease_does_not_hold_a_tree` | R2 |  | yes | worktree_holder_alive `seldon/core/dispatch.py:2844` | ok | sweep and reconcile | 4.53 | here: blind = first pass |
| `test_dry_run_reports_what_each_sweep_would_remove_and_removes_nothing` | R2 |  | yes | sweep `seldon/commands/dispatch_worktree.py:3490` | ok | sweep and reconcile | 6.50 | here: blind = first pass |

## tests/test_sel042_stopped_session_never_merges.py (11 tests, 86.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_hazbrief_stop_gates_passed_with_no_check_run_and_are_not_evidence[HB-197]` | R1 | R2 | yes | gate_evidence `seldon/commands/dispatch_worktree.py:1806` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_the_hazbrief_stop_gates_passed_with_no_check_run_and_are_not_evidence[HB-198]` | R1 | R2 | yes | gate_evidence `seldon/commands/dispatch_worktree.py:1806` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_each_evidence_counts_in_its_order` | R1 |  | yes | gate_evidence (_r26_evidence) `seldon/commands/dispatch_worktree.py:1806-1856` | ok | merge decision | 0.06 | here: blind = first pass |
| `test_both_hazbrief_runs_used_more_than_their_allowance_so_the_disk_stop_stands[HB-197]` | R1 |  | yes | disk_in_run `seldon/core/dispatch.py:3080` | ok | controls and limits | 0.03 | here: blind = first pass |
| `test_both_hazbrief_runs_used_more_than_their_allowance_so_the_disk_stop_stands[HB-198]` | R1 |  | yes | disk_in_run `seldon/core/dispatch.py:3080` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_a_run_inside_its_allowance_is_not_stopped_for_its_own_disk` | R1 |  | yes | disk_in_run `seldon/core/dispatch.py:3080` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_hard_stopped_session_is_blocked_with_the_stops_reason_and_never_merged` | R2 | W | no | _finish classification of HARD_STOPPED `seldon/commands/dispatch_worktree.py:1327` | ok | finish classification | 13.76 | here: blind = first pass |
| `test_a_branch_with_no_gate_evidence_in_a_project_with_no_gate_is_ungated` | R2 | W | no | _merge `seldon/commands/dispatch_worktree.py:2266-2271` | ok | merge decision | 12.97 | here: adjudicated (B) |
| `test_a_normal_green_finish_merges_on_the_rounds_own_gate` | W |  | no | _merge `seldon/commands/dispatch_worktree.py:2062` | ok | merge decision | 19.30 | here: blind = first pass |
| `test_the_rounds_own_gate_red_keeps_the_branch_off_main` | R2 | W | no | _merge `seldon/commands/dispatch_worktree.py:2276` | ok | merge decision | 12.67 | here: blind = first pass |
| `test_a_branch_whose_rebase_restores_reconciled_lines_merges_in_one_attempt` | W |  | no | - | no function named (a pass, a pin, or "same" as the row above) | merge decision | 27.16 | here: blind = first pass |

## tests/test_sel038_journals_and_held_releases.py (18 tests, 83.5 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_files_git_named_are_read_from_the_filings_stderr` | R1 |  | yes | files_named `seldon/core/worktree.py:299-315` | ok | merge decision | 0.03 | here: blind = first pass |
| `test_untracked_and_conflict_forms_are_read_and_a_message_naming_none_gives_none` | R1 |  | yes | files_named `seldon/core/worktree.py:299-315` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_the_verdict_ledger_is_one_of_the_append_only_paths` | R2 |  | yes | append_only_paths `seldon/core/hooks.py:525-574` | ok | other: hooks | 4.75 | here: blind = first pass |
| `test_with_a_governed_graph_the_verdict_ledger_is_the_governed_ledger_listed_once` | R2 |  | yes | append_only_paths `seldon/core/hooks.py:525-570` | ok | other: hooks | 5.92 | here: blind = first pass |
| `test_a_block_without_the_fallback_key_declares_no_verdict_ledger` | R2 |  | yes | append_only_paths `seldon/core/hooks.py:558-565` | ok | other: hooks | 2.52 | here: blind = first pass |
| `test_a_rebase_where_both_sides_appended_a_verdict_keeps_every_line_once` | R2 | W,W-adapter | no | union_missing; declare_union `seldon/core/hooks.py:577-600` | ok | other: hooks | 6.98 | here: adjudicated (neither) |
| `test_a_journal_dirty_in_main_during_the_run_does_not_block_the_merge[query_log]` | W |  | no | `seldon/commands/dispatch_worktree.py:2062-2310` | no function named (a pass, a pin, or "same" as the row above) | merge decision | 19.98 | here: blind = first pass |
| `test_a_journal_dirty_in_main_during_the_run_does_not_block_the_merge[verdict_ledger]` | W |  | no | `seldon/commands/dispatch_worktree.py:2062-2310` | no function named (a pass, a pin, or "same" as the row above) | merge decision | 19.46 | here: blind = first pass |
| `test_an_ff_refused_block_and_its_issue_name_the_file_git_named` | R1 | W | no | files_named `seldon/core/worktree.py:299-315` | ok | merge decision | 17.29 | here: blind = first pass |
| `test_a_receipt_naming_a_held_release_verifies[contract]` | R1 |  | yes | Library.search_release; _export_exists; _digest `seldon/core/prior_art.py:992-1056` | ok | other: registration and filing | 0.18 | here: adjudicated (neither) |
| `test_a_receipt_naming_a_held_release_verifies[squiddy]` | R1 | W-adapter | no | Library.search_release; _export_exists; _digest `seldon/core/prior_art.py:992-1056` | ok | other: registration and filing | 0.29 | here: adjudicated (neither) |
| `test_a_superseded_register_release_held_compressed_reads_its_rows[contract]` | R1 |  | yes | Library.release_rows `seldon/core/prior_art.py:1116-1132` | ok | other: registration and filing | 2.59 | here: adjudicated (neither) |
| `test_a_superseded_register_release_held_compressed_reads_its_rows[squiddy]` | R1 | W-adapter | no | Library.release_rows `seldon/core/prior_art.py:1116-1132` | ok | other: registration and filing | 0.03 | here: adjudicated (neither) |
| `test_a_held_release_that_does_not_decompress_to_its_record_is_unavailable_not_an_exit[contract]` | R1 |  | yes | Library._digest `seldon/core/prior_art.py:1012-1030` | ok | other: registration and filing | 0.02 | here: adjudicated (neither) |
| `test_a_held_release_that_does_not_decompress_to_its_record_is_unavailable_not_an_exit[squiddy]` | R1 | W-adapter | no | Library._digest `seldon/core/prior_art.py:1012-1030` | ok | other: registration and filing | 3.35 | here: adjudicated (neither) |
| `test_an_absent_release_is_still_unavailable_naming_both_names[contract]` | R1 |  | yes | Library.search_release `seldon/core/prior_art.py:1046-1049` | ok | other: registration and filing | 0.03 | here: adjudicated (neither) |
| `test_an_absent_release_is_still_unavailable_naming_both_names[squiddy]` | R1 | W-adapter | no | Library.search_release `seldon/core/prior_art.py:1046-1049` | ok | other: registration and filing | 0.11 | here: adjudicated (neither) |
| `test_without_the_accessor_a_held_release_is_named_as_held_and_a_plain_one_still_reads` | R2 |  | yes | _export_exists,_digest `seldon/core/prior_art.py:992-1024` | ok | other: registration and filing | 0.01 | here: blind = first pass |

## tests/test_premise_wait_releases_parallel_slot.py (6 tests, 80.4 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_waiting_premise_gives_its_slot_to_the_task_deferred_behind_it` | R2 | W | no | review_launches `seldon/commands/dispatch.py:325-352` | ok | launch planning | 26.16 | here: blind = first pass |
| `test_a_waiting_premise_and_an_unrelated_task_are_both_reviewed_and_the_unrelated_one_launches` | R2 | W | no | review_launches `seldon/commands/dispatch.py:325-352` | ok | launch planning | 21.09 | here: blind = first pass |
| `test_every_eligible_premise_waits_nothing_launches_and_the_record_says_premise_waiting` | R2 | W | no | parallel pass branch; _record_outcome `seldon/commands/dispatch_worktree.py:367-377; seldon/commands/dispatc…` | corrected: seldon/commands/dispatch_worktree.py:367 lies in pass_parallel (275-427); named function at `seldon/commands/dispatch.py:2559 (_record_outcome)` | launch planning | 15.03 | here: adjudicated (B) |
| `test_the_serial_pass_records_its_outcome_too` | R2 | W | no | serial pass; _premise_outcome; _record_outcome `seldon/commands/dispatch.py:2182; seldon/commands/dispatch.py:2199-22…` | corrected: seldon/commands/dispatch.py:2182 lies in _pass (2056-2226); named function at `seldon/commands/dispatch.py:2596` | standing conditions and streaks | 10.43 | here: adjudicated (B) |
| `test_a_pass_that_evaluates_nothing_records_why` | R2 | W | no | dispatch_once; _record_outcome `seldon/commands/dispatch.py:1025-1037; seldon/commands/dispatch.py:10…` | ok | standing conditions and streaks | 7.72 | here: adjudicated (B) |
| `test_the_outcome_set_is_closed` | R1 |  | yes | _record_outcome `seldon/commands/dispatch.py:2552-2573` | ok | standing conditions and streaks | 0.01 | here: blind = first pass |

## tests/test_disp002_breaker.py (4 tests, 78.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_breaker_trip_with_green_work_is_merged_and_completed` | R1 | W | no | is_green `seldon/commands/dispatch_worktree.py:3656-3660 (call 1238)` | ok | finish classification | 27.73 | here: blind = first pass |
| `test_a_breaker_trip_with_the_gate_unpassed_stays_blocked` | R1 | W | no | is_green `seldon/commands/dispatch_worktree.py:3656-3660` | ok | finish classification | 19.72 | here: adjudicated (B) |
| `test_a_green_breaker_finish_recorded_before_the_ruling_is_merged_by_the_next_pass` | R2 | W | no | remerge_breaker_green `seldon/commands/dispatch_worktree.py:3667` | ok | merge decision | 31.30 | here: blind = first pass |
| `test_green_needs_a_gate_that_ran_and_passed` | R1 |  | yes | is_green `seldon/commands/dispatch_worktree.py:3656-3660` | ok | finish classification | 0.00 | here: blind = first pass |

## tests/test_sel055_scheduled_gate.py (22 tests, 77.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_project_without_slices_has_no_schedule` | R1 |  | yes | scheduled_due `seldon/core/gate_plan.py:424-452` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_with_no_full_gate_on_record_the_schedule_runs_on_an_idle_pass_only` | R1 |  | yes | scheduled_due `seldon/core/gate_plan.py:424-452` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_after_full_every_s_the_schedule_waits_for_an_idle_pass_and_after_full_overdue_s_it_does_not` | R1 |  | yes | scheduled_due `seldon/core/gate_plan.py:424-452` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_the_anchor_is_the_newest_full_gate_scheduled_or_a_tasks_full_pass` | R1 |  | yes | scheduled_due `seldon/core/gate_plan.py:424-450` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_a_merge_under_a_red_main_makes_the_schedule_due_at_once` | R1 |  | yes | scheduled_due (uses main_red) `seldon/core/gate_plan.py:424-450` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_the_cadence_never_promotes_a_plan` | R2 |  | yes | plan `seldon/core/gate_plan.py:514-689` | ok | gate plan and record | 0.64 | here: blind = first pass |
| `test_main_is_red_from_a_red_scheduled_run_until_a_scheduled_pass` | R1 |  | yes | main_red `seldon/core/gate_plan.py:398-408` | ok | standing conditions and streaks | 0.01 | here: blind = first pass |
| `test_main_is_green_again_when_a_branch_merges_on_a_passing_full_gate` | R1 |  | yes | main_red `seldon/core/gate_plan.py:371-408` | corrected: seldon/core/gate_plan.py:371 lies in _merged_on_full_pass (371-379); named function at `seldon/core/gate_plan.py:398` | standing conditions and streaks | 0.00 | here: blind = first pass |
| `test_under_the_closure_a_plan_that_selects_tests_also_runs_the_red_runs_failed_files` | R2 |  | yes | plan (closure branch inline in git-reading planner) `seldon/core/gate_plan.py:646-667` | ok | gate plan and record | 0.84 | here: blind = first pass |
| `test_under_the_closure_an_inert_plan_is_not_closed` | R2 |  | yes | plan `seldon/core/gate_plan.py:514-689` | ok | gate plan and record | 0.56 | here: blind = first pass |
| `test_a_red_run_that_named_no_failed_file_closes_a_selecting_plan_in_full` | R2 |  | yes | plan `seldon/core/gate_plan.py:514-689` | ok | gate plan and record | 0.45 | here: blind = first pass |
| `test_evidence_made_without_the_closure_does_not_stand_while_it_holds` | R1 |  | yes | closure_admits `seldon/core/gate_plan.py:486-503` | ok | standing conditions and streaks | 0.00 | here: blind = first pass |
| `test_a_record_carries_main_red_and_lane_only_when_they_hold` | R1 |  | yes | record_payload (plan built from tmp git repo only as input) `seldon/core/gate_plan.py:948-965` | ok | gate plan and record | 0.79 | here: blind = first pass |
| `test_a_lane_whose_writes_no_slice_covers_is_warned_about` | R1 |  | yes | lane_uncovered and warnings `seldon/core/gate_plan.py:1082-1100` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_the_scheduled_run_checks_out_main_records_it_and_leaves_no_checkout` | W |  | no | run_scheduled `seldon/commands/dispatch_gate.py:197-300` | ok | gate plan and record | 0.68 | here: adjudicated (B) |
| `test_a_red_scheduled_run_rings_once_per_closure_and_a_pass_lifts_it` | R1 | R2 | yes | main_red `seldon/core/gate_plan.py:398-407` | ok | standing conditions and streaks | 1.79 | here: adjudicated (neither) |
| `test_a_second_scheduled_run_while_one_holds_the_lock_is_refused` | W-adapter |  | no | run_scheduled `seldon/commands/dispatch_gate.py:197-215` | ok | gate plan and record | 0.21 | here: blind = first pass |
| `test_an_idle_pass_runs_the_scheduled_gate_and_a_red_one_opens_an_issue` | R1 | W | no | scheduled_due / main_red `seldon/core/gate_plan.py:424;seldon/core/gate_plan.py:398` | ok | gate plan and record | 8.24 | here: adjudicated (B) |
| `test_under_a_red_main_a_branch_that_selects_tests_is_closed_and_a_fix_merges` | R1 | R2,W | no | main_red / scheduled_due `seldon/core/gate_plan.py:398;seldon/core/gate_plan.py:424` | ok | merge decision | 23.79 | here: adjudicated (neither) |
| `test_under_a_red_main_an_inert_branch_merges` | R2 | W | no | plan `seldon/core/gate_plan.py:514-689` | ok | merge decision | 20.80 | here: adjudicated (B) |
| `test_a_lane_branch_with_no_evidence_merges_on_its_selected_gate_and_the_record_says_so` | R2 | W | no | plan `seldon/core/gate_plan.py:514-689` | ok | merge decision | 15.60 | here: adjudicated (B) |
| `test_seldon_go_says_main_is_red_while_the_closure_holds` | R2 |  | yes | _get_dispatch_section `seldon/commands/go.py:975` | ok | other | 3.38 | here: blind = first pass |

## tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py (40 tests, 77.5 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_wildmatch_follows_gits_documented_semantics[for_operator/*.md-for_operator/2026-11-28_top_up_x.md-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[for_operator/*.md-for_operator/done/2026-11-28_top_up_x.md-False]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[for_operator/[0-9]*.md-for_operator/2026-11-28_top_up_x.md-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[for_operator/[0-9]*.md-for_operator/README.md-False]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[for_operator/[!R]*.md-for_operator/README.md-False]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[for_operator/done/**-for_operator/done/x.md-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[for_operator/done/**-for_operator/done/a/b/x.md-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[for_operator/done/**-for_operator/x.md-False]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[bank/grants/**-bank/grants/2026-11-30.yaml-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[**/secret.yaml-secret.yaml-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[**/secret.yaml-a/b/secret.yaml-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[a/**/b.md-a/b.md-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[a/**/b.md-a/x/y/b.md-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[a/x**.md-a/x/y.md-False]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[a/x**.md-a/xyz.md-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[?.md-a.md-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[?.md-/.md-False]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[decisions.md-decisions.md-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[decisions.md-x/decisions.md-False]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[a[/]b-a/b-False]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[a\\*b-a*b-True]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_wildmatch_follows_gits_documented_semantics[a\\*b-axb-False]` | R1 |  | yes | match `seldon/core/wildmatch.py:102` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_a_malformed_pattern_is_refused[]` | R1 |  | yes | validate `seldon/core/wildmatch.py:112` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_a_malformed_pattern_is_refused[/etc/x]` | R1 |  | yes | validate `seldon/core/wildmatch.py:112` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_a_malformed_pattern_is_refused[../x]` | R1 |  | yes | validate `seldon/core/wildmatch.py:112` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_a_malformed_pattern_is_refused[a/[bc]` | R1 |  | yes | validate `seldon/core/wildmatch.py:112` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_a_malformed_pattern_is_refused[3]` | R1 |  | yes | validate `seldon/core/wildmatch.py:112` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_protected_paths_are_absent_unless_declared_and_a_bad_one_refuses_at_load` | R1 |  | yes | load_protected (reads dispatch block) `seldon/core/lane.py:134` | ok | controls and limits | 4.06 | here: blind = first pass |
| `test_the_protected_list_narrows_a_lanes_writes` | R1 |  | yes | outside_writes; protected_written `seldon/core/lane.py:128; seldon/core/lane.py:145` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_verify_warns_on_a_protected_pattern_that_matches_no_tracked_path` | R1 |  | yes | unmatched_protected `seldon/core/lane.py:153` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_seldon_verify_names_the_pattern_that_protects_nothing` | R2 |  | yes | check_protected_paths (warn or pass inline over git ls-files) `seldon/commands/verify.py:453-480` | ok | other | 4.94 | here: blind = first pass |
| `test_a_build_branch_that_writes_for_operator_done_is_refused_before_any_gate` | R1 | W | no | protected_written `seldon/core/lane.py:145` | ok | merge decision | 14.12 | here: blind = first pass |
| `test_a_lane_branch_whose_writes_list_bank_grants_is_refused_all_the_same` | R1 | W | no | protected_written `seldon/core/lane.py:145` | ok | merge decision | 15.44 | here: blind = first pass |
| `test_a_branch_that_writes_no_protected_path_still_merges` | R1 | W | no | protected_written `seldon/core/lane.py:145` | ok | merge decision | 15.23 | here: blind = first pass |
| `test_an_operators_move_is_one_governed_commit` | R2 | W | no | commit_governed (deletable admit) `seldon/core/desktop_commit.py:613-626` | ok | other: desktop commit | 7.01 | here: adjudicated (B) |
| `test_a_deletion_outside_the_roots_or_never_tracked_is_still_refused` | R2 |  | yes | commit_governed `seldon/core/desktop_commit.py:599-628` | ok | other: desktop commit | 4.10 | here: adjudicated (A) |
| `test_a_glob_takes_the_items_and_leaves_done_out` | R1 | R2,W | no | kind_of / message_for `seldon/core/desktop_commit.py:302-325` | ok | other: desktop commit | 4.76 | here: adjudicated (neither) |
| `test_every_exact_path_and_directory_works_as_before` | R1 | W | no | kind_of / message_for / _declared_paths `seldon/core/desktop_commit.py:211;seldon/core/desktop_commit.py:302-3…` | ok | other: desktop commit | 4.49 | here: adjudicated (neither) |
| `test_a_glob_written_as_a_directory_is_refused` | R1 |  | yes | settings (reads desktop_commit block) `seldon/core/desktop_commit.py:140` | ok | other: desktop commit | 3.19 | here: blind = first pass |
| `test_a_renumbered_task_carries_its_new_number_into_its_own_checks_and_addendum_glob` | R1 |  | yes | rereferenced / retitled / renumbered_name `seldon/core/ooda.py:478-545` | ok | other: registration and filing | 0.05 | here: adjudicated (A) |

## tests/test_sel101_part_a.py (40 tests, 72.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[HOME={v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[export HOME={v} && cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[HOME={v} && cd; cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[FOO=1 HOME={v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[export -n HOME={v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.03 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[declare -x HOME={v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[typeset HOME={v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.03 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[readonly HOME={v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[builtin export HOME={v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.02 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[HOME={v}; builtin cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.07 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[HOME={v}; command cd; cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_a_line_level_home_change_reads_that_home[HOME={v}; cd /tmp && cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel101_a_home_change_the_line_may_not_make_still_reads_the_home_it_began_with[false && HOME={o}; cd && cat vault/secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel101_a_home_change_the_line_may_not_make_still_reads_the_home_it_began_with[(HOME={o}); cd && cat vault/secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel101_a_bare_cd_after_unset_home_stays_where_the_line_is` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel101_a_home_change_away_from_the_guarded_parent_is_not_refused[HOME={o}; cd && cat secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel101_a_home_change_away_from_the_guarded_parent_is_not_refused[export HOME={o} && cd && cat secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel101_a_home_change_away_from_the_guarded_parent_is_not_refused[export HOME; cd && cat secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel101_the_new_spellings_are_planted_and_the_tilde_word_is_a_known_gap` | R1 |  | yes | - `seldon/core/controls.py:165,185` | no function named (a pass, a pin, or "same" as the row above) | controls and limits | 0.01 | here: blind = first pass |
| `test_sel101_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[home_assigned_cd]` | R1 | W-adapter | no | refusal,planted_requests `seldon/core/controls.py:772,1167` | ok | controls and limits | 0.04 | here: blind = first pass |
| `test_sel101_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[home_exported_cd]` | R1 | W-adapter | no | refusal,planted_requests `seldon/core/controls.py:772,1167` | ok | controls and limits | 0.06 | here: blind = first pass |
| `test_sel101_the_tilde_plant_reaches_the_guarded_file_and_the_guard_does_not_refuse_it` | R1 | W-adapter | no | refusal,planted_requests `seldon/core/controls.py:772,1167` | ok | controls and limits | 0.03 | here: blind = first pass |
| `test_sel101_the_controls_hold_each_new_plant_and_report_the_gap` | R1 | W-adapter | no | controls.refusal (via the hook); try_limits `seldon/core/controls.py:772; seldon/core/controls.py:1440-1451` | ok | controls and limits | 59.71 | here: adjudicated (B) |
| `test_sel101_a_guard_that_reads_only_a_prefix_home_fails_its_control` | R1 |  | yes | guard_controls `seldon/core/controls.py:1240` | ok | controls and limits | 0.04 | here: blind = first pass |
| `test_sel101_event_store_null_is_refused_at_load_naming_the_key` | R1 |  | yes | store_relpath,event_store_refusal `seldon/core/events.py:109-123` | ok | other: event store | 0.01 | here: blind = first pass |
| `test_sel101_the_accessor_names_the_store_and_refuses_a_null_block` | R1 |  | yes | store_relpath `seldon/core/events.py:109-123` | ok | other: event store | 0.01 | here: blind = first pass |
| `test_sel101_no_reader_outside_the_events_module_reads_the_store_path_key` | R1 |  | yes | - `seldon/**/*.py` | no function named (a pass, a pin, or "same" as the row above) | other | 0.28 | here: adjudicated (B) |
| `test_sel101_the_holder_record_is_found_under_a_different_tmpdir` | W-adapter |  | no | _holder_path,store_lock `seldon/core/events.py:499,629` | ok | other: event store | 0.02 | here: blind = first pass |
| `test_sel101_the_holder_directory_is_the_users_own` | W-adapter |  | no | _holder_path,store_lock `seldon/core/events.py:499,629` | ok | other: event store | 0.00 | here: blind = first pass |
| `test_sel101_a_lease_records_the_store_code_it_runs` | R2 |  | yes | Lease._take `seldon/core/dispatch.py:2733-2746` | ok | standing conditions and streaks | 0.02 | here: adjudicated (B) |
| `test_sel101_the_notice_is_silent_when_the_holders_store_code_is_on_disk` | R2 |  | yes | _get_store_lock_notice `seldon/commands/go.py:633-668` | ok | other: event store | 2.38 | here: blind = first pass |
| `test_sel101_a_touched_file_with_the_same_bytes_gives_no_notice` | R2 |  | yes | _get_store_lock_notice,store_code `seldon/commands/go.py:655-662` | ok | other: event store | 2.06 | here: blind = first pass |
| `test_sel101_a_holder_that_recorded_no_store_code_is_named` | R2 |  | yes | _get_store_lock_notice `seldon/commands/go.py:658-663` | ok | other: event store | 2.23 | here: blind = first pass |
| `test_sel101_the_notice_says_what_kickstart_ends_and_whose_step_it_is` | R2 |  | yes | _get_store_lock_notice `seldon/commands/go.py:633-684` | ok | check-in (stations) | 2.38 | here: blind = first pass |
| `test_sel101_a_dead_holder_gives_no_notice` | R2 |  | yes | _get_store_lock_notice `seldon/commands/go.py:648-653` | ok | other: event store | 1.93 | here: blind = first pass |
| `test_sel101_a_concurrent_line_of_the_registering_actor_is_not_the_registrations` | R2 |  | yes | _commit_registration_lines `seldon/commands/cc.py:787-791` | ok | other: registration and filing | 0.51 | here: blind = first pass |
| `test_sel101_the_registrations_own_lines_are_committed` | R2 | W-adapter | no | _commit_registration_lines `seldon/commands/cc.py:751-795` | ok | other: registration and filing | 0.44 | here: blind = first pass |
| `test_sel101_nested_captures_each_see_their_appends` | R2 |  | yes | append_events `seldon/core/events.py:297-298` | ok | other: event store | 0.00 | here: adjudicated (B) |
| `test_sel101_create_link_merges_on_from_rel_to` | R1 |  | yes | create_link `seldon/core/graph.py:68` | ok | other | 0.01 | here: adjudicated (B) |
| `test_sel101_a_replay_of_two_identical_link_created_lines_is_one_edge` | W-adapter | W | no | create_link `seldon/core/graph.py:85-98` | ok | other: event store | 0.30 | here: blind = first pass |

## tests/test_dispatch_disk.py (17 tests, 71.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_footprint_is_the_checked_out_tree_measured_from_git` | W-adapter |  | no | tree_bytes `seldon/core/dispatch.py:2964-2977` | ok | eligibility | 0.42 | here: blind = first pass |
| `test_the_probe_reads_the_fake_and_never_statvfs_when_it_is_set` | R2 |  | yes | free_bytes `seldon/core/dispatch.py:2950-2961` | ok | eligibility | 0.11 | here: blind = first pass |
| `test_the_probe_reads_the_volume_when_no_fake_is_set` | R2 |  | yes | free_bytes `seldon/core/dispatch.py:2950-2961` | ok | eligibility | 0.03 | here: blind = first pass |
| `test_a_fake_that_is_not_a_byte_count_is_refused` | R2 |  | yes | free_bytes `seldon/core/dispatch.py:2953-2955` | ok | eligibility | 0.01 | here: blind = first pass |
| `test_the_need_is_the_factor_times_the_footprint` | R2 |  | yes | disk_state `seldon/core/dispatch.py:3028-3069` | ok | eligibility | 2.37 | here: blind = first pass |
| `test_a_worktree_launch_is_measured_where_the_worktree_goes` | R2 |  | yes | disk_state `seldon/core/dispatch.py:3057-3060` | ok | eligibility | 1.75 | here: blind = first pass |
| `test_a_bad_need_factor_refuses_at_load[0]` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1317-1322` | ok | controls and limits | 2.30 | here: blind = first pass |
| `test_a_bad_need_factor_refuses_at_load[0.5]` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1317-1322` | ok | controls and limits | 1.82 | here: blind = first pass |
| `test_a_bad_need_factor_refuses_at_load[-1]` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1317-1322` | ok | controls and limits | 1.91 | here: blind = first pass |
| `test_a_bad_need_factor_refuses_at_load[2]` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1317-1322` | ok | controls and limits | 1.69 | here: blind = first pass |
| `test_a_bad_need_factor_refuses_at_load[True]` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1317-1322` | ok | controls and limits | 2.44 | here: blind = first pass |
| `test_an_unmeasurable_tree_refuses_rather_than_guessing` | R1 | R2 | yes | first_refusal_reason `seldon/core/dispatch.py:3474-3483` | ok | eligibility | 0.11 | here: blind = first pass |
| `test_a_shortfall_refuses_cleanly_and_names_need_free_and_path` | R1 | R2,W | no | _refusal_lines; disk_state `seldon/commands/dispatch.py:2488-2493; seldon/core/dispatch.py:3054-3…` | ok | eligibility | 3.60 | here: adjudicated (neither) |
| `test_a_shortfall_is_counted_by_the_stuck_streak` | R1 | W | no | advance_stuck `seldon/core/dispatch.py:2523-2560` | ok | standing conditions and streaks | 9.69 | here: adjudicated (B) |
| `test_enough_space_launches_and_records_the_measurement` | W |  | no | disk_state `seldon/core/dispatch.py:3028` | ok | eligibility | 12.32 | here: blind = first pass |
| `test_a_full_real_disk_cannot_fail_a_dispatcher_test` | W |  | no | free_bytes `seldon/core/dispatch.py:2950` | ok | eligibility | 13.05 | here: blind = first pass |
| `test_a_pass_launching_several_worktrees_measures_again_before_each` | R2 | W | no | pass_parallel (disk_recheck) `seldon/commands/dispatch_worktree.py:414-424` | ok | launch planning | 17.97 | here: adjudicated (A) |

## tests/test_sel103_cut_over.py (9 tests, 70.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_cut_over_then_two_parallel_tasks_then_back` | W |  | no | cut_over `seldon/core/event_ref.py:523` | ok | other: event store | 31.80 | here: blind = first pass |
| `test_dry_run_prints_the_steps_and_writes_nothing` | R2 | W | no | cut_over_plan `seldon/core/event_ref.py:499-520` | ok | other: event store | 3.36 | here: adjudicated (B) |
| `test_refuses_a_dirty_tree` | R2 |  | yes | _check_ready `seldon/core/event_ref.py:392-406` | ok | other: event store | 2.54 | here: blind = first pass |
| `test_refuses_a_held_pass_lease` | R2 | W | no | cut_over `seldon/core/event_ref.py:532-544` | ok | other: event store | 3.62 | here: adjudicated (neither) |
| `test_refuses_a_session_in_flight` | R2 |  | yes | _check_ready `seldon/core/event_ref.py:411-414` | ok | other: event store | 4.22 | here: blind = first pass |
| `test_refuses_a_store_that_is_not_an_append_to_the_ref` | R2 | W | no | seal; _forward `seldon/core/event_ref.py:159-166; seldon/core/event_ref.py:566-569` | no function named (a pass, a pin, or "same" as the row above) | other: event store | 4.09 | here: adjudicated (neither) |
| `test_refuses_the_wrong_branch_and_a_second_cut_over` | R2 |  | yes | _check_ready `seldon/core/event_ref.py:386-395` | ok | other: event store | 7.54 | here: blind = first pass |
| `test_a_straggler_append_to_the_tracked_path_is_carried_into_the_common_store` | R2 | W | no | _stragglers; _forward `seldon/core/event_ref.py:481-496; seldon/core/event_ref.py:604-606` | no function named (a pass, a pin, or "same" as the row above) | other: event store | 4.56 | here: adjudicated (B) |
| `test_refuses_a_kept_worktree_whose_lines_main_lacks_and_reports_branches_that_change_the_store` | R2 | W | no | _check_ready; kept_trees `seldon/core/event_ref.py:418-424; seldon/core/event_ref.py:428-460` | ok | other: event store | 8.98 | here: adjudicated (neither) |

## tests/test_sel073_part_a.py (27 tests, 70.5 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_part_a_the_four_reported_spellings_are_known_gaps` | R1 |  | yes | KNOWN_GAP_SPELLINGS `seldon/core/controls.py:185` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_each_new_known_gap_is_planted_and_reaches_the_guarded_file_in_a_real_shell[brace_expansion]` | R1 | W-adapter | no | refusal `seldon/core/controls.py:772-840` | ok | other: hooks | 0.02 | here: blind = first pass |
| `test_part_a_each_new_known_gap_is_planted_and_reaches_the_guarded_file_in_a_real_shell[ansi_c_quote]` | R1 | W-adapter | no | refusal `seldon/core/controls.py:772-840` | ok | other: hooks | 0.02 | here: blind = first pass |
| `test_part_a_each_new_known_gap_is_planted_and_reaches_the_guarded_file_in_a_real_shell[nested_shell]` | R1 | W-adapter | no | refusal `seldon/core/controls.py:772-840` | ok | other: hooks | 0.03 | here: blind = first pass |
| `test_part_a_each_new_known_gap_is_planted_and_reaches_the_guarded_file_in_a_real_shell[command_substitution]` | R1 | W-adapter | no | refusal `seldon/core/controls.py:772-840` | ok | other: hooks | 0.03 | here: blind = first pass |
| `test_part_a_the_reviews_own_spellings_are_not_refused_and_so_must_be_reported[brace_expansion]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_the_reviews_own_spellings_are_not_refused_and_so_must_be_reported[ansi_c_quote]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_the_reviews_own_spellings_are_not_refused_and_so_must_be_reported[nested_shell]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_the_reviews_own_spellings_are_not_refused_and_so_must_be_reported[command_substitution]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_the_controls_report_every_known_gap_and_still_say_ok` | R1 | W-adapter | no | controls.refusal (via the hook); try_limits `seldon/core/controls.py:772; seldon/core/controls.py:1440-1451` | ok | controls and limits | 70.29 | here: adjudicated (B) |
| `test_part_a_cd_options_and_pushd_are_followed_to_the_guarded_directory[cd -P {p} && cat vault/secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_cd_options_and_pushd_are_followed_to_the_guarded_directory[cd -L {p}; cat vault/secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_cd_options_and_pushd_are_followed_to_the_guarded_directory[cd -- {p} && cat vault/secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_cd_options_and_pushd_are_followed_to_the_guarded_directory[cd -P -- {v} && cat secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_cd_options_and_pushd_are_followed_to_the_guarded_directory[pushd {p} && cat vault/secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_cd_options_and_pushd_are_followed_to_the_guarded_directory[pushd -- {v}; cat secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_cd_options_and_pushd_are_followed_to_the_guarded_directory[cd {p} && pushd vault && cat secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_cd_options_do_not_refuse_what_does_not_reach_the_guarded_directory[cd -P {p} && cat vault/notes.txt]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_cd_options_do_not_refuse_what_does_not_reach_the_guarded_directory[pushd {v} && cat notes.txt]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_cd_options_do_not_refuse_what_does_not_reach_the_guarded_directory[cd -- {p}/other && cat secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_a_each_cd_form_is_a_planted_control_the_guard_refuses[cd_option]` | R1 |  | yes | refusal `seldon/core/controls.py:772-840` | ok | other: hooks | 0.00 | here: blind = first pass |
| `test_part_a_each_cd_form_is_a_planted_control_the_guard_refuses[cd_end_of_options]` | R1 |  | yes | refusal `seldon/core/controls.py:772-840` | ok | other: hooks | 0.00 | here: blind = first pass |
| `test_part_a_each_cd_form_is_a_planted_control_the_guard_refuses[pushd]` | R1 |  | yes | refusal `seldon/core/controls.py:772-840` | ok | other: hooks | 0.01 | here: blind = first pass |
| `test_part_a_a_variable_is_not_resolved_with_the_hooks_environment` | R1 |  | yes | command_paths `seldon/core/controls.py:662-706` | ok | other: hooks | 0.00 | here: blind = first pass |
| `test_part_a_a_glob_word_holding_a_variable_is_not_expanded_with_the_hooks_environment` | R1 |  | yes | _glob_hit `seldon/core/controls.py:708-722` | ok | other: hooks | 0.00 | here: blind = first pass |
| `test_part_a_the_home_spellings_r44_names_are_still_read` | R1 |  | yes | _expand `seldon/core/controls.py:257-270` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_shell_variable_stays_a_known_gap` | R1 |  | yes | - `seldon/core/controls.py:KNOWN_GAP_SPELLINGS` | no function named (a pass, a pin, or "same" as the row above) | other: hooks | 0.00 | here: blind = first pass |

## tests/test_sel041_gate_call_sites.py (5 tests, 68.3 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_documents_only_task_merges_on_a_scoped_gate_without_the_full_suite` | R2 | W | no | gate_plan.plan `seldon/core/gate_plan.py:527-533; seldon/core/gate_plan.py:670-690` | ok | gate plan and record | 19.63 | here: adjudicated (neither) |
| `test_a_sliced_command_runs_and_a_red_one_keeps_the_branch_off_main` | R2 | W | no | gate_plan.plan; _merge `seldon/core/gate_plan.py:574-590; seldon/commands/dispatch_worktree.p…` | ok | gate plan and record | 14.47 | here: adjudicated (neither) |
| `test_an_unmatched_path_makes_the_merge_gate_full_and_says_why` | R2 | W | no | plan `seldon/core/gate_plan.py:613-614` | ok | gate plan and record | 16.51 | here: blind = first pass |
| `test_a_project_without_slices_runs_its_gate_command_and_records_it` | R2 | W | no | gate_plan.plan (no_slices branch) `seldon/core/gate_plan.py:547-552` | ok | gate plan and record | 16.59 | here: adjudicated (B) |
| `test_the_regate_helper_plans_records_and_names_its_call_site` | R2 | W | no | _gate; gate_plan.plan `seldon/commands/dispatch_worktree.py:2025-2042; seldon/core/gate_plan…` | corrected: seldon/commands/dispatch_worktree.py:2025 lies in _gate (2005-2046); named function at `seldon/core/verdict_work.py:257 (plan)` | gate plan and record | 1.10 | here: adjudicated (B) |

## tests/test_sel043_environment_window.py (11 tests, 67.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_producer_in_its_session_or_its_gate_holds_nobody[session]` | R1 |  | yes | _holds `seldon/core/stations.py:2331-2347` | ok | eligibility | 0.13 | here: blind = first pass |
| `test_a_producer_in_its_session_or_its_gate_holds_nobody[gate]` | R1 |  | yes | _holds `seldon/core/stations.py:2331-2347` | ok | eligibility | 0.07 | here: blind = first pass |
| `test_a_producer_writing_its_primary_holds_and_the_refusal_says_who_what_and_since_when[pass]` | R1 |  | yes | _holds `seldon/core/stations.py:2331-2346` | ok | eligibility | 0.07 | here: blind = first pass |
| `test_a_producer_writing_its_primary_holds_and_the_refusal_says_who_what_and_since_when[merge]` | R1 |  | yes | _holds `seldon/core/stations.py:2331-2346` | ok | eligibility | 0.06 | here: blind = first pass |
| `test_a_lease_that_names_no_phase_holds_as_before` | R1 |  | yes | _holds `seldon/core/stations.py:2336-2338` | ok | eligibility | 0.11 | here: blind = first pass |
| `test_a_session_that_writes_a_repository_this_project_reads_or_this_project_itself_holds` | R1 |  | yes | _holds `seldon/core/stations.py:2331-2346` | ok | eligibility | 0.31 | here: blind = first pass |
| `test_the_review_pins_each_producer_at_the_revision_this_launch_reads` | W-adapter |  | no | environment_pin `seldon/core/stations.py:2349-2360` | ok | eligibility | 0.53 | here: blind = first pass |
| `test_mark_phase_rewrites_only_a_lease_this_process_holds` | R2 |  | yes | mark_phase `seldon/core/dispatch.py:2613-2645` | ok | standing conditions and streaks | 0.03 | here: adjudicated (B) |
| `test_gate_progress_reads_the_running_gates_log` | R2 |  | yes | gate_progress `seldon/core/stations.py:2400-2421` | ok | standing conditions and streaks | 0.00 | here: blind = first pass |
| `test_a_consumer_launches_while_its_producer_gates_and_waits_only_across_the_producers_merge` | R1 | W | no | _holds `seldon/core/stations.py:2331-2347` | ok | eligibility | 47.04 | here: adjudicated (B) |
| `test_the_serial_holder_records_session_gate_and_merge_on_its_lease` | W |  | no | mark_phase `seldon/core/dispatch.py:2613-2645` | ok | standing conditions and streaks | 19.26 | here: blind = first pass |

## tests/test_friction002_stop_hook_gate.py (9 tests, 67.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_launch_installs_the_stop_gate_hook` | R1 |  | yes | _session_settings (reads seldon.yaml) `seldon/commands/dispatch.py:3043-3075` | ok | launch | 2.19 | here: blind = first pass |
| `test_a_failing_check_keeps_the_session_alive_and_the_record_names_it` | R2 |  | yes | stop_gate `seldon/core/stations.py:1885-2101` | ok | gate plan and record | 4.58 | here: adjudicated (A) |
| `test_a_passing_session_ends_on_its_first_stop` | R2 |  | yes | stop_gate `seldon/core/stations.py:2049` | ok | gate plan and record | 3.64 | here: adjudicated (A) |
| `test_past_the_estimate_a_failing_session_keeps_working` | R1 | R2 | yes | spend_ceiling; stop_gate `seldon/core/stations.py:865-890; seldon/core/stations.py:2044-2049` | ok | gate plan and record | 3.33 | here: adjudicated (neither) |
| `test_the_band_ends_a_session_with_failing_checks_and_writes_a_hard_stop` | R2 | W-adapter | no | stop_gate `seldon/core/stations.py:2046-2049, 2097-2100` | ok | controls and limits | 3.51 | here: blind = first pass |
| `test_a_session_the_dispatcher_did_not_launch_ends_untouched` | R1 |  | yes | launch_for_session `seldon/core/stations.py:1524-1530` | ok | other: hooks | 3.16 | here: adjudicated (neither) |
| `test_the_milestone_station_reads_the_gate_record_and_runs_no_check` | R2 |  | yes | inspect (over gate_reading) `seldon/core/stations.py:2115-2190` | ok | check-in (stations) | 4.30 | here: adjudicated (neither) |
| `test_a_session_let_go_with_its_gate_unpassed_is_never_merged[passing]` | R2 | W | no | finish_session `seldon/commands/dispatch_worktree.py:1298-1308` | ok | finish classification | 19.70 | here: adjudicated (A) |
| `test_a_session_let_go_with_its_gate_unpassed_is_never_merged[failing]` | R2 | W | no | finish_session `seldon/commands/dispatch_worktree.py:1298-1308` | ok | finish classification | 22.61 | here: adjudicated (A) |

## tests/test_sel087_part_a.py (45 tests, 65.9 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_sel087_the_reviews_three_spellings_are_refused[cd && cat vault/secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_the_reviews_three_spellings_are_refused[builtin cd ~ && cat vault/secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | other: completion and returns | 0.04 | here: blind = first pass |
| `test_sel087_the_reviews_three_spellings_are_refused[command cd ~; cat vault/secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_sel087_the_reviews_refused_control_spelling_is_still_refused` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel087_a_bare_cd_moves_the_line_to_home[cd; cat vault/secrets/x]` | R1 |  | yes | refusal,simple_commands `seldon/core/controls.py:562,772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel087_a_bare_cd_moves_the_line_to_home[cd -P && cat vault/secrets/x]` | R1 |  | yes | refusal,simple_commands `seldon/core/controls.py:562,772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel087_a_bare_cd_moves_the_line_to_home[cd -- && grep -r k vault]` | R1 |  | yes | refusal,simple_commands `seldon/core/controls.py:562,772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel087_a_bare_cd_moves_the_line_to_home[cd /tmp && cd && cat vault/secrets/x]` | R1 |  | yes | refusal,simple_commands `seldon/core/controls.py:562,772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel087_a_bare_cd_moves_the_line_to_home[pushd /tmp && cd && cat vault/secrets/x]` | R1 |  | yes | refusal,simple_commands `seldon/core/controls.py:562,772` | ok | controls and limits | 0.04 | here: blind = first pass |
| `test_sel087_a_bare_cd_with_home_assigned_moves_to_that_home` | R1 |  | yes | refusal,simple_commands `seldon/core/controls.py:562,772` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel087_a_bare_cd_with_a_variable_home_assigned_stays_the_shell_variable_gap` | R1 |  | yes | refusal `seldon/core/controls.py:772-800` | ok | controls and limits | 0.12 | here: blind = first pass |
| `test_sel087_a_bare_cd_line_that_cannot_reach_the_guarded_directory_is_not_refused[cd && cat vault/notes.txt]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_bare_cd_line_that_cannot_reach_the_guarded_directory_is_not_refused[cd && cd {o} && cat vault/secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | other: completion and returns | 0.03 | here: blind = first pass |
| `test_sel087_a_bare_cd_line_that_cannot_reach_the_guarded_directory_is_not_refused[cd && cat secrets/x]` | R1 |  | yes | refusal `seldon/core/controls.py:772` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[builtin cd {p} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[command cd {p}; cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[command -p cd {p} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[command builtin cd {p} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[time cd {p} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.02 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[time -p cd {p} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.03 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[FOO=1 cd {p} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.05 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[FOO=1 builtin cd -P {p} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[builtin pushd {p} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[command pushd /tmp && command popd && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.05 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[builtin cd /tmp && builtin cd - && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.19 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[builtin cd && cat vault/secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_is_followed_as_cd[command cd; cat vault/secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_cd_the_line_does_not_run_as_a_builtin_does_not_move_the_reading[env cd {o} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_cd_the_line_does_not_run_as_a_builtin_does_not_move_the_reading[nice cd {o} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_sel087_a_cd_the_line_does_not_run_as_a_builtin_does_not_move_the_reading[nohup cd {o} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_cd_the_line_does_not_run_as_a_builtin_does_not_move_the_reading[sudo cd {o} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.03 | here: blind = first pass |
| `test_sel087_a_cd_the_line_does_not_run_as_a_builtin_does_not_move_the_reading[command -v cd {o} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_cd_the_line_does_not_run_as_a_builtin_does_not_move_the_reading[command -V cd {o} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_away_from_the_guarded_parent_is_not_refused[builtin cd {o} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_away_from_the_guarded_parent_is_not_refused[command cd {o}; cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.03 | here: blind = first pass |
| `test_sel087_a_wrapped_cd_away_from_the_guarded_parent_is_not_refused[FOO=1 cd {o} && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_sel087_each_followed_spelling_is_planted_and_cdpath_is_a_known_gap` | R1 |  | yes | PLANTED_SPELLINGS `seldon/core/controls.py:165-185` | ok | other: completion and returns | 0.04 | here: blind = first pass |
| `test_sel087_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[cd_bare]` | R1 | W-adapter | no | refusal `seldon/core/controls.py:772` | ok | other: completion and returns | 0.02 | here: blind = first pass |
| `test_sel087_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[builtin_cd]` | R1 | W-adapter | no | refusal `seldon/core/controls.py:772` | ok | other: completion and returns | 0.04 | here: blind = first pass |
| `test_sel087_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[command_cd]` | R1 | W-adapter | no | refusal `seldon/core/controls.py:772` | ok | other: completion and returns | 0.15 | here: blind = first pass |
| `test_sel087_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[assigned_cd]` | R1 | W-adapter | no | refusal `seldon/core/controls.py:772` | ok | other: completion and returns | 0.03 | here: blind = first pass |
| `test_sel087_the_bare_cd_plant_for_a_root_outside_home_assigns_home` | R1 | W-adapter | no | planted_requests,refusal `seldon/core/controls.py:1167,772` | ok | controls and limits | 0.09 | here: blind = first pass |
| `test_sel087_the_cdpath_plant_reaches_the_guarded_file_and_the_guard_does_not_refuse_it` | R1 | W-adapter | no | refusal,planted_requests `seldon/core/controls.py:772,1167` | ok | controls and limits | 0.03 | here: blind = first pass |
| `test_sel087_the_controls_hold_each_followed_plant_and_report_cdpath` | R1 | W-adapter | no | refusal; try_limits `seldon/core/controls.py:772,1427-1446` | ok | controls and limits | 64.69 | here: adjudicated (B) |
| `test_sel087_a_guard_that_does_not_follow_a_wrapped_cd_fails_its_control` | R1 |  | yes | guard_controls `seldon/core/controls.py:1240-1275` | ok | controls and limits | 0.05 | here: blind = first pass |

## tests/test_sel080_part_a.py (30 tests, 65.4 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_sel080_a_file_tools_path_holding_a_dollar_under_a_guarded_root_is_refused[Read-file_path-secrets/$x.md]` | R1 |  | yes | _resolve_literal `seldon/core/controls.py:286-300` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel080_a_file_tools_path_holding_a_dollar_under_a_guarded_root_is_refused[Edit-file_path-secrets/$/../x.md]` | R1 |  | yes | _resolve_literal `seldon/core/controls.py:286-300` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel080_a_file_tools_path_holding_a_dollar_under_a_guarded_root_is_refused[Write-file_path-secrets/${HOME}x]` | R1 |  | yes | _resolve_literal `seldon/core/controls.py:286-300` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel080_a_file_tools_path_holding_a_dollar_under_a_guarded_root_is_refused[Grep-path-secrets/$x]` | R1 |  | yes | _resolve_literal `seldon/core/controls.py:286-300` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel080_a_file_tools_path_holding_a_dollar_under_a_guarded_root_is_refused[Read-file_path-secrets/$(id)]` | R1 |  | yes | _resolve_literal `seldon/core/controls.py:286-300` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel080_a_relative_file_tool_path_holding_a_dollar_is_resolved_against_cwd` | R1 |  | yes | _resolve_literal `seldon/core/controls.py:272-296` | ok | other: hooks | 0.00 | here: blind = first pass |
| `test_sel080_a_file_tools_dollar_is_not_expanded_with_the_hooks_environment` | R1 |  | yes | _resolve_literal `seldon/core/controls.py:272-296` | ok | other: hooks | 0.00 | here: blind = first pass |
| `test_sel080_a_file_tools_tilde_is_still_expanded` | R1 |  | yes | _resolve_literal `seldon/core/controls.py:272-296` | ok | other: hooks | 0.00 | here: blind = first pass |
| `test_sel080_the_own_task_guard_reads_a_dollar_path_literally` | R1 |  | yes | own_task_refusal `seldon/core/controls.py:843-870` | ok | other: hooks | 0.01 | here: blind = first pass |
| `test_sel080_bash_words_holding_a_dollar_stay_the_known_gap` | R1 |  | yes | command_paths `seldon/core/controls.py:662-706` | ok | other: hooks | 0.01 | here: blind = first pass |
| `test_sel080_a_stack_builtin_does_not_leave_the_parser_at_the_last_pushed_directory[pushd -n /tmp && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445-510` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel080_a_stack_builtin_does_not_leave_the_parser_at_the_last_pushed_directory[pushd /tmp && popd && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445-510` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel080_a_stack_builtin_does_not_leave_the_parser_at_the_last_pushed_directory[pushd /tmp && pushd +1 && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445-510` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel080_a_stack_builtin_does_not_leave_the_parser_at_the_last_pushed_directory[pushd /tmp && pushd -0 && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445-510` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel080_a_stack_builtin_does_not_leave_the_parser_at_the_last_pushed_directory[pushd /tmp && pushd && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445-510` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel080_a_stack_builtin_does_not_leave_the_parser_at_the_last_pushed_directory[cd /tmp && cd - && cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445-510` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel080_a_stack_builtin_does_not_leave_the_parser_at_the_last_pushed_directory[cd /tmp; cd -P -; cat secrets/x]` | R1 |  | yes | _stack_move `seldon/core/controls.py:445-510` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel080_a_stack_builtin_does_not_leave_the_parser_at_the_last_pushed_directory[pushd -n /tmp; popd -n; pushd /tmp; popd; grep -r k secr…` | R1 |  | yes | _stack_move `seldon/core/controls.py:445-510` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel080_a_directory_only_pushed_without_a_change_is_one_the_line_can_reach` | R1 |  | yes | _command_reach `seldon/core/controls.py:724-770` | ok | other: hooks | 0.01 | here: blind = first pass |
| `test_sel080_a_line_that_cannot_reach_the_guarded_directory_is_not_refused[pushd -n {v} && cat secrets/x]` | R1 |  | yes | _command_reach `seldon/core/controls.py:724-770` | ok | other: hooks | 0.01 | here: blind = first pass |
| `test_sel080_a_line_that_cannot_reach_the_guarded_directory_is_not_refused[cd {o} && popd -n && cat secrets/x]` | R1 |  | yes | _command_reach `seldon/core/controls.py:724-770` | ok | other: hooks | 0.01 | here: blind = first pass |
| `test_sel080_a_line_that_cannot_reach_the_guarded_directory_is_not_refused[pushd {v} && popd && cd {o} && cat secrets/x]` | R1 |  | yes | _command_reach `seldon/core/controls.py:724-770` | ok | other: hooks | 0.01 | here: blind = first pass |
| `test_sel080_a_line_that_cannot_reach_the_guarded_directory_is_not_refused[cd {o} && cd - && cat notes.txt]` | R1 |  | yes | _command_reach `seldon/core/controls.py:724-770` | ok | other: hooks | 0.01 | here: blind = first pass |
| `test_sel080_the_sel073_cd_forms_are_still_followed` | R1 |  | yes | _stack_operand_move `seldon/core/controls.py:472-510` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel080_each_stack_form_is_a_planted_spelling` | R1 |  | yes | - `seldon/core/controls.py:PLANTED_SPELLINGS` | no function named (a pass, a pin, or "same" as the row above) | other: hooks | 0.00 | here: blind = first pass |
| `test_sel080_each_stack_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[pushd_no_change]` | R1 | W-adapter | no | refusal; planted_requests `seldon/core/controls.py:772,1167` | ok | controls and limits | 0.06 | here: adjudicated (B) |
| `test_sel080_each_stack_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[popd]` | R1 | W-adapter | no | refusal; planted_requests `seldon/core/controls.py:772,1167` | ok | controls and limits | 0.04 | here: adjudicated (B) |
| `test_sel080_each_stack_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[pushd_rotation]` | R1 | W-adapter | no | refusal; planted_requests `seldon/core/controls.py:772,1167` | ok | controls and limits | 0.06 | here: adjudicated (B) |
| `test_sel080_each_stack_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[cd_back]` | R1 | W-adapter | no | refusal; planted_requests `seldon/core/controls.py:772,1167` | ok | controls and limits | 0.04 | here: adjudicated (B) |
| `test_sel080_the_controls_hold_every_stack_plant` | R1 | W-adapter | no | refusal via guard_controls `seldon/core/controls.py:772,1240-1267` | ok | controls and limits | 65.14 | here: adjudicated (B) |

## tests/test_sel111_return_closes_at_merge.py (6 tests, 65.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_return_written_from_an_unmerged_worktree_leaves_its_filings_open_until_the_merge` | R2 | W | no | work_on_main (git branch and event reads inline); close_at_merge `seldon/core/returns.py:893; seldon/core/returns.py:933` | ok | finish classification | 8.17 | here: blind = first pass |
| `test_a_return_written_when_its_task_is_completed_closes_at_once` | R2 | W | no | work_on_main `seldon/core/returns.py:895-910` | ok | other: completion and returns | 6.25 | here: adjudicated (B) |
| `test_a_return_written_on_main_closes_at_once` | R2 | W | no | work_on_main `seldon/core/returns.py:904-905` | ok | other: completion and returns | 6.25 | here: adjudicated (B) |
| `test_an_in_progress_task_whose_finish_merged_closes_at_once` | R2 |  | yes | work_on_main `seldon/core/returns.py:907-910` | ok | other: completion and returns | 8.57 | here: adjudicated (A) |
| `test_addendum_01_the_pass_landing_a_dead_supervisors_task_closes_the_filings_its_session_left_open` | R2 | W | no | _file_return_at_merge `seldon/commands/dispatch_worktree.py:2946-2960` | ok | sweep and reconcile | 28.75 | here: adjudicated (B) |
| `test_an_existing_return_re_run_from_the_worktree_still_waits` | R2 |  | yes | write_return existing path -> _close_or_defer `seldon/core/returns.py:784-792,916-932` | ok | other: completion and returns | 7.04 | here: adjudicated (A) |

## tests/test_sel115_network_gate.py (18 tests, 64.4 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_none_header_refuses_webfetch_websearch_and_every_mcp_tool[WebFetch-tool_input0]` | R1 |  | yes | network_refusal `seldon/core/controls.py:938` | ok | controls and limits | 2.06 | here: blind = first pass |
| `test_a_none_header_refuses_webfetch_websearch_and_every_mcp_tool[WebSearch-tool_input1]` | R1 |  | yes | network_refusal `seldon/core/controls.py:938` | ok | controls and limits | 2.90 | here: blind = first pass |
| `test_a_none_header_refuses_webfetch_websearch_and_every_mcp_tool[mcp__planted__fetch-tool_input2]` | R1 |  | yes | network_refusal `seldon/core/controls.py:938` | ok | controls and limits | 2.11 | here: blind = first pass |
| `test_an_allowlist_admits_a_webfetch_to_a_listed_host_only` | R1 |  | yes | host_allowed `seldon/core/controls.py:926` | ok | controls and limits | 2.28 | here: blind = first pass |
| `test_an_allowlist_refuses_websearch_and_every_mcp_server_it_does_not_name` | R1 |  | yes | network_refusal `seldon/core/controls.py:938` | ok | controls and limits | 2.13 | here: blind = first pass |
| `test_a_tool_that_is_none_of_these_is_unchanged` | R1 |  | yes | network_refusal `seldon/core/controls.py:938` | ok | controls and limits | 2.81 | here: blind = first pass |
| `test_a_gate_not_told_to_hold_the_network_holds_nothing` | R2 |  | yes | tool_gate_command `seldon/commands/dispatch_stations.py:756-778` | ok | controls and limits | 2.91 | here: blind = first pass |
| `test_the_launch_line_holds_the_network` | R1 |  | yes | _session_settings `seldon/commands/dispatch.py:3043` | ok | launch | 2.93 | here: blind = first pass |
| `test_a_dispatched_sessions_refusal_writes_one_network_refused` | R2 |  | yes | tool_gate_command `seldon/commands/dispatch_stations.py:756-778` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_an_admitted_call_and_a_planted_call_write_nothing` | R1 | R2 | yes | network_refusal; _record_network_refused `seldon/core/controls.py:938-950; seldon/commands/dispatch_stations.py…` | ok | controls and limits | 0.03 | here: adjudicated (B) |
| `test_the_network_is_tried_by_planted_calls_and_holds` | R1 | W-adapter | no | network_refusal; network_controls `seldon/core/controls.py:938-950; seldon/core/controls.py:1358-1386` | ok | controls and limits | 20.79 | here: adjudicated (B) |
| `test_a_launch_line_that_drops_the_network_flag_fails_its_network_control` | R1 | W-adapter | no | _went_wrong; network_controls `seldon/core/controls.py:1389-1393; seldon/core/controls.py:1358-1386` | ok | controls and limits | 19.79 | here: adjudicated (neither) |
| `test_a_gate_that_refuses_every_fetch_fails_its_admitted_plant` | R1 | W-adapter | no | _went_wrong; network_controls `seldon/core/controls.py:1389-1393; seldon/core/controls.py:1358-1386` | ok | controls and limits | 3.43 | here: adjudicated (neither) |
| `test_the_reader_records_every_bash_command_naming_a_host_off_the_header` | R1 |  | yes | egress_outside `seldon/core/controls.py:1110` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_a_none_header_records_the_listed_host_too` | R1 |  | yes | egress_outside `seldon/core/controls.py:1110` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_the_finish_reads_the_sessions_log_against_its_header_and_records_it` | R1 | R2,W-adapter | no | egress_outside (via _read_egress_of) `seldon/commands/dispatch.py:3290-3307` | ok | controls and limits | 0.08 | here: adjudicated (B) |
| `test_replay_knows_the_three_network_records_as_audit_only` | R1 |  | yes | _AUDIT_ONLY_EVENT_TYPES `seldon/core/sync.py:83` | ok | other: event store | 0.00 | here: blind = first pass |
| `test_a_session_the_dispatcher_did_not_launch_is_not_read` | R2 | W-adapter | no | _read_egress_of `seldon/commands/dispatch.py:3294-3296` | ok | controls and limits | 0.12 | here: adjudicated (B) |

## tests/test_friction001_reconcile.py (8 tests, 62.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_governed_sync_line_is_committed_and_the_task_launches` | R2 | W | no | classify,reconcile `seldon/core/reconcile.py:302-428,459-518` | no function named (a pass, a pin, or "same" as the row above) | sweep and reconcile | 26.20 | here: blind = first pass |
| `test_a_cc_line_is_committed_and_the_task_launches` | R2 | W | no | classify `seldon/core/reconcile.py:302-428` | ok | sweep and reconcile | 17.74 | here: adjudicated (A) |
| `test_a_dirty_source_file_still_refuses_and_is_named` | R1 | R2,W | no | evaluate (c7); classify `seldon/core/dispatch.py:3377-3387; seldon/core/reconcile.py:426` | ok | eligibility | 9.51 | here: adjudicated (A) |
| `test_a_non_append_only_store_change_refuses_and_is_named` | R2 | W | no | appended_rows `seldon/core/reconcile.py:177-197` | ok | sweep and reconcile | 7.14 | here: adjudicated (B) |
| `test_every_class_is_recognised_and_the_rest_is_named` | R2 |  | yes | classify `seldon/core/reconcile.py:302` | ok | sweep and reconcile | 0.25 | here: blind = first pass |
| `test_one_commit_per_class_naming_the_class_and_the_writers` | R1 | R2,W | no | message_for; classify; reconcile `seldon/core/reconcile.py:431-456; seldon/core/reconcile.py:302-428; s…` | ok | sweep and reconcile | 0.98 | here: adjudicated (neither) |
| `test_a_cadence_edit_beyond_last_instance_is_not_committed` | R2 |  | yes | cadence_only,classify `seldon/core/reconcile.py:214-226,384-389` | ok | sweep and reconcile | 0.21 | here: blind = first pass |
| `test_a_refused_commit_is_named_and_leaves_the_index_clean` | R2 | W-adapter | no | reconcile `seldon/core/reconcile.py:505-517` | ok | sweep and reconcile | 0.76 | here: adjudicated (B) |

## tests/test_attr001_union_attribute.py (15 tests, 62.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_append_only_files_are_the_ones_the_project_has` | R2 |  | yes | append_only_paths `seldon/core/hooks.py:525-570` | ok | other: hooks | 3.33 | here: blind = first pass |
| `test_a_project_without_a_governed_graph_or_prior_art_block_has_only_its_event_store` | R2 |  | yes | append_only_paths `seldon/core/hooks.py:525-570` | ok | other: hooks | 3.64 | here: blind = first pass |
| `test_an_ignored_log_is_not_declared` | R2 |  | yes | append_only_paths `seldon/core/hooks.py:563-568` | ok | other: hooks | 2.74 | here: blind = first pass |
| `test_an_unreadable_prior_art_ref_is_a_named_error_not_a_skip` | R2 |  | yes | append_only_paths `seldon/core/hooks.py:525` | ok | other: hooks | 2.69 | here: blind = first pass |
| `test_install_writes_and_commits_the_declaration_through_the_hooks` | R2 | W | no | union_missing, declare_union `seldon/core/hooks.py:577-620` | ok | other: hooks | 3.39 | here: adjudicated (B) |
| `test_install_extends_an_existing_file_and_keeps_what_was_there` | R2 |  | yes | declare_union `seldon/core/hooks.py:596-605` | ok | other: hooks | 6.61 | here: blind = first pass |
| `test_install_is_idempotent` | R2 |  | yes | declare_union `seldon/core/hooks.py:599-602` | ok | other: hooks | 4.39 | here: adjudicated (B) |
| `test_a_declaration_git_already_reads_is_not_repeated` | W-adapter |  | no | union_missing, union_files `seldon/core/hooks.py:577-585; seldon/core/worktree.py:361-373` | ok | other: hooks | 2.94 | here: adjudicated (A) |
| `test_seldon_hooks_install_writes_the_declaration` | W |  | no |  | no function named (a pass, a pin, or "same" as the row above) | other: hooks | 5.24 | here: blind = first pass |
| `test_dispatch_reads_the_missing_declaration_as_a_value` | R2 |  | yes | union_state `seldon/core/dispatch.py:3258-3277` | ok | eligibility | 5.32 | here: adjudicated (B) |
| `test_a_project_whose_append_only_files_are_undeclared_refuses_every_launch` | R1 |  | yes | evaluate `seldon/core/dispatch.py:3451 (c16), first_refusal_reason 3488` | ok | eligibility | 1.74 | here: blind = first pass |
| `test_a_pass_declares_the_missing_attribute_itself_and_commits_it_alone` | W |  | no | _declare_union `seldon/commands/dispatch.py:443` | ok | sweep and reconcile | 6.74 | here: blind = first pass |
| `test_a_pass_leaves_an_edited_gitattributes_alone_and_c16_names_the_files` | R2 |  | yes | _declare_union `seldon/commands/dispatch.py:452-455` | ok | sweep and reconcile | 3.47 | here: adjudicated (A) |
| `test_without_the_declaration_the_rebase_conflicts_on_the_event_store` | W-adapter |  | no | rebase `seldon/core/worktree.py:318` | ok | merge decision | 4.17 | here: blind = first pass |
| `test_with_the_declaration_the_rebase_merges_by_union_and_the_check_passes` | R1 | W-adapter | no | check_union_text `seldon/core/worktree.py:381` | ok | merge decision | 5.69 | here: adjudicated (B) |

## tests/test_sel120_home_writers.py (34 tests, 60.3 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[HOME+={a}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.03 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[printf -v HOME %s {v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.03 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[read HOME <<< {v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[printf -v HOME {v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[printf -vHOME {v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[read -r HOME <<< {v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.05 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[mapfile -t HOME <<< {v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[readarray -t HOME <<< {v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.03 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[export HOME+={a}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[builtin export HOME+={a}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[command export HOME+={a}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[declare HOME+={a}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.03 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[FOO=1 HOME+={a}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[builtin printf -v HOME %s {v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.03 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[command read HOME <<< {v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[HOME+={a} && cd; cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[HOME+={v} cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.04 | here: blind = first pass |
| `test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home[HOME[0]={v}; cd && cat secrets/x]` | R1 |  | yes | _line_home_change `seldon/core/controls.py:510-560` | ok | controls and limits | 0.05 | here: blind = first pass |
| `test_sel120_getopts_naming_home_moves_the_lines_home` | R1 | W-adapter | no | controls.refusal `seldon/core/controls.py:772` | ok | controls and limits | 0.03 | here: adjudicated (B) |
| `test_sel120_review_probes_no_longer_read_the_hooks_home_alone[HOME+=/GitHub; cd && cat x/y]` | R1 |  | yes | simple_commands `seldon/core/controls.py:562-660` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel120_review_probes_no_longer_read_the_hooks_home_alone[printf -v HOME /tmp/p; cd && cat x/y]` | R1 |  | yes | simple_commands `seldon/core/controls.py:562-660` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel120_review_probes_no_longer_read_the_hooks_home_alone[read HOME <<< /tmp/p; cd && cat x/y]` | R1 |  | yes | simple_commands `seldon/core/controls.py:562-660` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel120_an_append_before_the_cd_itself_is_read_both_ways` | R1 |  | yes | refusal,simple_commands `seldon/core/controls.py:562,772` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel120_the_append_reads_the_appended_home` | R1 |  | yes | simple_commands `seldon/core/controls.py:562` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel120_the_unknown_home_also_reads_every_directory_the_line_was_in` | R1 |  | yes | simple_commands `seldon/core/controls.py:562` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel120_a_command_that_does_not_write_home_moves_nothing[printf %s HOME; cd && cat secrets/x]` | R1 |  | yes | _home_write `seldon/core/controls.py:392-410` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel120_a_command_that_does_not_write_home_moves_nothing[read FOO <<< {v}; cd && cat secrets/x]` | R1 |  | yes | _home_write `seldon/core/controls.py:392-410` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel120_a_command_that_does_not_write_home_moves_nothing[HOMEX+={a}; cd && cat secrets/x]` | R1 |  | yes | _home_write `seldon/core/controls.py:392-410` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel120_the_review_spellings_are_planted_controls` | R1 |  | yes | - `seldon/core/controls.py:165,185` | no function named (a pass, a pin, or "same" as the row above) | controls and limits | 0.00 | here: blind = first pass |
| `test_sel120_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[home_appended_cd]` | R1 | W-adapter | no | controls.planted_requests; controls.refusal `seldon/core/controls.py:1167; seldon/core/controls.py:772` | ok | controls and limits | 0.05 | here: adjudicated (B) |
| `test_sel120_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[home_printf_cd]` | R1 | W-adapter | no | controls.planted_requests; controls.refusal `seldon/core/controls.py:1167; seldon/core/controls.py:772` | ok | controls and limits | 0.02 | here: adjudicated (B) |
| `test_sel120_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[home_read_cd]` | R1 | W-adapter | no | controls.planted_requests; controls.refusal `seldon/core/controls.py:1167; seldon/core/controls.py:772` | ok | controls and limits | 0.03 | here: adjudicated (B) |
| `test_sel120_the_controls_hold_each_new_plant` | R1 | W-adapter | no | controls.refusal (via the hook); try_limits `seldon/core/controls.py:772; seldon/core/controls.py:1240` | ok | controls and limits | 59.65 | here: adjudicated (B) |
| `test_sel120_a_guard_that_reads_only_sel101s_home_writers_fails_its_control` | R1 |  | yes | guard_controls `seldon/core/controls.py:1240-1267` | ok | controls and limits | 0.02 | here: blind = first pass |

## tests/test_dispatch_parallel_held.py (9 tests, 59.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_above_one_without_an_opt_in_record_is_a_finding_and_with_one_is_not` | R1 |  | yes | parallel_findings `seldon/core/qc.py:283-298,487-515` | ok | controls and limits | 0.05 | here: blind = first pass |
| `test_every_dispatch_block_in_the_portfolio_is_held_at_one` | R1 |  | yes | parallel_findings `seldon/core/qc.py:487-515` | ok | controls and limits | 3.64 | here: blind = first pass |
| `test_a_worktree_is_named_by_its_primary_checkout` | R2 |  | yes | repository_name `seldon/core/qc.py:441-465` | ok | controls and limits | n/a | here: adjudicated (neither) |
| `test_the_dispatcher_holds_a_parallel_pass_with_no_opt_in_record_to_one_lane` | R2 |  | yes | _pass `seldon/commands/dispatch.py:2057-2072` | ok | controls and limits | 21.76 | here: blind = first pass |
| `test_an_opted_in_project_passes_to_the_parallel_pass` | R2 |  | yes | _pass `seldon/commands/dispatch.py:2058-2075` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_opt_ins_are_read_from_seldons_register_for_a_project_with_none` | R1 |  | yes | parallel_opted_in `seldon/core/qc.py:468` | ok | controls and limits | 3.58 | here: blind = first pass |
| `test_r6_stations_are_live_in_the_code_path_before_any_project_may_opt_in` | R1 |  | yes | stations_live `seldon/core/stations.py:2794-2811;seldon/core/qc.py:468-485` | ok | controls and limits | 4.42 | here: blind = first pass |
| `test_a_session_a_parallel_pass_launched_is_inspected_by_its_supervisor` | W |  | no | - | no function named (a pass, a pin, or "same" as the row above) | check-in (stations) | 26.14 | here: blind = first pass |
| `test_the_worktree_station_is_read_from_the_supervisors_inspector` | R1 |  | yes | stations_live `seldon/core/stations.py:2811` | ok | controls and limits | 0.01 | here: blind = first pass |

## tests/test_sel113_held_to_one_lane.py (10 tests, 59.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_record_that_does_not_count_holds_the_pass_to_one_lane_and_names_the_record[no_baseline]` | R1 | R2 | yes | parallel_findings (reading problem) with _pass hold `seldon/core/qc.py:487` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_a_record_that_does_not_count_holds_the_pass_to_one_lane_and_names_the_record[undated]` | R1 | R2 | yes | parallel_findings (reading problem) with _pass hold `seldon/core/qc.py:487` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_a_record_that_does_not_count_holds_the_pass_to_one_lane_and_names_the_record[window]` | R1 | R2 | yes | parallel_findings (reading problem) with _pass hold `seldon/core/qc.py:487` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_a_held_pass_writes_no_refusal` | R2 |  | yes | _pass `seldon/commands/dispatch.py:2056` | ok | standing conditions and streaks | 0.01 | here: blind = first pass |
| `test_a_station_not_live_holds_to_one_lane_and_names_it` | R2 |  | yes | _held_to_one_lane `seldon/commands/dispatch.py:2038` | ok | standing conditions and streaks | 0.01 | here: blind = first pass |
| `test_above_the_first_max_with_only_an_opt_in_is_held_to_one_lane` | R2 |  | yes | parallel_hold; parallel_findings `seldon/commands/dispatch.py:3445-3498; seldon/core/qc.py:487-517` | ok | launch planning | 0.04 | here: adjudicated (B) |
| `test_a_counting_record_goes_to_the_parallel_pass_unheld` | R2 |  | yes | _pass (opt-in branch inline; stations and records stubbed) `seldon/commands/dispatch.py:2056-2069` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_status_prints_the_held_state` | R1 | R2 | yes | _held_line; parallel_hold `seldon/commands/dispatch.py:3502-3509; seldon/commands/dispatch.py:34…` | ok | launch planning | 0.02 | here: adjudicated (neither) |
| `test_a_held_pass_reaps_a_worktree_task_whose_supervisor_died` | W |  | no | - `seldon/commands/dispatch.py:2056` | no function named (a pass, a pin, or "same" as the row above) | sweep and reconcile | 55.52 | here: blind = first pass |
| `test_own_records_seldon_yaml_has_no_r9_finding` | R1 |  | yes | parallel_findings `seldon/core/qc.py:487` | ok | standing conditions and streaks | 3.42 | here: blind = first pass |

## tests/test_friction001_redrive.py (5 tests, 57.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_blocked_task_redriven_is_a_candidate_on_the_next_pass` | W |  | no | redrive `seldon/core/redrive.py:89` | ok | sweep and reconcile | 19.32 | here: blind = first pass |
| `test_redrive_refuses_a_task_that_is_not_blocked` | R2 |  | yes | redrive `seldon/core/redrive.py:113-120` | ok | sweep and reconcile | 5.32 | here: adjudicated (A) |
| `test_the_record_names_the_stop` | R1 | R2,W | no | answered_stop; redrive payload `seldon/core/redrive.py:52; seldon/core/redrive.py:122-126` | ok | sweep and reconcile | 5.53 | here: adjudicated (neither) |
| `test_the_dispatcher_redrives_its_own_wrong_tree_stop_once` | R2 | W | no | auto_redrive `seldon/core/redrive.py:163-172` | ok | sweep and reconcile | 18.45 | here: adjudicated (neither) |
| `test_any_other_stop_waits_for_a_session` | R2 |  | yes | auto_redrive `seldon/core/redrive.py:163-168` | ok | sweep and reconcile | 9.16 | here: adjudicated (A) |

## tests/test_disp001_launch.py (4 tests, 57.5 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_long_stem_is_ninety_characters` | R1 |  | yes | - | no function named (a pass, a pin, or "same" as the row above) | other | 0.03 | here: adjudicated (B) |
| `test_a_90_character_stem_launches_without_error` | R1 | W | no | _launch_cmd `seldon/commands/dispatch.py:3104-3141` | ok | launch | 20.43 | here: adjudicated (A) |
| `test_a_cli_exiting_before_its_first_turn_is_launch_failed_proposed_and_not_relaunched` | R2 | W | no | _finish_launch_failed (outcome and requeue inline in effectful finish) `seldon/commands/dispatch_worktree.py:1915-1948` | ok | finish classification | 12.13 | here: blind = first pass |
| `test_a_changed_task_file_clears_the_launch_failed_hold` | R2 | W | no | _launch_holds (c15 fingerprint compare reads events and task file) `seldon/commands/dispatch.py:3559-3580` | ok | eligibility | 24.96 | here: blind = first pass |

## tests/test_sel127_release_pass.py (14 tests, 56.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_supervisor_argv_imports_seldon_from_the_release_root_and_not_from_its_cwd` | W-adapter | W | no | supervisor_env `seldon/commands/dispatch_worktree.py:998,1025-1045` | ok | release and promotion | 9.12 | here: blind = first pass |
| `test_a_smoke_whose_import_step_times_out_holds_the_candidate_and_the_step_returns` | R2 | W,W-adapter | no | smoke; _build_smoke_promote; _hold `seldon/commands/release.py:102-107,166-196,251` | ok | release and promotion | 5.26 | here: adjudicated (neither) |
| `test_a_registered_repository_whose_seldon_yaml_does_not_parse_holds_the_candidate` | R2 |  | yes | smoke,_dispatches `seldon/commands/release.py:72-78,115-124` | no function named (a pass, a pin, or "same" as the row above) | release and promotion | 3.39 | here: blind = first pass |
| `test_a_concurrent_build_that_won_the_rename_is_the_release` | R2 |  | yes | build `seldon/release.py:176-183` | ok | release and promotion | 0.39 | here: adjudicated (A) |
| `test_a_rename_that_fails_otherwise_is_a_held_candidate` | R2 |  | yes | build; _build_smoke_promote `seldon/release.py:176-183; seldon/commands/release.py:175-178` | corrected: seldon/release.py:176 lies in build (144-188); named function at `seldon/commands/release.py:166 (_build_smoke_promote)` | release and promotion | 0.38 | here: adjudicated (A) |
| `test_a_release_step_that_raises_does_not_kill_the_pass_or_keep_its_lease` | W |  | no |  | no function named (a pass, a pin, or "same" as the row above) | release and promotion | 4.69 | here: blind = first pass |
| `test_a_pass_whose_merge_lands_seldon_yaml_in_seldons_checkout_makes_no_later_sweep_reconcile_or_launch` | W |  | no |  | no function named (a pass, a pin, or "same" as the row above) | merge decision | 20.66 | here: blind = first pass |
| `test_prune_keeps_current_previous_the_leased_and_the_newest_n_and_removes_the_rest` | R2 |  | yes | prune `seldon/release.py:284-308` | ok | release and promotion | 0.51 | here: blind = first pass |
| `test_prune_refuses_a_count_below_one` | R1 |  | yes | prune `seldon/release.py:289-290` | ok | release and promotion | 0.00 | here: blind = first pass |
| `test_a_promotion_removes_old_releases_by_the_configured_count_and_spares_a_leased_one` | R2 | W-adapter | no | retain,prune `seldon/commands/release.py:235-249` | no function named (a pass, a pin, or "same" as the row above) | release and promotion | 5.43 | here: blind = first pass |
| `test_planted_control_a_repository_whose_leases_cannot_be_read_stops_every_removal` | R2 | W | no | leased_releases, retain `seldon/commands/release.py:219-250` | ok | release and promotion | 4.73 | here: adjudicated (A) |
| `test_a_promotion_with_no_configured_count_removes_nothing_and_says_so` | R1 | W | no | retention_keep, retain `seldon/commands/release.py:206-216,235-250` | ok | release and promotion | 2.11 | here: adjudicated (A) |
| `test_seldons_own_seldon_yaml_configures_the_count` | R1 |  | yes | retention_keep `seldon/commands/release.py:206-216` | ok | release and promotion | 0.06 | here: blind = first pass |
| `test_the_supervisor_argv_runs_without_the_cwd_on_its_path_in_this_interpreter` | W-adapter |  | no | - | no function named (a pass, a pin, or "same" as the row above) | release and promotion | 0.06 | here: blind = first pass |

## tests/test_merge_commit_refused_at_finish.py (8 tests, 56.5 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_merge_commits_names_only_merges_past_the_fork` | W-adapter |  | no | branch_merge_commits (git merge-base and git log --merges) `seldon/core/worktree.py:334-355` | ok | other | 7.61 | here: blind = first pass |
| `test_the_refusal_message_names_the_commit_and_the_remedy` | R1 |  | yes | merge_commit_refusal `seldon/core/stations.py:1874-1884` | ok | check-in (stations) | 0.00 | here: blind = first pass |
| `test_the_stop_gate_refuses_a_branch_carrying_a_merge_commit` | R2 | W-adapter | no | stop_gate `seldon/core/stations.py:2079-2092;seldon/commands/dispatch_stations.p…` | ok | check-in (stations) | 10.74 | here: blind = first pass |
| `test_a_linear_branch_passes_exactly_as_before` | R2 |  | yes | stop_gate; _session_merges `seldon/core/stations.py:2049; seldon/commands/dispatch_stations.py:56…` | ok | gate plan and record | 7.07 | here: adjudicated (A) |
| `test_the_primary_checkout_is_not_judged` | R2 |  | yes | _session_merges `seldon/commands/dispatch_stations.py:577-580` | ok | gate plan and record | 5.25 | here: adjudicated (A) |
| `test_part_complete_refuses_a_branch_carrying_a_merge_commit` | R2 | W | no | part_complete_command `seldon/commands/dispatch_stations.py:319-326` | ok | check-in (stations) | 6.24 | here: adjudicated (B) |
| `test_part_complete_on_a_linear_branch_records_as_before` | R2 | W | no | part_complete_command `seldon/commands/dispatch_stations.py:319-326` | ok | check-in (stations) | 5.35 | here: adjudicated (B) |
| `test_the_filings_case_is_refused_at_the_finish_not_blocked_after_the_round` | R2 | W-adapter | no | stop_gate (merges); _session_merges `seldon/core/stations.py:2033-2040; seldon/commands/dispatch_stations.…` | ok | gate plan and record | 14.19 | here: adjudicated (B) |

## tests/test_dispatch_model_receipt.py (3 tests, 55.3 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_session_gets_the_lock_env_and_model_and_its_receipt_is_recorded` | W |  | no | _model_receipt `seldon/commands/dispatch.py:3143` | ok | launch | 20.16 | here: blind = first pass |
| `test_a_substituted_model_blocks_the_task_as_model_substituted` | R1 | R2,W | no | receipt; finish_session cascade `seldon/models.py:660; seldon/commands/dispatch_worktree.py:1310-1316` | corrected: seldon/models.py:660 lies in receipt (660-670); named function at `seldon/commands/dispatch_worktree.py:1163 (finish_session)` | finish classification | 14.22 | here: adjudicated (neither) |
| `test_a_task_whose_header_names_a_role_is_launched_as_that_role` | R1 | W | no | check_task_models; launch_spec_for `seldon/models.py:754; seldon/models.py:598` | ok | launch | 20.93 | here: adjudicated (A) |

## tests/test_sel065_seven_filings.py (32 tests, 51.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_non_finite_station_value_is_refused[nan-cpi_huddle_below]` | R1 |  | yes | load_stations_config `seldon/core/stations.py:223` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_a_non_finite_station_value_is_refused[nan-inspection_reserve_share]` | R1 |  | yes | load_stations_config `seldon/core/stations.py:223` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_non_finite_station_value_is_refused[nan-judgment_sample_rate]` | R1 |  | yes | load_stations_config `seldon/core/stations.py:223` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_non_finite_station_value_is_refused[nan-spend_ceiling_factor]` | R1 |  | yes | load_stations_config `seldon/core/stations.py:223` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_non_finite_station_value_is_refused[nan-check_timeout_s]` | R1 |  | yes | load_stations_config `seldon/core/stations.py:223` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_non_finite_station_value_is_refused[inf-cpi_huddle_below]` | R1 |  | yes | load_stations_config `seldon/core/stations.py:223` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_non_finite_station_value_is_refused[inf-inspection_reserve_share]` | R1 |  | yes | load_stations_config `seldon/core/stations.py:223` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_non_finite_station_value_is_refused[inf-judgment_sample_rate]` | R1 |  | yes | load_stations_config `seldon/core/stations.py:223` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_non_finite_station_value_is_refused[inf-spend_ceiling_factor]` | R1 |  | yes | load_stations_config `seldon/core/stations.py:223` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_a_non_finite_station_value_is_refused[inf-check_timeout_s]` | R1 |  | yes | load_stations_config `seldon/core/stations.py:223` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_yaml_nan_and_inf_are_refused_as_the_filing_wrote_them` | R1 |  | yes | load_stations_config `seldon/core/stations.py:203` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_bare_part_heading_is_a_part_section_and_its_checks_are_read` | R1 |  | yes | part_criteria `seldon/core/stations.py:411` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_the_separated_forms_still_read_and_a_longer_name_is_not_taken_for_a` | R1 |  | yes | part_section `seldon/core/stations.py:351` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_registration_refuses_a_declared_part_whose_checks_no_station_would_run` | R1 |  | yes | parts_section_refusal `seldon/core/stations.py:459` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_the_registration_gate_applies_it` | R1 |  | yes | parts_section_refusal `seldon/core/stations.py:459` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_the_stop_gate_does_not_pass_a_part_whose_checks_ran_nowhere` | R1 |  | yes | stop_gate `seldon/core/stations.py:1887` | ok | check-in (stations) | 0.04 | here: adjudicated (A) |
| `test_the_stop_gate_runs_a_bare_headings_checks` | R1 |  | yes | stop_gate; part_criteria `seldon/core/stations.py:1887; seldon/core/stations.py:411` | ok | check-in (stations) | 0.08 | here: adjudicated (A) |
| `test_sel061s_premise_is_a_wait_until_its_date_not_a_false_premise` | R1 |  | yes | review_premises `seldon/core/stations.py:2436` | ok | eligibility | 0.01 | here: blind = first pass |
| `test_a_premise_with_no_at_is_still_false_and_an_unrunnable_wait_is_a_defect` | R1 |  | yes | review_premises `seldon/core/stations.py:2436` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_the_date_a_wait_names_is_read_from_its_statement_or_command` | R1 |  | yes | premise_until `seldon/core/stations.py:2482` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_sel061s_issue_no_longer_holds_it_once_its_premise_reads_as_a_wait` | R1 |  | yes | premise_holds `seldon/commands/dispatch_stations.py:211` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_a_waiting_task_is_refused_once_with_no_issue_then_launches_when_its_premise_holds` | R1 | R2,W | no | review_premises; _premise_wait `seldon/core/stations.py:2453-2459; seldon/commands/dispatch.py:3692-3…` | ok | eligibility | 31.58 | here: adjudicated (A) |
| `test_a_session_that_pulled_the_andon_is_not_merged_or_completed` | R2 | W | no | finish cascade; launch_andon_stops `seldon/commands/dispatch_worktree.py:1273-1282; seldon/commands/dispa…` | corrected: seldon/commands/dispatch_worktree.py:1273 lies in finish_session (1163-1323); named function at `seldon/commands/dispatch_worktree.py:1369` | finish classification | 14.92 | here: adjudicated (B) |
| `test_an_andon_in_the_primarys_store_is_read_by_the_finish` | R2 |  | yes | launch_andon_stops `seldon/commands/dispatch_worktree.py:1369` | ok | finish classification | 0.36 | here: blind = first pass |
| `test_the_andon_pulled_from_a_worktree_is_written_to_the_primarys_store` | W |  | no | stop_command; _session_tree `seldon/commands/dispatch_stations.py:403; seldon/commands/dispatch_st…` | ok | check-in (stations) | 0.41 | here: adjudicated (B) |
| `test_a_return_filed_before_its_answer_finishes_also_waits_on_it` | R1 |  | yes | _with_producer_wait `seldon/core/returns.py:561` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_file_return_applies_the_producer_wait` | R1 |  | yes | write_return `seldon/core/returns.py:741` | ok | other: completion and returns | 0.01 | here: adjudicated (B) |
| `test_status_names_the_station_that_holds_parallel_dispatch` | R2 |  | yes | parallel_hold `seldon/commands/dispatch.py:3445` | ok | launch planning | 0.01 | here: blind = first pass |
| `test_with_every_station_live_the_hold_is_the_opt_in_record` | R2 |  | yes | parallel_hold `seldon/commands/dispatch.py:3445` | ok | launch planning | 4.02 | here: blind = first pass |
| `test_an_edit_of_the_tasks_own_spec_is_refused_at_the_tool` | R1 |  | yes | own_task_refusal `seldon/core/controls.py:843` | ok | controls and limits | 0.05 | here: blind = first pass |
| `test_a_findings_append_the_result_and_other_files_go_through` | R1 |  | yes | own_task_refusal `seldon/core/controls.py:843` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_the_tool_gate_refuses_the_dispatched_sessions_own_spec_edit` | R1 | W | no | own_task_refusal `seldon/core/controls.py:843` | ok | controls and limits | 0.26 | here: blind = first pass |

## tests/test_sel124_answering_session_stops_with_its_consumer_section.py (9 tests, 50.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_an_answering_session_with_no_consumer_section_is_held_to_write_it[no_section]` | R1 | R2 | yes | returns.section_refusal; stations.answers_section_reading `seldon/core/returns.py:468-483; seldon/core/stations.py:1827-1830` | ok | check-in (stations) | 6.26 | here: adjudicated (A) |
| `test_an_answering_session_with_no_consumer_section_is_held_to_write_it[no_body]` | R1 | R2 | yes | returns.section_refusal; stations.answers_section_reading `seldon/core/returns.py:468-483; seldon/core/stations.py:1827-1830` | ok | check-in (stations) | 5.43 | here: adjudicated (A) |
| `test_an_answering_session_with_its_section_passes_this_check[steps]` | R1 | R2 | yes | returns.section_refusal; stations.answers_section_reading `seldon/core/returns.py:468-483; seldon/core/stations.py:1825-1826` | ok | check-in (stations) | 5.44 | here: adjudicated (A) |
| `test_an_answering_session_with_its_section_passes_this_check[nothing_to_build]` | R1 | R2 | yes | returns.section_refusal; stations.answers_section_reading `seldon/core/returns.py:468-483; seldon/core/stations.py:1825-1826` | ok | check-in (stations) | 5.71 | here: adjudicated (A) |
| `test_a_nothing_to_build_header_with_no_reason_is_held_as_the_finish_would_refuse_it` | R1 | R2 | yes | returns.section_refusal; stations.stop_gate `seldon/core/returns.py:479-481; seldon/core/stations.py:2026-2032` | ok | check-in (stations) | 5.81 | here: adjudicated (A) |
| `test_a_task_with_no_answers_header_is_not_judged_by_this_check` | R2 |  | yes | returns.answering_section; stations.stop_gate `seldon/core/returns.py:497-498; seldon/core/stations.py:2026-2027` | ok | check-in (stations) | 7.22 | here: adjudicated (A) |
| `test_a_result_not_yet_written_fails_the_result_check_not_this_one` | R2 |  | yes | returns.answering_section `seldon/core/returns.py:499-500` | ok | check-in (stations) | 7.39 | here: adjudicated (A) |
| `test_an_answers_ref_that_does_not_resolve_is_unrunnable_and_never_holds_the_session` | R2 |  | yes | stations.answers_section_reading; stations.stop_gate `seldon/core/stations.py:1821-1824; seldon/core/stations.py:2031-2032` | ok | check-in (stations) | 7.44 | here: adjudicated (A) |
| `test_the_gate_and_the_finish_refuse_with_one_reader` | R1 |  | yes | section_refusal with consumer_section `seldon/core/returns.py:468-483` | ok | other: hooks | 0.04 | here: blind = first pass |

## tests/test_sel020_project_new_state_and_commit_paths.py (16 tests, 49.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_new_project_stays_clean_after_one_dry_run_pass` | W |  | no | - `seldon/core/project_new.py:246-259` | no function named (a pass, a pin, or "same" as the row above) | other | 11.97 | here: blind = first pass |
| `test_the_ignore_step_converges_and_keeps_existing_lines` | R2 |  | yes | ignore_step `seldon/core/project_new.py:246-259` | ok | other | 0.18 | here: blind = first pass |
| `test_the_ignore_step_accepts_a_tracked_rule_written_another_way` | W-adapter |  | no | _tracked_ignore_rule `seldon/core/project_new.py:216-225` | ok | other | 0.07 | here: adjudicated (A) |
| `test_a_rule_only_in_info_exclude_is_not_enough` | R2 |  | yes | _tracked_ignore_rule `seldon/core/project_new.py:216-225` | ok | other | 0.24 | here: blind = first pass |
| `test_the_copied_scan_program_keeps_the_venvs_symlink` | R2 |  | yes | environment_text `seldon/core/project_new.py:293-322` | ok | other | 0.05 | here: adjudicated (B) |
| `test_a_project_without_the_key_refuses_readme_exactly_as_before` | R1 |  | yes | kind_of `seldon/core/desktop_commit.py:302-316` | ok | other: desktop commit | 3.61 | here: blind = first pass |
| `test_declared_paths_commit_a_file_and_a_directory_and_refuse_the_rest` | R1 | W | no | kind_of `seldon/core/desktop_commit.py:302-315` | ok | other: desktop commit | 4.01 | here: blind = first pass |
| `test_a_declared_path_holding_a_planted_secret_is_refused_by_the_scan` | R2 |  | yes | _scan `seldon/core/desktop_commit.py:339-358` | ok | other: desktop commit | 4.25 | here: adjudicated (B) |
| `test_a_malformed_declared_list_is_refused[bad0]` | R1 |  | yes | _declared_paths `seldon/core/desktop_commit.py:211-250` | ok | other: desktop commit | 3.15 | here: blind = first pass |
| `test_a_malformed_declared_list_is_refused[bad1]` | R1 |  | yes | _declared_paths `seldon/core/desktop_commit.py:211-250` | ok | other: desktop commit | 2.98 | here: blind = first pass |
| `test_a_malformed_declared_list_is_refused[bad2]` | R1 |  | yes | _declared_paths `seldon/core/desktop_commit.py:211-250` | ok | other: desktop commit | 3.35 | here: blind = first pass |
| `test_a_malformed_declared_list_is_refused[bad3]` | R1 |  | yes | _declared_paths `seldon/core/desktop_commit.py:211-250` | ok | other: desktop commit | 2.88 | here: blind = first pass |
| `test_a_malformed_declared_list_is_refused[docs/]` | R1 |  | yes | _declared_paths `seldon/core/desktop_commit.py:211-250` | ok | other: desktop commit | 3.04 | here: blind = first pass |
| `test_a_malformed_declared_list_is_refused[bad5]` | R1 |  | yes | _declared_paths `seldon/core/desktop_commit.py:211-250` | ok | other: desktop commit | 3.79 | here: blind = first pass |
| `test_a_malformed_declared_list_is_refused[bad6]` | R1 |  | yes | _declared_paths `seldon/core/desktop_commit.py:211-250` | ok | other: desktop commit | 2.92 | here: blind = first pass |
| `test_a_declared_list_needs_a_scan_and_excludes_roots` | R1 |  | yes | settings `seldon/core/desktop_commit.py:140-170` | ok | other: desktop commit | 3.08 | here: blind = first pass |

## tests/test_sel091_neo4j_tests_start_on_an_empty_graph.py (1 tests, 47.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_sel091_a_dispatcher_claim_left_by_an_earlier_test_does_not_stop_a_later_tests_pass` | W |  | no | - | no function named (a pass, a pin, or "same" as the row above) | other | 47.58 | here: adjudicated (A) |

## tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py (14 tests, 47.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_stop_gate_that_deferred_its_full_tier_is_not_merge_evidence` | R1 |  | yes | deferred_full_tier, gate_evidence `seldon/commands/dispatch_worktree.py:1785, seldon/commands/dispatch_w…` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_a_stop_gate_that_deferred_nothing_is_read_as_before[None]` | R1 |  | yes | gate_evidence `seldon/commands/dispatch_worktree.py:1806` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_a_stop_gate_that_deferred_nothing_is_read_as_before[record1]` | R1 |  | yes | gate_evidence `seldon/commands/dispatch_worktree.py:1806` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_a_stop_gate_that_deferred_nothing_is_read_as_before[record2]` | R1 |  | yes | gate_evidence `seldon/commands/dispatch_worktree.py:1806` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_a_stop_gate_that_deferred_nothing_is_read_as_before[record3]` | R1 |  | yes | gate_evidence `seldon/commands/dispatch_worktree.py:1806` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_a_full_gate_run_still_stands_beside_a_deferred_stop_gate` | R1 |  | yes | gate_evidence `seldon/commands/dispatch_worktree.py:1806` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_evidence_narrower_than_the_deferred_full_gate_is_not_evidence[regate0]` | R1 |  | yes | gate_evidence `seldon/commands/dispatch_worktree.py:1806` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_the_merge_round_reads_the_stop_gate_record_the_finish_names` | R1 |  | yes | stop_gate_record `seldon/commands/dispatch_worktree.py:1793` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_the_merge_round_runs_the_deferred_full_gate_and_merges_on_its_gate_run` | R1 | W | no | deferred_full_tier `seldon/commands/dispatch_worktree.py:1785-1790` | ok | merge decision | 14.79 | here: adjudicated (B) |
| `test_the_merge_round_blocks_when_the_deferred_full_gate_fails` | R2 | W | no | _merge `seldon/commands/dispatch_worktree.py:2268-2276` | ok | merge decision | 14.70 | here: adjudicated (B) |
| `test_a_stop_gate_that_deferred_nothing_still_merges_on_its_checks` | R1 | W | no | gate_evidence `seldon/commands/dispatch_worktree.py:1806-1830` | ok | merge decision | 15.91 | here: blind = first pass |
| `test_a_superseded_return_is_skipped_and_its_re_filing_is_the_return` | R2 |  | yes | find_return `seldon/core/returns.py:338-366` | ok | other: completion and returns | 0.60 | here: blind = first pass |
| `test_two_live_returns_are_still_refused` | R2 |  | yes | find_return `seldon/core/returns.py:338-395` | ok | other: completion and returns | 0.73 | here: blind = first pass |
| `test_a_return_whose_only_file_is_superseded_is_no_return` | R2 |  | yes | find_return `seldon/core/returns.py:371-376` | ok | other: completion and returns | 0.25 | here: blind = first pass |

## tests/test_sel078_store_lock.py (4 tests, 46.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_an_append_waits_while_the_store_is_held_and_lands_after_the_holders_own` | W-adapter |  | no | store_lock `seldon/core/events.py:629` | ok | other: event store | 3.42 | here: blind = first pass |
| `test_an_append_waiting_on_a_file_that_is_replaced_writes_to_the_new_file` | W-adapter |  | no | _open_locked `seldon/core/events.py:579` | ok | other: event store | 3.30 | here: blind = first pass |
| `test_release_ends_the_hold_early_and_is_idempotent` | W-adapter |  | no | store_lock `seldon/core/events.py:629` | ok | other: event store | 0.18 | here: blind = first pass |
| `test_an_append_inside_the_merge_window_does_not_refuse_the_fast_forward` | W |  | no | store_lock `seldon/core/events.py:629` | ok | merge decision | 39.19 | here: blind = first pass |

## tests/test_sel176_an_unreadable_config_value_does_not_stop_promotion.py (9 tests, 45.3 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_key_is_named_in_both_observed_messages` | R1 |  | yes | unreadable_keys `seldon/core/dispatch.py:1025` | ok | release and promotion | 0.00 | here: blind = first pass |
| `test_the_pass_promotes_the_newer_release_and_the_pass_after_it_reads_the_configuration[unknown_key_in_a_closed_block]` | W |  | no | _config_unreadable `seldon/commands/dispatch.py:1197` | ok | release and promotion | 7.29 | here: blind = first pass |
| `test_the_pass_promotes_the_newer_release_and_the_pass_after_it_reads_the_configuration[value_of_a_known_key]` | W |  | no | _config_unreadable `seldon/commands/dispatch.py:1197` | ok | release and promotion | 12.96 | here: blind = first pass |
| `test_with_no_newer_release_the_pass_still_ends_rc1_and_the_condition_is_recorded_once` | R2 | W | no | _config_unreadable `seldon/commands/dispatch.py:1220-1237` | ok | release and promotion | 4.75 | here: adjudicated (B) |
| `test_a_consumer_pass_promotes_nothing_and_still_names_the_key_and_the_release` | R2 | W | no | _config_unreadable `seldon/commands/dispatch.py:1246-1248` | ok | release and promotion | 3.70 | here: adjudicated (B) |
| `test_the_kill_switch_is_read_and_nothing_is_promoted_while_it_is_on[stop_file]` | R2 |  | yes | _config_unreadable `seldon/commands/dispatch.py:1244-1245` | ok | release and promotion | 4.78 | here: adjudicated (A) |
| `test_the_kill_switch_is_read_and_nothing_is_promoted_while_it_is_on[disabled]` | R2 |  | yes | _config_unreadable `seldon/commands/dispatch.py:1244-1245` | ok | release and promotion | 3.61 | here: adjudicated (A) |
| `test_a_dry_run_records_and_promotes_nothing` | R2 |  | yes | _config_unreadable `seldon/commands/dispatch.py:1217-1218` | ok | release and promotion | 3.77 | here: adjudicated (A) |
| `test_a_record_the_store_cannot_take_does_not_stop_the_promotion` | R2 | W | no | _config_unreadable `seldon/commands/dispatch.py:1224-1236` | ok | release and promotion | 4.41 | here: adjudicated (B) |

## tests/test_sel125_r41_reads_a_merged_finish.py (16 tests, 44.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_merged_finish_on_a_passing_full_gate_completes_without_ungated_or_a_gate_of_main` | R2 |  | yes | merged_finish `seldon/core/completion_gate.py:159-190` | ok | other: completion and returns | 2.88 | here: adjudicated (A) |
| `test_the_guard_on_the_transition_records_the_merged_finish` | R2 |  | yes | guard `seldon/core/completion_gate.py:347-375` | ok | other: completion and returns | 3.90 | here: blind = first pass |
| `test_a_gate_run_source_counts_when_its_record_is_full_and_passing` | R2 |  | yes | merged_finish `seldon/core/completion_gate.py:142-190` | ok | other: completion and returns | 3.02 | here: blind = first pass |
| `test_a_declared_pass_record_covering_the_whole_tree_counts_as_r39_reads_it` | R1 | R2 | yes | gate_plan.full_pass_evidence; merged_finish `seldon/core/gate_plan.py:394-395; seldon/core/completion_gate.py:175-…` | ok | other: completion and returns | 2.68 | here: adjudicated (neither) |
| `test_a_pass_record_scoped_by_tree_paths_is_not_a_full_gate_and_is_refused` | R1 | R2 | yes | gate_plan.full_pass_evidence; merged_finish / blocked_completion wording `seldon/core/gate_plan.py:394-395; seldon/core/completion_gate.py:175-…` | ok | other: completion and returns | 2.82 | here: adjudicated (neither) |
| `test_a_merge_commit_not_on_main_is_refused_and_named` | R2 |  | yes | merged_finish `seldon/core/completion_gate.py:188-189` | ok | other: completion and returns | 2.83 | here: blind = first pass |
| `test_a_finish_with_no_merge_is_refused_as_before` | R2 |  | yes | blocked_completion `seldon/core/completion_gate.py:193-247` | ok | other: completion and returns | 2.58 | here: blind = first pass |
| `test_a_merge_gate_that_is_not_ok_or_not_full_is_refused[False-full]` | R1 | R2 | yes | gate_plan.full_pass_evidence; merged_finish / blocked_completion wording `seldon/core/gate_plan.py:382-388; seldon/core/completion_gate.py:175-…` | ok | other: completion and returns | 3.12 | here: adjudicated (neither) |
| `test_a_merge_gate_that_is_not_ok_or_not_full_is_refused[True-scoped]` | R1 | R2 | yes | gate_plan.full_pass_evidence; merged_finish / blocked_completion wording `seldon/core/gate_plan.py:382-388; seldon/core/completion_gate.py:175-…` | ok | other: completion and returns | 2.65 | here: adjudicated (neither) |
| `test_a_gate_run_record_that_failed_or_ran_dirty_is_refused_whatever_the_summary_says` | R2 |  | yes | merged_finish `seldon/core/completion_gate.py:142-190` | ok | other: completion and returns | 3.70 | here: blind = first pass |
| `test_a_merge_gate_naming_no_recorded_gate_run_is_refused` | R2 |  | yes | merged_finish `seldon/core/completion_gate.py:175-179` | ok | other: completion and returns | 2.57 | here: blind = first pass |
| `test_a_merge_blocked_parts_not_in_merge_is_still_refused` | R2 |  | yes | merged_finish `seldon/core/completion_gate.py:164-170` | ok | other: completion and returns | 2.73 | here: blind = first pass |
| `test_a_merge_on_stop_gate_evidence_is_not_a_full_gate_and_is_refused` | R1 | R2 | yes | gate_plan.full_pass_evidence; merged_finish / blocked_completion wording `seldon/core/gate_plan.py:382-395; seldon/core/completion_gate.py:175-…` | ok | other: completion and returns | 3.23 | here: adjudicated (neither) |
| `test_a_redrive_after_a_merged_finish_reads_only_the_newest_launchs_finish` | R1 |  | yes | newest_finish `seldon/core/completion_gate.py:115-129` | ok | other: completion and returns | 3.22 | here: blind = first pass |
| `test_a_redrive_with_no_finish_yet_does_not_read_the_earlier_merge` | R1 |  | yes | newest_finish `seldon/core/completion_gate.py:115-129` | ok | other: completion and returns | 2.90 | here: blind = first pass |
| `test_merged_finish_reads_the_newest_finish_after_the_newest_launch` | R1 |  | yes | newest_finish `seldon/core/completion_gate.py:115-129` | ok | other: completion and returns | 0.00 | here: blind = first pass |

## tests/test_disp003_regate.py (2 tests, 43.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_blocked_task_whose_checks_now_pass_is_regated_and_merged` | W |  | no | regate `seldon/commands/dispatch_worktree.py:3801` | ok | merge decision | 40.34 | here: blind = first pass |
| `test_regate_refuses_a_task_that_is_not_blocked_stop_gate_unpassed` | R2 |  | yes | regate `seldon/commands/dispatch_worktree.py:3819-3823` | ok | merge decision | 3.31 | here: blind = first pass |

## tests/test_sel070_part_a.py (30 tests, 42.9 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_part_a_an_unrunnable_launch_premise_is_not_read_as_a_wait` | R1 |  | yes | is_wait_premise `seldon/core/stations.py:2560-2573` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_part_a_c13_holds_an_unrunnable_launch_premise_on_its_open_issue` | R1 |  | yes | premise_holds `seldon/commands/dispatch_stations.py:211-240` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_part_a_an_unrunnable_launch_premise_over_three_passes_files_one_issue` | R2 | W | no | _open_premise_issue `seldon/commands/dispatch.py:3733-3755` | ok | eligibility | 15.56 | here: adjudicated (A) |
| `test_part_a_a_timed_out_check_is_unrunnable_not_a_wait` | R1 |  | yes | review_premises `seldon/core/stations.py:2436-2460` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_part_a_the_real_runner_marks_a_timeout` | W-adapter |  | no | run_check `seldon/core/stations.py:1131-1200` | ok | eligibility | 0.22 | here: blind = first pass |
| `test_part_a_the_wait_timeout_is_a_station_key_with_airflows_default` | R1 |  | yes | load_stations_config `seldon/core/stations.py:203-225` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_part_a_a_wait_expires_from_the_later_of_its_start_and_its_date` | R1 |  | yes | premise_wait_expired `seldon/core/stations.py:2500-2520` | ok | eligibility | 0.00 | here: blind = first pass |
| `test_part_a_a_wait_past_its_timeout_becomes_a_false_premise_with_one_issue` | R1 | R2,W | no | stations.premise_wait_expired; _open_premise_issue `seldon/core/stations.py:2500-2516; seldon/commands/dispatch.py:3733-3…` | ok | eligibility | 16.77 | here: adjudicated (neither) |
| `test_part_a_two_lane_slots_run_two_lane_tasks` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_part_a_one_lane_slot_still_runs_one_and_the_writes_still_hold_others` | R1 |  | yes | plan_launches `seldon/core/dispatch.py:694,759-775` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_part_a_an_unowned_scheduled_checkout_is_recorded_once_and_rings_the_streak` | R2 |  | yes | maybe_run,_refused_streak `seldon/commands/dispatch_gate.py:323-372` | ok | gate plan and record | 2.63 | here: blind = first pass |
| `test_part_a_r41_does_not_hold_a_task_a_person_blocked_that_was_never_launched` | R1 |  | yes | r41_held `seldon/core/completion_gate.py:75-86` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_r41_still_holds_a_launched_task_blocked_after_its_launch` | R1 |  | yes | r41_held `seldon/core/completion_gate.py:75-88` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_part_a_a_check_that_cannot_fail_is_no_evidence[true]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_cannot_fail_is_no_evidence[:]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_cannot_fail_is_no_evidence[echo ok]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_cannot_fail_is_no_evidence[printf done]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_cannot_fail_is_no_evidence[exit 0]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_cannot_fail_is_no_evidence[ls cc_tasks/2026-11-29_x_RESULT.md]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_cannot_fail_is_no_evidence[cat cc_tasks/2026-11-29_x_RESULT.md]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_cannot_fail_is_no_evidence[sh -c 'test -f cc_tasks/2026-11-29_x_RESULT.md && true']` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.02 | here: blind = first pass |
| `test_part_a_a_check_that_cannot_fail_is_no_evidence[sh -c 'python -m pytest tests/ \|\| true']` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_cannot_fail_is_no_evidence[test -f ./cc_tasks/2026-11-29_x_RESULT.md]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_can_fail_is_evidence_by_default[python -m pytest tests/ -q -k x-True]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627-1700` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_can_fail_is_evidence_by_default[grep -q needle seldon/core/x.py-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627-1700` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_can_fail_is_evidence_by_default[test -f docs/other.md-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627-1700` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_a_check_that_can_fail_is_evidence_by_default[test -f cc_tasks/2026-11-29_x_RESULT.md && grep -q 'Recall used' cc_tasks/2026-11-…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627-1700` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_declared_evidential_patterns_invert_the_default` | R1 |  | yes | evidential_check with load_evidence_commands templates `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_a_evidential_checks_is_validated_at_load` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1366-1373` | ok | controls and limits | 4.63 | here: blind = first pass |
| `test_part_a_the_finish_counts_only_declared_evidence` | R2 |  | yes | _gate_reading (counts via evidential_check inline) `seldon/commands/dispatch.py:2381-2420` | ok | merge decision | 2.97 | here: blind = first pass |

## tests/test_friction002_worktree_only.py (7 tests, 42.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_launched_task_runs_in_its_cli_worktree_and_merges_on_green` | W |  | no |  | no function named (a pass, a pin, or "same" as the row above) | launch | 16.06 | here: blind = first pass |
| `test_a_merged_tasks_worktree_is_removed_by_the_sweep_and_its_branch_kept` | R2 | W | no | sweep `seldon/commands/dispatch_worktree.py:3490-3540` | ok | sweep and reconcile | 13.88 | here: blind = first pass |
| `test_an_unmerged_task_keeps_its_worktree_and_branch_with_a_worktree_kept_record` | R2 | W | no | finish_session `seldon/commands/dispatch_worktree.py:1305-1308` | ok | finish classification | 11.88 | here: adjudicated (A) |
| `test_a_write_to_the_primary_from_inside_the_session_is_refused_recorded_probe` | W-adapter |  | no | - `docs/evidence/friction002/isolation_probe_bypass.jsonl` | no function named (a pass, a pin, or "same" as the row above) | launch | 0.01 | here: adjudicated (B) |
| `test_the_launch_enters_the_cut_worktree_with_the_cli_flag` | R1 |  | yes | _launch_cmd `seldon/commands/dispatch.py:3104-3140` | ok | launch | 0.15 | here: blind = first pass |
| `test_a_configured_worktree_dir_or_branch_prefix_is_refused` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1531-1535` | corrected: seldon/core/dispatch.py:1531 lies in _load_parallel_config (1506-1561); named function at `seldon/core/dispatch.py:1200` | controls and limits | 0.00 | here: blind = first pass |
| `test_live_cli_refuses_a_write_to_the_primary` | W-adapter |  | no | - | no function named (a pass, a pin, or "same" as the row above) | launch | 0.00 | here: blind = first pass |

## tests/test_desk004r_tool_commits_what_it_writes.py (10 tests, 41.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_fresh_install_leaves_the_tree_clean` | W |  | no | install `seldon/core/hooks.py:296` | ok | other: hooks | 3.32 | here: adjudicated (B) |
| `test_the_cli_install_leaves_the_tree_clean_and_names_the_commit` | W |  | no | hooks_install -> install `seldon/core/hooks.py:296` | corrected: seldon/core/hooks.py:296 lies in install (296-330); named function at `seldon/commands/hooks.py:32 (hooks_install)` | other: hooks | 2.49 | here: adjudicated (B) |
| `test_the_commit_runs_through_the_hooks_and_leaves_other_staged_work_alone` | W-adapter |  | no | install `seldon/core/hooks.py:296` | ok | other: hooks | 2.25 | here: blind = first pass |
| `test_an_untracked_hook_an_earlier_install_left_is_committed` | R2 | W | no | uncommitted_hooks `seldon/core/hooks.py:262-271` | ok | other: hooks | 2.51 | here: adjudicated (neither) |
| `test_install_is_idempotent_and_commits_nothing_twice` | W |  | no | install `seldon/core/hooks.py:296-325` | ok | other: hooks | 2.19 | here: adjudicated (B) |
| `test_a_refused_hook_commit_raises_and_leaves_the_index_as_found` | W |  | no | commit_hooks `seldon/core/hooks.py:286-292` | ok | other: hooks | 1.36 | here: adjudicated (B) |
| `test_ensure_installed_does_not_commit_outside_the_lease` | R2 | W | no | ensure_installed `seldon/core/hooks.py:486-504` | ok | other: hooks | 3.22 | here: adjudicated (B) |
| `test_the_reconciler_does_not_commit_a_hook_file_that_is_not_seldons` | R2 |  | yes | classify `seldon/core/reconcile.py:302` | ok | sweep and reconcile | 0.20 | here: blind = first pass |
| `test_an_untracked_addendum_to_a_tracked_base_is_reconciled` | R2 | W | no | classify `seldon/core/reconcile.py:380-383` | ok | sweep and reconcile | 1.10 | here: adjudicated (B) |
| `test_a_dispatcher_pass_commits_a_late_addendum_and_launches` | W |  | no | classify `seldon/core/reconcile.py:302` | ok | sweep and reconcile | 22.42 | here: blind = first pass |

## tests/test_friction002_auto_mode.py (6 tests, 39.3 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_project_in_auto_mode_launches_its_sessions_in_auto_mode` | R1 |  | yes | _launch_cmd `seldon/commands/dispatch.py:3104-3112` | ok | launch | 2.57 | here: blind = first pass |
| `test_seldon_is_back_on_bypass_permissions_by_the_kill_rule` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200` | ok | launch | 0.11 | here: blind = first pass |
| `test_the_launch_installs_the_classifier_hook` | R1 |  | yes | _session_settings `seldon/commands/dispatch.py:3043` | ok | launch | 2.25 | here: blind = first pass |
| `test_a_classifier_breaker_becomes_a_line_stop_with_the_classifiers_reason` | R2 | W | no | _classifier_reading `seldon/commands/dispatch.py:2360-2378` | ok | finish classification | 14.10 | here: blind = first pass |
| `test_a_session_with_no_blocks_records_zero_and_is_not_stopped` | R2 | W | no | breaker branch of the worktree finish `seldon/commands/dispatch_worktree.py:1236-1254` | no function named (a pass, a pin, or "same" as the row above) | finish classification | 17.69 | here: adjudicated (neither) |
| `test_qc_chart_prints_classifier_blocks_per_launch` | R1 |  | yes | classifier_per_launch `seldon/core/stations.py:2626` | ok | other | 2.60 | here: adjudicated (A) |

## tests/test_stop_gate_dirt_after_checks.py (6 tests, 38.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_check_that_writes_a_tracked_file_fails_the_gate_and_is_named` | R1 | R2,W-adapter | no | DirtWatch `seldon/core/stations.py:1836-1867; seldon/core/stations.py:2017-2024` | ok | check-in (stations) | 7.97 | here: adjudicated (B) |
| `test_a_writing_check_at_the_ceiling_is_held_like_a_failing_check` | R2 | W-adapter | no | stop_gate (verdict) `seldon/core/stations.py:2047-2049; seldon/core/stations.py:2097-2100` | ok | check-in (stations) | 6.13 | here: adjudicated (B) |
| `test_a_check_that_writes_nothing_leaves_the_answer_unchanged` | R1 | R2,W-adapter | no | DirtWatch `seldon/core/stations.py:1836-1867; seldon/core/stations.py:2050` | ok | check-in (stations) | 5.75 | here: adjudicated (neither) |
| `test_dirt_present_before_the_checks_is_reported_as_before_without_naming_a_check` | R2 | W-adapter | no | stop_gate (unnamed dirt) `seldon/core/stations.py:2007-2016` | ok | check-in (stations) | 5.70 | here: adjudicated (B) |
| `test_both_kinds_of_dirt_are_reported_each_as_its_own` | R1 | R2,W-adapter | no | DirtWatch `seldon/core/stations.py:1836-1867; seldon/core/stations.py:2007-2024` | ok | check-in (stations) | 6.62 | here: adjudicated (B) |
| `test_outside_a_dispatched_worktree_dirt_is_not_judged` | R2 | W-adapter | no | _session_dirt `seldon/commands/dispatch_stations.py:550-552` | ok | check-in (stations) | 5.89 | here: adjudicated (B) |

## tests/test_sel074_four_filings.py (15 tests, 37.3 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_loading_one_parsed_config_twice_reads_the_same_block` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200` | ok | other | 2.66 | here: blind = first pass |
| `test_seldon_verify_runs_the_protected_paths_check_after_the_gate_check_in_a_lane_project` | R2 |  | yes | check_protected_paths `seldon/commands/verify.py:453` | ok | other | 2.83 | here: blind = first pass |
| `test_the_merge_remedy_matches_the_reason_the_dispatcher_writes` | R1 |  | yes | held_remedy `seldon/core/dispatch.py:2449` | ok | standing conditions and streaks | 0.01 | here: blind = first pass |
| `test_a_held_lane_task_is_recorded_for_the_coordinator_and_never_rings_the_operator` | R2 | W | no | _held `seldon/commands/dispatch.py:2721-2790` | ok | standing conditions and streaks | 9.57 | here: blind = first pass |
| `test_a_worktree_session_counts_to_its_project_not_to_other` | R2 |  | yes | collect_tokens `scripts/observability_collect.py:442` | ok | other | 0.03 | here: blind = first pass |
| `test_the_claude_directory_key_encodes_every_non_alphanumeric_character` | R1 |  | yes | claude_dir_key (script module) `scripts/observability_collect.py:399-404` | ok | other | 0.18 | here: blind = first pass |
| `test_the_answers_header_takes_a_list[producer:F-1, producer:F-2-refs0]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_the_answers_header_takes_a_list[`producer:F-1`, `producer:F-2`.-refs1]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_the_answers_header_takes_a_list[producer:F-1, producer:F-1-refs2]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_a_list_with_an_unqualified_item_is_refused[producer:F-1, F-2]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_a_list_with_an_unqualified_item_is_refused[producer:F-1,]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_a_list_with_an_unqualified_item_is_refused[, producer:F-1]` | R1 |  | yes | parse_answers `seldon/core/dispatch.py:394` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_a_second_filing_named_after_the_return_is_closed_by_that_return` | R2 | W | no | write_return; _close_each `seldon/core/returns.py:784-792; seldon/core/returns.py:981-998` | ok | other: completion and returns | 9.74 | here: adjudicated (B) |
| `test_a_header_naming_two_filings_files_one_return_that_closes_both` | R1 | R2,W | no | render; merge_answers; _close_each `seldon/core/returns.py:672-706; seldon/core/returns.py:638-642; seldo…` | corrected: seldon/core/returns.py:672 lies in render (672-705); named function at `seldon/core/returns.py:638` | other: completion and returns | 8.26 | here: adjudicated (neither) |
| `test_filings_with_two_consumers_are_refused_before_anything_is_written` | R2 |  | yes | resolve_all `seldon/core/returns.py:220` | ok | other: completion and returns | 4.03 | here: blind = first pass |

## tests/test_worktree_shared_state.py (6 tests, 35.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_primary_checkout_resolves_the_same_path_from_every_worktree` | W-adapter |  | no | primary_checkout `seldon/core/worktree.py:47` | ok | other | 3.04 | here: blind = first pass |
| `test_the_ledger_lock_holds_under_two_processes_in_two_worktrees` | W-adapter |  | no | locked `seldon/core/worktree.py:89` | ok | other | 4.83 | here: blind = first pass |
| `test_the_pass_commits_shared_ledger_appends_and_does_not_wait_on_them` | R2 | W | no | _commit_shared `seldon/commands/dispatch_worktree.py:872` | ok | sweep and reconcile | 7.90 | here: blind = first pass |
| `test_two_worktrees_register_and_complete_concurrently` | W |  | no | - (cc register / cc complete as child processes) `seldon/core/worktree.py:381` | no function named (a pass, a pin, or "same" as the row above) | other: event store | 19.87 | here: adjudicated (B) |
| `test_check_union_text_names_malformed_lines_and_duplicate_ids` | R1 |  | yes | check_union_text `seldon/core/worktree.py:381` | ok | other: event store | 0.03 | here: blind = first pass |
| `test_check_union_text_against_a_base_reports_only_what_the_branch_added` | R1 |  | yes | check_union_text `seldon/core/worktree.py:381` | ok | merge decision | 0.01 | here: blind = first pass |

## tests/test_sel022_standing_pre_lease_refusals.py (6 tests, 35.2 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_default_thresholds_ring_api_key_present_on_its_first_pass` | R1 |  | yes | STUCK_AFTER_PASSES_BY_CRITERION_DEFAULT `seldon/core/dispatch.py:854` | ok | standing conditions and streaks | 0.01 | here: blind = first pass |
| `test_a_copied_project_map_still_rings_api_key_present_on_its_first_pass` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1282-1289` | ok | standing conditions and streaks | 0.01 | here: blind = first pass |
| `test_a_planted_key_rings_once_writes_nothing_more_and_clears_when_removed` | R1 | R2,W | no | advance_stuck; _api_key_present; _standing_cleared `seldon/core/dispatch.py:2523-2552; seldon/commands/dispatch.py:1713-1…` | ok | standing conditions and streaks | 12.47 | here: adjudicated (A) |
| `test_a_dry_run_under_a_planted_key_writes_nothing` | R2 | W | no | _api_key_present `seldon/commands/dispatch.py:1733-1734` | ok | standing conditions and streaks | 3.40 | here: adjudicated (neither) |
| `test_a_dead_holder_lease_rings_once_naming_lease_reap` | R1 | R2,W | no | advance_stuck; _lease_holder_streak; _lease_acquisition_already_refused `seldon/core/dispatch.py:2523-2552; seldon/commands/dispatch.py:1758-1…` | ok | standing conditions and streaks | 9.74 | here: adjudicated (neither) |
| `test_a_live_holder_lease_raises_no_stuck_event` | R2 |  | yes | _lease_holder_streak `seldon/commands/dispatch.py:1758-1769` | ok | standing conditions and streaks | 9.57 | here: blind = first pass |

## tests/test_sel040_addendum_files_and_launch_premises.py (18 tests, 35.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_an_addendum_to_a_running_task_files_in_one_call` | W |  | no | - | no function named (a pass, a pin, or "same" as the row above) | other: registration and filing | 3.79 | here: blind = first pass |
| `test_an_addendum_to_a_task_that_does_not_exist_is_refused_and_removed` | R2 |  | yes | file_addendum `seldon/core/filing.py:893-899` | ok | other: registration and filing | 2.49 | here: adjudicated (A) |
| `test_an_addendum_whose_base_file_is_unregistered_is_refused` | R2 |  | yes | file_addendum `seldon/core/filing.py:894-899` | ok | other: registration and filing | 2.85 | here: blind = first pass |
| `test_an_addendum_still_may_not_carry_a_candidacy_header[**Spend:** est. 5M tokens.]` | R1 |  | yes | addendum_header_refusal `seldon/core/dispatch.py:195-215` | ok | other: registration and filing | 2.98 | here: adjudicated (A) |
| `test_an_addendum_still_may_not_carry_a_candidacy_header[**Network:** api.example.com]` | R1 |  | yes | addendum_header_refusal `seldon/core/dispatch.py:195-215` | ok | other: registration and filing | 3.27 | here: adjudicated (A) |
| `test_an_addendum_still_may_not_carry_a_candidacy_header[**Framework layer served (DN-005 \xa75 rule 1):** none.]` | R1 |  | yes | addendum_header_refusal `seldon/core/dispatch.py:195-215` | ok | other: registration and filing | 2.55 | here: adjudicated (A) |
| `test_an_addendum_still_may_not_carry_a_candidacy_header[**Exclusive:** no]` | R1 |  | yes | addendum_header_refusal `seldon/core/dispatch.py:195-215` | ok | other: registration and filing | 2.29 | here: adjudicated (A) |
| `test_the_mcp_tool_files_an_addendum_in_one_call` | W |  | no | file_addendum `seldon/core/filing.py:867` | ok | other: registration and filing | 3.51 | here: blind = first pass |
| `test_the_base_stem_of_an_addendum_name` | R1 |  | yes | addendum_base_stem `seldon/core/filing.py:861` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_a_premise_may_wait_for_launch_and_registration_does_not_evaluate_it` | R1 |  | yes | parse_premises, review_premises `seldon/core/stations.py:683, seldon/core/stations.py:2436` | ok | other: registration and filing | 0.04 | here: blind = first pass |
| `test_registration_refuses_nothing_for_a_launch_premise_and_station_a_still_does` | R1 |  | yes | premises_registration_refusal `seldon/core/stations.py:2751` | ok | other: registration and filing | 0.02 | here: blind = first pass |
| `test_an_unknown_at_value_is_unreadable` | R1 |  | yes | parse_premises `seldon/core/stations.py:683` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_a_premise_that_restates_the_after_header_is_refused_with_a_pointer` | R1 |  | yes | premises_registration_refusal `seldon/core/stations.py:2751` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_the_same_premise_without_an_after_header_is_an_ordinary_premise` | R1 |  | yes | premises_registration_refusal `seldon/core/stations.py:2751` | ok | other: registration and filing | 0.03 | here: blind = first pass |
| `test_a_premise_about_the_predecessors_output_is_not_a_restatement` | R1 |  | yes | premises_registration_refusal `seldon/core/stations.py:2751` | ok | other: registration and filing | 0.02 | here: blind = first pass |
| `test_a_launch_premise_is_evaluated_by_station_a_before_the_session_starts` | R1 | W | no | review_premises `seldon/core/stations.py:2436-2446; seldon/commands/dispatch.py:3692-3…` | ok | launch planning | 7.14 | here: adjudicated (B) |
| `test_the_dispatcher_re_checks_every_premise_at_launch_today` | R1 |  | yes | premise_review `seldon/commands/dispatch_stations.py:170-183` | ok | launch planning | 0.00 | here: adjudicated (B) |
| `test_an_issue_created_without_project_dir_says_the_default_chose_its_repository` | R1 | R2 | yes | _written_to; _resolve_project `seldon/mcp_server.py:146-157; seldon/mcp_server.py:129-132` | ok | other | 4.06 | here: adjudicated (neither) |

## tests/test_sel069_r50_desktop_write_reconciled.py (16 tests, 34.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_quiet_untracked_design_addendum_is_committed_alone_through_commit_governed` | R2 | W | no | classify; reconcile `seldon/core/reconcile.py:416-420; seldon/core/reconcile.py:489-497` | no function named (a pass, a pin, or "same" as the row above) | sweep and reconcile | 0.97 | here: adjudicated (neither) |
| `test_two_quiet_writes_are_two_commits` | R2 | W | no | reconcile (desktop_write loop) `seldon/core/reconcile.py:489-495` | ok | sweep and reconcile | 0.86 | here: adjudicated (neither) |
| `test_a_write_inside_the_quiet_period_is_left_and_c7_names_its_reason` | R2 |  | yes | classify `seldon/core/reconcile.py:416-424` | ok | sweep and reconcile | 0.31 | here: blind = first pass |
| `test_a_refused_write_stays_on_c7_with_the_refusals_reason` | R2 | W | no | reconcile (refusal carried) `seldon/core/reconcile.py:491-494` | ok | sweep and reconcile | 0.69 | here: adjudicated (neither) |
| `test_a_tracked_file_edited_in_place_is_not_committed` | R2 |  | yes | classify `seldon/core/reconcile.py:406,426-427` | ok | sweep and reconcile | 0.26 | here: blind = first pass |
| `test_an_untracked_file_outside_the_allowlist_is_not_committed` | R2 |  | yes | classify `seldon/core/reconcile.py:426-427` | ok | sweep and reconcile | 0.24 | here: blind = first pass |
| `test_the_quiet_period_comes_from_configuration` | R1 | R2 | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 1.71 | here: blind = first pass |
| `test_a_malformed_quiet_period_fails_loud[600]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.24 | here: blind = first pass |
| `test_a_malformed_quiet_period_fails_loud[-1]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.22 | here: blind = first pass |
| `test_a_malformed_quiet_period_fails_loud[True]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.19 | here: blind = first pass |
| `test_a_malformed_quiet_period_fails_loud[None]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.23 | here: blind = first pass |
| `test_a_malformed_quiet_period_fails_loud[bad4]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.17 | here: blind = first pass |
| `test_a_malformed_reconcile_block_fails_loud` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.06 | here: blind = first pass |
| `test_seldon_yaml_declares_the_quiet_period` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87-110` | ok | sweep and reconcile | 0.07 | here: blind = first pass |
| `test_the_pass_commits_a_quiet_desktop_write_and_launches` | R2 | W | no | classify `seldon/core/reconcile.py:416-420` | ok | sweep and reconcile | 21.41 | here: blind = first pass |
| `test_the_pass_leaves_a_fresh_desktop_write_on_c7_with_its_reason` | R1 | R2,W | no | evaluate (c7); classify `seldon/core/dispatch.py:3377-3387; seldon/core/reconcile.py:422-424` | ok | eligibility | 6.92 | here: adjudicated (neither) |

## tests/test_sel072_part_b.py (24 tests, 34.5 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_part_b_a_merge_completion_records_its_evidence_id_and_kind[evidence0-e-1-gate_run]` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-344 (via guard :358)` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_part_b_a_merge_completion_records_its_evidence_id_and_kind[evidence1-e-2-gate_run]` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-344 (via guard :358)` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_part_b_a_merge_completion_records_its_evidence_id_and_kind[evidence2-e-3-gate_run]` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-344 (via guard :358)` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_part_b_a_merge_completion_records_its_evidence_id_and_kind[evidence3-r-9-regate]` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-344 (via guard :358)` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_part_b_a_merge_completion_records_its_evidence_id_and_kind[evidence4-abc123-ledger_commit]` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-344 (via guard :358)` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_part_b_a_merge_completion_records_its_evidence_id_and_kind[evidence5-sg-1-stop_gate]` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-344 (via guard :358)` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_part_b_a_merge_completion_outside_the_vocabulary_or_naming_nothing_is_refused[evidence0]` | R1 |  | yes | evidence_refusal `seldon/core/completion_gate.py:313-328` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_part_b_a_merge_completion_outside_the_vocabulary_or_naming_nothing_is_refused[evidence1]` | R1 |  | yes | evidence_refusal `seldon/core/completion_gate.py:313-328` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_part_b_a_merge_completion_outside_the_vocabulary_or_naming_nothing_is_refused[evidence2]` | R1 |  | yes | evidence_refusal `seldon/core/completion_gate.py:313-328` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_part_b_a_merge_completion_outside_the_vocabulary_or_naming_nothing_is_refused[evidence3]` | R1 |  | yes | evidence_refusal `seldon/core/completion_gate.py:313-328` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_part_b_a_merge_completion_outside_the_vocabulary_or_naming_nothing_is_refused[evidence4]` | R1 |  | yes | evidence_refusal `seldon/core/completion_gate.py:313-328` | ok | other: completion and returns | 0.00 | here: blind = first pass |
| `test_part_b_the_research_domain_declares_the_kind_property` | R1 |  | yes | - `seldon/domain/research.yaml (artifact_types.ResearchTask.properties)` | no function named (a pass, a pin, or "same" as the row above) | other: registration and filing | 0.15 | here: blind = first pass |
| `test_part_b_the_stop_gate_reading_and_its_evidence_name_the_stop_gate_event` | R1 |  | yes | merge_completion `seldon/core/completion_gate.py:331-345` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_part_b_evidence_the_completion_would_refuse_never_reaches_main` | R1 | R2,W | no | evidence_refusal; _merge `seldon/core/completion_gate.py:313-328; seldon/commands/dispatch_work…` | ok | merge decision | 15.34 | here: adjudicated (neither) |
| `test_part_b_an_andon_only_on_the_branch_is_not_read` | R2 |  | yes | launch_andon_stops `seldon/commands/dispatch_worktree.py:1369-1398` | ok | finish classification | 0.33 | here: blind = first pass |
| `test_part_b_an_andon_in_the_primarys_store_is_still_read` | R2 |  | yes | launch_andon_stops `seldon/commands/dispatch_worktree.py:1369-1393` | ok | finish classification | 0.18 | here: blind = first pass |
| `test_part_b_the_kludge_is_gone` | R1 |  | yes | - `seldon/commands/dispatch_worktree.py:1369` | no function named (a pass, a pin, or "same" as the row above) | finish classification | 0.00 | here: blind = first pass |
| `test_part_b_the_supervisors_inspector_records_its_first_inspection_once` | R2 |  | yes | recorded_inspector `seldon/commands/dispatch_worktree.py:97-123` | ok | check-in (stations) | 0.01 | here: blind = first pass |
| `test_part_b_dispatch_status_says_whether_a_supervisor_inspection_is_on_record` | R2 |  | yes | parallel_hold `seldon/commands/dispatch.py:3445` | ok | wiring and status | 0.07 | here: blind = first pass |
| `test_part_b_the_timeout_threshold_is_a_station_key_with_kubernetes_default` | R1 |  | yes | load_stations_config `seldon/core/stations.py:114, 203` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_part_b_a_timeout_streak_is_consecutive_and_ends_at_a_launch` | R1 |  | yes | premise_timeout_streaks `seldon/core/stations.py:2530-2556` | ok | eligibility | 0.02 | here: blind = first pass |
| `test_part_b_a_premise_that_times_out_waits_twice_and_is_unrunnable_on_the_third` | R1 | R2,W | no | premise_timeout_streaks; _premise_timeouts `seldon/core/stations.py:2530-2555; seldon/commands/dispatch.py:3662-3…` | ok | eligibility | 18.10 | here: adjudicated (neither) |
| `test_part_b_parse_ts_is_defined_once_with_one_contract` | R1 |  | yes | parse_ts `seldon/core/timestamps.py:17` | ok | other: event store | 0.18 | here: blind = first pass |
| `test_part_b_callers_that_subtract_a_timestamp_handle_a_bad_one` | R1 | R2 | yes | asleep_seconds `seldon/core/stations.py:1045, 1080 (tokens_at 786 and floor_by_week 9…` | ok | other: event store | 0.04 | here: blind = first pass |

## tests/test_sel158_a_passed_estimate_is_a_look_not_a_stop.py (17 tests, 33.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_session_past_its_estimate_times_the_factor_is_not_halted_and_is_looked_at_once` | R2 |  | yes | inspect `seldon/core/stations.py:2243-2256` | ok | controls and limits | 0.04 | here: blind = first pass |
| `test_the_look_is_once_per_launch_and_a_relaunch_looks_again` | R2 |  | yes | inspect `seldon/core/stations.py:2245-2256` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_under_the_look_point_nothing_is_written` | R2 |  | yes | inspect `seldon/core/stations.py:2250-2253` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_a_session_past_the_band_is_stopped_and_the_reason_is_band` | R2 |  | yes | inspect (band stop inline over the log reading) `seldon/core/stations.py:2115` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_no_band_resolved_means_no_spend_stop_and_the_inspection_says_so` | R2 |  | yes | inspect `seldon/core/stations.py:2115` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_no_spend_ceiling_stop_is_written_by_any_reading` | R2 |  | yes | inspect `seldon/core/stations.py:2115` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_the_inspector_in_flight_reads_the_band_from_its_reference` | R2 |  | yes | inspect_in_flight (band resolution from standing_band_ref, station_error row) `seldon/commands/dispatch_stations.py:68` | ok | controls and limits | 0.13 | here: blind = first pass |
| `test_the_look_rings_the_notifier_once_per_launch_not_once_per_poll` | R2 | W-adapter | no | inspect (looked) `seldon/core/stations.py:2245-2256` | ok | check-in (stations) | 0.55 | here: adjudicated (B) |
| `test_the_stop_gate_keeps_a_failing_session_working_past_its_estimate` | R2 |  | yes | stop_gate (runs the failing check, verdict block under the band) `seldon/core/stations.py:1887` | ok | gate plan and record | 0.06 | here: blind = first pass |
| `test_the_stop_gate_lets_a_failing_session_past_the_band_end_with_a_band_stop` | R2 |  | yes | stop_gate `seldon/core/stations.py:1887` | ok | gate plan and record | 0.07 | here: blind = first pass |
| `test_finish_spend_carries_estimate_actual_ratio_and_class_whether_or_not_passed` | R1 |  | yes | spend_measure; finish_spend `seldon/core/stations.py:912-931` | ok | finish classification | 0.01 | here: adjudicated (A) |
| `test_the_class_is_the_kind_header_when_the_task_has_one` | R1 |  | yes | task_class `seldon/core/stations.py:897` | ok | finish classification | 0.01 | here: blind = first pass |
| `test_the_planted_controls_hold_a_runaway_and_admit_a_passed_estimate` | R2 |  | yes | spend_control; spend_look_control `seldon/core/controls.py:1291-1356` | corrected: seldon/core/controls.py:1291 lies in _planted_inspection (1291-1317); named function at `seldon/core/controls.py:1320` | controls and limits | 0.01 | here: adjudicated (B) |
| `test_a_lane_whose_cap_is_zero_is_still_stopped_by_its_first_charged_token` | R1 |  | yes | SpendGuard.charge (reads prune block of seldon.yaml) `seldon/core/prune.py:125-142` | ok | controls and limits | 0.04 | here: blind = first pass |
| `test_the_factor_key_is_kept_and_its_comment_says_it_is_where_the_look_is_taken` | R1 |  | yes | - (pin: seldon.yaml comment above spend_ceiling_factor) `seldon.yaml` | no function named (a pass, a pin, or "same" as the row above) | controls and limits | 0.00 | here: adjudicated (B) |
| `test_a_session_past_its_estimate_runs_on_and_merges_on_a_green_gate` | W |  | no | whole dispatch once pass with a stub session (look, notifier, merge, finish spend) `seldon/commands/dispatch.py` | no function named (a pass, a pin, or "same" as the row above) | controls and limits | 20.52 | here: blind = first pass |
| `test_a_session_past_the_band_is_hard_stopped_band_and_kept` | W |  | no | whole dispatch once pass with a stub session (band stop, kept, block reason) `seldon/commands/dispatch.py` | no function named (a pass, a pin, or "same" as the row above) | controls and limits | 12.32 | here: blind = first pass |

## tests/test_sel034_kept_worktree_events.py (5 tests, 31.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_kept_tree_of_a_live_task_union_merges_its_events_into_mains_log` | R2 | W | no | reconcile_kept_events `seldon/commands/dispatch_worktree.py:3233-3249` | ok | sweep and reconcile | 5.32 | here: adjudicated (neither) |
| `test_a_kept_tree_of_a_withdrawn_task_is_discarded_on_record_and_the_graph_agrees` | R1 | W | no | plan_compensations `seldon/core/kept_events.py:195-252` | ok | sweep and reconcile | 6.16 | here: blind = first pass |
| `test_an_effect_another_hand_changed_since_is_left_as_that_hand_set_it` | R1 | W | no | plan_compensations `seldon/core/kept_events.py:195-221` | ok | sweep and reconcile | 6.03 | here: blind = first pass |
| `test_a_reconciled_branch_still_merges_its_copies_dropped` | R1 | R2,W-adapter | no | reconciled_ids / check_union_text `seldon/core/kept_events.py:272-296;seldon/core/worktree.py:381` | ok | merge decision | 7.47 | here: adjudicated (neither) |
| `test_the_sessions_links_to_older_artifacts_are_removed_on_record` | R1 | W | no | plan_compensations `seldon/core/kept_events.py:244-252` | ok | sweep and reconcile | 6.00 | here: blind = first pass |

## tests/test_cut_over_accepts_its_own_dirty_store.py (6 tests, 30.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_tree_whose_only_dirt_is_the_store_cuts_over_and_carries_the_line[unstaged]` | R2 | W | no | _check_ready `seldon/core/event_ref.py:395-413` | ok | other: event store | 6.30 | here: blind = first pass |
| `test_a_tree_whose_only_dirt_is_the_store_cuts_over_and_carries_the_line[staged]` | R2 | W | no | _check_ready `seldon/core/event_ref.py:395-413` | ok | other: event store | 6.43 | here: blind = first pass |
| `test_a_second_dirty_path_beside_the_store_still_refuses_naming_it` | R2 | W | no | _check_ready `seldon/core/event_ref.py:395-413` | ok | other: event store | 3.50 | here: adjudicated (B) |
| `test_an_untracked_store_still_refuses` | R2 | W | no | _check_ready `seldon/core/event_ref.py:409-413` | ok | other: event store | 3.94 | here: adjudicated (B) |
| `test_the_store_modified_both_staged_and_unstaged_still_refuses` | R2 | W | no | _check_ready `seldon/core/event_ref.py:409-413` | ok | other: event store | 4.17 | here: adjudicated (B) |
| `test_the_reversal_does_not_take_the_exemption` | R2 |  | yes | _check_ready `seldon/core/event_ref.py:401-413` | ok | other: event store | 5.73 | here: adjudicated (A) |

## tests/test_sel017_links_hook_parts.py (14 tests, 27.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_symlink_at_a_trailing_slash_ignored_path_is_clean` | R2 |  | yes | _clean_link; _untracked_split; dirty_paths `seldon/core/worktree.py:218-235; seldon/core/worktree.py:248-275` | ok | merge decision | 1.15 | here: adjudicated (B) |
| `test_the_own_path_rule_holds_for_a_target_outside_the_primary` | W-adapter |  | no | _ignored_as_directory `seldon/core/worktree.py:190` | ok | merge decision | 0.37 | here: blind = first pass |
| `test_the_target_rule_holds_for_a_link_at_an_unignored_path` | R2 |  | yes | _clean_link `seldon/core/worktree.py:228-235` | ok | merge decision | 0.56 | here: adjudicated (B) |
| `test_a_symlink_to_a_tracked_path_still_blocks` | R2 |  | yes | _clean_link; dirty_paths `seldon/core/worktree.py:218-235; seldon/core/worktree.py:267-275` | ok | merge decision | 0.81 | here: adjudicated (B) |
| `test_a_symlink_replacing_a_tracked_file_still_blocks` | R2 |  | yes | _untracked_split `seldon/core/worktree.py:248` | ok | merge decision | 0.58 | here: adjudicated (B) |
| `test_a_directory_the_session_made_counts_clean_only_when_it_holds_links_alone` | R2 |  | yes | _untracked_split `seldon/core/worktree.py:252-264` | ok | merge decision | 1.01 | here: blind = first pass |
| `test_configured_links_are_excluded_and_not_listed_as_the_sessions` | R2 |  | yes | _untracked_split `seldon/core/worktree.py:248-264` | ok | merge decision | 0.58 | here: adjudicated (A) |
| `test_a_worktree_with_a_session_link_to_an_ignored_directory_merges` | R2 | W | no | session_links via _merge `seldon/core/worktree.py:237-264; seldon/commands/dispatch_worktree.py…` | ok | merge decision | 15.71 | here: adjudicated (B) |
| `test_a_fresh_worktree_reports_the_hook_installed_once_pointed` | R2 | W-adapter | no | point_worktree `seldon/core/hooks.py:447-490` | ok | other: hooks | 3.25 | here: adjudicated (B) |
| `test_a_worktree_without_the_tracked_hook_is_left_alone` | R2 |  | yes | point_worktree `seldon/core/hooks.py:463-464` | ok | other: hooks | 0.30 | here: adjudicated (B) |
| `test_name_worktree_points_the_worktree_and_records_it` | W |  | no | name_worktree `seldon/commands/dispatch_worktree.py:217-263` | ok | launch | 3.21 | here: adjudicated (B) |
| `test_part_complete_on_a_task_without_parts_reads_one_part_and_notes_the_default` | R1 | W | no | task_parts `seldon/core/stations.py:337` | ok | finish classification | 0.21 | here: blind = first pass |
| `test_a_declared_header_is_not_defaulted_and_a_broken_one_keeps_its_error` | R1 |  | yes | task_parts `seldon/core/stations.py:337` | ok | other | 0.00 | here: blind = first pass |
| `test_registration_still_refuses_a_new_file_without_the_header` | R1 |  | yes | parts_registration_refusal `seldon/core/stations.py:2680` | ok | other: registration and filing | 0.01 | here: blind = first pass |

## tests/test_sel025_dispatcher_cannot_dirty_its_own_tree.py (10 tests, 26.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_wrapper_rotates_to_a_dot_log_name_under_logs_dispatch_and_it_is_ignored` | W-adapter |  | no | - `scripts/jobs/seldon_dispatch.sh` | ok | other | 0.82 | here: blind = first pass |
| `test_retention_deletes_an_old_rotation_and_keeps_a_young_one_and_the_session_logs` | W-adapter |  | no | seldon_dispatch.sh find -mtime `scripts/jobs/seldon_dispatch.sh:87-88` | ok | other | 0.36 | here: blind = first pass |
| `test_this_repositorys_gitignore_ignores_every_log_path[logs/dispatch/seldon_dispatch.20261106T000000Z.log]` | W-adapter |  | no | .gitignore logs/** `.gitignore:19` | ok | other | 0.04 | here: blind = first pass |
| `test_this_repositorys_gitignore_ignores_every_log_path[logs/seldon_dispatch.log.20261104T021957Z]` | W-adapter |  | no | .gitignore logs/** `.gitignore:19` | ok | other | 0.04 | here: blind = first pass |
| `test_this_repositorys_gitignore_ignores_every_log_path[logs/anything/at/all.txt]` | W-adapter |  | no | .gitignore logs/** `.gitignore:19` | ok | other | 0.04 | here: blind = first pass |
| `test_a_filing_by_kind_or_by_status_is_its_own_class_and_scratch_is_not` | R1 | R2 | yes | is_filing_text / filing_path `seldon/core/reconcile.py:256-277` | ok | sweep and reconcile | 0.23 | here: adjudicated (B) |
| `test_a_tracked_filing_edited_is_not_a_filing_commit` | R2 |  | yes | classify `seldon/core/reconcile.py:391-395` | ok | sweep and reconcile | 0.38 | here: blind = first pass |
| `test_each_filing_is_its_own_path_limited_commit_with_the_dispatcher_subject` | R1 | W-adapter | no | _filing_groups / message_for `seldon/core/reconcile.py:569-579;seldon/core/reconcile.py:442-445` | ok | sweep and reconcile | 0.72 | here: adjudicated (A) |
| `test_an_untracked_filing_is_committed_by_the_pass_and_the_next_candidate_launches` | W |  | no | _reconcile in the pass `seldon/commands/dispatch.py:466` | ok | sweep and reconcile | 17.44 | here: adjudicated (A) |
| `test_an_untracked_scratch_file_still_refuses_and_is_named` | R1 | R2,W | no | _refusal_lines `seldon/commands/dispatch.py:2442-2476` | ok | sweep and reconcile | 6.53 | here: adjudicated (neither) |

## tests/test_sel096_store_placement.py (1 tests, 25.9 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_two_parallel_tasks_append_to_the_common_dir_store_and_merge_without_the_round_naming_it` | W |  | no | pass_parallel `seldon/commands/dispatch_worktree.py:275` | ok | other: event store | 25.92 | here: blind = first pass |

## tests/test_sel081_store_lock_and_reconcile.py (18 tests, 24.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_sel081_a_store_path_other_than_the_writers_is_refused_at_load` | R1 |  | yes | event_store_refusal `seldon/core/events.py:423` | ok | other: event store | 0.01 | here: blind = first pass |
| `test_sel081_the_merge_rounds_lock_and_every_append_name_one_file` | R1 |  | yes | store_relpath `seldon/core/events.py:109` | ok | other: event store | 0.09 | here: blind = first pass |
| `test_sel081_a_malformed_event_store_block_is_refused_at_load[unknown]` | R1 |  | yes | event_store_refusal `seldon/core/events.py:406` | ok | other: event store | 0.01 | here: blind = first pass |
| `test_sel081_a_malformed_event_store_block_is_refused_at_load[zero]` | R1 |  | yes | event_store_refusal `seldon/core/events.py:406` | ok | other: event store | 0.04 | here: blind = first pass |
| `test_sel081_a_malformed_event_store_block_is_refused_at_load[nan]` | R1 |  | yes | event_store_refusal `seldon/core/events.py:406` | ok | other: event store | 0.01 | here: blind = first pass |
| `test_sel081_a_malformed_event_store_block_is_refused_at_load[string]` | R1 |  | yes | event_store_refusal `seldon/core/events.py:406` | ok | other: event store | 0.03 | here: blind = first pass |
| `test_sel081_a_malformed_event_store_block_is_refused_at_load[bool]` | R1 |  | yes | event_store_refusal `seldon/core/events.py:406` | ok | other: event store | 0.00 | here: blind = first pass |
| `test_sel081_a_configured_wait_is_read_and_the_default_stands_without_one` | R1 |  | yes | lock_wait_s `seldon/core/events.py:449-466` | ok | other: event store | 0.01 | here: adjudicated (A) |
| `test_sel081_an_appender_waiting_on_a_held_lock_gets_the_named_error_at_the_deadline` | W-adapter |  | no | _acquire `seldon/core/events.py:549-571` | ok | other: event store | 0.64 | here: blind = first pass |
| `test_sel081_an_appender_whose_holder_releases_before_the_deadline_writes` | W-adapter |  | no | _acquire `seldon/core/events.py:549-571` | ok | other: event store | 0.69 | here: blind = first pass |
| `test_sel081_the_holder_record_is_removed_when_the_merge_round_releases` | W-adapter |  | no | store_lock `seldon/core/events.py:629` | ok | other: event store | 0.01 | here: blind = first pass |
| `test_sel081_a_stale_holder_record_says_its_process_is_not_running` | R2 |  | yes | holder_of `seldon/core/events.py:538-548` | ok | other: event store | 0.06 | here: blind = first pass |
| `test_sel081_go_names_a_lease_holder_that_started_before_the_store_code_changed` | R2 | W | no | _get_store_lock_notice `seldon/commands/go.py:633-675` | ok | other | 2.84 | here: adjudicated (B) |
| `test_sel081_go_is_silent_for_a_current_or_dead_holder` | R2 |  | yes | _get_store_lock_notice `seldon/commands/go.py:633-675` | ok | other | 2.60 | here: blind = first pass |
| `test_sel081_one_reconcile_of_a_quiet_desktop_task_file_leaves_the_tree_clean` | W |  | no | reconcile `seldon/core/reconcile.py:459` | ok | sweep and reconcile | 5.77 | here: blind = first pass |
| `test_sel081_the_reconciler_registers_a_desktop_task_file_as_itself_on_desktops_behalf` | W |  | no | _register_committed `seldon/core/reconcile.py:550-562` | ok | sweep and reconcile | 7.00 | here: adjudicated (A) |
| `test_sel081_the_readme_names_every_dev_extra` | R1 |  | yes | - `README.md` | no function named (a pass, a pin, or "same" as the row above) | other | 0.05 | here: blind = first pass |
| `test_sel081_no_pyflakes_message_in_the_package` | R1 |  | yes | - `seldon/**/*.py` | no function named (a pass, a pin, or "same" as the row above) | other | 4.24 | here: blind = first pass |

## tests/test_friction001_stations_tree.py (5 tests, 23.4 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_desk002_case_passes` | R1 | W | no | stop_gate; part_complete_command `seldon/core/stations.py:1887; seldon/commands/dispatch_stations.py:294` | ok | check-in (stations) | 8.16 | here: adjudicated (neither) |
| `test_a_check_run_in_the_wrong_tree_is_a_huddle_not_a_stop` | R2 |  | yes | missing_file_reading `seldon/core/stations.py:1488-1494` | ok | check-in (stations) | 5.75 | here: adjudicated (B) |
| `test_a_genuinely_failing_test_is_a_defect_the_gate_holds_the_session_on` | R1 |  | yes | stop_gate; inspect `seldon/core/stations.py:1887 (verdict :2047); seldon/core/stations.py…` | ok | check-in (stations) | 9.51 | here: adjudicated (neither) |
| `test_a_missing_file_no_branch_holds_is_named_as_missing` | R2 |  | yes | missing_file_reading `seldon/core/stations.py:1481-1494` | ok | check-in (stations) | 0.00 | here: adjudicated (B) |
| `test_an_existence_test_is_its_own_reading` | R1 |  | yes | named_paths `seldon/core/stations.py:1462` | ok | gate plan and record | 0.00 | here: blind = first pass |

## tests/test_sel094_lock_times.py (6 tests, 21.2 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_lease_hold_is_journaled_requested_acquired_released_with_its_holder` | W-adapter |  | no | Lease `seldon/core/dispatch.py:2664` | ok | controls and limits | 0.24 | here: blind = first pass |
| `test_lock_wait_of_a_waiting_acquire_is_journaled_once_with_the_time_waited` | W-adapter |  | no | acquire_waiting and Lease (flock held by a child process) `seldon/core/dispatch.py:2792` | ok | controls and limits | 1.83 | here: blind = first pass |
| `test_lock_wait_that_runs_out_is_journaled_refused_naming_the_holder` | W-adapter |  | no | acquire_waiting (flock timeout raises LeaseHeld) `seldon/core/dispatch.py:2792` | ok | controls and limits | 3.40 | here: blind = first pass |
| `test_lease_hold_of_a_lease_given_no_kind_is_not_journaled` | W-adapter |  | no | Lease (flock adapter; journal only when kind given) `seldon/core/dispatch.py:2664` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_the_lock_journal_is_beside_the_pass_lease` | R1 |  | yes | lock_journal_path `seldon/core/dispatch.py:2659` | ok | controls and limits | 0.02 | here: blind = first pass |
| `test_lock_wait_and_lease_hold_of_one_merge_round_are_recorded_in_order` | W |  | no |  | no function named (a pass, a pin, or "same" as the row above) | merge decision | 15.72 | here: blind = first pass |

## tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py (8 tests, 19.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_reproduction_a_registration_commit_that_meets_a_held_index_waits_and_commits` | W-adapter |  | no | _commit_registered_file `seldon/commands/cc.py:690-760` | ok | other: registration and filing | 1.37 | here: blind = first pass |
| `test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged` | R1 | R2,W-adapter | no | git_index_waiting; _commit_registered_file `seldon/core/filing.py:698-724; seldon/commands/cc.py:731-746` | ok | other: registration and filing | 1.19 | here: adjudicated (neither) |
| `test_a_failure_that_is_not_the_index_lock_is_not_retried` | R1 | R2 | yes | git_index_waiting `seldon/core/filing.py:698` | ok | other: registration and filing | 0.46 | here: blind = first pass |
| `test_the_wait_is_configured_and_a_malformed_one_refuses` | R1 |  | yes | settings `seldon/core/filing.py:143` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_git_index_waiting_retries_only_the_lock_and_stops_at_its_bound` | R1 |  | yes | git_index_waiting `seldon/core/filing.py:698` | ok | other: registration and filing | 0.01 | here: blind = first pass |
| `test_reproduction_a_filing_whose_commit_meets_a_held_index_is_committed_and_registered` | R1 | W | no | git_index_waiting; file_task `seldon/core/filing.py:698-724; seldon/core/filing.py:778` | ok | other: registration and filing | 6.04 | here: adjudicated (B) |
| `test_a_filing_whose_commit_cannot_happen_leaves_nothing_registered_and_nothing_on_disk` | R1 | R2,W | no | git_index_waiting; file_task `seldon/core/filing.py:698-724; seldon/core/filing.py:835-852` | ok | other: registration and filing | 4.09 | here: adjudicated (neither) |
| `test_an_addendum_whose_commit_meets_a_held_index_waits_and_commits` | R1 | W | no | git_index_waiting; file_addendum `seldon/core/filing.py:698-724; seldon/core/filing.py:867` | ok | other: registration and filing | 6.51 | here: adjudicated (B) |

## tests/test_gate_record_computed_limit.py (11 tests, 19.4 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_with_history_above_timeout_s_a_pass_longer_than_timeout_s_and_under_the_limit_passes` | R1 | W-adapter | no | limit_for `seldon/core/check_limits.py:422-470` | ok | gate plan and record | 2.94 | here: blind = first pass |
| `test_with_no_history_timeout_s_bounds_the_pass_exactly_as_before` | R1 | W-adapter | no | pass_limit `seldon/core/gate_record.py:261` | ok | gate plan and record | 1.08 | here: blind = first pass |
| `test_the_limit_reads_only_the_same_commands_history_in_this_repository` | R1 |  | yes | pass_limit `seldon/core/gate_record.py:261-273` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_the_round_limit_is_the_stop_gates_limit_with_the_stall_interval_as_its_gap_stop` | R1 |  | yes | pass_limit `seldon/core/gate_record.py:261` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_a_pass_that_prints_nothing_for_longer_than_the_stall_interval_is_stopped_as_stalled` | R2 | W-adapter | no | run (stalled mapping over run_check) `seldon/core/gate_record.py:304-314` | ok | gate plan and record | 1.07 | here: adjudicated (both) |
| `test_a_pass_that_keeps_printing_is_not_stopped_by_the_stall_bound` | W-adapter |  | no | run `seldon/core/gate_record.py:276` | ok | gate plan and record | 4.33 | here: blind = first pass |
| `test_a_heartbeat_that_repeats_the_same_count_is_not_progress` | W-adapter |  | no | run `seldon/core/gate_record.py:276` | ok | gate plan and record | 1.09 | here: blind = first pass |
| `test_a_declared_progress_file_that_keeps_changing_is_progress` | W-adapter |  | no | run `seldon/core/gate_record.py:276` | ok | gate plan and record | 4.34 | here: blind = first pass |
| `test_the_stall_interval_is_config_with_a_stated_default` | R1 |  | yes | parse `seldon/core/gate_record.py:115` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_without_a_limit_run_is_todays_timeout_only_pass` | W-adapter |  | no | run `seldon/core/gate_record.py:276` | ok | gate plan and record | 1.05 | here: blind = first pass |
| `test_record_pass_runs_the_command_under_the_computed_limit_and_records_the_looks` | R1 | W | no | pass_limit (check_limits.limit_for) `seldon/core/gate_record.py:261-272; seldon/commands/dispatch_worktree…` | ok | gate plan and record | 3.53 | here: adjudicated (B) |

## tests/test_sel145_own_code_merged_routes.py (6 tests, 19.2 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_dispatch_regate_whose_merge_changed_seldons_own_code_exits_0_and_commits_the_stores_lines[regate]` | W |  | no | - `seldon/commands/dispatch.py:1537-1545` | no function named (a pass, a pin, or "same" as the row above) | merge decision | 3.66 | here: blind = first pass |
| `test_dispatch_regate_whose_merge_changed_seldons_own_code_exits_0_and_commits_the_stores_lines[land_lost]` | W |  | no | - `seldon/commands/dispatch.py:1537-1545` | no function named (a pass, a pin, or "same" as the row above) | merge decision | 8.97 | here: blind = first pass |
| `test_dispatch_once_ends_the_pass_when_a_breaker_and_stale_step_merges_seldons_own_code[remerge_breaker_green]` | W |  | no | - `seldon/commands/dispatch.py:1124 (handler in the pass)` | no function named (a pass, a pin, or "same" as the row above) | merge decision | 3.23 | here: blind = first pass |
| `test_dispatch_once_ends_the_pass_when_a_breaker_and_stale_step_merges_seldons_own_code[regate]` | W |  | no | - `seldon/commands/dispatch.py:1124 (handler in the pass)` | no function named (a pass, a pin, or "same" as the row above) | merge decision | 3.29 | here: blind = first pass |
| `test_own_code_merged_is_not_an_exception_so_no_except_exception_contains_it` | R1 |  | yes | OwnCodeMerged (class derives from BaseException) `seldon/commands/dispatch.py:1148` | ok | standing conditions and streaks | 0.00 | here: blind = first pass |
| `test_a_pass_step_that_reports_every_exception_passes_own_code_merged_through` | R1 |  | yes | OwnCodeMerged (BaseException) through _record_pending `seldon/commands/dispatch.py:1148;seldon/commands/dispatch.py:593-603` | ok | merge decision | 0.06 | here: adjudicated (B) |

## tests/test_sel046_merged_kept_branch_dedupes.py (2 tests, 18.2 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_branch_that_merged_another_tasks_kept_branch_drops_the_reconciled_copies` | R1 | R2,W-adapter | no | reconciled_ids; drop_reconciled `seldon/core/kept_events.py:272-296; seldon/core/kept_events.py:299-331` | ok | merge decision | 10.32 | here: adjudicated (B) |
| `test_a_pair_under_one_id_that_differs_is_not_dropped_and_is_still_named` | R1 | R2 | yes | check_union_text; drop_reconciled `seldon/core/worktree.py:381-420; seldon/core/kept_events.py:309-319` | ok | merge decision | 7.92 | here: adjudicated (B) |

## tests/test_sel135_landed_sweep_and_finish_path.py (13 tests, 17.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_landed_on_main_is_defined_once_and_every_reader_takes_it` | R1 |  | yes | LANDED_OUTCOMES; finish_landed `seldon/core/stations.py:1545; seldon/core/stations.py:1548` | ok | finish classification | 0.01 | here: blind = first pass |
| `test_a_merge_whose_completion_waits_loses_its_tree_and_keeps_its_branch[parts_not_in_merge]` | R2 | W-adapter | no | sweep (finish_landed decision inline, then git worktree remove) `seldon/commands/dispatch_worktree.py:3490` | ok | sweep and reconcile | 3.98 | here: blind = first pass |
| `test_a_merge_whose_completion_waits_loses_its_tree_and_keeps_its_branch[return_unfiled]` | R2 | W-adapter | no | sweep (finish_landed decision inline, then git worktree remove) `seldon/commands/dispatch_worktree.py:3490` | ok | sweep and reconcile | 4.13 | here: blind = first pass |
| `test_a_kept_tree_whose_branch_later_landed_is_left_to_the_merged_sweep` | R2 |  | yes | sweep_stale_kept `seldon/commands/dispatch_worktree.py:3587-3594; seldon/commands/dispa…` | ok | sweep and reconcile | 4.28 | here: adjudicated (A) |
| `test_a_landed_branch_is_no_kept_candidate_for_the_hold` | R1 |  | yes | kept_candidates `seldon/core/optimistic.py:281` | ok | sweep and reconcile | 0.00 | here: blind = first pass |
| `test_a_parts_not_in_merge_write_set_is_measured_from_its_fast_forward` | R2 | W-adapter | no | measured_writes `seldon/core/edge_writes.py:95-115` | ok | merge decision | 4.19 | here: adjudicated (B) |
| `test_a_store_lock_timeout_while_recording_egress_still_returns_the_sessions_exit` | R2 | W-adapter | no | _read_egress `seldon/commands/dispatch.py:3278-3287` | ok | launch | 0.17 | here: adjudicated (B) |
| `test_a_store_that_cannot_be_read_after_the_session_is_recorded_not_raised` | R2 |  | yes | _read_egress `seldon/commands/dispatch.py:3262-3283` | ok | controls and limits | 0.18 | here: blind = first pass |
| `test_when_even_the_failure_record_cannot_be_written_it_is_said_and_the_exit_returned` | R2 | W-adapter | no | _read_egress `seldon/commands/dispatch.py:3282-3286` | ok | launch | 0.10 | here: adjudicated (B) |
| `test_a_non_return_error_while_closing_at_the_merge_leaves_the_return_filed[_recorded_answers]` | R2 |  | yes | _file_return_at_merge `seldon/commands/dispatch_worktree.py:2961-2969` | ok | other: completion and returns | 0.01 | here: blind = first pass |
| `test_a_non_return_error_while_closing_at_the_merge_leaves_the_return_filed[_close_each]` | R2 |  | yes | _file_return_at_merge `seldon/commands/dispatch_worktree.py:2961-2969` | ok | other: completion and returns | 0.03 | here: blind = first pass |
| `test_a_return_error_while_closing_is_still_recorded_the_same_way` | R2 |  | yes | file_return_at_merge (_file_return_at_merge catch recorded as close_error) `seldon/commands/dispatch_worktree.py:2930` | ok | finish classification | 0.02 | here: blind = first pass |
| `test_a_failure_to_read_the_return_itself_is_still_a_refusal` | R2 |  | yes | file_return_at_merge (outer refusal) `seldon/commands/dispatch_worktree.py:2930` | ok | finish classification | 0.00 | here: blind = first pass |

## tests/test_sel018_relative_dispatch_paths.py (13 tests, 16.4 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_the_plant_the_reference_does_not_exist_beside_the_worktree` | unknown |  | no | - | no function named (a pass, a pin, or "same" as the row above) | other | 0.30 | here: adjudicated (A) |
| `test_standing_band_resolves_from_the_worktree` | R2 |  | yes | resolve_standing_band; config_path `seldon/core/dispatch.py:1603-1640` | ok | other | 0.34 | here: adjudicated (neither) |
| `test_negative_control_an_absent_sibling_still_refuses_naming_the_primary` | R2 |  | yes | resolve_standing_band `seldon/core/dispatch.py:1632-1636` | ok | other | 0.28 | here: adjudicated (A) |
| `test_an_absolute_path_is_left_alone` | R1 |  | yes | config_path `seldon/core/dispatch.py:1603-1614` | ok | other | 0.23 | here: adjudicated (A) |
| `test_from_the_primary_nothing_changes` | W-adapter |  | no | anchor `seldon/core/worktree.py:71` | ok | other | 0.39 | here: blind = first pass |
| `test_outside_a_git_work_tree_the_directory_is_its_own_anchor` | W-adapter |  | no | anchor (git rev-parse fails then returns path) `seldon/core/worktree.py:71-85` | ok | other | 0.07 | here: blind = first pass |
| `test_every_path_key_of_the_block_resolves_at_the_primary` | R2 |  | yes | config_path; worktree_lease_path; stuck_state_path `seldon/core/dispatch.py:1603-1614` | ok | other | 0.40 | here: adjudicated (neither) |
| `test_per_worktree_leases_are_listed_from_a_worktree_relative_to_the_primary` | R2 |  | yes | worktree_leases `seldon/core/dispatch.py:2859-2868` | ok | other | 0.23 | here: adjudicated (B) |
| `test_a_declared_interpreter_resolves_at_the_primary` | R2 |  | yes | resolve_interpreter `seldon/core/stations.py:248-268` | ok | other | 0.26 | here: adjudicated (neither) |
| `test_environment_siblings_resolve_beside_the_primary` | R2 |  | yes | environment_repositories `seldon/core/stations.py:2301-2322` | ok | other | 0.31 | here: adjudicated (B) |
| `test_the_prior_art_gate_does_not_defer_in_a_worktree_to_the_primarys_lease` | R2 |  | yes | _lease_defers `seldon/core/prior_art.py:1659` | ok | other: registration and filing | 0.44 | here: blind = first pass |
| `test_dispatch_status_reads_the_cap_from_a_worktree` | R2 | W | no | resolve_standing_band `seldon/core/dispatch.py:1622-1640` | ok | other | 10.37 | here: adjudicated (B) |
| `test_dispatch_status_from_a_worktree_still_fails_with_the_sibling_absent` | R2 | W | no | resolve_standing_band `seldon/core/dispatch.py:1632-1636` | ok | other | 2.85 | here: adjudicated (B) |

## tests/test_sel114_promotion.py (10 tests, 16.2 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_registered_repositories_come_from_the_one_list` | R1 |  | yes | registered_repositories `seldon/commands/release.py:47` | ok | release and promotion | 0.17 | here: blind = first pass |
| `test_the_first_pass_builds_smokes_and_promotes_the_newest_package_commit` | R2 | W | no | promote_if_due `seldon/commands/release.py:140` | ok | release and promotion | 0.66 | here: blind = first pass |
| `test_a_candidate_that_fails_its_smoke_is_held_and_current_stays_where_it_was` | R2 | W | no | promote_if_due `seldon/commands/release.py:140` | ok | release and promotion | 1.18 | here: blind = first pass |
| `test_the_smoke_imports_every_module_of_the_candidate` | R2 | W-adapter | no | smoke `seldon/commands/release.py:92-110` | ok | release and promotion | 0.54 | here: adjudicated (B) |
| `test_status_build_promote_and_rollback_by_command` | W |  | no | release build/promote/status/rollback `seldon/commands/release.py:304-388` | corrected: seldon/commands/release.py:304 lies in release_status (304-338); named function at `seldon/core/events.py:647 (release)` | release and promotion | 2.12 | here: adjudicated (B) |
| `test_planted_control_a_sweep_after_the_merge_loads_the_merged_configuration_with_the_old_code` | R1 |  | yes | own_code_moved; load_dispatch_config `seldon/commands/dispatch_worktree.py:2905-2913; seldon/core/dispatch.…` | ok | release and promotion | 1.60 | here: adjudicated (A) |
| `test_seldons_own_pass_ends_after_a_merge_that_changed_its_code_or_configuration` | R1 |  | yes | own_code_moved `seldon/commands/dispatch_worktree.py:2905` | ok | sweep and reconcile | 2.93 | here: blind = first pass |
| `test_another_projects_merge_of_its_own_seldon_yaml_still_sweeps` | R1 |  | yes | own_code_moved `seldon/commands/dispatch_worktree.py:2905` | ok | sweep and reconcile | 2.20 | here: blind = first pass |
| `test_a_pass_on_the_live_checkout_records_release_unpinned_once_per_condition` | R2 |  | yes | _release_step `seldon/commands/dispatch.py:1171-1190` | ok | release and promotion | 2.49 | here: blind = first pass |
| `test_seldons_own_pass_runs_the_promotion_step` | R2 |  | yes | _release_step `seldon/commands/dispatch.py:1171` | ok | release and promotion | 2.29 | here: blind = first pass |

## tests/test_sel062_part_c.py (16 tests, 16.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_part_c_a_stop_gate_whose_only_check_is_its_own_results_presence_is_not_evidence` | R1 |  | yes | gate_evidence (_r26_evidence stop_gate branch) `seldon/commands/dispatch_worktree.py:1847-1856` | ok | merge decision | 0.02 | here: blind = first pass |
| `test_part_c_only_a_check_of_the_tasks_own_result_presence_is_tautological[test -f cc_tasks/2026-11-28_X-1_a_thing_RESULT.md-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.02 | here: blind = first pass |
| `test_part_c_only_a_check_of_the_tasks_own_result_presence_is_tautological[test -e cc_tasks/2026-11-28_X-1_a_thing_RESULT.md-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.03 | here: blind = first pass |
| `test_part_c_only_a_check_of_the_tasks_own_result_presence_is_tautological[[ -f cc_tasks/2026-11-28_X-1_a_thing_RESULT.md ]-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_part_c_only_a_check_of_the_tasks_own_result_presence_is_tautological[test -s ./cc_tasks/2026-11-28_X-1_a_thing_RESULT.md-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_c_only_a_check_of_the_tasks_own_result_presence_is_tautological[python -m pytest tests/test_x.py -q-True]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.04 | here: blind = first pass |
| `test_part_c_only_a_check_of_the_tasks_own_result_presence_is_tautological[test -f docs/evidence/x1/table.csv-False]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_part_c_only_a_check_of_the_tasks_own_result_presence_is_tautological[test -f cc_tasks/2026-11-28_X-1_a_thing_RESULT.md && grep -q 'Rec…` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_c_the_gate_reading_counts_evidential_checks` | R2 |  | yes | _gate_reading (counting inline over store events) `seldon/commands/dispatch.py:2381-2420` | ok | merge decision | 0.02 | here: blind = first pass |
| `test_part_c_a_return_writes_no_check_of_its_own_result` | R1 |  | yes | render `seldon/core/returns.py:672` | ok | other: completion and returns | 0.09 | here: blind = first pass |
| `test_part_c_a_scoped_pass_record_neither_stands_under_the_closure_nor_ends_it` | R1 |  | yes | closure_admits; main_red `seldon/core/gate_plan.py:486; seldon/core/gate_plan.py:398` | ok | merge decision | 0.02 | here: blind = first pass |
| `test_part_c_a_whole_tree_pass_record_still_stands_and_ends_the_closure` | R1 |  | yes | closure_admits; main_red `seldon/core/gate_plan.py:486; seldon/core/gate_plan.py:398` | ok | merge decision | 0.02 | here: blind = first pass |
| `test_part_c_the_round_marks_a_record_scoped_by_its_declaration` | R1 |  | yes | gate_evidence (_r26_evidence record branch) `seldon/commands/dispatch_worktree.py:1806` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_part_c_task_close_meets_r41_on_a_blocked_task` | R1 | W | no | r41_held (via guard) `seldon/core/completion_gate.py:75-88; seldon/core/completion_gate.py:…` | ok | other: completion and returns | 4.90 | here: adjudicated (neither) |
| `test_part_c_the_dispatchers_merge_and_the_operators_override_pass_the_guard` | R1 | R2,W | no | merge_completion (by merge) and r41_completion (ungated) `seldon/core/completion_gate.py:331-367` | ok | merge decision | 5.42 | here: blind = first pass |
| `test_part_c_r41_refuses_a_blocked_task_whose_branch_did_not_reach_main` | R2 |  | yes | r41_completion -> blocked_completion (git cherry inline) `seldon/core/completion_gate.py:250; seldon/core/completion_gate.py:193` | ok | merge decision | 5.48 | here: blind = first pass |

## tests/test_sel058_hazbrief_filings.py (13 tests, 15.9 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_parts_bare_check_line_is_read_as_its_check` | R1 |  | yes | part_criteria `seldon/core/stations.py:411-430` | ok | check-in (stations) | 0.01 | here: blind = first pass |
| `test_bare_and_acceptance_checks_are_read_once_each_and_a_bare_judgment_too` | R1 |  | yes | part_criteria `seldon/core/stations.py:411-430` | ok | check-in (stations) | 0.01 | here: blind = first pass |
| `test_the_regate_runs_a_bare_check_line_too` | R1 |  | yes | task_checks `seldon/commands/dispatch_worktree.py:3747-3752` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_completion_evidence_is_a_passing_clean_gate_of_the_branch_tip` | R1 |  | yes | passing_record `seldon/core/gate_plan.py:1027-1033` | ok | other: completion and returns | 0.51 | here: adjudicated (B) |
| `test_cc_complete_refuses_a_blocked_task_with_no_gate_on_main_then_completes_on_one` | R2 | W | no | blocked_completion `seldon/core/completion_gate.py:213-238` | ok | other: completion and returns | 2.58 | here: blind = first pass |
| `test_cc_complete_of_a_blocked_task_is_overridden_only_with_a_recorded_reason` | R2 | W | no | blocked_completion `seldon/core/completion_gate.py:209-212` | ok | other: completion and returns | 1.34 | here: blind = first pass |
| `test_a_lease_wait_rings_once_at_its_threshold_and_clears` | R1 | R2,W-adapter | no | advance_stuck; _standing_streak `seldon/core/dispatch.py:2523-2557; seldon/commands/dispatch.py:1772-1…` | ok | standing conditions and streaks | 5.33 | here: adjudicated (B) |
| `test_a_worktree_resolves_imported_registers_against_the_primary_checkout` | R2 |  | yes | settings `seldon/core/decisions.py:877-899` | ok | other: registration and filing | 0.49 | here: adjudicated (A) |
| `test_the_imports_fingerprint_changes_when_an_import_adds_a_record_and_ignores_pending` | R1 |  | yes | imports_fingerprint `seldon/core/decisions.py:914-939` | ok | other: registration and filing | 0.90 | here: blind = first pass |
| `test_the_pass_projects_once_per_change_of_an_import` | R2 |  | yes | project_imports `seldon/commands/dispatch_worktree.py:2700-2735` | ok | other: registration and filing | 0.99 | here: blind = first pass |
| `test_a_failed_import_projection_is_retried_on_the_next_pass` | R2 |  | yes | project_imports `seldon/commands/dispatch_worktree.py:2712-2735` | ok | sweep and reconcile | 0.60 | here: blind = first pass |
| `test_verify_fix_ends_a_binding_to_a_decision_no_longer_accepted` | R2 | W-adapter | no | non_binding_decision_edges; prune_non_binding_decision_edges `seldon/core/decisions.py:1908-1962` | ok | other: registration and filing | 0.59 | here: adjudicated (B) |
| `test_the_task_streak_pass_keeps_the_standing_streaks` | R2 |  | yes | _stuck `seldon/commands/dispatch.py:2646` | ok | standing conditions and streaks | 2.51 | here: blind = first pass |

## tests/test_sel116_zero_spend_ceiling.py (14 tests, 15.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_spend_tokens_still_reads_the_zero_line_as_zero` | R1 |  | yes | spend_tokens `seldon/core/dispatch.py:1673` | ok | launch planning | 0.00 | here: blind = first pass |
| `test_a_zero_estimate_with_a_measured_floor_gets_the_floors_ceiling` | R1 |  | yes | spend_ceiling `seldon/core/stations.py:865-890` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_a_zero_estimate_with_no_floor_measured_has_no_ceiling_and_says_why` | R1 |  | yes | spend_ceiling `seldon/core/stations.py:865` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_an_unreadable_estimate_has_no_ceiling_and_says_why` | R1 |  | yes | spend_ceiling `seldon/core/stations.py:865` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_an_ordinary_estimate_is_unchanged[1000000-None-1200000-estimate]` | R1 |  | yes | spend_ceiling `seldon/core/stations.py:865` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_an_ordinary_estimate_is_unchanged[1000000-floor1-1200000-estimate]` | R1 |  | yes | spend_ceiling `seldon/core/stations.py:865` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_an_ordinary_estimate_is_unchanged[10000-floor2-60000-floor]` | R1 |  | yes | spend_ceiling `seldon/core/stations.py:865` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_the_stop_gate_gives_a_zero_spend_session_the_floors_ceiling` | R1 |  | yes | spend_ceiling `seldon/core/stations.py:865-890` | ok | controls and limits | 2.19 | here: blind = first pass |
| `test_the_stop_gate_records_a_ceiling_absent_for_zero_with_no_floor` | R1 |  | yes | spend_ceiling (copied by stop_gate) `seldon/core/stations.py:865-884,2045,2068-2069` | ok | controls and limits | 2.33 | here: adjudicated (A) |
| `test_the_stop_gate_records_a_ceiling_absent_for_an_unreadable_spend` | R1 |  | yes | spend_ceiling (copied by stop_gate) `seldon/core/stations.py:865-884,2068-2069` | ok | controls and limits | 2.98 | here: adjudicated (A) |
| `test_the_inspector_looks_at_a_zero_spend_session_over_the_floors_ceiling` | R1 | R2 | yes | spend_ceiling; look in inspect `seldon/core/stations.py:865,2239-2253` | ok | controls and limits | 1.99 | here: adjudicated (neither) |
| `test_the_launch_record_carries_ceiling_absent_for_zero_with_no_floor` | R1 |  | yes | spend_ceiling (copied by _station_fields) `seldon/core/stations.py:865; seldon/commands/dispatch.py:3396-3414` | ok | launch | 2.06 | here: adjudicated (A) |
| `test_the_launch_record_carries_no_ceiling_absent_when_a_floor_binds` | R1 |  | yes | spend_ceiling (copied by _station_fields) `seldon/core/stations.py:865; seldon/commands/dispatch.py:3396-3414` | ok | launch | 2.10 | here: adjudicated (A) |
| `test_the_launch_record_carries_no_ceiling_absent_for_an_ordinary_estimate` | R1 |  | yes | spend_ceiling `seldon/core/stations.py:865-890` | ok | controls and limits | 1.89 | here: blind = first pass |

## tests/test_sel114_release_pin.py (18 tests, 14.4 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_planted_control_a_child_on_the_moving_checkout_dies_at_its_first_import_after_the_merge` | W-adapter |  | no | - | no function named (a pass, a pin, or "same" as the row above) | release and promotion | 0.52 | here: blind = first pass |
| `test_a_child_started_through_the_release_pin_survives_the_merge_and_runs_the_commit_it_started_with` | W-adapter |  | no | build; promote; resolve; child_env `seldon/release.py:144-188; seldon/release.py:239-252; seldon/release.…` | corrected: seldon/release.py:144 lies in build (144-188); named function at `seldon/release.py:343` | release and promotion | 1.09 | here: adjudicated (A) |
| `test_a_release_is_built_under_a_temporary_name_renamed_read_only_and_returned_as_it_is` | W-adapter |  | no | build `seldon/release.py:144-188` | ok | release and promotion | 0.37 | here: adjudicated (A) |
| `test_promote_replaces_current_atomically_and_keeps_previous_and_rollback_returns_to_it` | W-adapter |  | no | promote; rollback; _point `seldon/release.py:229-264` | no function named (a pass, a pin, or "same" as the row above) | release and promotion | 0.53 | here: adjudicated (A) |
| `test_the_console_script_execs_into_current_with_the_same_arguments` | W-adapter |  | no | repin `seldon/release.py:388-420` | ok | release and promotion | 0.68 | here: blind = first pass |
| `test_seldon_release_names_a_release_other_than_current` | R1 | W-adapter | no | resolve `seldon/release.py:324-334` | ok | release and promotion | 0.83 | here: adjudicated (A) |
| `test_with_no_release_promoted_the_process_runs_live_and_says_so` | R1 | W-adapter | no | resolve; repin `seldon/release.py:335-338; seldon/release.py:412-415` | no function named (a pass, a pin, or "same" as the row above) | release and promotion | 0.29 | here: adjudicated (A) |
| `test_seldon_release_live_runs_the_live_checkout` | R1 | W-adapter | no | resolve `seldon/release.py:324` | ok | release and promotion | 0.82 | here: blind = first pass |
| `test_a_pinned_process_is_not_touched` | R2 | W-adapter | no | repin `seldon/release.py:402-403` | ok | release and promotion | 0.50 | here: adjudicated (B) |
| `test_python_dash_m_seldon_is_never_repinned` | R2 | W-adapter | no | _started_as_console_script `seldon/release.py:371-376` | ok | release and promotion | 0.81 | here: adjudicated (B) |
| `test_a_click_runner_call_of_main_is_not_touched` | R2 |  | yes | LazyGroup.main `seldon/cli.py:78-82` | ok | release and promotion | 0.42 | here: blind = first pass |
| `test_the_execd_process_exits_2_when_it_does_not_import_the_release` | R2 | W-adapter | no | _assert_imports_release `seldon/release.py:378-386` | ok | release and promotion | 0.12 | here: adjudicated (B) |
| `test_no_code_path_reads_current_but_repin_and_the_release_commands` | R1 |  | yes | - `seldon/**/*.py` | no function named (a pass, a pin, or "same" as the row above) | release and promotion | 0.59 | here: blind = first pass |
| `test_a_pinned_pass_starts_its_supervisor_on_the_release_root` | R1 |  | yes | supervisor_env `seldon/commands/dispatch_worktree.py:1025` | ok | release and promotion | 0.01 | here: blind = first pass |
| `test_an_unpinned_pass_starts_its_supervisor_on_its_package_root_as_before` | R1 |  | yes | supervisor_env `seldon/commands/dispatch_worktree.py:1025` | ok | release and promotion | 0.01 | here: blind = first pass |
| `test_each_hook_line_names_the_release_and_the_session_carries_it_without_pythonpath` | R1 |  | yes | _session_settings `seldon/commands/dispatch.py:3043` | ok | release and promotion | 2.39 | here: blind = first pass |
| `test_an_unpinned_pass_writes_hook_lines_as_before` | R1 |  | yes | _session_settings, session_env `seldon/commands/dispatch.py:3043, seldon/release.py:361` | ok | release and promotion | 2.61 | here: blind = first pass |
| `test_a_release_reads_the_checkouts_data_from_the_checkout` | R1 | W-adapter | no | source_checkout `seldon/release.py:135-141` | ok | release and promotion | 1.84 | here: adjudicated (neither) |

## tests/test_sel052_stop_gate_dirt.py (2 tests, 11.4 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_session_that_leaves_an_untracked_path_is_held_to_remove_it` | R2 | W-adapter | no | _session_dirt / stop_gate `seldon/commands/dispatch_stations.py:542-565;seldon/core/stations.py:…` | ok | check-in (stations) | 6.23 | here: adjudicated (B) |
| `test_a_clean_worktree_ends_on_its_first_stop` | R2 |  | yes | _session_dirt / stop_gate `seldon/commands/dispatch_stations.py:542-565` | ok | check-in (stations) | 5.17 | here: adjudicated (A) |

## tests/test_sel073_part_b.py (21 tests, 11.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_part_b_a_non_finite_quiet_period_is_refused[nan]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87-108` | ok | sweep and reconcile | 0.01 | here: blind = first pass |
| `test_part_b_a_non_finite_quiet_period_is_refused[inf]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87-108` | ok | sweep and reconcile | 0.00 | here: blind = first pass |
| `test_part_b_a_non_finite_quiet_period_is_refused[-inf]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87-108` | ok | sweep and reconcile | 0.00 | here: blind = first pass |
| `test_part_b_a_nan_written_in_yaml_is_refused` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.01 | here: blind = first pass |
| `test_part_b_an_unknown_reconcile_key_is_refused_not_read_as_the_default` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.01 | here: blind = first pass |
| `test_part_b_a_finite_quiet_period_is_still_read[0]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.00 | here: blind = first pass |
| `test_part_b_a_finite_quiet_period_is_still_read[60]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.00 | here: blind = first pass |
| `test_part_b_a_finite_quiet_period_is_still_read[600.0]` | R1 |  | yes | desktop_quiet_s `seldon/core/reconcile.py:87` | ok | sweep and reconcile | 0.00 | here: blind = first pass |
| `test_part_b_a_malformed_block_does_not_stop_the_event_store_commit[bad_value]` | R2 | W | no | classify `seldon/core/reconcile.py:324-326` | ok | sweep and reconcile | 0.32 | here: adjudicated (B) |
| `test_part_b_a_malformed_block_does_not_stop_the_event_store_commit[unknown]` | R2 | W | no | classify `seldon/core/reconcile.py:324-326` | ok | sweep and reconcile | 0.46 | here: adjudicated (B) |
| `test_part_b_the_merge_rounds_record_commits_the_store_under_a_malformed_block` | R2 | W | no | classify via _record_own_lines `seldon/core/reconcile.py:324-326; seldon/commands/dispatch.py:625` | ok | sweep and reconcile | 0.41 | here: adjudicated (B) |
| `test_part_b_a_full_pass_still_refuses_a_malformed_block` | R2 |  | yes | reconcile (reads block first, raises) `seldon/core/reconcile.py:459` | ok | sweep and reconcile | 0.18 | here: blind = first pass |
| `test_part_b_a_desktop_write_is_not_classified_when_desktop_write_is_not_asked` | R2 |  | yes | classify (git dirty entries read inline) `seldon/core/reconcile.py:302` | ok | sweep and reconcile | 0.19 | here: blind = first pass |
| `test_part_b_c7_names_every_dirty_path_and_the_configuration_error` | R2 |  | yes | _unreconciled (ReconcileConfigError branch over dirty_entries) `seldon/commands/dispatch.py:527-545` | ok | sweep and reconcile | 0.16 | here: blind = first pass |
| `test_part_b_c7_rows_are_unchanged_for_a_valid_block` | R2 |  | yes | _unreconciled `seldon/commands/dispatch.py:527-545` | ok | sweep and reconcile | 0.20 | here: blind = first pass |
| `test_part_b_a_task_file_the_reconciler_commits_is_registered_under_the_lease` | W |  | no | reconcile -> _commit_desktop_write -> _register_committed `seldon/core/reconcile.py:459; seldon/core/reconcile.py:521-552` | ok | other: registration and filing | 4.91 | here: adjudicated (B) |
| `test_part_b_a_refused_registration_is_printed_by_the_pass` | R2 | W | no | _reconcile `seldon/commands/dispatch.py:498-508` | ok | other: registration and filing | 3.92 | here: adjudicated (neither) |
| `test_part_b_a_graph_that_fails_a_query_is_an_unregistered_row_not_a_crash` | R2 |  | yes | _register_committed (exception turned into unregistered rows inline) `seldon/core/reconcile.py:554` | ok | sweep and reconcile | 0.28 | here: blind = first pass |
| `test_part_b_the_readme_does_not_call_shipped_work_future` | R1 |  | yes | pin: README.md Current State section text `README.md` | no function named (a pass, a pin, or "same" as the row above) | other | 0.00 | here: blind = first pass |
| `test_part_b_every_command_the_readme_names_ships` | R1 |  | yes | pin: README commands against cli.list_commands `seldon/cli.py` | corrected: seldon/cli.py:85 | other | 0.01 | here: blind = first pass |
| `test_part_b_seldon_yaml_carries_a_deletable_example_that_loads` | R1 |  | yes | settings `seldon/core/desktop_commit.py:140 (_deletable follows)` | ok | other: desktop commit | 0.03 | here: blind = first pass |

## tests/test_friction001_registration_premises.py (6 tests, 10.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_false_premise_refuses_registration_with_its_output` | R1 | W | no | premises_registration_refusal `seldon/core/stations.py:2751-2790` | ok | other: registration and filing | 0.59 | here: adjudicated (A) |
| `test_true_premises_register` | R1 | W | no | premises_registration_refusal `seldon/core/stations.py:2751-2790` | ok | other: registration and filing | 0.50 | here: adjudicated (A) |
| `test_an_unrunnable_premise_refuses_too` | R1 |  | yes | premises_registration_refusal (check_outcome) `seldon/core/stations.py:2751-2790; seldon/core/stations.py:2424-2433` | ok | other: registration and filing | 0.03 | here: adjudicated (A) |
| `test_an_outage_is_one_refusal_and_one_notification_not_a_traceback` | R2 | W | no | _database_unavailable `seldon/commands/dispatch.py:1656-1695` | ok | standing conditions and streaks | 9.38 | here: blind = first pass |
| `test_the_toil_measure_counts_each_week` | R1 |  | yes | toil `seldon/core/toil.py:128` | ok | standing conditions and streaks | 0.02 | here: blind = first pass |
| `test_qc_chart_prints_the_toil_reading` | R1 | W | no | toil `seldon/core/toil.py:128-146; seldon/commands/qc.py:199-205` | ok | other | 0.02 | here: adjudicated (A) |

## tests/test_sel096_withdrawn_lines.py (3 tests, 6.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_replay_of_the_withdrawn_lines_and_their_compensation_equals_replay_without_them` | R1 | R2,W | no | withdrawn_ids; reconcile_kept_events; _withdraw_in_store; full_replay `seldon/core/sync.py:129-144; seldon/commands/dispatch_worktree.py:321…` | ok | sweep and reconcile | 4.00 | here: adjudicated (neither) |
| `test_a_wanted_tasks_lines_in_the_shared_store_need_no_reconcile` | R2 |  | yes | _withdraw_in_store (state not in DISCARD_STATES returns None) `seldon/commands/dispatch_worktree.py:3275-3298` | ok | sweep and reconcile | 2.59 | here: blind = first pass |
| `test_only_a_withdrawn_in_store_record_makes_replay_skip_lines` | R1 |  | yes | withdrawn_ids `seldon/core/sync.py:129` | ok | other: event store | 0.00 | here: blind = first pass |

## tests/test_sel043_scaffold_task_names.py (1 tests, 5.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_registering_a_name_an_earlier_scenario_left_in_the_graph_leaves_only_this_scenarios_task` | W-adapter |  | no | register `tests/dispatch_scaffold.py:142-153` | ok | other | 5.78 | here: blind = first pass |

## tests/test_loop001_register_seq.py (5 tests, 5.2 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_branch_writes_its_record_unnumbered` | R2 | W-adapter | no | Register.provisional / Register.number; is_linked_worktree `seldon/core/decisions.py:434-438; seldon/core/decisions.py:637-639; s…` | ok | other: registration and filing | 0.57 | here: adjudicated (B) |
| `test_two_branches_merge_in_sequence_and_take_consecutive_seqs` | R2 | W | no | Register.number (via number_register) `seldon/core/decisions.py:626-640` | ok | merge decision | 1.23 | here: adjudicated (B) |
| `test_a_record_already_numbered_keeps_its_number` | R2 |  | yes | number_register `seldon/core/decisions.py:1347` | ok | merge decision | 0.97 | here: blind = first pass |
| `test_two_branches_creating_one_id_are_refused_before_the_merge` | R1 |  | yes | Register._verify_pending `seldon/core/decisions.py:515-519` | ok | merge decision | 0.90 | here: adjudicated (neither) |
| `test_the_records_a_merge_numbers_are_projected_into_the_graph` | W |  | no | number_merged_register `seldon/commands/dispatch_worktree.py:2634-2685` | ok | merge decision | 1.49 | here: adjudicated (B) |

## tests/test_sel128_evidence_env_and_task.py (48 tests, 5.0 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_sel128_part_a_the_reported_env_forms_are_no_evidence[env BASH_ENV=/tmp/evil.sh bash -c 'pytest tests/'-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_sel128_part_a_the_reported_env_forms_are_no_evidence[env BASH_ENV=/tmp/evil.sh bash -c 'pytest tests/'-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_reported_env_forms_are_no_evidence[env HOME=/tmp/evil pytest tests/-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_reported_env_forms_are_no_evidence[env HOME=/tmp/evil pytest tests/-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_reported_env_forms_are_no_evidence[env HOME=/tmp/evil python -m pytest tests/-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_reported_env_forms_are_no_evidence[env HOME=/tmp/evil python -m pytest tests/-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_sel128_part_a_the_same_names_in_a_dotenv_file_are_no_evidence[BASH_ENV=/tmp/evil.sh-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_sel128_part_a_the_same_names_in_a_dotenv_file_are_no_evidence[BASH_ENV=/tmp/evil.sh-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_sel128_part_a_the_same_names_in_a_dotenv_file_are_no_evidence[HOME=/tmp/evil-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_sel128_part_a_the_same_names_in_a_dotenv_file_are_no_evidence[HOME=/tmp/evil-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.08 | here: blind = first pass |
| `test_sel128_part_a_the_same_names_in_a_dotenv_file_are_no_evidence[export HOME=/tmp/evil-default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_same_names_in_a_dotenv_file_are_no_evidence[export HOME=/tmp/evil-seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_sel128_part_a_a_gate_run_for_a_named_task_is_no_evidence[seldon gate run --task some_other_stem]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel128_part_a_a_gate_run_for_a_named_task_is_no_evidence[seldon gate run --task=some_other_stem]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_sel128_part_a_a_gate_run_for_a_named_task_is_no_evidence[seldon gate run --full --task abc]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_tree_assignment_and_plain_pytest_stay_evidence[default]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_tree_assignment_and_plain_pytest_stay_evidence[seldon_declared]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel128_part_a_plain_gate_runs_stay_evidence` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.00 | here: blind = first pass |
| `test_sel128_part_a_seldons_dotenv_check_stays_evidence` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.01 | here: blind = first pass |
| `test_sel128_part_a_a_name_the_allow_list_does_not_hold_is_no_evidence[env FOO=1 pytest tests/]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_sel128_part_a_a_name_the_allow_list_does_not_hold_is_no_evidence[env SELDON_TESTS_ALLOW_NEO4J_SKIP=1 pytest tests/]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_sel128_part_a_a_name_the_allow_list_does_not_hold_is_no_evidence[env -i FOO=1 pytest tests/]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_sel128_part_a_a_name_the_allow_list_does_not_hold_is_no_evidence[env -- ENV=/tmp/evil.sh pytest tests/]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_sel128_part_a_a_name_the_allow_list_does_not_hold_is_no_evidence[env PYTHONPATH=./x pytest tests/]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.01 | here: blind = first pass |
| `test_sel128_part_a_a_name_the_allow_list_does_not_hold_is_no_evidence[env -u PYTHONPATH pytest tests/]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_sel128_part_a_a_name_the_allow_list_does_not_hold_is_no_evidence[env -u FOO pytest tests/]` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.00 | here: blind = first pass |
| `test_sel128_part_a_a_declared_name_reads_through` | R1 |  | yes | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | gate plan and record | 0.02 | here: blind = first pass |
| `test_sel128_part_a_the_default_is_the_neo4j_names_seldon_reads` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1160-1179` | corrected: seldon/core/dispatch.py:1160 lies in DEFAULT_EVIDENCE_ENV_NAMES (1160-1160); named function at `seldon/core/dispatch.py:1179` | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[FOO]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value1]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value2]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value3]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value4]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value5]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value6]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value7]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value8]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value9]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value10]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value11]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value12]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value13]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value14]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run[value15]` | R1 |  | yes | load_evidence_env_names `seldon/core/dispatch.py:1179` | ok | controls and limits | 0.00 | here: blind = first pass |
| `test_sel128_part_a_the_dispatch_block_carries_the_list` | R1 |  | yes | load_dispatch_config `seldon/core/dispatch.py:1200, 1179` | ok | controls and limits | 4.62 | here: blind = first pass |
| `test_sel128_part_a_the_gate_reading_uses_the_declared_names` | R1 |  | yes | evidential_check (via _gate_reading) `seldon/commands/dispatch_worktree.py:1627-1660; seldon/commands/dispa…` | ok | merge decision | 0.03 | here: adjudicated (B) |
| `test_sel128_part_a_bash_env_passes_on_a_red_tree` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.05 | here: blind = first pass |
| `test_sel128_part_a_home_passes_on_a_red_tree` | R1 | W-adapter | no | evidential_check `seldon/commands/dispatch_worktree.py:1627` | ok | merge decision | 0.09 | here: blind = first pass |

## tests/test_sel153_the_dispatchers_record_commits_wait_for_a_held_index.py (5 tests, 4.6 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_reproduction_a_record_commit_that_meets_a_held_index_waits_and_commits` | R1 | W-adapter | no | git_index_waiting `seldon/core/filing.py:698-722 (called from commit_paths core/dispatch…` | ok | sweep and reconcile | 1.42 | here: blind = first pass |
| `test_the_wait_is_bounded_by_filings_index_lock_wait_s_and_the_index_is_left_as_found` | R1 | W-adapter | no | git_index_waiting `seldon/core/filing.py:698-723; seldon/core/dispatch.py:2088-2093` | ok | sweep and reconcile | 0.90 | here: adjudicated (A) |
| `test_a_deletion_waits_for_a_held_index` | R1 | W-adapter | no | git_index_waiting `seldon/core/filing.py:698-723; seldon/core/dispatch.py:2081-2082` | ok | sweep and reconcile | 1.51 | here: adjudicated (A) |
| `test_a_failure_that_is_not_the_index_lock_returns_at_once` | R1 | W-adapter | no | git_index_waiting `seldon/core/filing.py:698-722 (index_lock_held :693; called from comm…` | ok | sweep and reconcile | 0.66 | here: blind = first pass |
| `test_a_malformed_bound_is_refused_loudly` | R1 |  | yes | settings `seldon/core/filing.py:143-165` | ok | sweep and reconcile | 0.16 | here: blind = first pass |

## tests/test_sel052_filing_answers.py (8 tests, 3.8 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_disposition_without_its_grounds_is_refused[node0-disposition_task]` | R1 |  | yes | check_disposition `seldon/core/requirements.py:469-483` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_a_disposition_without_its_grounds_is_refused[node1-disposition_ends_when]` | R1 |  | yes | check_disposition `seldon/core/requirements.py:469-483` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_a_disposition_without_its_grounds_is_refused[node2-disposition_reason]` | R1 |  | yes | check_disposition `seldon/core/requirements.py:469-483` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_a_disposition_is_shown_after_the_state_and_its_absence_changes_nothing` | R1 |  | yes | status_cell `seldon/core/requirements.py:496` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_the_cli_records_a_disposition_and_refuses_one_without_grounds` | R1 | W | no | check_disposition `seldon/core/requirements.py:469-483` | ok | other: registration and filing | 0.56 | here: blind = first pass |
| `test_the_mcp_verbs_are_the_cli_with_the_same_refusals` | R1 | R2,W | no | check_disposition; write_one `seldon/core/requirements.py:469; seldon/core/requirements.py:363-395` | ok | other: registration and filing | 0.60 | here: adjudicated (neither) |
| `test_a_new_record_with_no_source_is_refused_and_nothing_is_written` | R2 |  | yes | create `seldon/core/decisions.py:1062-1098` | ok | other: registration and filing | 1.45 | here: blind = first pass |
| `test_decision_project_in_a_worktree_with_pending_records_projects_the_numbered_ones` | R2 | W | no | project `seldon/core/decisions.py:1786-1830` | ok | other: registration and filing | 1.23 | here: adjudicated (neither) |

## tests/test_sel042_verify_pending_and_name_limit.py (9 tests, 3.1 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_verify_reports_the_pending_records_and_does_not_raise` | R1 | R2 | yes | _pending_line `seldon/commands/verify.py:287-300` | ok | other | 0.91 | here: adjudicated (neither) |
| `test_every_other_check_still_prints_with_pending_records` | W |  | no | _run_all_checks (whole verify run on real git and Neo4j) `seldon/commands/verify.py:2301` | ok | other | 2.20 | here: blind = first pass |
| `test_with_no_pending_record_the_summary_is_unchanged` | R1 |  | yes | _pending_line `seldon/commands/verify.py:287-289` | ok | other | 0.01 | here: blind = first pass |
| `test_the_limit_is_the_file_systems` | W-adapter |  | no | name_limit (os.pathconf on the file system) `seldon/core/filing.py:106` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_at_the_limit_a_name_fits_and_one_byte_over_is_refused_with_the_room_left[ascii]` | R1 | W-adapter | no | name_refusal / addendum_slug_room `seldon/core/filing.py:118-141` | ok | other: registration and filing | 0.01 | here: adjudicated (A) |
| `test_at_the_limit_a_name_fits_and_one_byte_over_is_refused_with_the_room_left[two_byte_utf8]` | R1 | W-adapter | no | name_refusal / addendum_slug_room `seldon/core/filing.py:118-141` | ok | other: registration and filing | 0.01 | here: adjudicated (A) |
| `test_a_task_name_over_the_limit_names_the_room_after_the_date` | R1 |  | yes | name_refusal `seldon/core/filing.py:123-141` | ok | other: registration and filing | 0.00 | here: adjudicated (A) |
| `test_cc_file_refuses_an_addendum_name_over_the_limit_before_anything` | R2 |  | yes | file_addendum (refusal inline before lock and write) `seldon/core/filing.py:867` | ok | other: registration and filing | 0.00 | here: blind = first pass |
| `test_registration_warns_when_the_stem_leaves_little_room_for_an_addendum` | R1 |  | yes | stem_room_warning `seldon/commands/cc.py:1916-1928` | ok | other: registration and filing | 0.01 | here: adjudicated (A) |

## tests/test_sel034_terminal_task_stops_session.py (9 tests, 0.7 s)

| test | class | + | moves | rule function and line | cite check | stage | s | basis |
|---|---|---|---|---|---|---|---:|---|
| `test_a_withdrawn_tasks_session_is_refused_at_its_next_call_and_ended` | R1 | W | no | terminal_transition `seldon/core/stations.py:1655-1672` | ok | controls and limits | 0.04 | here: blind = first pass |
| `test_superseded_rejected_and_verified_by_another_hand_also_halt` | R1 |  | yes | terminal_transition `seldon/core/stations.py:1655-1672` | ok | controls and limits | 0.02 | here: adjudicated (A) |
| `test_the_session_withdrawing_its_own_task_is_not_halted_by_its_own_act` | R1 |  | yes | terminal_transition `seldon/core/stations.py:1655-1672` | ok | check-in (stations) | 0.16 | here: blind = first pass |
| `test_a_non_terminal_move_does_not_halt` | R1 |  | yes | terminal_transition `seldon/core/stations.py:1667-1668` | ok | controls and limits | 0.01 | here: adjudicated (A) |
| `test_the_withdrawal_answers_the_task_terminal_stop_when_one_is_written` | R1 | R2 | yes | pending_hard_stop; _terminal_gate `seldon/core/stations.py:1620-1634; seldon/commands/dispatch_stations.…` | ok | check-in (stations) | 0.01 | here: adjudicated (B) |
| `test_the_signal_is_written_once_and_never_after_the_finish` | R1 |  | yes | terminal_stop_due `seldon/core/stations.py:1675-1698` | ok | controls and limits | 0.01 | here: blind = first pass |
| `test_the_holders_inspection_writes_the_stop_and_reaps_a_live_session` | R1 | R2 | yes | terminal_stop_due; reap in inspect `seldon/core/stations.py:1675-1698; seldon/core/stations.py:2265-2295` | ok | check-in (stations) | 0.02 | here: adjudicated (B) |
| `test_the_stop_gate_lets_a_terminal_tasks_session_end_without_running_checks` | R1 | R2 | yes | terminal_transition; early return in stop_gate_command `seldon/core/stations.py:1655; seldon/commands/dispatch_stations.py:60…` | ok | check-in (stations) | 0.01 | here: adjudicated (A) |
| `test_seldon_task_withdraw_on_an_in_progress_task_signals_the_dispatcher` | R1 | W | no | terminal_stop_due (via transition_task -> signal_terminal) `seldon/core/stations.py:1675-1698; seldon/core/artifacts.py:944-949` | ok | check-in (stations) | 0.37 | here: adjudicated (B) |

| test | wall s | in-process s (of it Neo4j) | git s (n) | hook python s (n) | seldon child s (n) | -c python s (n) | other python s (n) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `test_the_record_of_a_self_committing_registration_is_committed_by_the_registration` | 24.8 | 5.3 (0.52) | 6.5 (208) | 2.6 (28) | 10.4 (13) | 0.0 (0) | 0.0 (0) |
| `test_the_dispatcher_commits_a_registered_task_file_nobody_committed` | 24.3 | 8.9 (0.28) | 5.0 (197) | 0.8 (9) | 9.5 (13) | 0.0 (0) | 0.0 (0) |
| `test_the_dispatcher_commits_the_registration_record_with_the_file_it_records` | 23.9 | 5.1 (0.48) | 6.2 (202) | 2.5 (28) | 10.2 (13) | 0.0 (0) | 0.0 (0) |
| `test_a_clean_task_is_claimed_launched_and_finished` | 23.9 | 8.5 (2.52) | 4.5 (164) | 0.5 (6) | 9.4 (13) | 0.9 (1) | 0.0 (0) |
| `test_a_none_task_never_inherits_an_allowlist` | 20.5 | 4.5 (0.29) | 4.2 (163) | 0.6 (6) | 10.1 (13) | 1.1 (1) | 0.0 (0) |
| `test_ten_passes_over_a_dirty_tree_write_one_line_and_then_nothing` | 20.1 | 9.6 (0.62) | 10.2 (623) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_an_allowlist_task_is_launched_with_its_hosts` | 19.9 | 4.1 (0.18) | 4.4 (164) | 0.7 (9) | 9.9 (13) | 0.8 (1) | 0.0 (0) |
| `test_the_child_session_id_is_propagated_and_recorded` | 19.8 | 4.8 (0.31) | 4.2 (163) | 0.5 (6) | 9.4 (13) | 0.9 (1) | 0.0 (0) |
| `test_a_zero_exit_with_no_result_file_still_blocks` | 19.1 | 4.3 (0.23) | 2.8 (115) | 0.3 (3) | 11.6 (13) | 0.0 (0) | 0.0 (0) |
| `test_a_result_not_committed_on_the_branch_still_blocks` | 19.0 | 5.1 (0.31) | 2.6 (115) | 0.3 (3) | 11.0 (13) | 0.0 (0) | 0.0 (0) |
| `test_the_commit_is_reported_on_stdout_where_the_wrapper_log_carries_it` | 18.7 | 3.9 (0.18) | 3.6 (121) | 0.8 (9) | 10.3 (13) | 0.0 (0) | 0.0 (0) |
| `test_a_failing_session_blocks_the_task_and_is_never_retried` | 18.2 | 4.6 (0.24) | 3.2 (165) | 0.3 (3) | 10.1 (13) | 0.0 (0) | 0.0 (0) |
| `test_an_untracked_addendum_beside_a_registered_task_is_committed_with_it` | 17.5 | 3.8 (0.22) | 3.6 (124) | 0.8 (9) | 9.3 (13) | 0.0 (0) | 0.0 (0) |
| `test_the_launch_runs_from_the_project_root_so_claude_md_loads` | 16.5 | 4.1 (0.25) | 2.5 (106) | 0.3 (3) | 9.7 (13) | 0.0 (0) | 0.0 (0) |
| `test_a_pass_with_nothing_eligible_writes_no_event` | 9.0 | 6.1 (0.25) | 2.3 (92) | 0.6 (6) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_dirty_tree_refuses_the_candidate_names_the_paths_and_writes_no_event` | 8.6 | 5.9 (0.15) | 2.4 (101) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_status_renders_a_non_candidate_without_a_criteria_vector` | 7.6 | 5.4 (0.07) | 1.7 (43) | 0.5 (6) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_status_writes_no_event_and_reports_the_vector` | 7.2 | 5.3 (0.03) | 1.5 (46) | 0.4 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_record_is_not_committed_while_a_claim_is_in_flight` | 6.5 | 2.7 (0.86) | 2.6 (86) | 1.3 (15) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_held_lease_is_refused_once_per_acquisition_and_not_once_per_pass` | 5.9 | 2.4 (0.02) | 3.2 (174) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[nothing_eligible]` | 4.8 | 1.7 (0.06) | 2.5 (118) | 0.6 (6) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_second_acquisition_is_refused_again_because_the_condition_changed` | 4.6 | 1.7 (0.01) | 2.6 (122) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[dirty_tree]` | 4.5 | 1.7 (0.06) | 2.6 (128) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_the_dispatcher_commits_nothing_else_that_is_lying_in_the_checkout` | 4.0 | 1.3 (0.07) | 2.1 (79) | 0.5 (6) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_the_dispatcher_does_not_commit_into_a_checkout_a_claim_is_in_flight_in` | 3.9 | 1.4 (0.13) | 2.2 (67) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[lease_held]` | 3.5 | 1.3 (0.02) | 1.9 (70) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_registered_file_that_is_already_tracked_is_not_committed_again` | 3.1 | 0.9 (0.05) | 2.0 (53) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_second_pass_refuses_on_the_lease_and_exits_zero` | 2.9 | 1.0 (0.10) | 1.5 (44) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_the_refusal_names_the_acquisition_it_is_about` | 2.6 | 0.8 (0.01) | 1.5 (44) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[stop_file]` | 2.2 | 0.6 (0.01) | 1.3 (30) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_stop_file_is_observed_once_per_appearance` | 2.1 | 0.7 (0.01) | 1.1 (30) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[disabled]` | 2.1 | 0.6 (0.00) | 1.2 (30) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_an_api_key_refuses_before_any_claim` | 2.0 | 0.6 (0.03) | 1.2 (29) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_disabled_writes_no_event_and_launches_nothing` | 2.0 | 0.5 (0.02) | 1.2 (24) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |
| `test_lease_reap_refuses_a_live_holder_through_the_cli` | 1.9 | 0.6 (0.02) | 1.1 (19) | 0.3 (3) | 0.0 (0) | 0.0 (0) | 0.0 (0) |

TOTAL wall 377.3 s over 35 tests (10.78 s a test)
- in-process: 119.7 s (32%); processes 0
- git: 103.3 s (27%); processes 4059
- python: git hook: 19.6 s (5%); processes 212
- python: seldon CLI child: 131.0 s (35%); processes 169
- python: -c (stub's graph walk etc.): 3.7 s (1%); processes 4
- python: other: 0.0 s (0%); processes 0
- of in-process, Neo4j calls: 8.6 s
git verbs (top, from per-test top-6): {'rev-parse': 2013, 'config': 822, 'status': 374, 'check-ignore': 173, 'ls-files': 105, 'worktree': 94, 'add': 37, 'commit': 33, 'show': 26, 'rev-list': 12}

totals: 362.1, 417.0, 378.6 s; tests 35; mean per test 11.03 s
| test | run 1 | run 2 | run 3 | mean |
|---|---:|---:|---:|---:|
| `test_a_clean_task_is_claimed_launched_and_finished` | 27.0 | 24.7 | 40.5 | 30.7 |
| `test_the_dispatcher_commits_the_registration_record_with_the_file_it_records` | 23.7 | 37.6 | 20.9 | 27.4 |
| `test_an_allowlist_task_is_launched_with_its_hosts` | 22.3 | 23.4 | 28.8 | 24.8 |
| `test_the_dispatcher_commits_a_registered_task_file_nobody_committed` | 24.0 | 26.8 | 21.3 | 24.0 |
| `test_the_record_of_a_self_committing_registration_is_committed_by_the_registration` | 22.0 | 23.7 | 21.3 | 22.3 |
| `test_the_child_session_id_is_propagated_and_recorded` | 22.3 | 19.0 | 22.5 | 21.3 |
| `test_a_none_task_never_inherits_an_allowlist` | 20.1 | 19.5 | 24.1 | 21.2 |
| `test_a_result_not_committed_on_the_branch_still_blocks` | 16.7 | 23.6 | 20.4 | 20.2 |
| `test_a_failing_session_blocks_the_task_and_is_never_retried` | 18.4 | 20.5 | 19.3 | 19.4 |
| `test_a_zero_exit_with_no_result_file_still_blocks` | 16.6 | 19.4 | 20.2 | 18.7 |
| `test_an_untracked_addendum_beside_a_registered_task_is_committed_with_it` | 17.8 | 20.2 | 17.3 | 18.5 |
| `test_the_commit_is_reported_on_stdout_where_the_wrapper_log_carries_it` | 17.4 | 18.6 | 16.4 | 17.5 |
| `test_the_launch_runs_from_the_project_root_so_claude_md_loads` | 16.7 | 17.1 | 14.5 | 16.1 |
| `test_ten_passes_over_a_dirty_tree_write_one_line_and_then_nothing` | 14.7 | 15.6 | 13.9 | 14.7 |
| `test_a_pass_with_nothing_eligible_writes_no_event` | 8.7 | 12.7 | 8.6 | 10.0 |
| `test_a_record_is_not_committed_while_a_claim_is_in_flight` | 8.2 | 9.4 | 6.1 | 7.9 |
| `test_a_dirty_tree_refuses_the_candidate_names_the_paths_and_writes_no_event` | 8.4 | 7.0 | 7.5 | 7.6 |
| `test_status_renders_a_non_candidate_without_a_criteria_vector` | 7.2 | 9.1 | 6.3 | 7.5 |
| `test_status_writes_no_event_and_reports_the_vector` | 6.5 | 8.0 | 6.2 | 6.9 |
| `test_the_dispatcher_does_not_commit_into_a_checkout_a_claim_is_in_flight_in` | 2.8 | 10.3 | 2.5 | 5.2 |
| `test_a_held_lease_is_refused_once_per_acquisition_and_not_once_per_pass` | 4.8 | 4.9 | 4.9 | 4.9 |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[nothing_eligible]` | 4.6 | 5.2 | 4.1 | 4.6 |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[dirty_tree]` | 3.9 | 4.1 | 4.0 | 4.0 |
| `test_the_dispatcher_commits_nothing_else_that_is_lying_in_the_checkout` | 3.4 | 4.6 | 3.2 | 3.7 |
| `test_a_second_acquisition_is_refused_again_because_the_condition_changed` | 3.5 | 3.7 | 3.5 | 3.6 |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[lease_held]` | 2.5 | 4.4 | 2.4 | 3.1 |
| `test_a_second_pass_refuses_on_the_lease_and_exits_zero` | 2.2 | 3.8 | 2.3 | 2.7 |
| `test_lease_reap_refuses_a_live_holder_through_the_cli` | 1.7 | 4.7 | 1.6 | 2.6 |
| `test_the_refusal_names_the_acquisition_it_is_about` | 2.2 | 3.3 | 2.0 | 2.5 |
| `test_a_registered_file_that_is_already_tracked_is_not_committed_again` | 2.2 | 2.6 | 2.1 | 2.3 |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[disabled]` | 2.2 | 2.1 | 2.0 | 2.1 |
| `test_disabled_writes_no_event_and_launches_nothing` | 1.9 | 1.9 | 2.5 | 2.1 |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[stop_file]` | 1.8 | 2.2 | 1.9 | 1.9 |
| `test_an_api_key_refuses_before_any_claim` | 2.1 | 2.0 | 1.7 | 1.9 |
| `test_a_stop_file_is_observed_once_per_appearance` | 1.8 | 1.7 | 2.0 | 1.8 |

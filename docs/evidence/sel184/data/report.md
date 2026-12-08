## Per file: one instrumented serial run each, before (SEL-183) and after (SEL-184)

| file | tests | wall s before | wall s after | probe s before | probe s after | probe share after | `tool-gate` children before | after | all Python children before | after | git calls before | after | non-probe s before | after |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `test_dispatch_launch` | 35 | 377 | 296 | 131 | 0 | 0% | 169 | 0 | 386 | 217 | 4059 | 4059 | 246 | 296 |
| `test_dispatch_parallel` | 15 | 463 | 326 | 148 | 0 | 0% | 169 | 0 | 649 | 480 | 4847 | 4856 | 316 | 326 |
| `test_sel054_identity_and_controls` | 21 | 326 | 342 | 229 | 232 | 68% | 283 | 283 | 376 | 376 | 836 | 836 | 97 | 110 |
| `test_sel098_kept_hold` | 13 | 179 | 155 | 32 | 0 | 0% | 39 | 0 | 201 | 162 | 1605 | 1608 | 147 | 155 |
| `test_sel024_gate_record` | 24 | 210 | 160 | 77 | 0 | 0% | 91 | 0 | 314 | 223 | 1618 | 1618 | 132 | 160 |
| **all five** | | 1556 | 1280 | 617 | 232 | 18% | 751 | 283 | 1926 | 1458 | 12965 | 12977 | 939 | 1048 |

## `tests/test_dispatch_launch.py`: three plain serial runs (JUnit test-seconds)

- before: 362.1, 417.0, 378.6 s (mean 385.9, median 378.6); 35 tests
- after: 331.7, 338.0, 336.4 s (mean 335.4, median 336.4); 35 tests

## Per test, mean of three plain runs (s), and the probe's seconds per test before (SEL-183's instrumented run)

| test | before | after | fall | probe s before |
|---|---:|---:|---:|---:|
| `test_a_clean_task_is_claimed_launched_and_finished` | 30.7 | 20.8 | 9.9 | 9.4 |
| `test_the_dispatcher_commits_the_registration_record_with_the_file_it_records` | 27.4 | 13.5 | 13.9 | 10.2 |
| `test_an_allowlist_task_is_launched_with_its_hosts` | 24.8 | 11.0 | 13.8 | 9.9 |
| `test_the_dispatcher_commits_a_registered_task_file_nobody_committed` | 24.0 | 48.9 | -24.8 | 9.5 |
| `test_the_record_of_a_self_committing_registration_is_committed_by_the_registration` | 22.3 | 12.8 | 9.5 | 10.4 |
| `test_the_child_session_id_is_propagated_and_recorded` | 21.3 | 11.1 | 10.2 | 9.4 |
| `test_a_none_task_never_inherits_an_allowlist` | 21.2 | 18.4 | 2.8 | 10.1 |
| `test_a_result_not_committed_on_the_branch_still_blocks` | 20.2 | 6.5 | 13.7 | 11.0 |
| `test_a_failing_session_blocks_the_task_and_is_never_retried` | 19.4 | 7.2 | 12.2 | 10.1 |
| `test_a_zero_exit_with_no_result_file_still_blocks` | 18.7 | 5.6 | 13.2 | 11.6 |
| `test_an_untracked_addendum_beside_a_registered_task_is_committed_with_it` | 18.5 | 8.3 | 10.2 | 9.3 |
| `test_the_commit_is_reported_on_stdout_where_the_wrapper_log_carries_it` | 17.5 | 7.0 | 10.5 | 10.3 |
| `test_the_launch_runs_from_the_project_root_so_claude_md_loads` | 16.1 | 7.0 | 9.1 | 9.7 |
| `test_ten_passes_over_a_dirty_tree_write_one_line_and_then_nothing` | 14.7 | 20.6 | -5.9 | 0.0 |
| `test_a_pass_with_nothing_eligible_writes_no_event` | 10.0 | 19.1 | -9.1 | 0.0 |
| `test_a_record_is_not_committed_while_a_claim_is_in_flight` | 7.9 | 14.6 | -6.7 | 0.0 |
| `test_a_dirty_tree_refuses_the_candidate_names_the_paths_and_writes_no_event` | 7.6 | 12.8 | -5.2 | 0.0 |
| `test_status_renders_a_non_candidate_without_a_criteria_vector` | 7.5 | 7.8 | -0.2 | 0.0 |
| `test_status_writes_no_event_and_reports_the_vector` | 6.9 | 15.5 | -8.5 | 0.0 |
| `test_the_dispatcher_does_not_commit_into_a_checkout_a_claim_is_in_flight_in` | 5.2 | 3.1 | 2.1 | 0.0 |
| `test_a_held_lease_is_refused_once_per_acquisition_and_not_once_per_pass` | 4.9 | 7.2 | -2.4 | 0.0 |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[nothing_eligible]` | 4.6 | 6.3 | -1.7 | 0.0 |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[dirty_tree]` | 4.0 | 4.9 | -1.0 | 0.0 |
| `test_the_dispatcher_commits_nothing_else_that_is_lying_in_the_checkout` | 3.7 | 4.0 | -0.3 | 0.0 |
| `test_a_second_acquisition_is_refused_again_because_the_condition_changed` | 3.6 | 5.6 | -2.1 | 0.0 |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[lease_held]` | 3.1 | 10.1 | -7.0 | 0.0 |
| `test_a_second_pass_refuses_on_the_lease_and_exits_zero` | 2.7 | 2.6 | 0.1 | 0.0 |
| `test_lease_reap_refuses_a_live_holder_through_the_cli` | 2.6 | 2.1 | 0.5 | 0.0 |
| `test_the_refusal_names_the_acquisition_it_is_about` | 2.5 | 2.6 | -0.1 | 0.0 |
| `test_a_registered_file_that_is_already_tracked_is_not_committed_again` | 2.3 | 4.5 | -2.2 | 0.0 |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[disabled]` | 2.1 | 2.3 | -0.2 | 0.0 |
| `test_disabled_writes_no_event_and_launches_nothing` | 2.1 | 4.7 | -2.7 | 0.0 |
| `test_a_second_pass_under_a_standing_condition_leaves_the_event_log_byte_identical[stop_file]` | 1.9 | 2.2 | -0.3 | 0.0 |
| `test_an_api_key_refuses_before_any_claim` | 1.9 | 2.5 | -0.6 | 0.0 |
| `test_a_stop_file_is_observed_once_per_appearance` | 1.8 | 2.0 | -0.2 | 0.0 |

Tests that paid the probe before (probe > 1 s): 13; mean fall 8.0 s (median 10.2 s); mean probe before 10.1 s.

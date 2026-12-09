## 1. SEL-188R finish-classification rows (54 expected)

| file | test | class | + | moves | SEL-186 s | newest JUnit s |
|---|---|---|---|---|---:|---:|
| tests/test_dispatch_launch.py | `test_a_failing_session_blocks_the_task_and_is_never_retried` | R2 |  | yes | 10.70 | 9.33 |
| tests/test_dispatch_launch.py | `test_a_zero_exit_with_no_result_file_still_blocks` | R2 |  | yes | 7.76 | 7.93 |
| tests/test_dispatch_launch.py | `test_a_result_not_committed_on_the_branch_still_blocks` | R2 | W | no | 7.43 | 8.32 |
| tests/test_sel013r_answers_files_its_return.py | `test_a_merged_task_whose_return_cannot_be_filed_is_blocked_not_completed` | R2 | W | no | 18.16 | 19.19 |
| tests/test_sel114_supervisor_lost.py | `test_planted_control_a_session_that_did_not_exit_0_is_blocked` | R2 | W | no | 15.30 | 8.91 |
| tests/test_sel114_supervisor_lost.py | `test_planted_control_a_branch_without_a_committed_result_is_blocked` | R2 | W | no | 15.77 | 18.81 |
| tests/test_sel114_supervisor_lost.py | `test_planted_control_an_unpassed_stop_gate_is_blocked` | R2 | W | no | 15.91 | 12.57 |
| tests/test_sel040_interrupted_session_resumed.py | `test_the_hb189_tail_is_interrupted_not_blocked_for_a_person` | R1 | W | no | 14.10 | 15.65 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_third_interruption_blocks_with_interrupted_thrice` | R2 | W | no | 41.52 | 40.89 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_session_that_committed_its_result_is_never_redriven` | R1 | W | no | 15.16 | 9.60 |
| tests/test_sel040_interrupted_session_resumed.py | `test_the_fixture_tail_reads_as_the_cli_wrote_it` | R1 |  | yes | 0.00 | 0.00 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_closed_lid_is_named_when_the_host_log_shows_it` | R1 |  | yes | 0.01 | 0.00 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_session_that_ran_to_its_gate_or_was_stopped_is_not_interrupted[gate-no-progress]` | R1 |  | yes | 0.01 | 0.00 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_session_that_ran_to_its_gate_or_was_stopped_is_not_interrupted[gate-ceiling]` | R1 |  | yes | 0.00 | 0.01 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_session_that_ran_to_its_gate_or_was_stopped_is_not_interrupted[dispatcher-stop]` | R1 |  | yes | 0.01 | 0.01 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_session_that_ran_to_its_gate_or_was_stopped_is_not_interrupted[result]` | R1 |  | yes | 0.01 | 0.09 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_gate_that_refused_and_kept_the_session_working_does_not_hide_a_later_cut` | R1 |  | yes | 0.00 | 0.01 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_killed_session_is_interrupted_only_with_the_host_log_beside_it` | R1 |  | yes | 0.00 | 0.00 |
| tests/test_sel040_interrupted_session_resumed.py | `test_an_ordinary_failure_with_no_transport_evidence_is_not_interrupted` | R1 |  | yes | 0.00 | 0.01 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_client_refusal_is_not_a_transport_failure` | R1 |  | yes | 0.01 | 0.00 |
| tests/test_sel040_interrupted_session_resumed.py | `test_the_host_power_log_is_parsed_for_sleeps_in_the_window` | R1 |  | yes | 0.00 | 0.07 |
| tests/test_sel040_interrupted_session_resumed.py | `test_a_resumed_launch_counts_the_interrupted_sessions_tokens` | R1 |  | yes | 0.01 | 0.00 |
| tests/test_sel070_part_b.py | `test_part_b_a_branch_andon_in_the_stop_commands_shape_is_no_longer_read` | R2 |  | yes | 0.45 | 0.60 |
| tests/test_sel070_part_b.py | `test_part_b_a_branch_andon_outside_the_shape_or_the_launchs_time_is_not_read[after_the_read]` | R2 |  | yes | 0.26 | 1.10 |
| tests/test_sel070_part_b.py | `test_part_b_a_branch_andon_outside_the_shape_or_the_launchs_time_is_not_read[before_the_launch]` | R2 |  | yes | 0.27 | 0.53 |
| tests/test_sel070_part_b.py | `test_part_b_a_branch_andon_outside_the_shape_or_the_launchs_time_is_not_read[another_actor]` | R2 |  | yes | 0.29 | 1.01 |
| tests/test_sel070_part_b.py | `test_part_b_a_branch_andon_outside_the_shape_or_the_launchs_time_is_not_read[another_station]` | R2 |  | yes | 0.23 | 0.69 |
| tests/test_sel111_completion_reads_the_merged_launch.py | `test_hb246_a_merge_whose_launch_recorded_no_part_does_not_complete` | R1 | W | no | 31.21 | 47.84 |
| tests/test_sel111_completion_reads_the_merged_launch.py | `test_a_part_an_earlier_merged_launch_recorded_counts` | R1 | W | no | 35.22 | 52.20 |
| tests/test_sel111_completion_reads_the_merged_launch.py | `test_r30_landing_with_a_part_unrecorded_is_blocked_and_the_merge_kept` | R1 | W | no | 18.35 | 33.74 |
| tests/test_sel111_completion_reads_the_merged_launch.py | `test_the_reading_bounds_the_merging_launch_and_counts_an_earlier_part_only_when_its_branch_landed` | R1 |  | yes | 0.01 | 0.02 |
| tests/test_sel042_stopped_session_never_merges.py | `test_a_hard_stopped_session_is_blocked_with_the_stops_reason_and_never_merged` | R2 | W | no | 13.76 | 19.55 |
| tests/test_disp002_breaker.py | `test_a_breaker_trip_with_green_work_is_merged_and_completed` | R1 | W | no | 27.73 | 43.95 |
| tests/test_disp002_breaker.py | `test_a_breaker_trip_with_the_gate_unpassed_stays_blocked` | R1 | W | no | 19.72 | 36.44 |
| tests/test_disp002_breaker.py | `test_green_needs_a_gate_that_ran_and_passed` | R1 |  | yes | 0.00 | 0.34 |
| tests/test_friction002_stop_hook_gate.py | `test_a_session_let_go_with_its_gate_unpassed_is_never_merged[passing]` | R2 | W | no | 19.70 | 28.68 |
| tests/test_friction002_stop_hook_gate.py | `test_a_session_let_go_with_its_gate_unpassed_is_never_merged[failing]` | R2 | W | no | 22.61 | 38.84 |
| tests/test_sel111_return_closes_at_merge.py | `test_a_return_written_from_an_unmerged_worktree_leaves_its_filings_open_until_the_merge` | R2 | W | no | 8.17 | 13.73 |
| tests/test_disp001_launch.py | `test_a_cli_exiting_before_its_first_turn_is_launch_failed_proposed_and_not_relaunched` | R2 | W | no | 12.13 | 8.94 |
| tests/test_dispatch_model_receipt.py | `test_a_substituted_model_blocks_the_task_as_model_substituted` | R1 | R2,W | no | 14.22 | 20.25 |
| tests/test_sel065_seven_filings.py | `test_a_session_that_pulled_the_andon_is_not_merged_or_completed` | R2 | W | no | 14.92 | 22.69 |
| tests/test_sel065_seven_filings.py | `test_an_andon_in_the_primarys_store_is_read_by_the_finish` | R2 |  | yes | 0.36 | 0.68 |
| tests/test_friction002_worktree_only.py | `test_an_unmerged_task_keeps_its_worktree_and_branch_with_a_worktree_kept_record` | R2 | W | no | 11.88 | 22.88 |
| tests/test_friction002_auto_mode.py | `test_a_classifier_breaker_becomes_a_line_stop_with_the_classifiers_reason` | R2 | W | no | 14.10 | 11.59 |
| tests/test_friction002_auto_mode.py | `test_a_session_with_no_blocks_records_zero_and_is_not_stopped` | R2 | W | no | 17.69 | 21.79 |
| tests/test_sel072_part_b.py | `test_part_b_an_andon_only_on_the_branch_is_not_read` | R2 |  | yes | 0.33 | 0.31 |
| tests/test_sel072_part_b.py | `test_part_b_an_andon_in_the_primarys_store_is_still_read` | R2 |  | yes | 0.18 | 0.20 |
| tests/test_sel072_part_b.py | `test_part_b_the_kludge_is_gone` | R1 |  | yes | 0.00 | 0.01 |
| tests/test_sel158_a_passed_estimate_is_a_look_not_a_stop.py | `test_finish_spend_carries_estimate_actual_ratio_and_class_whether_or_not_passed` | R1 |  | yes | 0.01 | 0.01 |
| tests/test_sel158_a_passed_estimate_is_a_look_not_a_stop.py | `test_the_class_is_the_kind_header_when_the_task_has_one` | R1 |  | yes | 0.01 | 0.01 |
| tests/test_sel017_links_hook_parts.py | `test_part_complete_on_a_task_without_parts_reads_one_part_and_notes_the_default` | R1 | W | no | 0.21 | 0.78 |
| tests/test_sel135_landed_sweep_and_finish_path.py | `test_landed_on_main_is_defined_once_and_every_reader_takes_it` | R1 |  | yes | 0.01 | 0.00 |
| tests/test_sel135_landed_sweep_and_finish_path.py | `test_a_return_error_while_closing_is_still_recorded_the_same_way` | R2 |  | yes | 0.02 | 0.20 |
| tests/test_sel135_landed_sweep_and_finish_path.py | `test_a_failure_to_read_the_return_itself_is_still_a_refusal` | R2 |  | yes | 0.00 | 0.35 |

- one-claim: 30 tests, 21.0 s (SEL-186), 23.5 s (newest JUnit)
- two-claim: 24 tests, 425.0 s (SEL-186), 557.8 s (newest JUnit)

## 2. Files asserting on the finish record (EVENT_FINISHED / dispatch_finished)

| file | lines naming the finish event | finish-outcome assertion lines |
|---|---:|---:|
| tests/test_disp001_launch.py | 3 | 3 |
| tests/test_disp001r_stations.py | 1 | 0 |
| tests/test_disp002_breaker.py | 7 | 6 |
| tests/test_disp003_regate.py | 3 | 5 |
| tests/test_disp004r_cross_repo_push.py | 6 | 4 |
| tests/test_dispatch_launch.py | 6 | 11 |
| tests/test_dispatch_model_receipt.py | 1 | 3 |
| tests/test_dispatch_notify.py | 4 | 1 |
| tests/test_dispatch_own_record.py | 10 | 0 |
| tests/test_dispatch_parallel.py | 1 | 12 |
| tests/test_dispatch_parallel_held.py | 1 | 1 |
| tests/test_finished_work_lands_first.py | 1 | 0 |
| tests/test_friction001_reconcile.py | 1 | 0 |
| tests/test_friction001_redrive.py | 1 | 0 |
| tests/test_friction002_auto_mode.py | 2 | 2 |
| tests/test_friction002_stop_hook_gate.py | 1 | 2 |
| tests/test_friction002_worktree_only.py | 2 | 2 |
| tests/test_go.py | 5 | 0 |
| tests/test_sel013r_answers_files_its_return.py | 1 | 2 |
| tests/test_sel024_gate_record.py | 6 | 15 |
| tests/test_sel034_terminal_task_stops_session.py | 1 | 0 |
| tests/test_sel040_interrupted_session_resumed.py | 2 | 7 |
| tests/test_sel041_gate_call_sites.py | 1 | 8 |
| tests/test_sel042_stopped_session_never_merges.py | 2 | 12 |
| tests/test_sel043_environment_window.py | 2 | 8 |
| tests/test_sel054_launch_path.py | 2 | 4 |
| tests/test_sel055_scheduled_gate.py | 2 | 9 |
| tests/test_sel062_part_c.py | 1 | 0 |
| tests/test_sel065_seven_filings.py | 1 | 4 |
| tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py | 1 | 3 |
| tests/test_sel071_part_a.py | 1 | 0 |
| tests/test_sel072_part_b.py | 3 | 2 |
| tests/test_sel075_parallel_ruling.py | 4 | 4 |
| tests/test_sel094_gate_records.py | 2 | 13 |
| tests/test_sel096_store_placement.py | 1 | 1 |
| tests/test_sel097_writes_edge_dispatch.py | 1 | 2 |
| tests/test_sel098_kept_hold.py | 3 | 1 |
| tests/test_sel098_optimistic_launch.py | 1 | 1 |
| tests/test_sel103_cut_over.py | 1 | 1 |
| tests/test_sel111_completion_reads_the_merged_launch.py | 3 | 4 |
| tests/test_sel111_return_closes_at_merge.py | 2 | 1 |
| tests/test_sel112_sweep_keeps_the_branch.py | 1 | 0 |
| tests/test_sel113_held_to_one_lane.py | 1 | 1 |
| tests/test_sel114_supervisor_lost.py | 3 | 3 |
| tests/test_sel125_r41_reads_a_merged_finish.py | 3 | 0 |
| tests/test_sel127_release_pass.py | 1 | 4 |
| tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py | 1 | 3 |
| tests/test_sel135_landed_sweep_and_finish_path.py | 2 | 0 |
| tests/test_sel141_r39_counts_every_landing.py | 1 | 0 |
| tests/test_sel158_a_passed_estimate_is_a_look_not_a_stop.py | 1 | 2 |
| tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py | 1 | 0 |

51 files.

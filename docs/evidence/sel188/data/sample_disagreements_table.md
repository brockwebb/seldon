| chunk | test | first pass | blind | final | basis |
|---|---|---|---|---|---|
| 1 | `test_sel091_neo4j_tests_start_on_an_empty_graph.py::test_sel091_a_dispatcher_claim_left_by_an_earlier_test_does_not_stop_a_later_tests_pass` | W | W-adapter | W | adjudicated:A |
| 1 | `test_sel103_cut_over.py::test_refuses_a_held_pass_lease` | W-adapter | R2 | R2 + W | adjudicated:neither |
| 1 | `test_sel111_completion_reads_the_merged_launch.py::test_r30_landing_with_a_part_unrecorded_is_blocked_and_the_merge_kept` | W | R1 + W | R1 + W | adjudicated:B |
| 1 | `test_sel125_r41_reads_a_merged_finish.py::test_a_merge_gate_that_is_not_ok_or_not_full_is_refused[False-full]` | R2 | R1 | R1 + R2 | adjudicated:neither |
| 1 | `test_sel127_release_pass.py::test_a_promotion_with_no_configured_count_removes_nothing_and_says_so` | R1 (reads seldon.yaml) + W | R2 + W-adapter | R1 + W | adjudicated:A |
| 1 | `test_sel145_own_code_merged_routes.py::test_a_pass_step_that_reports_every_exception_passes_own_code_merged_through` | W | R1 | R1 | adjudicated:B |
| 2 | `test_friction001_reconcile.py::test_a_cc_line_is_committed_and_the_task_launches` | R2 + W | W | R2 + W | adjudicated:A |
| 2 | `test_sel022_standing_pre_lease_refusals.py::test_a_dead_holder_lease_rings_once_naming_lease_reap` | R1 + R2 | W | R1 + R2,W | adjudicated:neither |
| 2 | `test_sel022_standing_pre_lease_refusals.py::test_a_planted_key_rings_once_writes_nothing_more_and_clears_when_removed` | R1 + R2 + W | W | R1 + R2,W | adjudicated:A |
| 2 | `test_sel040_interrupted_session_resumed.py::test_an_interrupted_task_resumes_in_its_kept_worktree_once_the_api_answers` | W | R2 + W | R1 + W | adjudicated:neither |
| 2 | `test_sel040_interrupted_session_resumed.py::test_no_resume_without_a_redrive_or_without_the_kept_tree` | R1 (one `is_dir`) | R2 | R1 | adjudicated:A |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -c 'print(1)'-de` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -c 'print(1)'-se` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[bash -o pipefail -c '/opt/anaconda3/bin/py` | W-adapter | R1 + W-adapter | R1 + W-adapter | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[env PYTHONPATH=. /opt/anaconda3/bin/python` | W-adapter | R1 + W-adapter | R1 + W-adapter | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[grep -e x cc_tasks/2026-11-30_x_RESULT.md-` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[grep -q pytest cc_tasks/2026-11-30_x_RESUL` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --cache-show -p no:cacheprovider-se` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --markers -p no:cacheprovider-seldo` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest -V-seldon_declared]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ --fixtures -p no:cacheprovid` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider --overri` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider -o addop` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -q --collect-only -p no:cach` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/../../../green/proj/tests -q ` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest {green}/tests -q -p no:cacheprovide` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate main-default]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate plan-default]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate plan-seldon_declared]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate run-default]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon verify-default]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest` | W-adapter | R1 + W-adapter | R1 + W-adapter | measured |
| 2 | `test_sel081_store_lock_and_reconcile.py::test_sel081_the_reconciler_registers_a_desktop_task_file_as_itself_on_desktops_behalf` | W | R2 + W | W | adjudicated:A |
| 3 | `test_desk004r_tool_commits_what_it_writes.py::test_a_refused_hook_commit_raises_and_leaves_the_index_as_found` | W-adapter | W | W | adjudicated:B |
| 3 | `test_desk004r_tool_commits_what_it_writes.py::test_install_is_idempotent_and_commits_nothing_twice` | W-adapter | W | W | adjudicated:B |
| 3 | `test_sel023_filing_kind_hand_dispatch_file_and_push.py::test_a_refused_cc_file_leaves_the_tree_as_it_was` | W (whole command) | R1 + W | R1 + W | adjudicated:B |
| 3 | `test_sel034_kept_worktree_events.py::test_a_kept_tree_of_a_live_task_union_merges_its_events_into_mains_log` | R2 + W-adapter | W | R2 + W | adjudicated:neither |
| 3 | `test_sel041_gate_call_sites.py::test_a_project_without_slices_runs_its_gate_command_and_records_it` | W | R2 + W | R2 + W | adjudicated:B |
| 3 | `test_sel052_filing_answers.py::test_decision_project_in_a_worktree_with_pending_records_projects_the_numbered_ones` | W-adapter | W | R2 + W | adjudicated:neither |
| 3 | `test_sel052_filing_answers.py::test_the_mcp_verbs_are_the_cli_with_the_same_refusals` | W (whole command) | R1 + W | R1 + R2,W | adjudicated:neither |
| 3 | `test_sel062_part_a.py::test_part_a_the_fingerprint_covers_the_code_that_enforces_the_limits` | R1 (reads the enforcing files) | R2 | R1 | adjudicated:A |
| 3 | `test_sel073_part_a.py::test_part_a_the_controls_report_every_known_gap_and_still_say_ok` | W-adapter | R1 + W-adapter | R1 + W-adapter | adjudicated:B |
| 3 | `test_sel115_network_gate.py::test_an_admitted_call_and_a_planted_call_write_nothing` | R2 | R1 + R2 | R1 + R2 | adjudicated:B |
| 3 | `test_sel115_network_gate.py::test_the_finish_reads_the_sessions_log_against_its_header_and_records_it` | R2 | R1 + R2,W-adapter | R1 + R2,W-adapter | adjudicated:B |
| 4 | `test_dispatch_disk.py::test_a_pass_launching_several_worktrees_measures_again_before_each` | R2 + W | W | R2 + W | adjudicated:A |
| 4 | `test_dispatch_model_receipt.py::test_a_task_whose_header_names_a_role_is_launched_as_that_role` | R1 (reads the task file and the model lock) + W | W | R1 + W | adjudicated:A |
| 4 | `test_dispatch_parallel_held.py::test_a_worktree_is_named_by_its_primary_checkout` |  | R1 + R2 | R2 | adjudicated:neither |
| 4 | `test_dispatch_premises.py::test_a_task_with_no_premises_block_launches_and_its_launch_lists_the_review` | R1 + W | W | R1 + W | adjudicated:A |
| 4 | `test_dispatch_premises.py::test_plant_a_held_lease_in_a_named_sibling_repository_refuses` | R1 + R2 + W-adapter | W | R1 + R2,W | adjudicated:neither |
| 4 | `test_friction001_registration_premises.py::test_a_false_premise_refuses_registration_with_its_output` | R1 (reads the task file; `run` injectable) + W | R2 + W | R1 + W | adjudicated:A |
| 4 | `test_friction001_registration_premises.py::test_an_unrunnable_premise_refuses_too` | R1 (reads the task file; runs the check as a child process by default) | R2 | R1 | adjudicated:A |
| 4 | `test_friction001_stations_tree.py::test_a_genuinely_failing_test_is_a_defect_the_gate_holds_the_session_on` | R1 (reads the task file; `run` injectable) + W | R2 + W | R1 | adjudicated:neither |
| 4 | `test_friction001_stations_tree.py::test_a_missing_file_no_branch_holds_is_named_as_missing` | R1 (touches the filesystem: `Path.exists`) | R2 | R2 | adjudicated:B |
| 4 | `test_sel013r_answers_files_its_return.py::test_a_task_with_no_answers_header_completes_as_before` | R1 (reads the task file) + W | R2 + W | R1 + W | adjudicated:A |
| 4 | `test_sel013r_answers_files_its_return.py::test_fixture_an_answering_task_is_refused_then_returned_then_completed` | W | R2 + W | R2 + W | adjudicated:B |
| 4 | `test_sel101_part_a.py::test_sel101_create_link_merges_on_from_rel_to` | unknown | R1 | R1 | adjudicated:B |
| 4 | `test_sel101_part_a.py::test_sel101_nested_captures_each_see_their_appends` | W-adapter | R2 | R2 | adjudicated:B |
| 4 | `test_sel111_return_closes_at_merge.py::test_addendum_01_the_pass_landing_a_dead_supervisors_task_closes_the_filings_its_session_left_open` | W | R2 + W | R2 + W | adjudicated:B |
| 4 | `test_sel128_evidence_env_and_task.py::test_sel128_part_a_the_gate_reading_uses_the_declared_names` | R2 | R1 | R1 | adjudicated:B |
| 5 | `test_disp001_launch.py::test_the_long_stem_is_ninety_characters` | unknown | R1 | R1 | adjudicated:B |
| 5 | `test_dispatch_stuck_and_journal.py::test_a_pass_commits_an_uncommitted_desktop_line_and_dispatches` | W | R2 + W | W | adjudicated:A |
| 5 | `test_friction002_stop_hook_gate.py::test_a_session_let_go_with_its_gate_unpassed_is_never_merged[passing]` | R2 + W | W | R2 + W | adjudicated:A |
| 5 | `test_merge_commit_refused_at_finish.py::test_the_filings_case_is_refused_at_the_finish_not_blocked_after_the_round` | W-adapter | R2 + W-adapter | R2 + W-adapter | adjudicated:B |
| 5 | `test_sel018_relative_dispatch_paths.py::test_a_declared_interpreter_resolves_at_the_primary` | W-adapter | R2 + W-adapter | R2 | adjudicated:neither |
| 5 | `test_sel040_addendum_files_and_launch_premises.py::test_the_dispatcher_re_checks_every_premise_at_launch_today` | W | R1 | R1 | adjudicated:B |
| 5 | `test_sel042_verify_pending_and_name_limit.py::test_registration_warns_when_the_stem_leaves_little_room_for_an_addendum` | R1 | R2 | R1 | adjudicated:A |
| 5 | `test_sel042_verify_pending_and_name_limit.py::test_verify_reports_the_pending_records_and_does_not_raise` | R1 + W-adapter | R2 + W | R1 + R2 | adjudicated:neither |
| 5 | `test_sel070_part_a.py::test_part_a_a_wait_past_its_timeout_becomes_a_false_premise_with_one_issue` | R2 + W | R1 + W | R1 + R2,W | adjudicated:neither |
| 5 | `test_sel096_withdrawn_lines.py::test_replay_of_the_withdrawn_lines_and_their_compensation_equals_replay_without_them` | W-adapter | R2 + W | R1 + R2,W | adjudicated:neither |
| 6 | `test_friction002_worktree_only.py::test_a_write_to_the_primary_from_inside_the_session_is_refused_recorded_probe` | unknown | W-adapter | W-adapter | adjudicated:B |
| 6 | `test_gate_record_computed_limit.py::test_a_pass_that_prints_nothing_for_longer_than_the_stall_interval_is_stopped_as_stalled` | W-adapter + R2 | R2 + W-adapter | R2 + W-adapter | adjudicated:both |
| 6 | `test_loop001_register_seq.py::test_the_records_a_merge_numbers_are_projected_into_the_graph` | W-adapter | W | W | adjudicated:B |
| 6 | `test_sel034_terminal_task_stops_session.py::test_the_holders_inspection_writes_the_stop_and_reaps_a_live_session` | R2 | R1 + R2 | R1 + R2 | adjudicated:B |
| 6 | `test_sel034_terminal_task_stops_session.py::test_the_withdrawal_answers_the_task_terminal_stop_when_one_is_written` | R2 | R1 + R2 | R1 + R2 | adjudicated:B |
| 6 | `test_sel038_journals_and_held_releases.py::test_a_superseded_register_release_held_compressed_reads_its_rows[squiddy]` | W-adapter | R2 + W-adapter | R1 + W-adapter | adjudicated:neither |
| 6 | `test_sel046_merged_kept_branch_dedupes.py::test_a_branch_that_merged_another_tasks_kept_branch_drops_the_reconciled_copies` | R2 | R1 + R2,W-adapter | R1 + R2,W-adapter | adjudicated:B |
| 6 | `test_sel046_merged_kept_branch_dedupes.py::test_a_pair_under_one_id_that_differs_is_not_dropped_and_is_still_named` | R2 | R1 + R2 | R1 + R2 | adjudicated:B |
| 6 | `test_sel080_part_a.py::test_sel080_the_controls_hold_every_stack_plant` | W-adapter | R1 + W-adapter | R1 + W-adapter | adjudicated:B |
| 6 | `test_sel114_supervisor_lost.py::test_planted_control_a_holder_that_is_alive_is_left_alone` | W-adapter | R2 + W-adapter | R2 + W-adapter | adjudicated:B |
| 6 | `test_sel158_a_passed_estimate_is_a_look_not_a_stop.py::test_the_look_rings_the_notifier_once_per_launch_not_once_per_poll` | W | R2 + W-adapter | R2 + W-adapter | adjudicated:B |
| 6 | `test_stop_gate_dirt_after_checks.py::test_both_kinds_of_dirt_are_reported_each_as_its_own` | R2 | R1 + R2,W-adapter | R1 + R2,W-adapter | adjudicated:B |

# SEL-089: the recorded verdict of every design note and addendum the census listed as unverified

**Census:** `docs/evidence/sel089/census.json`, `scripts/sel084/census.py ../../../..` at launch: 139 notes with no passing verdict for their current bytes. **Run:** `scripts/sel089/verify_all.py`, one recorded `seldon prior-art verify` per note in the note's own repository (AD-036-R10, R11, R37); each row of `verify_checkpoint.jsonl` carries the ledger event id and the commit. **No verdict was waived.**

**Outcome:** 87 PASS, 52 FAIL, 0 ended in errors, 0 not run.

| repository | listed | pass | fail | error |
|---|---|---|---|---|
| seldon | 57 | 54 | 3 | 0 |
| squiddy | 32 | 19 | 13 | 0 |
| hazbrief-mcp | 26 | 4 | 22 | 0 |
| ai-readiness-kg | 13 | 0 | 13 | 0 |
| critical-thinking-ai | 6 | 6 | 0 | 0 |
| factory | 5 | 4 | 1 | 0 |

## seldon

### Pass (54)

- `docs/design/AD-013_ADDENDUM_03_a_requirement_carries_its_disposition_and_a_desktop_thread_can_write_one.md` (sha256 `0fa4a1fc1f7c`, event `5f4b4fc8d0334b19b3ea5af244feb4d8`)
- `docs/design/AD-033_ADDENDUM_01_register_numbers_at_merge.md` (sha256 `f60f49c6bd9c`, event `3e4a2cc48b8d4a1f976a94f21bfb825d`)
- `docs/design/AD-034_ADDENDUM_01_worktree_is_the_only_mode.md` (sha256 `028b0c9c9f61`, event `0e71703cc88e4fa99cbda555a42e6fad`)
- `docs/design/AD-034_ADDENDUM_02_breaker_does_not_veto_green.md` (sha256 `4284e1d07454`, event `34b2823885f84e9ca856bdec63bab8ff`)
- `docs/design/AD-034_ADDENDUM_03_kept_work_is_regated_in_place.md` (sha256 `2b1424ed8568`, event `4e51a8e07bfb4a44bacb5c176cb52350`)
- `docs/design/AD-034_ADDENDUM_04_stop_gate_ends_on_no_progress.md` (sha256 `8efe2b924196`, event `5266a7ef524046fcb1ed9b4f29524938`)
- `docs/design/AD-034_ADDENDUM_05_union_attribute_in_every_governed_repo.md` (sha256 `b13516ffb1bb`, event `c8859b8fb6104e3d8f285cff57991d8f`)
- `docs/design/AD-034_ADDENDUM_08_the_merge_requires_the_declared_pass_record.md` (sha256 `5bd5eefba222`, event `e4719cc3663949edba38e00d2ae08ce0`)
- `docs/design/AD-034_ADDENDUM_09_every_journal_is_committed_before_the_fast_forward_and_a_block_names_the_files_git_named.md` (sha256 `8b5d253e9f68`, event `7021e9dd85114b5c88d4e6dfbf6faf18`)
- `docs/design/AD-034_ADDENDUM_16_a_regate_red_on_a_red_main_is_redriven_once_main_is_green.md` (sha256 `da5d157ba789`, event `37734ce29e4648bc8e1a41248941a3e0`)
- `docs/design/AD-034_ADDENDUM_17_a_check_that_cannot_fail_is_no_evidence_a_refused_scheduled_run_rings_and_r41_reads_the_dispatchers_own_blocks.md` (sha256 `c501a672f605`, event `81b33920cb1741c78004ec78d093e143`)
- `docs/design/AD-034_ADDENDUM_18_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_completion_records_what_it_names.md` (sha256 `cf735bdfa47b`, event `88bc344581ef45fe87f02f521360ac19`)
- `docs/design/AD-035_ADDENDUM_01_prior_art_verified.md` (sha256 `b0d71a1bfb20`, event `db51b850c9c24f34ab9ba09185b622ca`)
- `docs/design/AD-035_ADDENDUM_02_pinned_roles.md` (sha256 `e40cd03bc8f2`, event `4a5e28ec27554f71b946479b38a67e61`)
- `docs/design/AD-035_ADDENDUM_03_a_run_holds_the_lock_and_a_project_declares_its_pilot.md` (sha256 `7a861e2dc2ab`, event `3f50cccfe9054efc8f42eec9688daf6b`)
- `docs/design/AD-035_erratum_01_prior_art_overstated.md` (sha256 `c5a96263a4eb`, event `2d67fea21a2a4390a85059a72a90ae43`)
- `docs/design/AD-036_ADDENDUM_01_self_test.md` (sha256 `9b40ff3a4c63`, event `22fc1c10852049e48c87c56ec1ed56e8`)
- `docs/design/AD-036_ADDENDUM_02_commit_hook.md` (sha256 `e0057e385995`, event `c2a15fa6555e4e3cb2580458833ba471`)
- `docs/design/AD-036_ADDENDUM_03_prior_art_by_reference.md` (sha256 `4a91d1503e41`, event `18dd01e2f1ea4766855dc090cfd6305f`)
- `docs/design/AD-036_ADDENDUM_04_query_log_in_the_calling_repo.md` (sha256 `de7a731f12e7`, event `c1be77b5e8c1444cbdc5269167084788`)
- `docs/design/AD-036_ADDENDUM_05_drafts_commit_the_gate_holds_the_task.md` (sha256 `dfaf19eed9a5`, event `f0ffd5e13bbb4492944b33dc0857f34a`)
- `docs/design/AD-036_ADDENDUM_06_receipts_resolve_the_named_release.md` (sha256 `95e24108c896`, event `f22a48cb1f754131bf0563c4420dc85d`)
- `docs/design/AD-036_ADDENDUM_07_self_citation_and_the_governing_header.md` (sha256 `42de2be3af15`, event `8f47ae437f1b4caa9710e917718bac73`)
- `docs/design/AD-036_ADDENDUM_08_ref_anchors_at_the_primary.md` (sha256 `0bc9ea1cc09e`, event `27577c3f3496467a83558dd704607ddc`)
- `docs/design/AD-036_ADDENDUM_09_an_answer_files_its_own_return.md` (sha256 `64f02960279a`, event `0bcb7f07f4824739b8b19962f09fe653`)
- `docs/design/AD-036_ADDENDUM_10_a_filing_is_a_kind_and_a_consumer_reports.md` (sha256 `91b2a8f1f3fe`, event `6c6c10f2625a4aed97f566707a49c9bd`)
- `docs/design/AD-036_ADDENDUM_11_a_superseded_release_verifies_and_the_ledger_commits_with_its_note.md` (sha256 `b1f77e8aba63`, event `391001473ac74e37b4a3a537962e5a9f`)
- `docs/design/AD-036_ADDENDUM_12_the_library_arm_searches_a_list_of_graphs_and_a_citation_resolves_to_its_work.md` (sha256 `e8ed08f702a6`, event `f8a2bc22280f48e2a24109e0e88dee6c`)
- `docs/design/AD-036_ADDENDUM_13_the_verdict_ledger_merges_by_union_and_a_held_release_is_read_through_squiddys_accessor.md` (sha256 `03cee3ae6e64`, event `a2323addb16d415c96814ba665a6477c`)
- `docs/design/AD-036_ADDENDUM_16_the_commit_hooks_path_survives_the_cli_worktree_step_the_search_reads_every_registered_repository_and_a_return_never_waits_on_a_filing.md` (sha256 `bc24e366fe7b`, event `791741abd4d145ba8a5fc4b1987b9488`)
- `docs/design/AD-036_ADDENDUM_18_a_return_filed_before_its_answer_finishes_waits_on_it.md` (sha256 `397238b85e68`, event `93e2ee1a611f43119651460acbc063c4`)
- `docs/design/AD-037_ADDENDUM_01_spend_floor_tool_boundary_liveness.md` (sha256 `a693e8273ec3`, event `65ec485f407d4ef39af3174e4228e783`)
- `docs/design/AD-037_ADDENDUM_02_a_check_runs_the_branch_code.md` (sha256 `108da05bd807`, event `705f0aa685cf4f22955884d7ffe1e945`)
- `docs/design/AD-037_ADDENDUM_04_a_terminal_task_stops_its_session.md` (sha256 `0ce2116ec744`, event `a132d13beaf14dd7843746b7a0c2d631`)
- `docs/design/AD-037_ADDENDUM_07_a_part_whose_checks_no_station_runs_is_refused_and_the_andon_keeps_a_branch_off_main.md` (sha256 `fc1f56c54394`, event `a233290016c84032a6fe1737f765fc4f`)
- `docs/design/AD-037_ADDENDUM_08_a_branch_andon_counts_in_the_stop_commands_shape_and_inside_its_launch.md` (sha256 `76c2117bbff2`, event `8d948d32d89e487bb862926d55e0f756`)
- `docs/design/AD-037_ADDENDUM_09_the_branch_andon_read_is_torn_down_and_status_shows_the_supervisors_inspection.md` (sha256 `23eaf955febb`, event `4d51deada78a484597f6d24a9d43a1e5`)
- `docs/design/AD-037_erratum_01_the_environment_wait_threshold_rang_inside_a_producers_normal_window.md` (sha256 `0616486e74da`, event `7461523325634a2a970ed9a78e097ff9`)
- `docs/design/AD-037_erratum_02_the_disk_reservation_reads_every_look_and_live_launches_and_the_first_opt_in_cap_is_enforced.md` (sha256 `a0b0805753c5`, event `149e579935a74bec98fc42fc2e4bbcf2`)
- `docs/design/AD-038_ADDENDUM_01_every_tool_runs_fresh.md` (sha256 `16f03528127c`, event `5ea57428b7774070906a629a4287dd0a`)
- `docs/design/AD-038_ADDENDUM_03_the_ooda_between_chained_tasks_and_adoption.md` (sha256 `ef2b44401d26`, event `c058fec447c64e5087dbd23d56d62f3f`)
- `docs/design/AD-038_ADDENDUM_04_registration_runs_the_dispatchers_static_checks.md` (sha256 `7e201954ee62`, event `9684c55c715e40649c073f940e8cb052`)
- `docs/design/AD-038_ADDENDUM_05_task_numbers_allocated_and_headers_read_from_the_header_block.md` (sha256 `6797a5a0b936`, event `400a1af64b61448aa26d51143809759c`)
- `docs/design/AD-038_ADDENDUM_06_the_hooks_installer_commits_what_it_writes.md` (sha256 `76ff2eae6d6b`, event `27c5a8b16bbe45efbea8bbf44a075373`)
- `docs/design/AD-038_ADDENDUM_08_hand_dispatch_one_call_filing_and_a_push_on_every_pass.md` (sha256 `aceb0a201f7b`, event `34b1909c92bf4f1880acd6f512cf79f7`)
- `docs/design/AD-038_ADDENDUM_09_the_dispatcher_cannot_dirty_its_own_tree.md` (sha256 `7828f3c840ee`, event `f0483cf6df6c469c9fc828afec5f6854`)
- `docs/design/AD-038_ADDENDUM_10_an_addendum_cannot_carry_a_candidacy_header.md` (sha256 `0b287e1b1b4e`, event `36786617bce24e5597b1c4079e49233f`)
- `docs/design/AD-038_ADDENDUM_11_a_kept_worktrees_events_reach_mains_log_or_are_discarded_on_record.md` (sha256 `4253c6fad40c`, event `ffa45e8713484395bbb6b71e3e11ff49`)
- `docs/design/AD-038_ADDENDUM_15_a_blocked_task_rings_with_its_age_a_session_cannot_end_with_what_the_merge_refuses_and_a_stale_schema_says_so.md` (sha256 `2fafeec6dcc9`, event `ecba6429974242589c7f73bfa5a44fcc`)
- `docs/design/AD-038_ADDENDUM_18_a_launch_premise_waits_a_sessions_own_spec_is_refused_at_the_tool_and_paths_no_branch_may_change.md` (sha256 `c550310d5427`, event `3611ff49c95e4654997205c6f41d10ff`)
- `docs/design/AD-038_ADDENDUM_19_a_renumbered_task_carries_its_own_references_and_a_desktop_write_left_uncommitted_is_reconciled.md` (sha256 `598976e4c2a6`, event `ac8dda9fa2d64bf78db62ecd2a03a9b3`)
- `docs/design/AD-038_ADDENDUM_20_a_launch_premise_wait_ends_at_its_timeout_lane_slots_act_a_desktop_deletion_needs_a_declaration_and_the_guard_reports_what_it_cannot_read.md` (sha256 `6de9a4a2c065`, event `8b00495c516043728e969bb4556389eb`)
- `docs/design/AD-038_ADDENDUM_21_a_premise_check_that_times_out_waits_until_it_has_timed_out_three_passes_running.md` (sha256 `d02251645aef`, event `d36dd96b54d044b0b22e95ffcf047970`)
- `docs/design/AD-038_ADDENDUM_22_a_held_coordination_lane_task_is_the_coordinators_not_the_operators.md` (sha256 `506d90898e3f`, event `b37a37c315824d2f9297cac3e6a743ea`)

### Fail (3)

- `docs/design/AD-032_ADDENDUM_01_a_lesson_closes_by_a_validated_fix_of_its_cause_and_a_gate_only_where_required.md` (sha256 `75485a3dccbc`, event `64599d404b6045f485a8392e7577fa79`):
  - PROBLEM: empty: `### External` carries no receipt (AD-036-R1)
- `docs/design/evolution_burst_2026-04/cc5_sleep_function_architecture_erratum_01_misattributed_authors.md` (sha256 `35bfaa6db2e7`, event `408a00aae19f41609b67a2640a1f1500`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/seldon_architectural_decisions_erratum_01_saga_doi.md` (sha256 `4e14fdfc71bc`, event `567eb39911a1477f8f06be88e515e6a3`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)

## squiddy

### Pass (19)

- `docs/design/2026-10-22_DN-025_ADDENDUM_01_one_text_of_record.md` (sha256 `ec4f09d86477`, event `211708c4541e43df8583633f6bb7f90a`)
- `docs/design/2026-10-25_DN-050_ADDENDUM_01_r230_identifier.md` (sha256 `6727942a50af`, event `5f05cf6318a14f76ae257c29be7452d8`)
- `docs/design/2026-11-26_DN-049_ADDENDUM_02_an_inbox_copy_of_an_entry_the_graph_holds_is_an_item_of_that_work.md` (sha256 `26eff9973276`, event `c62881db594a4e8faa51323662691bae`)
- `docs/design/2026-11-26_DN-056_ADDENDUM_01_an_archive_root_refusal_is_the_machines_fault_not_the_entrys_answer.md` (sha256 `74c02f9873ea`, event `020fc94c49ba436192b30e1f40365a0c`)
- `docs/design/2026-11-26_DN-063_ADDENDUM_01_the_served_index_manifest_is_a_record_of_the_served_release.md` (sha256 `215079fa77e4`, event `51b028c12f0a4dfaa27140353b74ee58`)
- `docs/design/2026-11-27_DN-025_ADDENDUM_03_a_coarse_entry_is_searchable_when_its_text_is_cut_and_its_dense_shard_follows_the_release.md` (sha256 `d1774ab51d97`, event `5d49df6819da484fb78d68c2a9566e45`)
- `docs/design/2026-11-27_DN-026_ADDENDUM_01_f30_parses_a_markdown_text_in_a_batch_and_the_manifest_is_read_with_libyaml.md` (sha256 `e11cd7fe7b18`, event `9053b6521bd9472e82a7069ea10a91dc`)
- `docs/design/2026-11-27_DN-049_ADDENDUM_03_an_inbox_copy_whose_stub_was_filled_after_it_was_cataloged_is_folded_by_the_build.md` (sha256 `f9e71ab30dac`, event `c495858693704ee0b99301496a09bf72`)
- `docs/design/2026-11-27_DN-050_ADDENDUM_04_a_cited_passage_is_located_in_its_cited_pages_with_no_whole_document_parse.md` (sha256 `8f8a6cb2f69e`, event `6b791292c15f4cbbbbc7ccd2e2c82566`)
- `docs/design/2026-11-27_DN-056_ADDENDUM_02_held_bytes_are_found_by_their_hash_and_bytes_a_killed_acquire_fetched_are_attached.md` (sha256 `968926e3fbff`, event `2006c7f03bcb4ec98a0ca594ec7c9edd`)
- `docs/design/2026-11-27_DN-063_ADDENDUM_02_what_search_serves_before_its_release_is_sealed_says_so.md` (sha256 `d2a78cae770f`, event `51ca13cbe0874b019150d5813ca459d4`)
- `docs/design/2026-11-28_DN-050_ADDENDUM_05_a_rows_file_is_one_document_ingested_only_when_declared_and_a_reparsed_passage_is_anchored_by_its_quote.md` (sha256 `26dba14cd491`, event `ee30ed931e0e46cf9671f67f2ae13aa3`)
- `docs/design/2026-11-28_DN-065_ADDENDUM_01_a_link_reads_both_graphs_visibility_a_decline_is_no_holder_one_catalog_per_run_and_a_clone.md` (sha256 `e3ad4cd9da22`, event `e5120a846f7a460589e28bdd3f7a6a08`)
- `docs/design/2026-11-29_DN-025_ADDENDUM_05_r333_and_r334_decided_on_the_count_and_the_text_of_record_stays.md` (sha256 `3161baa6a855`, event `8f147159999c45d280e1453711642967`)
- `docs/design/2026-11-29_DN-050_ADDENDUM_06_three_code_built_layers_need_a_row_shape_proposed.md` (sha256 `d57c9448f6ad`, event `98b2cc076c254e03a4e65de6f3687fbb`)
- `docs/design/2026-11-29_DN-050_ADDENDUM_07_r330_and_r331_decided_on_their_dry_runs_and_a_rows_key_is_unique.md` (sha256 `92dbd16d456e`, event `ed1b873ae8b9483da8b4e8c3582fa288`)
- `docs/design/2026-11-29_DN-059_ADDENDUM_02_the_diff_base_is_the_release_the_checkouts_own_ledger_sealed_last.md` (sha256 `d6088f60c0c7`, event `6bb0c8e6e08743c69f72d66f8b75c826`)
- `docs/design/2026-11-29_DN-064_ADDENDUM_02_a_repositorys_own_file_is_held_by_its_commit_and_path_proposed.md` (sha256 `901bc20ff4ce`, event `4dd8e56812554872bd1c4e9707501f42`)
- `docs/design/2026-11-30_DN-050_ADDENDUM_09_r332_decided_on_ctai034s_agreement_and_three_filings_answered.md` (sha256 `79890b9ca5bc`, event `bb1ba17b910c416d93df0861a0260d07`)

### Fail (13)

- `docs/design/2026-10-10_DN-043_ADDENDUM_01_r181_renumbered_r188.md` (sha256 `014c14f58dd4`, event `514b4b2bb47a45df929af2d158bafb22`):
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:30 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:31 library receipt release_unavailable: release_unavailable: release sha256:99984ba3da90... cannot be rebuilt: the `index:` block of /Users/brock/GitHub/squiddy/graphs/library/extract/control.yaml at edd5d5d66bf2 differs from today's; the release ranked under other parameters; rows missing from the current release library_graph_20261110_sq133r_b.r1_2026-11-13.json: off-topic
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:32 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:33 library receipt release_unavailable: release_unavailable: release sha256:99984ba3da90... cannot be rebuilt: the `index:` block of /Users/brock/GitHub/squiddy/graphs/library/extract/control.yaml at edd5d5d66bf2 differs from today's; the release ranked under other parameters; rows missing from the current release library_graph_20261110_sq133r_b.r1_2026-11-13.json: off-topic
- `docs/design/2026-10-11_DN-043_ADDENDUM_02_recovery_of_abandoned_admissions.md` (sha256 `650ea1bf20da`, event `86964d5966154a9991d2761a89aa228c`):
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:30 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:31 library receipt release_unavailable: release_unavailable: release sha256:99984ba3da90... cannot be rebuilt: the `index:` block of /Users/brock/GitHub/squiddy/graphs/library/extract/control.yaml at edd5d5d66bf2 differs from today's; the release ranked under other parameters; rows missing from the current release library_graph_20261110_sq133r_b.r1_2026-11-13.json: off-topic
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:32 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:33 library receipt release_unavailable: release_unavailable: release sha256:99984ba3da90... cannot be rebuilt: the `index:` block of /Users/brock/GitHub/squiddy/graphs/library/extract/control.yaml at edd5d5d66bf2 differs from today's; the release ranked under other parameters; rows missing from the current release library_graph_20261110_sq133r_b.r1_2026-11-13.json: off-topic
- `docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md` (sha256 `77ea5ba8036f`, event `ff34964f8dc049ef8ecfce57ae57181f`):
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:30 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:31 library receipt release_unavailable: release_unavailable: release sha256:99984ba3da90... cannot be rebuilt: the `index:` block of /Users/brock/GitHub/squiddy/graphs/library/extract/control.yaml at edd5d5d66bf2 differs from today's; the release ranked under other parameters; rows missing from the current release library_graph_20261110_sq133r_b.r1_2026-11-13.json: off-topic
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:32 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:33 library receipt release_unavailable: release_unavailable: release sha256:99984ba3da90... cannot be rebuilt: the `index:` block of /Users/brock/GitHub/squiddy/graphs/library/extract/control.yaml at edd5d5d66bf2 differs from today's; the release ranked under other parameters; rows missing from the current release library_graph_20261110_sq133r_b.r1_2026-11-13.json: off-topic
- `docs/design/2026-10-27_DN-042_ADDENDUM_01_graph_scoped_approval_and_the_quota_pause.md` (sha256 `9d63bffe2313`, event `20cfd60e25b048fabef0d4cce97f56e1`):
  - PROBLEM: docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md:48 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md:49 library receipt malformed: rows must be a comma-separated list of row ids, or none
- `docs/design/2026-11-15_DN-062_ADDENDUM_01_the_escaping_test_errors_by_name_and_the_keys_are_set_before_the_pass.md` (sha256 `2bab49fcdfa9`, event `d6225ad870f94d0dbbbc0c02e4a20fdf`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-26_DN-034_ADDENDUM_01_a_private_graph_takes_free_copies_and_a_new_graph_is_private.md` (sha256 `c3ebdfe041d9`, event `00cf2af59e2d424ba8c17fdd6bdfd35c`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-11-26_DN-041_ADDENDUM_01_a_decision_row_is_captured_once_and_a_direct_decision_is_ordered_after_it.md` (sha256 `e98e4864a474`, event `88201328fdfa45fda416d870e528f123`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-11-26_DN-042_ADDENDUM_02_a_lanes_breaker_closes_again_by_a_timed_trial_call.md` (sha256 `5dc467258642`, event `3e617604683949519162eb3ff73b0523`):
  - PROBLEM: docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md:48 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md:49 library receipt malformed: rows must be a comma-separated list of row ids, or none
- `docs/design/2026-11-27_DN-043_ADDENDUM_04_the_kits_own_governed_graph_is_cataloged_and_swept_under_its_pinned_checkout.md` (sha256 `d7970d814695`, event `ccfcf6b4148f4b03b8c192ac27627aad`):
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:30 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:31 library receipt release_unavailable: release_unavailable: release sha256:99984ba3da90... cannot be rebuilt: the `index:` block of /Users/brock/GitHub/squiddy/graphs/library/extract/control.yaml at edd5d5d66bf2 differs from today's; the release ranked under other parameters; rows missing from the current release library_graph_20261110_sq133r_b.r1_2026-11-13.json: off-topic
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:32 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:33 library receipt release_unavailable: release_unavailable: release sha256:99984ba3da90... cannot be rebuilt: the `index:` block of /Users/brock/GitHub/squiddy/graphs/library/extract/control.yaml at edd5d5d66bf2 differs from today's; the release ranked under other parameters; rows missing from the current release library_graph_20261110_sq133r_b.r1_2026-11-13.json: off-topic
- `docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md` (sha256 `b51582aa964a`, event `df247f3bfb3d45e584348512d1edfdb5`):
  - PROBLEM: docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md:48 library receipt malformed: rows must be a comma-separated list of row ids, or none
  - PROBLEM: docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md:49 library receipt malformed: rows must be a comma-separated list of row ids, or none
- `docs/design/2026-11-29_DN-027_ADDENDUM_01_kit_changed_fires_only_when_the_graphs_re_render_would_differ.md` (sha256 `459b6d2eeb2b`, event `56155b192d05447e8dc66aaf99dc0f44`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-29_DN-035_ADDENDUM_01_a_node_may_have_its_own_disk_floor_and_a_measured_need_is_proposed.md` (sha256 `925884f09ef4`, event `57e0bb555f064c2eadc5134235770430`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-12-01_DN-035_ADDENDUM_02_the_kits_default_floor_is_15_gb_on_the_operators_word.md` (sha256 `55a24d54140c`, event `6ba37d4fbd8144d49663039fe3166fef`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)

## hazbrief-mcp

### Pass (4)

- `docs/design/2026-11-04_DN-019_ADDENDUM_01_the_wind_record_has_three_sources_forecast_observed_or_stated_chosen_in_configuration_and_named_on_the_first_screen.md` (sha256 `076efd005d2f`, event `be0baa6e000348928ac12151be28367b`)
- `docs/design/2026-11-12_DN-024_ADDENDUM_00_a_passive_puff_follows_every_hours_wind_dn025.md` (sha256 `0654bc79fcb1`, event `49dff8aa5811491ab06171901f97fc90`)
- `docs/design/2026-11-12_DN-028_ADDENDUM_01_the_night_gap_traced_the_stable_class_layer_and_what_a_night_brief_draws.md` (sha256 `5fc87faa77f0`, event `9adac77295dc4f559da92f9572a1279a`)
- `docs/design/2026-11-12_DN-028_ADDENDUM_02_every_citation_checked_against_the_held_text_and_what_the_held_evaluations_say.md` (sha256 `c385211fda4b`, event `f9202ab422094695a4c1678227f99c25`)

### Fail (22)

- `docs/design/2026-10-24_DN-008_ADDENDUM_00_v2_measured_not_served.md` (sha256 `98a39804e25f`, event `196b572db8f447858243e08a89740ae1`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-25_DN-009_ADDENDUM_00_e4_moved_up_deck_demoted_tevv_parked.md` (sha256 `31eb85b17691`, event `f377f8c54b0842b2a6d7efa640082753`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-25_DN-009_ADDENDUM_01_deck_parked_brief_verdict_data_layer_first.md` (sha256 `d7b355ae3f30`, event `d3572094255c484eaf517bc9b1b57cce`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-25_DN-010_ADDENDUM_00_caller_supplied_values.md` (sha256 `556d438bafd2`, event `4c78bf6fd16f4cfb967017c99dc346b7`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-25_DN-011_ADDENDUM_00_d3_as_built.md` (sha256 `347808341dcf`, event `6616eae1f8df4e69b030d252832cfff2`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-25_DN-012_ADDENDUM_00_what_the_held_sources_say.md` (sha256 `2a915b47ddcd`, event `5d0518beb5804d22bad40af568b7f2d9`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-26_DN-013_ADDENDUM_00_what_the_held_sources_say.md` (sha256 `f896ee104e0b`, event `3ac732638f9e4ce2af22871faedcd4bc`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-27_DN-012_ADDENDUM_01_data_first_the_brief_is_assembly.md` (sha256 `4474d75b8bdc`, event `b9b90ec3530247e3b842958ed92c39f8`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-27_DN-016_ADDENDUM_00_what_the_held_sources_say_about_the_stability_class.md` (sha256 `b5ba84324f60`, event `19ed58d3bcd5479aacb3f86a8b57185b`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-28_DN-017_ADDENDUM_00_the_external_references_are_held_or_reference_only.md` (sha256 `bbceac9a01da`, event `f620c7a7f2a04d4aad1ea058cccde2f1`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-28_DN-018_ADDENDUM_00_the_sources_held_the_engine_premise_corrected_and_the_quantity_is_given_not_defaulted.md` (sha256 `dfa2b14e091f`, event `c7fb6df011514f6484d8a1c104d08bdb`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-10-30_DN-012_ADDENDUM_02_prior_art_before_the_display_design_and_four_conduct_corrections.md` (sha256 `7a8d34e267a8`, event `2310c06ef4aa44a3af8d16c6b3660e76`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-01_DN-009_ADDENDUM_02_e6_timing_amended_by_dn018_and_the_puff_disclosed.md` (sha256 `71a3eb412d6d`, event `0e388f06516f4d97ae0954de06040a7f`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-03_DN-005_ADDENDUM_00_the_licence_route_is_the_kits_text_record_revision.md` (sha256 `6f5d92add247`, event `801bd5e395a5434a824c41788a8263ea`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-04_DN-009_ADDENDUM_03_the_modelled_tier_moves_up_the_brief_becomes_live_and_weather_is_a_layer.md` (sha256 `bd1303522d7e`, event `b6c901996c52488589cc3654ca41a35e`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-04_DN-009_ADDENDUM_04_erratum_the_1991_evaluation_and_slabs_licence_and_the_order_to_submission.md` (sha256 `986b11786d55`, event `e372b9bb59fa402ea44c45a3fe12b60c`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-06_DN-009_ADDENDUM_05_the_standing_band_is_ten_million_tokens_for_the_submission_window_and_the_manifest_logs_every_rejection.md` (sha256 `0a378f32d078`, event `e7e197c82e644c5fb3efe4215b30dc0a`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-06_DN-020_ADDENDUM_00_a_python_slab_is_tried_before_the_fortran_container_and_a_ports_tolerance.md` (sha256 `b6293a4381f7`, event `de024e9767ad4db3aa8e47eaf6433041`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-06_DN-020_ADDENDUM_01_four_classes_not_one_a_footprint_per_class_a_level_of_concern_per_class_and_the_fixtures_carry_quantities.md` (sha256 `435339badf66`, event `5ec99e9520c242b99fd3367dbf947018`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-06_DN-020_ADDENDUM_02_any_material_not_a_seed_set_properties_resolved_at_runtime_every_guide_routed_and_the_fixtures_are_demonstrations.md` (sha256 `14825943eb60`, event `8c61017c4227467db1599440353be2f6`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-11_DN-027_ADDENDUM_00_a_proposed_answer_on_the_harm_bands_aegl_tiers_matched_to_exposure_duration_not_adopted.md` (sha256 `18eac380449f`, event `d1733fc61f8f4b8db8e23495da51299a`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-11-12_DN-026_ADDENDUM_00_the_display_science_hbd147_names_for_the_levels_colours_and_patterns.md` (sha256 `0ca9b42fe83d`, event `30ee506fe8114fd799f85b8e005ee535`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)

## ai-readiness-kg

### Pass (0)


### Fail (13)

- `docs/design/2026-09-15_DN-005_reorientation_the_framework_is_the_goal_ADDENDUM_01.md` (sha256 `8ba311886c98`, event `ab2b987308c8473f91e2402e6bfa10ed`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-09-15_DN-005_reorientation_the_framework_is_the_goal_ADDENDUM_02.md` (sha256 `44196f274e55`, event `ee0d8a1bb29547fa9b097a3610ac26b7`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-09-15_DN-005_reorientation_the_framework_is_the_goal_ADDENDUM_03.md` (sha256 `f6dad09890f9`, event `3c0c26def1ac4ae88731c2684b560507`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_01.md` (sha256 `163fbc31de4f`, event `aead22f91b7c4e2395583d027313c692`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_02.md` (sha256 `dc9709f2a239`, event `6c12c134d7214097ac7fc445fd1be5bc`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_03.md` (sha256 `5ba22d8b7b27`, event `5ebf1ad0478e4ed682fa652eca268960`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_04.md` (sha256 `4e4594ef05ca`, event `b27bc1ad75164fa48755fe3293989ad6`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_05.md` (sha256 `fb70b5c8c63c`, event `4a20d956c9cd443bb2d9be5cd3f6fd43`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_06.md` (sha256 `e913001d0427`, event `c9122fc66e4947f0b18fa59c6d500e0d`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_07.md` (sha256 `d0cb4a58e9ce`, event `2ca28fe0c3384b38bdd8c7295c0f553b`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_08.md` (sha256 `711ef29882f5`, event `b98dcf04bb9344379f3d8a2f696f0be7`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-10-04_DN-011_dcat_us_3_intake_ADDENDUM_01.md` (sha256 `7972488f742f`, event `3a6bafb196f546b1a8374ed53157f1a6`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)
- `docs/design/2026-10-07_DN-013_ADDENDUM_01_split_r1_and_r3_premise.md` (sha256 `75b34ecdbd4a`, event `e57372e105bf40cba13aeee102989be9`):
  - PROBLEM: missing: no `## Prior art` section (AD-036-R1)

## critical-thinking-ai

### Pass (6)

- `docs/design/DN-001_ADDENDUM_01_the_authors_vision_of_2026-11-25_and_what_it_changes.md` (sha256 `3359aad00841`, event `28fe026c5f924062868f2640348ea541`)
- `docs/design/DN-001_ADDENDUM_02_licence_working_title_the_so_what_and_where_the_opportunity_is.md` (sha256 `7c98c4feac4f`, event `ee45597b5a3b490b9d55024179ee2457`)
- `docs/design/DN-001_ADDENDUM_03_every_free_to_read_copy_is_held_whatever_licence_is_on_record.md` (sha256 `5979d9c8b438`, event `855b3cbed21c4e3fa16e3657e401106e`)
- `docs/design/DN-001_ADDENDUM_04_a_works_status_travels_with_its_citation.md` (sha256 `d063d70ef8a7`, event `852b8fef8731489e8987eba8852719f9`)
- `docs/design/DN-001_ADDENDUM_05_claim_links_are_measured_where_a_link_is_not_rare.md` (sha256 `0e852a493895`, event `83e0fec018d04e718d028ca94bc309c1`)
- `docs/design/DN-001_ADDENDUM_06_the_claim_link_verdicts_get_boundary_rules.md` (sha256 `0b2d3b936f32`, event `18a8ec9361754e8f989021a430bd9494`)

### Fail (0)


## factory

### Pass (4)

- `docs/design/2026-11-27_DN-005_ADDENDUM_02_a_blocked_request_code_cannot_settle_gets_an_answerer_task_and_no_request_rides_in_a_start_context.md` (sha256 `800410fc8ed3`, event `4fb85469292b48ba986c48370f6371f3`)
- `docs/design/2026-11-28_DN-004_ADDENDUM_02_a_new_weeks_grants_are_issued_by_code.md` (sha256 `8c2717e1aabd`, event `dd5d612aa6474ef49716e66b98ae8e8f`)
- `docs/design/2026-11-28_DN-004_ADDENDUM_03_every_grant_line_is_rechecked_on_read.md` (sha256 `779d904cb93f`, event `52f96c8978d343f4b7cb9d7e153d9609`)
- `docs/design/2026-11-29_DN-004_ADDENDUM_04_the_top_up_answer_path_stays_event_recorded_and_why.md` (sha256 `d697f1ab3953`, event `0c9e70b6939047829d6638b85cc3c64e`)

### Fail (1)

- `docs/design/2026-11-30_DN-010_what_fct10_settled_a_missing_piece_is_work_he_is_one_node_stops_by_stakes_and_the_disk.md` (sha256 `1d04c5e38781`, event `e49d341718cc4febb955a25a8ec4c348`):
  - PROBLEM: missing: no `### External` subsection (AD-036-R1)
  - PROBLEM: missing: no `### Internal` subsection (AD-036-R1)


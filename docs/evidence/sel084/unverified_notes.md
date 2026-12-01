# SEL-084 Part B step 1: every `governing_unverified` refusal, and every note that will refuse the next task

**Date:** 2026-12-01. **Read from:** each registered repository's event store (`seldon_events.jsonl` in the primary
checkout of the nine repositories factory's `portfolio.repositories` lists), its verdict ledger, `git log` of each
note, and seldon's `.seldon/dispatch_stuck.json` (a refusal of fewer than three passes is in no event store).
**Scripts:** `scripts/sel084/census.py` and `scripts/sel084/notes_of.py`, run as `python scripts/sel084/census.py <directory holding the checkouts>` (read only; the rules are seldon's own
`prior_art.governing_notes`, `verdicts` and `judge`, so nothing here judges differently from c14).
**Limit:** a refusal lasting fewer than three passes writes no `dispatch_stuck` event and a held task without a
terminal reason leaves nothing, so the count is a floor.

## 1. The refusals

Fourteen tasks in five repositories. Times are UTC; "refused for" runs from the first refused pass to the launch.

| # | repository | task | note c14 named | written by, Network | verdict before the refusal | refused for | what ended it | cause |
|---|---|---|---|---|---|---|---|---|
| 1 | seldon | STD-001 `ac82552e` | AD-036 ADDENDUM 01 (named as a file to correct, not as governing) | n/a | yes, failing receipts after PA-002 | held, never launched | re-filed as STD-001R without the path (2026-10-20) | D |
| 2 | seldon | DISP-003 `7f5de59e` | the addendum it repairs, named in a premise | n/a | n/a | held, never launched | re-filed as DISP-003R; R15 (ADDENDUM 07) then read the Governing block only | D |
| 3 | hazbrief-mcp | HB-130R `69440348` | DN-019 | Desktop, registered with HB-112 | PASS on these bytes (11-06), then a FAIL on the SAME bytes at 11-08 17:48 | 3 h 34 m (11-08 19:01 to 22:35) | a re-verify at 22:11 passed (newest verdict wins) | C |
| 4 | hazbrief-mcp | HB-134R2 `e04e3e92` | DN-019 | as above | as above | 4 h 25 m | as above | C |
| 5 | hazbrief-mcp | HB-225 `86830c40` | DN-030 ADDENDUM 03 | Desktop (`desktop: design:` commit, 11-23) | none ever | 1 h 26 m (11-24 07:54 to 09:20) | a verify at 09:19 PASSED the unchanged bytes | A |
| 6 | squiddy | SQ-146 `89aa7486` | DN-058 | Desktop, committed `draft:` 11-07 | FAIL recorded 11-07 14:02 on these bytes | 4 h 50 m (11-26 13:16 to 18:06) | a verify at 18:05 passed the same bytes | B |
| 7 | factory | FAC-81 `6429918d` | DN-008 | Desktop, committed `draft:` 11-28 | none for these bytes | 3 h 24 m (11-29 00:43 to 04:07) | DN-008 edited and verified PASS at 03:45 | B |
| 8 | critical-thinking-ai | REVIEW-001-F1R `52db96cd` | DN-001 ADDENDUM 07 | Desktop; committed by registration as `draft:` 11-29 | none for the addendum: registration verified its base, DN-001 (`governing_commit.governing_notes` reads an addendum path as its base; c14 reads it as itself). CTAI-040's unrecorded verify: FAIL, no External, no Internal | 6 h 17 m (11-30 01:13 to 07:30) | CTAI-040 wrote both subsections; PASS 07:21 | A |
| 9 | factory | FAC-122 `2ac39bc3` | DN-009 | Desktop, committed `draft:` 11-29 | none ever | held, never launched | re-filed as FAC-122R without the Governing line (the note still has none) | B |
| 10 | critical-thinking-ai | REVIEW-002-F1R `e656ec3e` | DN-001 ADDENDUM 07 | as #8 | as #8 | 6 h 22 m (11-30 05:57 to 12:19) | CTAI-040's PASS | A |
| 11 | seldon | SEL-081 `7ddfd29e` | AD-034 ADDENDUM 19 | SEL-078, a dispatched session, `Network: none` | none ever | 2 h 52 m (12-01 08:08 to 11:01) | SEL-082 marked its recalled items and refreshed stale receipts; PASS 10:50 | A |
| 12 | seldon | `b0ce4240` (filed by REVIEW-006) | AD-036 ADDENDUM 19 | SEL-074, a dispatched session, `Network: none` | none ever | open since 12-01 09:32 | this task, Part A; the note PASSED unchanged before any edit (`verify_before.txt`) | A |
| 13 | factory | FAC-155 `1e730ba2` | DN-009 | as #9 | none ever | open since 12-01 13:03 | not ended | B |
| 14 | seldon | SEL-085 `0106ea87` | AD-034 ADDENDUM 20 | SEL-081, a dispatched session, `Network: none` | none ever | open since 12-01 13:27 (2 passes, in `dispatch_stuck.json` only) | not ended; the note PASSES unchanged (`--no-record`, this session) | A |

Not a refusal: seldon `e9911bb1`, an `artifact_updated` whose text quotes R13's amendment.

## 2. The causes, counted

- **A. An addendum reached main with no verdict, and the first task naming it was refused (6: #5, #8, #10, #11, #12,
  #14).** The commit gate exempts addenda (`gate.exempt_globs`, AD-036-R7: an addendum completes its base note's
  section, so it is verified with the base). The base notes of #11, #12 and #14 (AD-034, AD-036) are BASELINE and
  are never verified, and c14 judges a note named by path by its own path. So nothing ever ran a recorded verify.
  Three of the four notes (AD-036 ADDENDUM 19, AD-034 ADDENDUM 20, DN-030 ADDENDUM 03) passed with their bytes
  unchanged as soon as anyone ran it; the fourth (DN-001 ADDENDUM 07) had no prior-art section and needed an agent.
- **B. A Desktop design note committed as a `draft:` was never verified afterwards (4: #6, #7, #9, #13).**
  AD-036 ADDENDUM 05 lets a draft commit and holds the task; nothing produces the verdict. #6's note held a FAIL
  recorded the day it was drafted; #7, #9 and #13 had none at all.
- **C. A recorded PASS was overturned by a later FAIL on the same bytes (2: #3, #4).** `verdicts` keeps the newest
  verdict per (note, sha256), so a re-verify whose receipts had decayed held tasks the note had already passed for.
- **D. A note named outside the Governing line was read as governing (2: #1, #2).** Fixed by AD-036-R15
  (ADDENDUM 07, DISP-003R), which reads the Governing block only; nothing since.

**Missing versus failing.** Nine of the fourteen (A's six and B's #7, #9, #13) were refused for a verdict that was
MISSING, not failing: no verify had ever been recorded for the bytes c14 judged. Three were held on a recorded FAIL
(#6, and C's two, where the FAIL overturned a PASS); D's two are fixed. Of the nine, three (#5, #12, #14) were notes
that pass unchanged: a recorded verify at any point would have ended the refusal before it began. Four (#7, #8, #10,
#11) were notes that failed when first verified (DN-008's first recorded verdict, 11-29 02:44, is a FAIL; DN-001
ADDENDUM 07 had no subsections; AD-034 ADDENDUM 19's receipts no longer resolved) and needed an agent's edit. Two
(#9, #13, DN-009) have never been verified, so which group they are in is not known.

## 3. What will refuse the next task that names it

A note below has no passing verdict for its current bytes and is outside its repository's baseline, so a task whose
Governing line names it (by path; an addendum named by its base's identifier resolves to the base) is refused by c14
until a verdict is produced. Read from each primary checkout at 2026-12-01 ~14:00Z. An addendum may be covered inside
its base note's verdict (the payload's `addenda` list) and still be listed: c14 does not read that list.

Total: 142 files on main (140 addenda or errata, 2 base notes) with no passing verdict for their current bytes, outside each repository's baseline.

| repository | unverified | of which addenda | of which ever had a verdict (other bytes) | baseline size |
|---|---|---|---|---|
| seldon | 59 | 59 | 3 | 56 |
| squiddy | 32 | 32 | 1 | 42 |
| hazbrief-mcp | 26 | 26 | 0 | 1 |
| ai-readiness-kg | 13 | 13 | 0 | 19 |
| icsp_notebook | 0 | 0 | 0 | 0 |
| arnold | 0 | 0 | 0 | 2 |
| aacps-ai-policy | 0 | 0 | 0 | 3 |
| critical-thinking-ai | 6 | 6 | 0 | 1 |
| factory | 6 | 4 | 1 | 0 |

### seldon

- `docs/design/AD-013_ADDENDUM_03_a_requirement_carries_its_disposition_and_a_desktop_thread_can_write_one.md` (addendum; no verdict for these bytes)
- `docs/design/AD-032_ADDENDUM_01_a_lesson_closes_by_a_validated_fix_of_its_cause_and_a_gate_only_where_required.md` (addendum; no verdict for these bytes)
- `docs/design/AD-033_ADDENDUM_01_register_numbers_at_merge.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_01_worktree_is_the_only_mode.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_02_breaker_does_not_veto_green.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_03_kept_work_is_regated_in_place.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_04_stop_gate_ends_on_no_progress.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_05_union_attribute_in_every_governed_repo.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_08_the_merge_requires_the_declared_pass_record.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_09_every_journal_is_committed_before_the_fast_forward_and_a_block_names_the_files_git_named.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_16_a_regate_red_on_a_red_main_is_redriven_once_main_is_green.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_17_a_check_that_cannot_fail_is_no_evidence_a_refused_scheduled_run_rings_and_r41_reads_the_dispatchers_own_blocks.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_18_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_completion_records_what_it_names.md` (addendum; no verdict for these bytes)
- `docs/design/AD-034_ADDENDUM_20_the_event_store_has_one_path_and_every_wait_for_its_lock_is_bounded.md` (addendum; no verdict for these bytes)
- `docs/design/AD-035_ADDENDUM_01_prior_art_verified.md` (addendum; no verdict for these bytes)
- `docs/design/AD-035_ADDENDUM_02_pinned_roles.md` (addendum; no verdict for these bytes)
- `docs/design/AD-035_ADDENDUM_03_a_run_holds_the_lock_and_a_project_declares_its_pilot.md` (addendum; recorded FAIL; had a verdict for other bytes)
- `docs/design/AD-035_erratum_01_prior_art_overstated.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_01_self_test.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_02_commit_hook.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_03_prior_art_by_reference.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_04_query_log_in_the_calling_repo.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_05_drafts_commit_the_gate_holds_the_task.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_06_receipts_resolve_the_named_release.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_07_self_citation_and_the_governing_header.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_08_ref_anchors_at_the_primary.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_09_an_answer_files_its_own_return.md` (addendum; recorded FAIL; had a verdict for other bytes)
- `docs/design/AD-036_ADDENDUM_10_a_filing_is_a_kind_and_a_consumer_reports.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_11_a_superseded_release_verifies_and_the_ledger_commits_with_its_note.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_12_the_library_arm_searches_a_list_of_graphs_and_a_citation_resolves_to_its_work.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_13_the_verdict_ledger_merges_by_union_and_a_held_release_is_read_through_squiddys_accessor.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_16_the_commit_hooks_path_survives_the_cli_worktree_step_the_search_reads_every_registered_repository_and_a_return_never_waits_on_a_filing.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_18_a_return_filed_before_its_answer_finishes_waits_on_it.md` (addendum; no verdict for these bytes)
- `docs/design/AD-036_ADDENDUM_19_one_return_answers_every_filing_its_task_answers.md` (addendum; no verdict for these bytes)
- `docs/design/AD-037_ADDENDUM_01_spend_floor_tool_boundary_liveness.md` (addendum; no verdict for these bytes)
- `docs/design/AD-037_ADDENDUM_02_a_check_runs_the_branch_code.md` (addendum; no verdict for these bytes)
- `docs/design/AD-037_ADDENDUM_04_a_terminal_task_stops_its_session.md` (addendum; no verdict for these bytes)
- `docs/design/AD-037_ADDENDUM_07_a_part_whose_checks_no_station_runs_is_refused_and_the_andon_keeps_a_branch_off_main.md` (addendum; no verdict for these bytes)
- `docs/design/AD-037_ADDENDUM_08_a_branch_andon_counts_in_the_stop_commands_shape_and_inside_its_launch.md` (addendum; no verdict for these bytes)
- `docs/design/AD-037_ADDENDUM_09_the_branch_andon_read_is_torn_down_and_status_shows_the_supervisors_inspection.md` (addendum; no verdict for these bytes)
- `docs/design/AD-037_erratum_01_the_environment_wait_threshold_rang_inside_a_producers_normal_window.md` (addendum; no verdict for these bytes)
- `docs/design/AD-037_erratum_02_the_disk_reservation_reads_every_look_and_live_launches_and_the_first_opt_in_cap_is_enforced.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_01_every_tool_runs_fresh.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_03_the_ooda_between_chained_tasks_and_adoption.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_04_registration_runs_the_dispatchers_static_checks.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_05_task_numbers_allocated_and_headers_read_from_the_header_block.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_06_the_hooks_installer_commits_what_it_writes.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_08_hand_dispatch_one_call_filing_and_a_push_on_every_pass.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_09_the_dispatcher_cannot_dirty_its_own_tree.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_10_an_addendum_cannot_carry_a_candidacy_header.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_11_a_kept_worktrees_events_reach_mains_log_or_are_discarded_on_record.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_15_a_blocked_task_rings_with_its_age_a_session_cannot_end_with_what_the_merge_refuses_and_a_stale_schema_says_so.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_18_a_launch_premise_waits_a_sessions_own_spec_is_refused_at_the_tool_and_paths_no_branch_may_change.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_19_a_renumbered_task_carries_its_own_references_and_a_desktop_write_left_uncommitted_is_reconciled.md` (addendum; no verdict for these bytes; had a verdict for other bytes)
- `docs/design/AD-038_ADDENDUM_20_a_launch_premise_wait_ends_at_its_timeout_lane_slots_act_a_desktop_deletion_needs_a_declaration_and_the_guard_reports_what_it_cannot_read.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_21_a_premise_check_that_times_out_waits_until_it_has_timed_out_three_passes_running.md` (addendum; no verdict for these bytes)
- `docs/design/AD-038_ADDENDUM_22_a_held_coordination_lane_task_is_the_coordinators_not_the_operators.md` (addendum; no verdict for these bytes)
- `docs/design/evolution_burst_2026-04/cc5_sleep_function_architecture_erratum_01_misattributed_authors.md` (addendum; no verdict for these bytes)
- `docs/design/seldon_architectural_decisions_erratum_01_saga_doi.md` (addendum; no verdict for these bytes)

### squiddy

- `docs/design/2026-10-10_DN-043_ADDENDUM_01_r181_renumbered_r188.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-11_DN-043_ADDENDUM_02_recovery_of_abandoned_admissions.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-22_DN-025_ADDENDUM_01_one_text_of_record.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-25_DN-050_ADDENDUM_01_r230_identifier.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-27_DN-042_ADDENDUM_01_graph_scoped_approval_and_the_quota_pause.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-15_DN-062_ADDENDUM_01_the_escaping_test_errors_by_name_and_the_keys_are_set_before_the_pass.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-26_DN-034_ADDENDUM_01_a_private_graph_takes_free_copies_and_a_new_graph_is_private.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-26_DN-041_ADDENDUM_01_a_decision_row_is_captured_once_and_a_direct_decision_is_ordered_after_it.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-26_DN-042_ADDENDUM_02_a_lanes_breaker_closes_again_by_a_timed_trial_call.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-26_DN-049_ADDENDUM_02_an_inbox_copy_of_an_entry_the_graph_holds_is_an_item_of_that_work.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-26_DN-056_ADDENDUM_01_an_archive_root_refusal_is_the_machines_fault_not_the_entrys_answer.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-26_DN-063_ADDENDUM_01_the_served_index_manifest_is_a_record_of_the_served_release.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-27_DN-025_ADDENDUM_03_a_coarse_entry_is_searchable_when_its_text_is_cut_and_its_dense_shard_follows_the_release.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-27_DN-026_ADDENDUM_01_f30_parses_a_markdown_text_in_a_batch_and_the_manifest_is_read_with_libyaml.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-27_DN-043_ADDENDUM_04_the_kits_own_governed_graph_is_cataloged_and_swept_under_its_pinned_checkout.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-27_DN-049_ADDENDUM_03_an_inbox_copy_whose_stub_was_filled_after_it_was_cataloged_is_folded_by_the_build.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-27_DN-050_ADDENDUM_04_a_cited_passage_is_located_in_its_cited_pages_with_no_whole_document_parse.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-27_DN-056_ADDENDUM_02_held_bytes_are_found_by_their_hash_and_bytes_a_killed_acquire_fetched_are_attached.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-27_DN-063_ADDENDUM_02_what_search_serves_before_its_release_is_sealed_says_so.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-28_DN-050_ADDENDUM_05_a_rows_file_is_one_document_ingested_only_when_declared_and_a_reparsed_passage_is_anchored_by_its_quote.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-28_DN-065_ADDENDUM_01_a_link_reads_both_graphs_visibility_a_decline_is_no_holder_one_catalog_per_run_and_a_clone.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-29_DN-025_ADDENDUM_05_r333_and_r334_decided_on_the_count_and_the_text_of_record_stays.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-29_DN-027_ADDENDUM_01_kit_changed_fires_only_when_the_graphs_re_render_would_differ.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-29_DN-035_ADDENDUM_01_a_node_may_have_its_own_disk_floor_and_a_measured_need_is_proposed.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-29_DN-050_ADDENDUM_06_three_code_built_layers_need_a_row_shape_proposed.md` (addendum; no verdict for these bytes; had a verdict for other bytes)
- `docs/design/2026-11-29_DN-050_ADDENDUM_07_r330_and_r331_decided_on_their_dry_runs_and_a_rows_key_is_unique.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-29_DN-059_ADDENDUM_02_the_diff_base_is_the_release_the_checkouts_own_ledger_sealed_last.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-29_DN-064_ADDENDUM_02_a_repositorys_own_file_is_held_by_its_commit_and_path_proposed.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-30_DN-050_ADDENDUM_09_r332_decided_on_ctai034s_agreement_and_three_filings_answered.md` (addendum; no verdict for these bytes)
- `docs/design/2026-12-01_DN-035_ADDENDUM_02_the_kits_default_floor_is_15_gb_on_the_operators_word.md` (addendum; no verdict for these bytes)

### hazbrief-mcp

- `docs/design/2026-10-24_DN-008_ADDENDUM_00_v2_measured_not_served.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-25_DN-009_ADDENDUM_00_e4_moved_up_deck_demoted_tevv_parked.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-25_DN-009_ADDENDUM_01_deck_parked_brief_verdict_data_layer_first.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-25_DN-010_ADDENDUM_00_caller_supplied_values.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-25_DN-011_ADDENDUM_00_d3_as_built.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-25_DN-012_ADDENDUM_00_what_the_held_sources_say.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-26_DN-013_ADDENDUM_00_what_the_held_sources_say.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-27_DN-012_ADDENDUM_01_data_first_the_brief_is_assembly.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-27_DN-016_ADDENDUM_00_what_the_held_sources_say_about_the_stability_class.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-28_DN-017_ADDENDUM_00_the_external_references_are_held_or_reference_only.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-28_DN-018_ADDENDUM_00_the_sources_held_the_engine_premise_corrected_and_the_quantity_is_given_not_defaulted.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-30_DN-012_ADDENDUM_02_prior_art_before_the_display_design_and_four_conduct_corrections.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-01_DN-009_ADDENDUM_02_e6_timing_amended_by_dn018_and_the_puff_disclosed.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-03_DN-005_ADDENDUM_00_the_licence_route_is_the_kits_text_record_revision.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-04_DN-009_ADDENDUM_03_the_modelled_tier_moves_up_the_brief_becomes_live_and_weather_is_a_layer.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-04_DN-009_ADDENDUM_04_erratum_the_1991_evaluation_and_slabs_licence_and_the_order_to_submission.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-04_DN-019_ADDENDUM_01_the_wind_record_has_three_sources_forecast_observed_or_stated_chosen_in_configuration_and_named_on_the_first_screen.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-06_DN-009_ADDENDUM_05_the_standing_band_is_ten_million_tokens_for_the_submission_window_and_the_manifest_logs_every_rejection.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-06_DN-020_ADDENDUM_00_a_python_slab_is_tried_before_the_fortran_container_and_a_ports_tolerance.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-06_DN-020_ADDENDUM_01_four_classes_not_one_a_footprint_per_class_a_level_of_concern_per_class_and_the_fixtures_carry_quantities.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-06_DN-020_ADDENDUM_02_any_material_not_a_seed_set_properties_resolved_at_runtime_every_guide_routed_and_the_fixtures_are_demonstrations.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-11_DN-027_ADDENDUM_00_a_proposed_answer_on_the_harm_bands_aegl_tiers_matched_to_exposure_duration_not_adopted.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-12_DN-024_ADDENDUM_00_a_passive_puff_follows_every_hours_wind_dn025.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-12_DN-026_ADDENDUM_00_the_display_science_hbd147_names_for_the_levels_colours_and_patterns.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-12_DN-028_ADDENDUM_01_the_night_gap_traced_the_stable_class_layer_and_what_a_night_brief_draws.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-12_DN-028_ADDENDUM_02_every_citation_checked_against_the_held_text_and_what_the_held_evaluations_say.md` (addendum; no verdict for these bytes)

### ai-readiness-kg

- `docs/design/2026-09-15_DN-005_reorientation_the_framework_is_the_goal_ADDENDUM_01.md` (addendum; no verdict for these bytes)
- `docs/design/2026-09-15_DN-005_reorientation_the_framework_is_the_goal_ADDENDUM_02.md` (addendum; no verdict for these bytes)
- `docs/design/2026-09-15_DN-005_reorientation_the_framework_is_the_goal_ADDENDUM_03.md` (addendum; no verdict for these bytes)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_01.md` (addendum; no verdict for these bytes)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_02.md` (addendum; no verdict for these bytes)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_03.md` (addendum; no verdict for these bytes)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_04.md` (addendum; no verdict for these bytes)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_05.md` (addendum; no verdict for these bytes)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_06.md` (addendum; no verdict for these bytes)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_07.md` (addendum; no verdict for these bytes)
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_08.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-04_DN-011_dcat_us_3_intake_ADDENDUM_01.md` (addendum; no verdict for these bytes)
- `docs/design/2026-10-07_DN-013_ADDENDUM_01_split_r1_and_r3_premise.md` (addendum; no verdict for these bytes)

### critical-thinking-ai

- `docs/design/DN-001_ADDENDUM_01_the_authors_vision_of_2026-11-25_and_what_it_changes.md` (addendum; no verdict for these bytes)
- `docs/design/DN-001_ADDENDUM_02_licence_working_title_the_so_what_and_where_the_opportunity_is.md` (addendum; no verdict for these bytes)
- `docs/design/DN-001_ADDENDUM_03_every_free_to_read_copy_is_held_whatever_licence_is_on_record.md` (addendum; no verdict for these bytes)
- `docs/design/DN-001_ADDENDUM_04_a_works_status_travels_with_its_citation.md` (addendum; no verdict for these bytes)
- `docs/design/DN-001_ADDENDUM_05_claim_links_are_measured_where_a_link_is_not_rare.md` (addendum; no verdict for these bytes)
- `docs/design/DN-001_ADDENDUM_06_the_claim_link_verdicts_get_boundary_rules.md` (addendum; no verdict for these bytes)

### factory

- `docs/design/2026-11-27_DN-005_ADDENDUM_02_a_blocked_request_code_cannot_settle_gets_an_answerer_task_and_no_request_rides_in_a_start_context.md` (addendum; no verdict for these bytes; had a verdict for other bytes)
- `docs/design/2026-11-28_DN-004_ADDENDUM_02_a_new_weeks_grants_are_issued_by_code.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-28_DN-004_ADDENDUM_03_every_grant_line_is_rechecked_on_read.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-29_DN-004_ADDENDUM_04_the_top_up_answer_path_stays_event_recorded_and_why.md` (addendum; no verdict for these bytes)
- `docs/design/2026-11-29_DN-009_what_fct9_settled_spend_root_cause_parallel_work_and_what_the_after_action_found.md` (BASE NOTE; no verdict for these bytes)
- `docs/design/2026-11-30_DN-010_what_fct10_settled_a_missing_piece_is_work_he_is_one_node_stops_by_stakes_and_the_disk.md` (BASE NOTE; no verdict for these bytes)

# SEL-179 sensors, 2026-11-30T16:00:00Z to 2026-12-07T16:00:00Z

Events read in the window: 5064. Launch intervals: 125.

## (a) Overlapping launch intervals of two tasks

- pairs: 0; both code-changing: 0; read-only tasks launched: 3

## (b) Red gates

- gates at merge_gate, regate: 44
- red, all: 8/44 = 18.2%
- red, leaving out reds confined to the load-sensitive list: 8/44 = 18.2%
- red, confined to the load-sensitive list: 0
  - 2026-11-30T17:25 merge_gate worktree-woolly-stargazing-matsumoto outcome=fail load1 None->None failed=['tests/test_dispatch_parallel.py'] other lane running: False; attributable to load: False
  - 2026-12-01T06:55 merge_gate worktree-velvety-wondering-sunrise outcome=fail load1 None->None failed=['tests/test_friction002_auto_mode.py'] other lane running: False; attributable to load: False
  - 2026-12-02T08:58 merge_gate worktree-magical-sauteeing-brooks outcome=fail load1 5.79->5.79 failed=[] other lane running: False; attributable to load: False
  - 2026-12-02T11:39 merge_gate worktree-jiggly-pondering-nautilus outcome=fail load1 14.82->14.82 failed=[] other lane running: False; attributable to load: False
  - 2026-12-02T13:51 merge_gate worktree-tingly-coalescing-snail outcome=fail load1 13.7->13.7 failed=[] other lane running: False; attributable to load: False
  - 2026-12-04T19:43 merge_gate worktree-abundant-churning-wozniak outcome=fail load1 8.63->14.17 failed=['tests/test_cadence_pass.py', 'tests/test_desk004r_tool_commits_what_it_writes.py', 'tests/test_disp001_launch.py', 'tests/test_disp002_allow.py', 'tests/test_disp002_breaker.py', 'tests/test_disp003_regate.py', 'tests/test_disp004r_cross_repo_push.py', 'tests/test_dispatch_disk.py', 'tests/test_dispatch_launch.py', 'tests/test_dispatch_model_receipt.py', 'tests/test_dispatch_notify.py', 'tests/test_dispatch_own_record.py', 'tests/test_dispatch_parallel.py', 'tests/test_dispatch_parallel_held.py', 'tests/test_dispatch_premises.py', 'tests/test_dispatch_serial_transcript.py', 'tests/test_dispatch_stuck_and_journal.py', 'tests/test_friction001_reconcile.py', 'tests/test_friction001_redrive.py', 'tests/test_friction002_auto_mode.py', 'tests/test_friction002_stop_hook_gate.py', 'tests/test_friction002_worktree_only.py', 'tests/test_sel013r_answers_files_its_return.py', 'tests/test_sel017_links_hook_parts.py', 'tests/test_sel024_gate_record.py', 'tests/test_sel025_dispatcher_cannot_dirty_its_own_tree.py', 'tests/test_sel038_journals_and_held_releases.py', 'tests/test_sel040_addendum_files_and_launch_premises.py', 'tests/test_sel040_interrupted_session_resumed.py', 'tests/test_sel041_gate_call_sites.py', 'tests/test_sel042_stopped_session_never_merges.py', 'tests/test_sel043_environment_window.py', 'tests/test_sel054_launch_path.py', 'tests/test_sel055_scheduled_gate.py', 'tests/test_sel065_seven_filings.py', 'tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py', 'tests/test_sel069_r50_desktop_write_reconciled.py', 'tests/test_sel070_part_a.py', 'tests/test_sel072_part_b.py', 'tests/test_sel078_store_lock.py', 'tests/test_sel094_lock_times.py', 'tests/test_sel096_store_placement.py', 'tests/test_sel097_writes_edge_dispatch.py', 'tests/test_sel098_kept_hold.py', 'tests/test_sel098_optimistic_launch.py', 'tests/test_sel103_cut_over.py', 'tests/test_sel111_completion_reads_the_merged_launch.py', 'tests/test_sel111_return_closes_at_merge.py', 'tests/test_sel113_held_to_one_lane.py', 'tests/test_sel114_supervisor_lost.py', 'tests/test_sel127_release_pass.py', 'tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py'] other lane running: False; attributable to load: False
  - 2026-12-05T22:28 merge_gate worktree-validated-enchanting-giraffe outcome=fail load1 6.9->12.37 failed=['tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py'] other lane running: False; attributable to load: False
  - 2026-12-06T01:47 merge_gate worktree-swirling-wishing-wombat outcome=fail load1 12.5->9.77 failed=['tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py'] other lane running: False; attributable to load: False

## (c) Merges refused for the other lane's change

- merge_blocked finishes: 8; with another task merged during its interval: 0
  - 2026-12-01T06:55 2026-11-30_SEL-076_merge_evidence_is_an_allow_list_of_declared_command reason=regate_red other lane merged under it: False
  - 2026-12-02T08:58 2026-12-01_SEL-094_the_design_notes_and_addenda_whose_prior_art_verdic reason=regate_red other lane merged under it: False
  - 2026-12-02T11:39 2026-12-01_SEL-094_the_design_notes_and_addenda_whose_prior_art_verdic reason=regate_red other lane merged under it: False
  - 2026-12-02T13:51 2026-12-02_SEL-099_ad_031_addendum_01_gets_a_passing_prior_art_verdict reason=regate_red other lane merged under it: False
  - 2026-12-02T18:03 2026-12-02_SEL-099_ad_031_addendum_01_gets_a_passing_prior_art_verdict reason=rebase_conflict other lane merged under it: False
  - 2026-12-04T19:43 2026-12-04_SEL-136_the_network_header_holds_the_mcp_resource_tools.md reason=regate_red other lane merged under it: False
  - 2026-12-05T22:28 2026-12-04_SEL-145_dispatch_regate_reports_a_merge_that_changed_seldon reason=regate_red other lane merged under it: False
  - 2026-12-06T01:47 2026-12-05_SEL-148_a_filing_that_quotes_a_plan_item_is_not_that_items_ reason=regate_red other lane merged under it: False

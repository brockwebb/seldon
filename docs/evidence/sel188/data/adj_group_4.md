## tests/test_disp002_allow.py

### test_untracked_files_keep_a_redriven_tree_and_go_with_a_superseded_one
- reading A: class cell `R2`; rule: seldon/commands/dispatch_worktree.py:3619-3620 in `sweep_stale_kept` (`untracked and not ended`), `TERMINAL_KEPT_STATES` :3558; stage: sweep and reconcile; evidence: two passes for setup, then `sweep_stale_kept` direct; `discarded_untracked` read from the return
- reading B ids test_untracked_files_keep_a_redriven_tree_and_go_with_a_superseded_one: class R2; also W-adapter; rule: sweep_stale_kept seldon/commands/dispatch_worktree.py:3610,3618-3621; stage: sweep and reconcile; evidence: redriven (accepted) tree with untracked tests/test_left.py stays; superseded one removed

### test_an_empty_kept_tree_of_a_redriven_task_is_removed_with_its_branch
- reading A: class cell `R2`; rule: seldon/commands/dispatch_worktree.py:3601-3622 in `sweep_stale_kept` (state in `STALE_KEPT_STATES`, commits beyond main, `_why_it_stays` :3480, untracked); the git facts come from `_tree_reading` :3454; stage: sweep and reconcile; evidence: two whole passes build two kept trees (`_kept`), a real `redrive`, then `W.sweep_stale_kept` called directly; asserts the tree and branch are gone in git (adapter half)
- reading B: class R2; also W-adapter; rule: sweep_stale_kept seldon/commands/dispatch_worktree.py:3561; stage: sweep and reconcile; evidence: W.sweep_stale_kept called directly after redrive; tree and branch gone, blocked one kept (rule 4, git worktree remove inline)

## tests/test_dispatch_model_receipt.py

### test_a_substituted_model_blocks_the_task_as_model_substituted
- reading A: class cell `R1 + R2`; rule: `seldon/models.py:660 receipt(requested, envelope)`, `served_model` :634, `last_result_envelope` :681 (pure); the block is the cascade `commands/dispatch_worktree.py:1310-1316 in finish_session`; stage: finish classification; evidence: stub serves another id; finish `ok False`, `failure == model_substituted`; task blocked
- reading B ids test_a_substituted_model_blocks_the_task_as_model_substituted: class R1; also W; rule: receipt seldon/models.py:660; stage: finish classification; evidence: served claude-opus-4-8 vs requested: failure model_substituted and task blocked after a whole pass

### test_a_task_whose_header_names_a_role_is_launched_as_that_role
- reading A: class cell `R1 (reads the task file and the model lock) + W`; rule: `seldon/models.py:754 check_task_models`, `launch_spec_for` :598, through `commands/dispatch.py:3001 _session_spec`; stage: launch; evidence: `**Model:** judge` header; receipt `requested` is the fixture's fable id, `role == judge`
- reading B ids test_a_task_whose_header_names_a_role_is_launched_as_that_role: class W; also -; rule: resolve_role seldon/models.py:452; stage: launch; evidence: Model: judge header then dispatch_finished model_receipt requested is the fable id after a real pass

## tests/test_friction001_redrive.py

### test_any_other_stop_waits_for_a_session
- reading A: class cell `R2`; rule: same lines :163-168 (reason not in the list); stage: sweep and reconcile (redrive); evidence: planted `check_failed`, one `once`; no "redrive:", still `blocked`
- reading B ids test_any_other_stop_waits_for_a_session: class R2; also W; rule: auto_redrive seldon/core/redrive.py:167; stage: other: redrive; evidence: stop reason check_failed not in AUTO_REDRIVE_REASONS (inline in Neo4j-reading auto_redrive); pass leaves task blocked

### test_redrive_refuses_a_task_that_is_not_blocked
- reading A: class cell `R2`; rule: core/redrive.py:113-120 in `redrive` (state read from Neo4j, then the `not blocked` refusal); stage: sweep and reconcile (redrive); evidence: CLI exit nonzero, "not blocked", no `dispatch_redrive` event
- reading B ids test_redrive_refuses_a_task_that_is_not_blocked: class R2; also W; rule: redrive seldon/core/redrive.py:120; stage: other: redrive; evidence: state != blocked raises RedriveRefused inside effectful redrive; CLI exit nonzero and no event written

### test_the_record_names_the_stop
- reading A: class cell `R1 + R2`; rule: R1: `redrive.answered_stop` core/redrive.py:52 (events in, stop out). R2: the payload built inline :122-126 (`cleared_claim` from the graph row, `by`); stage: sweep and reconcile (redrive); evidence: planted `session_stop`; payload `answers`, `stop_reason`, `by`, `cleared_claim`
- reading B: class R1; also W; rule: answered_stop seldon/core/redrive.py:52; stage: other: redrive; evidence: payload answers/stop_reason read from session_stop record; redrive command run on Neo4j

### test_the_dispatcher_redrives_its_own_wrong_tree_stop_once
- reading A: class cell `R2`; rule: core/redrive.py:163-172 in `auto_redrive` (reason in `AUTO_REDRIVE_REASONS` :34 and not `already_redriven` :81; the blocked list is a Neo4j read); the relaunch is W; stage: sweep and reconcile (redrive); evidence: planted stop `check_unrunnable_wrong_tree`, one `once`; "redrive:", "launching", one automatic record
- reading B: class R1; also W; rule: already_redriven seldon/core/redrive.py:81; stage: other: redrive; evidence: one dispatch_redrive per stop, automatic True after a whole once pass; AUTO_REDRIVE_REASONS test at auto_redrive redrive.py:145

## tests/test_friction001_stations_tree.py

### test_a_genuinely_failing_test_is_a_defect_the_gate_holds_the_session_on
- reading A: class cell `R1 (reads the task file; `run` injectable) + W`; rule: verdict `core/stations.py:2047-2060 in stop_gate` (:1887; here with the real runner on a failing pytest); milestone `defect` is `inspect_in_flight`; stage: stations/stop gate; evidence: failing test file on the branch; `_gate(...)["block"] is True`; milestone `defect True`, no stops
- reading B ids test_a_genuinely_failing_test_is_a_defect_the_gate_holds_the_session_on: class R2; also W; rule: stop_gate seldon/core/stations.py:1887; stage: gate plan and record; evidence: part-complete in a worktree then real pytest fails: stop_gate block True, milestone defect

### test_a_missing_file_no_branch_holds_is_named_as_missing
- reading A: class cell `R1 (touches the filesystem: `Path.exists`)`; rule: `core/stations.py:1481 missing_file_reading`; stage: stations/stop gate; evidence: direct call with cwd `/` and no branch; dict equality
- reading B ids test_a_missing_file_no_branch_holds_is_named_as_missing: class R2; also -; rule: missing_file_reading seldon/core/stations.py:1481-1493; stage: gate plan and record; evidence: missing_file_reading(cmd, Path("/"), None) returns missing and REASON_MISSING_FILE (Path.exists)

### test_the_desk002_case_passes
- reading A: class cell `W`; rule: `part_complete_command` `commands/dispatch_stations.py:294` with `_session_tree` :274 (record goes to the primary store with cwd and branch), `stop_gate` `core/stations.py:1887`, `inspect_in_flight` `commands/dispatch_stations.py:68`; stage: stations/stop gate; evidence: CLI run from the worktree; one `part_complete` in the primary store, none in the worktree's; gate does not block; milestone check `pass`
- reading B: class R2; also W; rule: stop_gate (runs the Part's check in cwd) seldon/core/stations.py:1887; stage: gate plan and record; evidence: run_cli part-complete from the worktree then _gate(...)["block"] is False and the record landed in the primary store

### test_a_check_run_in_the_wrong_tree_is_a_huddle_not_a_stop
- reading A: class cell `R2 + W`; rule: `core/stations.py:1488-1494 in missing_file_reading` (file existence and `git cat-file -e` decide `wrong_tree`), via `run_station_check` :1497; the huddle is `inspect_in_flight`; stage: stations/stop gate; evidence: `part_complete` with no `cwd`; gate does not block; check `unrunnable`, reason wrong tree; one huddle, no stop
- reading B: class R2; also -; rule: missing_file_reading (git cat-file inline) seldon/core/stations.py:1481; stage: gate plan and record; evidence: check["reason"] == S.REASON_WRONG_TREE and huddles missing tests/test_new.py

## tests/test_premise_wait_releases_parallel_slot.py

### test_a_pass_that_evaluates_nothing_records_why
- reading A: class cell `R2`; rule: CD:1020-1079 in `dispatch_once` (early refusals, each calling `_record_outcome`); stage: other (last-pass record); evidence: stop file, held lease, disabled: three passes, record's `outcome` each time; `at` kept
- reading B ids test_a_pass_that_evaluates_nothing_records_why: class R2; also W; rule: _record_outcome seldon/commands/dispatch.py:2559-2594; stage: other: last-pass record; evidence: four whole passes (stop file, lease held, disabled) each leave outcome stopped/lease_held/disabled with the prior evaluation fields kept

### test_the_serial_pass_records_its_outcome_too
- reading A: class cell `R2`; rule: CD:2182 and CD:2199-2209 in the serial pass (outcome choice inline, `_premise_outcome` CD:2596); stage: other (last-pass record); evidence: serial project; `nothing_eligible` then `premise_waiting` in the record
- reading B ids test_the_serial_pass_records_its_outcome_too: class R2; also W; rule: _record_outcome seldon/commands/dispatch.py:2559-2594; stage: other: last-pass record; evidence: two whole serial passes; last pass outcome nothing_eligible then premise_waiting with premise_waits keys

### test_every_eligible_premise_waits_nothing_launches_and_the_record_says_premise_waiting
- reading A: class cell `R2`; rule: DW:367-377 in the parallel pass (the `not chosen and ...` branch) with `_premise_outcome` CD:2596 (pure) and `_record_outcome` CD:2559 (writes the last-pass file); stage: launch planning; evidence: three waiting tasks; asserts no launch and the last-pass record's fields
- reading B: class R2; also W; rule: review_launches seldon/commands/dispatch.py:325-352; stage: launch planning; evidence: all three premises wait; last["outcome"] == "premise_waiting", RECORD_FIELDS kept

## tests/test_sel013r_answers_files_its_return.py

### test_a_task_with_no_answers_header_completes_as_before
- reading A: class cell `R1 (reads the task file) + W`; rule: `core/returns.py:388 completion_refusal` (returns None at :397 before any graph or git read); `cc complete` exit 0 is the command; stage: filing/registration (return); evidence: `completion_refusal(...) is None`, then `complete` exits 0
- reading B ids test_a_task_with_no_answers_header_completes_as_before: class R2; also W; rule: completion_refusal seldon/core/returns.py:388-407; stage: other: returns; evidence: completion_refusal None for no Answers header and cc complete exit 0

### test_fixture_an_answering_task_is_refused_then_returned_then_completed
- reading A: class cell `W`; rule: whole `cc complete` / `cc return` / `cc complete` across two repositories: `completion_refusal` `core/returns.py:388`, `write_return` :741, `render` :672; stage: filing/registration (return); evidence: exit codes, return file text, git log and status in consumer, PRECEDES edge and states in both graphs
- reading B ids test_fixture_an_answering_task_is_refused_then_returned_then_completed: class R2; also W; rule: completion_refusal seldon/core/returns.py:388-407; stage: other: returns; evidence: cc complete refused return_unfiled, cc return files in consumer repo and graph, complete then succeeds

### test_the_mcp_complete_refuses_and_then_completes_by_the_same_gate
- reading A: class cell `W`; rule: `mcp_server.seldon_cc_complete` reaching the same `completion_refusal` `core/returns.py:388`; stage: filing/registration (return); evidence: MCP tool returns "Error: ... return_unfiled", then "state: completed" after `cc return`
- reading B: class R2; also W; rule: completion_refusal seldon/core/returns.py:388; stage: other: returns; evidence: seldon_cc_complete refuses with RETURN_UNFILED then completes after cc return

### test_re_running_cc_return_reports_the_return_and_writes_no_second
- reading A: class cell `R2`; rule: `core/returns.py:783-792 in write_return` (an existing return is reported), over `find_return` :338 (files, graph, git); stage: filing/registration (return); evidence: second `return` prints "return already filed"; one HB-38 file
- reading B: class R2; also W; rule: write_return seldon/core/returns.py:741; stage: other: returns; evidence: second cc return says return already filed, one HB-38 file

### test_cc_return_refuses_without_a_usable_section_and_leaves_the_consumer_untouched
- reading A: class cell `R1 + W`; rule: `core/returns.py:468 section_refusal` (cases 2 and 3); case 1 (no RESULT) is `write_return` :796-798 (file existence, R2); "untouched" is the command's order; stage: filing/registration (return); evidence: exit 1; consumer HEAD and porcelain unchanged
- reading B: class R2; also -; rule: write_return seldon/core/returns.py:741; stage: other: returns; evidence: exit 1 and consumer HEAD and tree unchanged params: all 3 params R2

### test_a_return_on_disk_but_unregistered_and_uncommitted_still_refuses_completion
- reading A: class cell `R2 + W-adapter`; rule: `core/returns.py:372-385 in find_return` (problems built inline from graph rows and git log/status), `completion_refusal` :388; stage: filing/registration (return); evidence: hand-written return file; direct `completion_refusal` call; "not registered" and "not committed"
- reading B: class R2; also -; rule: completion_refusal seldon/core/returns.py:388; stage: other: returns; evidence: refusal says not registered and not committed

## tests/test_sel017_links_hook_parts.py

### test_a_symlink_at_a_trailing_slash_ignored_path_is_clean
- reading A: class cell `W-adapter`; rule: `core/worktree.py:267 dirty_paths`, `:237 session_links` -> `:245 _untracked_split`, `:218 _clean_link` (git status and ignore rules on a real worktree); stage: merge decision (clean tree reading); evidence: real symlinks in a real linked worktree; git itself reports them, `dirty_paths == []`
- reading B: class R2; also -; rule: _clean_link seldon/core/worktree.py:219-235, 267-275; stage: merge decision; evidence: dirty_paths(wt) == [] and session_links lists HAZBRIEF_LINKS on real git

### test_the_target_rule_holds_for_a_link_at_an_unignored_path
- reading A: class cell `W-adapter`; rule: `_clean_link` :218; stage: merge decision (clean tree reading); evidence: link at an unignored path into an ignored directory
- reading B: class R2; also -; rule: _clean_link seldon/core/worktree.py:228-235; stage: merge decision; evidence: link at unignored path pointing into primary ignored dir is clean

### test_a_symlink_to_a_tracked_path_still_blocks
- reading A: class cell `W-adapter`; rule: `_clean_link` :218, `dirty_paths` :267; stage: merge decision (clean tree reading); evidence: `dirty_paths == ["notes_link"]`
- reading B: class R2; also -; rule: dirty_paths seldon/core/worktree.py:267-275; stage: merge decision; evidence: WT.dirty_paths(wt) == ["notes_link"]

### test_a_symlink_replacing_a_tracked_file_still_blocks
- reading A: class cell `W-adapter`; rule: `_untracked_split` :248 (only `??` entries are candidates; a type change is not untracked, a git fact); stage: merge decision (clean tree reading); evidence: `dirty_paths == ["notes.md"]`
- reading B: class R2; also -; rule: dirty_paths seldon/core/worktree.py:267-275; stage: merge decision; evidence: type change is not untracked so never a session link; dirty_paths == ["notes.md"]

### test_configured_links_are_excluded_and_not_listed_as_the_sessions
- reading A: class cell `R2`; rule: `core/worktree.py:248, 256-257 in _untracked_split` (`exclude`), with `:139 link` making the configured link; stage: merge decision (clean tree reading); evidence: `WT.link` then `dirty_paths(exclude=[".env"])`
- reading B: class R2; also W-adapter; rule: session_links seldon/core/worktree.py:237-264, link 139; stage: merge decision; evidence: WT.link(p, wt, [".env"]) then dirty_paths/session_links exclude=[".env"]

### test_a_worktree_with_a_session_link_to_an_ignored_directory_merges
- reading A: class cell `W`; rule: `commands/dispatch_worktree.py:2062 _merge` (merge record `linked_by_session` :2346) through `test_dispatch_parallel`'s project and a whole pass; stage: merge decision; evidence: stub makes the symlink; outcome `merged`, `linked_by_session == ["graphs/g/work"]`, task completed
- reading B: class R2; also W; rule: dirty_paths seldon/core/worktree.py:267-275; stage: merge decision; evidence: fin outcome merged and fin["merge"]["linked_by_session"] == ["graphs/g/work"] through a whole pass

### test_a_fresh_worktree_reports_the_hook_installed_once_pointed
- reading A: class cell `W-adapter`; rule: `core/hooks.py:447 point_worktree`, `:382 status` (git per-worktree config); `commands/verify.py:548 check_commit_hook`; stage: hooks (commit hook install); evidence: real `git worktree add`; status before and after, primary's value untouched, second call unchanged
- reading B: class R2; also W-adapter; rule: point_worktree seldon/core/hooks.py:447-490; stage: other: hooks; evidence: H.point_worktree(wt) changed True then False; status installed scope worktree (git config)

### test_a_worktree_without_the_tracked_hook_is_left_alone
- reading A: class cell `W-adapter`; rule: `core/hooks.py:463-466 in point_worktree` (no hook file -> unchanged); stage: hooks (commit hook install); evidence: returns unchanged; `extensions.worktreeConfig` not set in git
- reading B: class R2; also -; rule: point_worktree seldon/core/hooks.py:466-468; stage: other: hooks; evidence: no .githooks/pre-commit: ok True changed False, extensions.worktreeConfig unset

### test_name_worktree_points_the_worktree_and_records_it
- reading A: class cell `W-adapter`; rule: `commands/dispatch_worktree.py:217 name_worktree` (:259-263 calls `H.point_worktree` and records `hooks_path`) on a real worktree; stage: launch (worktree naming); evidence: `DW.name_worktree(..., emit=False)`; record has `hooks_path.ok`, `H.status(wt)["installed"]`
- reading B: class W; also -; rule: name_worktree seldon/commands/dispatch_worktree.py:217; stage: launch; evidence: DW.name_worktree(...) record hooks_path ok True and H.status(wt) installed on a real worktree

## tests/test_sel038_journals_and_held_releases.py

### test_a_superseded_register_release_held_compressed_reads_its_rows
- reading A: class cell `W-adapter`; rule: `Library.release_rows` core/prior_art.py:1116 through the accessor; stage: other (prior-art library); evidence: held file, `release_row_ids` patched
- reading B ids test_a_superseded_register_release_held_compressed_reads_its_rows[squiddy]: class R2; also W-adapter; rule: Library.release_rows seldon/core/prior_art.py:1116-1132; stage: other: prior-art library; evidence: sha16 prefix check and held .gz read through the squiddy.exports accessor (_export_exists :992, _digest :1012); contract stand-in for the other parameter id

### test_a_rebase_where_both_sides_appended_a_verdict_keeps_every_line_once
- reading A: class cell `W-adapter`; rule: git's `merge=union` driver as `hooks install` declares it; `WT.rebase` core/worktree.py:318, `check_union_text` :381; stage: hooks; evidence: real worktree, two commits, real rebase
- reading B: class R2; also W-adapter; rule: union_missing,declare_union seldon/core/hooks.py:577-600; stage: other: hooks; evidence: hooks install declares VERDICTS merge=union then WT.rebase of two appends keeps every line once (git union merge)

### test_a_receipt_naming_a_held_release_verifies
- reading A: class cell `W-adapter`; rule: `Library.search_release` core/prior_art.py:1032 through `_export_exists` :992 and `_digest` :1012 (the `squiddy.exports` accessor); stage: other (prior-art library); evidence: real `.gz` on disk, accessor is a contract stand-in or squiddy's own
- reading B: class R2; also -; rule: search_release,_export_exists,_digest seldon/core/prior_art.py:992-1056; stage: other: prior art; evidence: lib.search_release finds the held .gz through the accessor and returns the plain export_path params: contract=R2; squiddy=R2

### test_a_held_release_that_does_not_decompress_to_its_record_is_unavailable_not_an_exit
- reading A: class cell `W-adapter`; rule: `Library._digest` core/prior_art.py:1012 (SystemExit from the accessor turned into `PriorArtError`); stage: other (prior-art library); evidence: gz overwritten with other bytes
- reading B: class R2; also -; rule: _digest seldon/core/prior_art.py:1012-1030; stage: other: prior art; evidence: SystemExit from the held accessor becomes PriorArtError release_unavailable params: contract=R2; squiddy=R2

### test_an_absent_release_is_still_unavailable_naming_both_names
- reading A: class cell `W-adapter`; rule: `Library.search_release` core/prior_art.py:1032 (the not-on-disk refusal); stage: other (prior-art library); evidence: a release name with no file
- reading B: class R2; also -; rule: search_release seldon/core/prior_art.py:1046-1049; stage: other: prior art; evidence: not on disk message names the plain and the .gz name params: contract=R2; squiddy=R2

## tests/test_sel043_environment_window.py

### test_mark_phase_rewrites_only_a_lease_this_process_holds
- reading A: class cell `W-adapter`; rule: `mark_phase` D:2613 on a real `D.Lease` (flock, file rewrite); the `ValueError` half is R1 (D:2625-2626); stage: other (lease phases); evidence: takes the lease, marks phases, releases, marks again
- reading B: class R2; also -; rule: mark_phase seldon/core/dispatch.py:2613-2645; stage: other: lease phase; evidence: released lease not rewritten; bad phase ValueError

### test_a_consumer_launches_while_its_producer_gates_and_waits_only_across_the_producers_merge
- reading A: class cell `W`; rule: four passes and two `status` calls against a held sibling lease; refusal record written at CD:3622-3630; stage: stations/stop gate; evidence: real `Lease` on the sibling, `dispatch once` x4; one launch, two refusals
- reading B: class R1; also W; rule: _holds seldon/core/stations.py:2331-2347; stage: eligibility; evidence: merge phase refused once per window, gate phase launches, two real passes

## tests/test_sel046_merged_kept_branch_dedupes.py

### test_a_branch_that_merged_another_tasks_kept_branch_drops_the_reconciled_copies
- reading A: class cell `R2`; rule: core/kept_events.py:286-295 in `reconciled_ids` (def :272; reads the store file) and :309-319 in `drop_reconciled` (def :299; then commits with git); `check_union_text` core/worktree.py:381 is pure; stage: merge decision; evidence: all-task lookup holds X's ids; dropped set equals them; union check ok; ff merge
- reading B ids test_a_branch_that_merged_another_tasks_kept_branch_drops_the_reconciled_copies: class R1; also R2,W-adapter; rule: check_union_text seldon/core/worktree.py:381-420; stage: merge decision; evidence: union check before not ok then ok after drop_reconciled (kept_events.py:299-331, reconciled_ids :272) then real git ff-only merge

### test_a_pair_under_one_id_that_differs_is_not_dropped_and_is_still_named
- reading A: class cell `R2`; rule: core/kept_events.py:314-318 in `drop_reconciled` (byte-identical only); stage: merge decision; evidence: one copy altered; not dropped; `check_union_text` names it
- reading B ids test_a_pair_under_one_id_that_differs_is_not_dropped_and_is_still_named: class R1; also R2; rule: check_union_text seldon/core/worktree.py:381-420; stage: merge decision; evidence: differing copy kept so duplicates == [changed] (pure union check); drop_reconciled keeps non-identical copy kept_events.py:309-319

## tests/test_sel065_seven_filings.py

### test_the_stop_gate_does_not_pass_a_part_whose_checks_ran_nowhere
- reading A: class cell `R1 (reads the task file)`; rule: `stations.stop_gate` :1887 (launch and events are arguments; `run`, `emit`, `read_dirt` injectable; it reads the task file itself); stage: stations/stop gate; evidence: store and task file in tmp_path, direct `Q.stop_gate` call; no check runs
- reading B: class R2; also -; rule: stop_gate seldon/core/stations.py:1887; stage: finish classification; evidence: Q.stop_gate(...) record verdict != "pass", failed names part_section (runs checks, reads task file)

### test_the_stop_gate_runs_a_bare_headings_checks
- reading A: class cell `R1 (reads the task file; the default `run_check` runs four `test -f` children)`; rule: `stations.stop_gate` :1887, `part_criteria` :411; stage: stations/stop gate; evidence: direct `Q.stop_gate`, verdict pass with 4 checks
- reading B: class R2; also -; rule: stop_gate seldon/core/stations.py:1887; stage: finish classification; evidence: stop_gate record verdict == "pass" with 4 checks run against files in tmp_path

### test_a_waiting_task_is_refused_once_with_no_issue_then_launches_when_its_premise_holds
- reading A: class cell `R1 + R2 + W`; rule: R1: `stations.review_premises` :2453-2459. R2: `_premise_wait` commands/dispatch.py:3692-3711 (one refusal per episode, reads the store). W: the third pass launches; the status line; stage: eligibility; evidence: three `once` passes and a `status`; one `premise_waiting` event, zero Issues, then a launch
- reading B: class R2; also W; rule: _premise_wait seldon/commands/dispatch.py:3692; stage: eligibility; evidence: three passes: one premise_waiting record, no Issue, then launched when .seldon/day_has_come exists

### test_a_session_that_pulled_the_andon_is_not_merged_or_completed
- reading A: class cell `R2`; rule: the finish cascade commands/dispatch_worktree.py:1273-1282 (andon branch -> `SESSION_STOPPED`), fed by `launch_andon_stops` :1369 (reads the store); stage: finish classification; evidence: stub appends an andon line to the primary's store; finish outcome `session_stopped`, graph `blocked`
- reading B: class R2; also W; rule: launch_andon_stops seldon/commands/dispatch_worktree.py:1369; stage: finish classification; evidence: stub appends andon to store; fin["outcome"] == SESSION_STOPPED, task blocked session_stopped

### test_the_andon_pulled_from_a_worktree_is_written_to_the_primarys_store
- reading A: class cell `W-adapter`; rule: `stop_command` commands/dispatch_stations.py:403 (`_session_tree(cwd)["primary"]` on a real linked git worktree); stage: stations/stop gate; evidence: `git worktree add`, chdir into it, CLI `stop`; the event is in the primary's store
- reading B: class W; also -; rule: - seldon/commands/dispatch.py:3445; stage: finish classification; evidence: CliRunner invoke dispatch stop from a real git worktree; stop event in primary store

### test_file_return_applies_the_producer_wait
- reading A: class cell `R2`; rule: `returns.write_return` core/returns.py:741 (the call of `_with_producer_wait` and `producer_state` :547 is inline; the test only greps the function's source); stage: filing/registration; evidence: `inspect.getsource(R.write_return)` and two `in`
- reading B: class R1; also -; rule: write_return seldon/core/returns.py:741; stage: other: returns; evidence: pin: inspect.getsource(R.write_return) contains "_with_producer_wait(" and "producer_state("

## tests/test_sel096_withdrawn_lines.py

### test_replay_of_the_withdrawn_lines_and_their_compensation_equals_replay_without_them
- reading A: class cell `W-adapter`; rule: `commands/dispatch_worktree.py:3275 _withdraw_in_store` via `reconcile_kept_events` :3217, then `core/sync.py:279 full_replay` three times against Neo4j (`withdrawn_ids` :129 is the pure rule); stage: sweep and reconcile; evidence: common_dir store, real worktree, graphs compared after each replay
- reading B ids test_replay_of_the_withdrawn_lines_and_their_compensation_equals_replay_without_them: class R2; also W; rule: reconcile_kept_events and _withdraw_in_store (compensation count and kinds) seldon/commands/dispatch_worktree.py:3217-3231; stage: sweep and reconcile; evidence: record count 4 and compensations kinds; two full_replay rebuilds on Neo4j give equal graphs

## tests/test_sel111_completion_reads_the_merged_launch.py

### test_r30_landing_with_a_part_unrecorded_is_blocked_and_the_merge_kept
- reading A: class cell `W`; rule: the pass's landing of a dead supervisor's branch reaches `_finish_merged` with the dead launch's `child_session_id` (helpers `_died_at_its_merge`, `_reap` of tests/test_sel114_supervisor_lost.py, not read here); stage: finish classification; evidence: `finished_by == FINISHED_BY_PASS` and `launch_child_session_id` equals the dead launch's; the missing-Part verdict itself is `parts_in_merge` (R1)
- reading B ids test_r30_landing_with_a_part_unrecorded_is_blocked_and_the_merge_kept: class R1; also W; rule: parts_in_merge seldon/core/stations.py:1553-1620; stage: merge decision; evidence: fin["outcome"] == PARTS_NOT_IN_MERGE, missing == ["B"], finished_by pass; main:out/a.txt

## tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py

### test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged
- reading A: class cell `W-adapter`; rule: `commands/cc.py:737-746 in _commit_registered_file` (commit gives up -> waiting `git rm --cached`) on a real lock; stage: filing/registration; evidence: lock released on the unstage's first refusal; status is `?? <file>`
- reading B: class R2; also W-adapter; rule: _commit_registered_file seldon/commands/cc.py:731-745; stage: other: filing; evidence: real index.lock past wait_s 0.4 then status '?? rel' not staged (real git)

### test_reproduction_a_filing_whose_commit_meets_a_held_index_is_committed_and_registered
- reading A: class cell `W (whole command)`; rule: `core/filing.py:778 file_task` -> `commands/cc.py:1394 register_task_file(require_commit=True)` -> `_commit_registered_file` :690, real lock, real graph; stage: filing/registration; evidence: `source_commit` set, tree clean, one registered node
- reading B: class R1; also W; rule: git_index_waiting seldon/core/filing.py:698; stage: other: filing; evidence: file_task with lock held 1.0 s then source_commit set, tree clean, registered

### test_a_filing_whose_commit_cannot_happen_leaves_nothing_registered_and_nothing_on_disk
- reading A: class cell `W (whole command)`; rule: `core/filing.py:835-852 in file_task` (refusal -> `_remove_unborn` :727), with `require_commit` refusing before anything is created; stage: filing/registration; evidence: `FilingError` names COMMIT_FAILED and index.lock; no file, clean tree, no node
- reading B: class R2; also W; rule: file_task seldon/core/filing.py:846-852, seldon/commands/cc.py:1762-1766; stage: other: filing; evidence: lock outlasts wait then FilingError COMMIT_FAILED, file removed, nothing registered

### test_an_addendum_whose_commit_meets_a_held_index_waits_and_commits
- reading A: class cell `W (whole command)`; rule: `core/filing.py:867 file_addendum` (through `file_task` :813-817) with a real lock planted on `D.git`; stage: filing/registration; evidence: addendum committed (`source_commit` holds it), tree clean
- reading B: class R1; also W; rule: git_index_waiting seldon/core/filing.py:911-917; stage: other: filing; evidence: addendum commit with index held 0.6 s waits and commits, tree clean

## tests/test_sel176_an_unreadable_config_value_does_not_stop_promotion.py

### test_a_dry_run_records_and_promotes_nothing
- reading A: class cell `R2`; rule: commands/dispatch.py:1216-1217 in `_config_unreadable` (dry run returns after the one line); stage: release; evidence: `once --dry-run` raises; no event, `current` None
- reading B ids test_a_dry_run_records_and_promotes_nothing: class R2; also W; rule: _config_unreadable seldon/commands/dispatch.py:1197; stage: release and promotion; evidence: once --dry-run on planted unreadable key: no promotion, no dispatch_config_unreadable event (dry_run return inline in command)

### test_a_record_the_store_cannot_take_does_not_stop_the_promotion
- reading A: class cell `R2`; rule: commands/dispatch.py:1224-1234 in `_config_unreadable` (record failure printed, state not written, promotion still runs); stage: release; evidence: `_emit` patched to raise for this event; exit 0, "record NOT written", promoted, no state file
- reading B ids test_a_record_the_store_cannot_take_does_not_stop_the_promotion: class R2; also W; rule: _config_unreadable seldon/commands/dispatch.py:1224; stage: release and promotion; evidence: _emit patched to raise OSError; except block prints "record NOT written", promotion still runs, no state file

### test_with_no_newer_release_the_pass_still_ends_rc1_and_the_condition_is_recorded_once
- reading A: class cell `R2`; rule: commands/dispatch.py:1220-1237 in `_config_unreadable` (record once per condition, by a state file); the rc=1 is the re-raise when nothing is promoted; stage: release; evidence: two `once` passes each raise; exactly one event; no promotion
- reading B: class R2; also W; rule: _config_unreadable seldon/commands/dispatch.py:1200-1262; stage: release and promotion; evidence: two passes raise DispatchConfigError, one record, no promotion

### test_a_consumer_pass_promotes_nothing_and_still_names_the_key_and_the_release
- reading A: class cell `R2`; rule: commands/dispatch.py:1246-1248 in `_config_unreadable` (project is not seldon's own checkout -> no promotion); stage: release; evidence: `source_checkout` patched elsewhere, `promote_if_due` patched to fail if called
- reading B: class R2; also W; rule: _config_unreadable seldon/commands/dispatch.py:1244-1246; stage: release and promotion; evidence: promote_if_due fails if called, key event still recorded

### test_the_kill_switch_is_read_and_nothing_is_promoted_while_it_is_on
- reading A: class cell `R2`; rule: commands/dispatch.py:1244-1245 in `_config_unreadable` (disabled or STOP file, read from `release_view` core/dispatch.py:1045); stage: release; evidence: STOP file or `enabled: false`; `current` None, no promoted event
- reading B: class R2; also W; rule: _config_unreadable seldon/commands/dispatch.py:1241-1243; stage: release and promotion; evidence: STOP file or enabled false so REL.current is None


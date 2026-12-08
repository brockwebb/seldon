## tests/test_dispatch_own_record.py

### test_a_line_somebody_else_wrote_is_committed_by_the_reconciler
- reading A: class cell `R1 + R2`; rule: message: `core/reconcile.py:431 _event_store_message`, `writer_of` :200; admission whoever the writer: `classify` :346-352 (inline with file reads); stage: sweep and reconcile; evidence: cc line and dispatcher line planted; subject has "written by cc, dispatcher" and "event_store"
- reading B: class R1; also R2,W; rule: _event_store_message seldon/core/reconcile.py:431-439; stage: sweep and reconcile; evidence: head names written by cc, dispatcher and event_store

### test_a_rewritten_store_is_not_committed
- reading A: class cell `R2`; rule: `core/reconcile.py:183-188 in appended_rows` (`work.startswith(base)`); message at `commands/dispatch.py:661-666 in _record_own_lines`; stage: sweep and reconcile; evidence: store truncated then appended; HEAD unmoved; "not append-only" in output
- reading B: class R2; also W; rule: appended_rows seldon/core/reconcile.py:187-188; stage: sweep and reconcile; evidence: rewritten store: HEAD unchanged and not append-only in output

### test_the_dispatcher_pushes_what_it_commits
- reading A: class cell `W`; rule: whole pass ending in `_push_unless_tried` `commands/dispatch.py:825` / `push_if_ahead` `core/dispatch.py:2130`; stage: sweep and reconcile; evidence: after a completing pass ahead count is 0 against a bare origin
- reading B: class W-adapter; also W; rule: push_if_ahead seldon/core/dispatch.py:2130-2153; stage: other: push; evidence: _ahead == 0 and status -sb shows main...origin/main

### test_a_failed_push_is_reported_is_not_a_refusal_and_is_retried_next_pass
- reading A: class cell `R2 + W-adapter`; rule: wording by reason: `commands/dispatch.py:748-754 in _push`; ahead/failed read from git in `core/dispatch.py:2130 push_if_ahead`; stage: sweep and reconcile; evidence: origin URL set to a missing path; "push FAILED", ahead 1, no new event; URL restored, "pushed", ahead 0
- reading B: class W-adapter; also R2,W; rule: push_if_ahead seldon/core/dispatch.py:2139-2153;seldon/commands/dispatch.py:740-756; stage: other: push; evidence: push FAILED printed, no event, retried and pushed next pass

### test_a_branch_with_no_upstream_is_reported_and_not_an_error
- reading A: class cell `R2 + W-adapter`; rule: `commands/dispatch.py:753-754 in _push`; `push_if_ahead` `core/dispatch.py:2138-2141` (rev-list fails means `no_upstream`); stage: sweep and reconcile; evidence: `branch --unset-upstream`; store committed; "no upstream" in output
- reading B: class W-adapter; also R2; rule: push_if_ahead seldon/core/dispatch.py:2139-2142;seldon/commands/dispatch.py:753-754; stage: other: push; evidence: branch --unset-upstream, output says no upstream, exit 0

## tests/test_loop001_register_seq.py

### test_a_branch_writes_its_record_unnumbered
- reading A: class cell `R2`; rule: `Register` core/decisions.py:419 (provisional set from `is_linked_worktree` :402 at :438); `number`'s refusal at :637-639; stage: other (decision register); evidence: `dr.create` in a linked worktree; file under `pending/`, no seq; `reg.number()` raises
- reading B ids test_a_branch_writes_its_record_unnumbered: class R2; also W-adapter; rule: Register.append_pending seldon/core/decisions.py:608-624; stage: other: decision register numbering; evidence: record in a linked git worktree lands in pending/ with provisional_id and no seq; is_linked_worktree decisions.py:402 runs git; number() refuses

### test_the_records_a_merge_numbers_are_projected_into_the_graph
- reading A: class cell `W-adapter`; rule: `number_merged_register` DW:2634 with a driver (projection into Neo4j); stage: merge decision; evidence: `MATCH (d:Decision)` holds `proj:R-2`
- reading B ids test_the_records_a_merge_numbers_are_projected_into_the_graph: class W; also -; rule: number_merged_register seldon/commands/dispatch_worktree.py:2634-2685; stage: merge decision; evidence: merge numbering then _project_register writes Decision into Neo4j; asserts out['projected'] and graph ids

### test_two_branches_creating_one_id_are_refused_before_the_merge
- reading A: class cell `R2`; rule: `Register.verify` core/decisions.py:455 (reads the register files; its lines were not read), called by `_register_findings` DW:2624; stage: merge decision; evidence: both branches accept R-2; findings say "already holds"
- reading B ids test_two_branches_creating_one_id_are_refused_before_the_merge: class R2; also W-adapter; rule: Register.verify seldon/core/decisions.py:455-521; stage: other: decision register numbering; evidence: _register_findings reads pending files in a rebased worktree; 'already holds' for the second branch's R-2

### test_two_branches_merge_in_sequence_and_take_consecutive_seqs
- reading A: class cell `W`; rule: `_register_findings` DW:2624 then `number_merged_register` DW:2634 (number, render, commit, event) after a real rebase and ff; stage: merge decision; evidence: two branches; seqs 2 and 3; REGISTER.md, clean tree, two `register_numbered` events
- reading B: class R2; also W; rule: number_register seldon/core/decisions.py:1347; stage: merge decision; evidence: merge two branches numbers records 2 and 3, REGISTER.md rendered, committed

## tests/test_sel022_standing_pre_lease_refusals.py

### test_a_dead_holder_lease_rings_once_naming_lease_reap
- reading A: class cell `R1 + R2`; rule: R1: `advance_stuck` :2523 (one alarm at the threshold). R2: `_lease_holder_streak` commands/dispatch.py:1758-1769 (dead pid read by `pid_alive`, identity per acquisition, remedy text); once-per-acquisition refusal `_lease_acquisition_already_refused` :1867; stage: eligibility; evidence: a real flock held by the test with a dead pid in the body; threshold+4 passes; one stuck, one refused, one notify
- reading B ids test_a_dead_holder_lease_rings_once_naming_lease_reap: class W; also -; rule: _standing_streak seldon/commands/dispatch.py:1745; stage: standing conditions and streaks; evidence: real flock held with dead pid; repeated once passes yield one dispatch_stuck and one notification

### test_a_planted_key_rings_once_writes_nothing_more_and_clears_when_removed
- reading A: class cell `R1 + R2 + W`; rule: R1: `advance_stuck` core/dispatch.py:2523 with `stuck_threshold` :2493 (rings at 1), `api_key_present(env)` :3598. R2: `_api_key_present` commands/dispatch.py:1713-1755 (outage-once by a state file) and `_standing_streak` :1772, `_standing_cleared` :1810. W: lines committed without the lease (`commit_journal_append`), notifier run once, byte-identical log over ten passes; stage: eligibility; evidence: 13 `once` passes around a planted `.env`; one stuck, one refused, one notify line, clean porcelain, no lock file
- reading B ids test_a_planted_key_rings_once_writes_nothing_more_and_clears_when_removed: class W; also -; rule: _api_key_present seldon/commands/dispatch.py:1713; stage: standing conditions and streaks; evidence: 11 passes leave store byte-identical, one notification, state file cleared when key removed

### test_a_dry_run_under_a_planted_key_writes_nothing
- reading A: class cell `R2`; rule: commands/dispatch.py:1733-1734 in `_api_key_present` (dry run returns before any write); stage: eligibility; evidence: `once --dry-run`; store empty, no state file, no notify
- reading B: class W; also -; rule: dispatch_once seldon/commands/dispatch.py:1017-1022; stage: standing conditions and streaks; evidence: once --dry-run with planted key then event store empty, no state file, no notify

## tests/test_sel041_gate_call_sites.py

### test_a_project_without_slices_runs_its_gate_command_and_records_it
- reading A: class cell `W`; rule: `_gate` :2005 -> `GP.plan` `no_slices` branch :547-552 -> `GP.run` -> `GP.emit`; gate log first line; stage: gate record; evidence: `make_project` with no slices; one `gate_run` (full, no_slices, merge_gate, pass) and the gate log line
- reading B ids test_a_project_without_slices_runs_its_gate_command_and_records_it: class R2; also W; rule: plan seldon/core/gate_plan.py:549-552; stage: gate plan and record; evidence: gate_run tier full reason no_slices call_site merge_gate; gate log first line unchanged (whole pass)

### test_the_regate_helper_plans_records_and_names_its_call_site
- reading A: class cell `R2`; rule: `commands/dispatch_worktree.py:2025-2042 in _gate` (plan -> run -> `GP.record_payload` core/gate_plan.py:948 -> emit; `log_path` rel :2037); no scaffold, a plain git checkout; stage: gate record; evidence: calls `W._gate(..., call_site="regate")` directly on a hand-made repo; asserts the `gate_run` payload fields
- reading B ids test_the_regate_helper_plans_records_and_names_its_call_site: class R2; also W; rule: _gate seldon/commands/dispatch_worktree.py:2005; stage: gate plan and record; evidence: _gate on a plain checkout returns tier scoped; run record call_site regate (real git)

### test_a_documents_only_task_merges_on_a_scoped_gate_without_the_full_suite
- reading A: class cell `W`; rule: `commands/dispatch_worktree.py:2062 _merge` (evidence gate :2268-2277) -> `:2005 _gate` -> `core/gate_plan.py:514 plan`; the tier choice itself is inline in `plan` after its git reads (:527-533, slice loop :574-590); stage: gate planning + merge decision; evidence: scaffold pass; `finished.merge.gate_evidence` names the `gate_run` event, tier scoped, file on main
- reading B: class R1; also W; rule: plan seldon/core/gate_plan.py:686; stage: gate plan and record; evidence: tier scoped reason declared_none and steps [] with merged finish

### test_a_sliced_command_runs_and_a_red_one_keeps_the_branch_off_main
- reading A: class cell `W`; rule: `_merge` :2272-2276 (`regate_red`) with `GP.run` running the slice command; stage: gate planning + merge decision; evidence: scaffold pass; `merge_blocked`/`regate_red`, `gate_run` commands == the slice's command, outcome fail
- reading B: class R1; also W; rule: plan seldon/core/gate_plan.py:514-690; stage: gate plan and record; evidence: sliced command runs and red gives merge_blocked regate_red

## tests/test_sel042_stopped_session_never_merges.py

### test_a_branch_with_no_gate_evidence_in_a_project_with_no_gate_is_ungated
- reading A: class cell `R2`; rule: `commands/dispatch_worktree.py:2266-2271 in _merge` (`evidence is None` and no `gate_command` -> `UNGATED`); stage: merge decision; evidence: `gate_command: None`, reason `ungated`
- reading B: class R2; also W; rule: _merge seldon/commands/dispatch_worktree.py:2268; stage: merge decision; evidence: merge_blocked reason ungated, not on main

## tests/test_sel070_part_a.py

### test_part_a_a_wait_past_its_timeout_becomes_a_false_premise_with_one_issue
- reading A: class cell `R2 + W`; rule: `commands/dispatch.py:3634-3644 in _premise_review` with `_premise_wait_expired` :3714 (reads the store and the clock; the verdict is `premise_wait_expired`, R1); stage: launch planning; evidence: `premise_wait_timeout_s: 1`, real `sleep 1.5`, three passes, one Issue
- reading B ids test_part_a_a_wait_past_its_timeout_becomes_a_false_premise_with_one_issue: class R1; also W; rule: premise_wait_expired seldon/core/stations.py:2500; stage: eligibility; evidence: three real passes after sleep 1.5 give one premise_false refusal outcome WAIT_EXPIRED and one Issue

### test_part_a_an_unrunnable_launch_premise_over_three_passes_files_one_issue
- reading A: class cell `R2 + W`; rule: `commands/dispatch.py:3733 _open_premise_issue` (reads the store and the Issue's state in Neo4j; the episode comparison is inline) inside `_premise_review` :3603; stage: launch planning; evidence: three passes, one Issue in Neo4j, one `premise_false`, no launch
- reading B: class W; also -; rule:  -; stage: eligibility; evidence: three dispatch once passes leave one Issue, one refusal, and no launch

## tests/test_sel073_part_a.py

### test_part_a_the_controls_report_every_known_gap_and_still_say_ok
- reading A: class cell `W-adapter`; rule: `commands/dispatch.py:3853 try_limits` -> `core/controls.py:1427 try_limits` (`known_gaps` :1444) -> `:1240 guard_controls` (real hook child processes); stage: hooks (planted controls); evidence: `S.try_limits` on a `make_project`; `ok`, the four gaps reported, the cd forms held
- reading B ids test_part_a_the_controls_report_every_known_gap_and_still_say_ok: class R1; also W-adapter; rule: try_limits seldon/core/controls.py:1448-1451; stage: controls and limits; evidence: S.try_limits runs planted requests through the real hook child; known_gaps and ok asserted

## tests/test_sel074_four_filings.py

### test_a_second_filing_named_after_the_return_is_closed_by_that_return
- reading A: class cell `W`; rule: `seldon cc return` -> `core/returns.py:741 write_return` -> `_close_each` :981 (two repositories, two Neo4j databases, git); stage: filing/registration; evidence: two `cc return` runs, states in the graph, one return file
- reading B: class R2; also W; rule: write_return seldon/core/returns.py:741; stage: other: returns; evidence: second `cc return --answers` closes the other filing, "already filed", no second return file

### test_a_header_naming_two_filings_files_one_return_that_closes_both
- reading A: class cell `W`; rule: same path; `record_answers` :645 at registration; stage: filing/registration; evidence: one return closes both filings, names both
- reading B: class R2; also W; rule: write_return seldon/core/returns.py:741; stage: other: returns; evidence: one return filed, both filings completed, return text names both

## tests/test_sel081_store_lock_and_reconcile.py

### test_sel081_the_reconciler_registers_a_desktop_task_file_as_itself_on_desktops_behalf
- reading A: class cell `W`; rule: `_register_committed` core/reconcile.py:554 with `REGISTER_ACTOR`/`REGISTER_ON_BEHALF_OF` :550-551 -> `desktop_commit.register_committed_tasks` (store and graph); stage: filing/registration; evidence: one `R.reconcile`; the `artifact_created` event's actor and the Neo4j node's `created_by`/`on_behalf_of`
- reading B ids test_sel081_the_reconciler_registers_a_desktop_task_file_as_itself_on_desktops_behalf: class R2; also W; rule: _register_committed seldon/core/reconcile.py:554; stage: sweep and reconcile; evidence: R.reconcile on real git and Neo4j; artifact_created actor dispatcher with on_behalf_of desktop and node created_by dispatcher

### test_sel081_a_configured_wait_is_read_and_the_default_stands_without_one
- reading A: class cell `R1 (reads seldon.yaml)`; rule: `events.lock_wait_s` core/events.py:449 (reads and caches the yaml beside the store; the check is `event_store_refusal`); stage: other (config load); evidence: three calls, values compared
- reading B: class R2; also -; rule: lock_wait_s seldon/core/events.py:449-466; stage: other: event store; evidence: lock_wait_s reads seldon.yaml, default without key or file

### test_sel081_go_names_a_lease_holder_that_started_before_the_store_code_changed
- reading A: class cell `R2`; rule: commands/go.py:633-665 `_get_store_lock_notice` (config load, lease file read, `os.kill` probe and the digest comparison inline); `assemble_go_context` is the wiring half; stage: other (seldon go briefing); evidence: lease file with this pid and no digest; notice text and its presence in the briefing
- reading B: class R2; also W; rule: _get_store_lock_notice seldon/commands/go.py:633-675; stage: other: go briefing; evidence: live pid lease without store_code then notice naming launchctl kickstart, also in assemble_go_context

## tests/test_sel098_optimistic_launch.py

### test_the_same_two_tasks_under_declared_run_one_at_a_time
- reading A: class cell `R1 + W`; rule: `plan_launches` :776-785 (`exclusive_waits`); a.end <= b.start and the status line are W; stage: launch planning; evidence: two `once` passes, `out.count("launching") == 1`, mark ordering
- reading B: class W; also -; rule: - -; stage: launch; evidence: real passes, a ends before b starts

### test_under_optimistic_a_writes_edge_still_holds_two_undeclared_tasks_apart
- reading A: class cell `R1 + W`; rule: `plan_launches` :746-755; the edge reaching `writes_with` (commands/dispatch.py:143-164 Cypher) is W; stage: launch planning; evidence: `add_chain(kind="writes")` then `once`; "waits (writes_edge) on" in output
- reading B: class W; also -; rule: - -; stage: launch; evidence: real passes, writes edge holds b until a ends

## tests/test_sel101_part_a.py

### test_sel101_create_link_merges_on_from_rel_to
- reading A: class cell `unknown`; rule: none: `inspect.getsource(graph.create_link)` (`core/graph.py:68`) is searched for `MERGE`; stage: other (source scan); evidence: fits none of the four classes: it tests source text
- reading B ids test_sel101_create_link_merges_on_from_rel_to: class R1; also -; rule: create_link seldon/core/graph.py:68; stage: other: event store; evidence: pin: inspect.getsource(create_link) holds "MERGE (a)-[r:" and not "CREATE (a)-[r:"

### test_sel101_nested_captures_each_see_their_appends
- reading A: class cell `W-adapter`; rule: `core/events.py:308 capture_appends` over real `append_event` :265; stage: other (event store); evidence: nested `with`; outer has both ids, inner one
- reading B ids test_sel101_nested_captures_each_see_their_appends: class R2; also -; rule: append_events seldon/core/events.py:297-298; stage: other: event store; evidence: nested capture_appends: outer holds both ids inner only second (append_event writes file)

### test_sel101_the_controls_hold_each_new_plant_and_report_the_gap
- reading A: class cell `W-adapter`; rule: `commands/dispatch.py:3853 try_limits` into `core/controls.py:1427 try_limits` and `guard_controls` :1240 (real hook child processes); stage: hooks (guard controls); evidence: `make_project` with a hive block; `S.try_limits(p, cfg)`; rows refused for the new spellings
- reading B: class R1; also W-adapter; rule: refusal,try_limits seldon/core/controls.py:772,1240; stage: controls and limits; evidence: try_limits runs the real hook child, FOLLOWED held and home_reassigned_tilde in known_gaps

### test_sel101_no_reader_outside_the_events_module_reads_the_store_path_key
- reading A: class cell `unknown`; rule: none: a regex scan of every `seldon/**/*.py` source line; stage: other (source scan); evidence: fits none of the four classes: it tests source text, not a function
- reading B: class R1; also -; rule: - seldon/**/*.py; stage: other: event store; evidence: pin: regex over every seldon module source for event_store .get(path) or EVENTS_FILENAME

### test_sel101_a_lease_records_the_store_code_it_runs
- reading A: class cell `W-adapter`; rule: `core/dispatch.py:2664 Lease`, `read_lease` :2902, `core/events.py:83 store_code` (hashes files); stage: other (lease); evidence: real `D.Lease` in tmp_path; body `store_code` equals `EV.store_code()`
- reading B: class R2; also -; rule: Lease.__enter__ seldon/core/dispatch.py:2723-2750; stage: other: standing conditions and lease; evidence: with D.Lease(...) the lease body store_code equals EV.store_code() with the two module files

## tests/test_sel112_sweep_keeps_the_branch.py

### test_a_redriven_tasks_empty_tree_goes_with_its_branch_as_before
- reading A: class cell `R2`; rule: DW:3603-3623 in `sweep_stale_kept` (`STALE_KEPT_STATES` DW:3553); stage: sweep and reconcile; evidence: state `accepted`, no commits
- reading B ids test_a_redriven_tasks_empty_tree_goes_with_its_branch_as_before: class R2; also W-adapter; rule: sweep_stale_kept seldon/commands/dispatch_worktree.py:3611-3640; stage: sweep and reconcile; evidence: state accepted with zero commits beyond main: tree removed and branch deleted with git branch -d on real worktrees

### test_a_redriven_tasks_tree_keeps_todays_rules
- reading A: class cell `R2`; rule: DW:3611-3616 and DW:3619-3620 in `sweep_stale_kept`; stage: sweep and reconcile; evidence: untracked file, or a commit beyond main, with a redriven state
- reading B ids test_a_redriven_tasks_tree_keeps_todays_rules[accepted]: class R2; also W-adapter; rule: sweep_stale_kept seldon/commands/dispatch_worktree.py:3611-3625; stage: sweep and reconcile; evidence: not-ended task with an untracked file or a commit beyond main keeps its tree (same for proposed); real git worktrees

### test_an_ended_tasks_kept_tree_with_commits_beyond_main_goes_and_its_branch_stays
- reading A: class cell `R2`; rule: DW:3603-3623 in `sweep_stale_kept` (`ended` at :3610-3612); the kept branch is `git branch -d` refusing (adapter fact, :3639); stage: sweep and reconcile; evidence: three terminal states; asserts `branch_delete_error`
- reading B ids test_an_ended_tasks_kept_tree_with_commits_beyond_main_goes_and_its_branch_stays[superseded]: class R2; also W-adapter; rule: sweep_stale_kept seldon/commands/dispatch_worktree.py:3611-3645; stage: sweep and reconcile; evidence: ended task with commits beyond main: tree removed, branch kept because git branch -d refuses (same for completed and withdrawn)

### test_the_callers_own_lease_does_not_hold_its_tree
- reading A: class cell `R2`; rule: DW:3435 in `_live_trees` (`pid == os.getpid()`); stage: sweep and reconcile; evidence: lease naming this process
- reading B ids test_the_callers_own_lease_does_not_hold_its_tree: class R2; also W-adapter; rule: _live_trees seldon/commands/dispatch_worktree.py:3421-3443; stage: sweep and reconcile; evidence: lease pid == os.getpid() is skipped so sweep removes the tree; leases read from disk and worktree is real git

### test_a_merged_task_whose_branch_main_does_not_contain_loses_its_tree_and_keeps_its_branch
- reading A: class cell `R2`; rule: DW:3519-3536 in `sweep` (ancestry only reported, `branch_in_main`); stage: sweep and reconcile; evidence: branch ahead of main; asserts tree gone, tip kept, record fields
- reading B: class R2; also W-adapter; rule: sweep seldon/commands/dispatch_worktree.py:3490; stage: sweep and reconcile; evidence: tree removed, branch tip kept, record branch_kept true

### test_a_pass_landed_merge_r30_is_swept_like_any_merged_record
- reading A: class cell `R1`; rule: `finish_landed` core/stations.py:1548 (pure), used at DW:3513; stage: sweep and reconcile; evidence: finish event with `finished_by: pass`
- reading B: class R1; also W-adapter; rule: finish_landed seldon/core/stations.py:1548; stage: sweep and reconcile; evidence: merged record with finished_by pass is swept

### test_an_ended_tasks_tree_whose_branch_main_contains_has_its_branch_deleted_with_d
- reading A: class cell `W-adapter`; rule: `git branch -d` at DW:3639-3642; stage: sweep and reconcile; evidence: empty branch; asserts the ref is gone
- reading B: class R2; also W-adapter; rule: sweep_stale_kept seldon/commands/dispatch_worktree.py:3561; stage: sweep and reconcile; evidence: superseded task tree gone and branch deleted with -d

### test_a_modified_tracked_file_keeps_the_tree_in_both_sweeps
- reading A: class cell `R1`; rule: `_why_it_stays` DW:3480-3482, given `_tree_reading` DW:3454; stage: sweep and reconcile; evidence: tracked file changed in two trees; both sweeps return []
- reading B: class R1; also W-adapter; rule: _why_it_stays seldon/commands/dispatch_worktree.py:3480; stage: sweep and reconcile; evidence: modified tracked file keeps both trees

### test_a_tree_whose_head_left_its_branch_stays
- reading A: class cell `R1`; rule: `_why_it_stays` DW:3485-3486; `head_on_branch` measured by git at DW:3474-3476 (adapter); stage: sweep and reconcile; evidence: detached HEAD with a commit
- reading B: class R1; also W-adapter; rule: _why_it_stays seldon/commands/dispatch_worktree.py:3480; stage: sweep and reconcile; evidence: detached HEAD tree stays

### test_a_tree_a_live_lease_names_stays
- reading A: class cell `W-adapter`; rule: `_live_trees` DW:3421 through `D.worktree_leases` (pid liveness); stage: sweep and reconcile; evidence: lease files naming a live `sleep` pid
- reading B: class R2; also W-adapter; rule: worktree_holder_alive seldon/core/dispatch.py:2844; stage: sweep and reconcile; evidence: lease with live pid holds the tree

### test_a_tree_a_live_process_group_names_stays
- reading A: class cell `W-adapter`; rule: `_group_alive` DW:3442 (`os.killpg(pgid, 0)`); stage: sweep and reconcile; evidence: child with its own session; swept once it is killed
- reading B: class R2; also W-adapter; rule: sweep seldon/commands/dispatch_worktree.py:3490; stage: sweep and reconcile; evidence: live session_pgid keeps the tree, goes once dead

## tests/test_sel120_home_writers.py

### test_sel120_getopts_naming_home_moves_the_lines_home
- reading A: class cell `R1`; rule: `refusal` core/controls.py:772; stage: hooks; evidence: symlink, real bash, then `C.refusal`
- reading B: class R1; also W-adapter; rule: refusal,simple_commands seldon/core/controls.py:562,772; stage: controls and limits; evidence: getopts o HOME -o; cd && cat secrets/x reads the file in bash and C.refusal is truthy

### test_sel120_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused
- reading A: class cell `R1`; rule: `planted_requests` core/controls.py:1167, `refusal` :772; stage: hooks; evidence: plant command run in a real bash, then `C.refusal`
- reading B: class R1; also W-adapter; rule: refusal,planted_requests seldon/core/controls.py:772,1167; stage: controls and limits; evidence: plant prints body in real bash and C.refusal is truthy params: all three params R1 also W-adapter

### test_sel120_the_controls_hold_each_new_plant
- reading A: class cell `W-adapter`; rule: `try_limits` CD:3853 -> `CT.try_limits` core/controls.py:1427 -> `guard_controls` :1240 (the installed hook as a child process); stage: hooks; evidence: `make_project` with a hive block; `S.try_limits(p, cfg)`
- reading B: class R1; also W-adapter; rule: refusal,try_limits seldon/core/controls.py:772,1240; stage: controls and limits; evidence: S.try_limits runs the real hook child and the three plants are held

## tests/test_sel124_answering_session_stops_with_its_consumer_section.py

### test_a_task_with_no_answers_header_is_not_judged_by_this_check
- reading A: class cell `R2`; rule: `core/returns.py:497 in answering_section` (header absent -> None -> `skip` at `core/stations.py:1827`); stage: stations/stop gate; evidence: task rewritten without Answers, record has no `answers_section`
- reading B ids test_a_task_with_no_answers_header_is_not_judged_by_this_check: class R2; also W-adapter; rule: answering_section (absent Answers returns None) seldon/core/returns.py:486-499; stage: other: hooks; evidence: Stop hook child process passes and gate has no answers_section key

### test_an_answering_session_with_no_consumer_section_is_held_to_write_it
- reading A: class cell `R1 + R2`; rule: verdict on the section: `core/returns.py:468 section_refusal`, `consumer_section` :430 (pure); its use: `core/stations.py:2026-2032 in stop_gate` via `answers_section_reading` :1804 -> `core/returns.py:486 answering_section` (reads the RESULT file and the graph); stage: stations/stop gate; evidence: hook blocks, reason names `## For consumer` and the protocol line
- reading B ids test_an_answering_session_with_no_consumer_section_is_held_to_write_it[no_section]: class R1; also R2,W-adapter; rule: section_refusal (via answering_section and stop hook) seldon/core/returns.py:468-483; stage: other: hooks; evidence: hook blocks with reason naming ## For consumer and protocol line; gate answers_section outcome fail

### test_an_answering_session_with_its_section_passes_this_check
- reading A: class cell `R1 + R2`; rule: same: `section_refusal` returns None; stage: stations/stop gate; evidence: hook prints nothing, `answers_section.outcome == "pass"`
- reading B: class R1; also W-adapter; rule: section_refusal seldon/core/returns.py:468; stage: finish classification; evidence: _stop hook child returns None; gate answers_section outcome pass for steps and nothing_to_build params: both ids R1

### test_a_nothing_to_build_header_with_no_reason_is_held_as_the_finish_would_refuse_it
- reading A: class cell `R1 + R2`; rule: `core/returns.py:468 section_refusal` (the `Nothing to build` branch); stage: stations/stop gate; evidence: reason has "has no reason"
- reading B: class R1; also W-adapter; rule: section_refusal seldon/core/returns.py:468; stage: finish classification; evidence: has no reason in decision["reason"] for empty Nothing to build header

### test_a_result_not_yet_written_fails_the_result_check_not_this_one
- reading A: class cell `R2`; rule: `core/returns.py:499 in answering_section` (no RESULT file -> None); stage: stations/stop gate; evidence: failed is only `test -f cc_tasks/t_RESULT.md`
- reading B: class R2; also W-adapter; rule: answers_section_reading seldon/core/stations.py:1804-1830; stage: finish classification; evidence: no RESULT yet: outcome skip, gate["failed"] only the RESULT check, no answers_section

### test_an_answers_ref_that_does_not_resolve_is_unrunnable_and_never_holds_the_session
- reading A: class cell `R2`; rule: `core/stations.py:1821-1826 in answers_section_reading` (exception -> `unrunnable`) and `stop_gate` :2026-2032 (only `fail` is added to `failed`); stage: stations/stop gate; evidence: unknown repository ref, hook lets go, outcome `unrunnable`
- reading B: class R2; also W-adapter; rule: answers_section_reading seldon/core/stations.py:1818-1824; stage: finish classification; evidence: unresolved Answers ref outcome unrunnable "answers_unresolved"; _stop(p, wt) is None

## tests/test_sel125_r41_reads_a_merged_finish.py

### test_a_merge_gate_that_is_not_ok_or_not_full_is_refused
- reading A: class cell `R2`; rule: seldon/core/completion_gate.py:175-177 in `merged_finish`; stage: other (completion guard, R41); evidence: `ok=False` full, and `ok=True` scoped
- reading B ids test_a_merge_gate_that_is_not_ok_or_not_full_is_refused[False-full]: class R1; also -; rule: full_pass_evidence seldon/core/gate_plan.py:382-395; stage: other: completion guard; evidence: _merge_gate(run_id, ok=False) refused: g.get("tier") == full and bool(g.get("ok"))

### test_a_merged_finish_on_a_passing_full_gate_completes_without_ungated_or_a_gate_of_main
- reading A: class cell `R2`; rule: seldon/core/completion_gate.py:159-190 in `merged_finish` (pure over events but for the git call at :187); stage: other (completion guard, R41); evidence: planted launch, gate_run, blocked and finish events; a real commit on main; four `completion_*` props compared
- reading B ids test_a_merged_finish_on_a_passing_full_gate_completes_without_ungated_or_a_gate_of_main: class R2; also W-adapter; rule: merged_finish seldon/core/completion_gate.py:142-190; stage: other: completion guard; evidence: props["completion_merge"] == sha and completion_gate == run_id (commit_on_branch runs git)

### test_a_declared_pass_record_covering_the_whole_tree_counts_as_r39_reads_it
- reading A: class cell `R2`; rule: seldon/core/completion_gate.py:175-177 in `merged_finish` (`gate_plan.full_pass_evidence`), then :187; stage: other (completion guard, R41); evidence: a `gate_record` evidence with `scoped=None`; kind `ledger_commit`
- reading B: class R1; also -; rule: full_pass_evidence seldon/core/gate_plan.py:382-395; stage: other: completion guard; evidence: gate_record unscoped counts, kind ledger_commit (reads events and git)

### test_a_pass_record_scoped_by_tree_paths_is_not_a_full_gate_and_is_refused
- reading A: class cell `R2`; rule: seldon/core/completion_gate.py:175-177 in `merged_finish` (before any git), worded at :224-235 in `blocked_completion`; stage: other (completion guard, R41); evidence: `scoped=["squiddy", "tests"]`; refusal starts `REFUSED_UNGATED` and names `gate_record`
- reading B: class R1; also -; rule: full_pass_evidence seldon/core/gate_plan.py:395; stage: other: completion guard; evidence: gate_record scoped by tree_paths refused blocked_ungated

### test_a_merge_on_stop_gate_evidence_is_not_a_full_gate_and_is_refused
- reading A: class cell `R2`; rule: seldon/core/completion_gate.py:175-177 in `merged_finish`; stage: other (completion guard, R41); evidence: evidence source `stop_gate` named in the refusal
- reading B: class R1; also -; rule: full_pass_evidence seldon/core/gate_plan.py:382-395; stage: other: completion guard; evidence: source stop_gate is not a full gate, refused


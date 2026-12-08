## tests/test_attr001_union_attribute.py

### test_a_pass_leaves_an_edited_gitattributes_alone_and_c16_names_the_files
- reading A: class cell `R2`; rule: commands/dispatch.py:452-455 in `_declare_union` (uncommitted `.gitattributes` -> not declared; a `git status` read inline); stage: sweep and reconcile; evidence: hand-edited `.gitattributes`, one `once`; file unchanged, `union_state` still missing
- reading B ids test_a_pass_leaves_an_edited_gitattributes_alone_and_c16_names_the_files: class R2; also W; rule: _declare_union seldon/commands/dispatch.py:452; stage: sweep and reconcile; evidence: uncommitted .gitattributes edit is left alone (git status guard inline in command); pass output asserted

### test_install_writes_and_commits_the_declaration_through_the_hooks
- reading A: class cell `W-adapter`; rule: `hooks.declare_union` core/hooks.py:588 (real `git add`/`commit` through the installed hooks), `union_missing` :577 (git check-attr); stage: hooks; evidence: one commit holding `.gitattributes` alone; unrelated edit still untracked
- reading B: class R2; also W; rule: declare_union seldon/core/hooks.py:577-620; stage: other: hooks; evidence: union_missing then declare_union; one commit holding .gitattributes alone through hooks (end state W)

### test_install_is_idempotent
- reading A: class cell `W-adapter`; rule: `declare_union` :588 early return :601-602, decided by `union_missing` :577 reading git's own attribute answer; stage: hooks; evidence: second call returns nothing added, HEAD unchanged
- reading B: class R2; also -; rule: declare_union seldon/core/hooks.py:594-595; stage: other: hooks; evidence: second declare_union returns added [] committed False, HEAD unchanged

### test_a_declaration_git_already_reads_is_not_repeated
- reading A: class cell `W-adapter`; rule: `union_missing` :577 (`worktree.union_files`, git check-attr on a wider pattern); stage: hooks; evidence: `*.jsonl merge=union` committed; `added == []`
- reading B: class R2; also -; rule: union_missing seldon/core/hooks.py:577-585; stage: other: hooks; evidence: wider *.jsonl merge=union already read by git check-attr; added == []

### test_dispatch_reads_the_missing_declaration_as_a_value
- reading A: class cell `W-adapter`; rule: `union_state` core/dispatch.py:3258 (reads seldon.yaml, then `append_only_paths` and `union_missing` on real git); stage: eligibility; evidence: real repo before and after `declare_union`
- reading B: class R2; also -; rule: union_state seldon/core/dispatch.py:3258-3277; stage: eligibility; evidence: D.union_state(p) missing list then ok True after declare_union (reads seldon.yaml and git)

### test_with_the_declaration_the_rebase_merges_by_union_and_the_check_passes
- reading A: class cell `W-adapter`; rule: git's `merge=union` driver through `worktree.rebase` :318; `check_union_text` :381 is the pure half; stage: merge decision; evidence: merged store has both lines; `check_union_text` ok
- reading B: class R1; also W-adapter; rule: check_union_text seldon/core/worktree.py:381; stage: merge decision; evidence: WT.check_union_text(merged, "event_id", base=base) == ok True; real git union rebase

## tests/test_cut_over_accepts_its_own_dirty_store.py

### test_a_second_dirty_path_beside_the_store_still_refuses_naming_it
- reading A: class cell `R2`; rule: core/event_ref.py:400-413 in `_check_ready`; stage: other (event-store cut-over); evidence: stray.txt beside the store line; output names it
- reading B ids test_a_second_dirty_path_beside_the_store_still_refuses_naming_it: class R2; also W; rule: _check_ready seldon/core/event_ref.py:395-413; stage: other: event store cut-over; evidence: stray.txt beside the dirty store still refuses and names it; the dirty filter is inline in a git-reading function; cut-over left unchanged

### test_an_untracked_store_still_refuses
- reading A: class cell `R2`; rule: core/event_ref.py:409-413 in `_check_ready` (`??` is not in `own`); stage: other (event-store cut-over); evidence: store removed from the index
- reading B ids test_an_untracked_store_still_refuses: class R2; also W; rule: _check_ready seldon/core/event_ref.py:395-413; stage: other: event store cut-over; evidence: '?? store' is not in the own-set so the tree is not clean; refusal and _unchanged(p, head)

### test_the_store_modified_both_staged_and_unstaged_still_refuses
- reading A: class cell `R2`; rule: core/event_ref.py:409-413 in `_check_ready` (`MM`); stage: other (event-store cut-over); evidence: add, append again; status `MM`
- reading B: class R2; also W; rule: _check_ready seldon/core/event_ref.py:399-413; stage: other: event store cut-over; evidence: MM status is not in the own-store exemption set so the cut-over refuses and _unchanged(p, head)

### test_the_reversal_does_not_take_the_exemption
- reading A: class cell `R2`; rule: core/event_ref.py:401 in `_check_ready` (exemption only for the forward placement); stage: other (event-store cut-over); evidence: cut over, write the tracked path, `--back` refuses
- reading B: class R2; also W; rule: _check_ready seldon/core/event_ref.py:401-413; stage: other: event store cut-over; evidence: the --back reversal gets no store exemption (want_placement guard) so a dirty store refuses

## tests/test_disp001_launch.py

### test_the_long_stem_is_ninety_characters
- reading A: class cell `unknown`; rule: none: asserts only the test's own constant `LONG_STEM` (len 90); no rule under `seldon/` to class; stage: other (test constant); evidence: `len(LONG_STEM) == 90`, no fixture
- reading B ids test_the_long_stem_is_ninety_characters: class R1; also -; rule: - -; stage: launch planning; evidence: assert len(LONG_STEM) == 90 on a module constant; no function under test

### test_a_90_character_stem_launches_without_error
- reading A: class cell `R1 + W`; rule: `commands/dispatch.py:3104 _launch_cmd` (bare `--worktree` last, about :3127-3141, pure); the name read from the CLI's `init` (`commands/dispatch_worktree.py:193 cli_init`, `name_worktree` :217) and the merge are W; stage: launch; evidence: command ends " --worktree", `worktree_named` event, merged
- reading B: class W; also -; rule: - seldon/commands/dispatch.py:3104; stage: launch; evidence: run once; launch command ends --worktree, event worktree_named, main:out/long.txt committed

## tests/test_dispatch_stuck_and_journal.py

### test_a_dirty_tree_alarms_on_the_first_pass_and_the_body_names_the_dirt
- reading A: class cell `R1 + R2`; rule: `core/dispatch.py:2493 stuck_threshold` with defaults :854; message body built inline `commands/dispatch.py:2665-2686 in _stuck`; stage: stations/stop gate (stuck alarm); evidence: default thresholds, 1 pass, notify body "stuck: dirty_tree for 1 pass(es)"
- reading B ids test_a_dirty_tree_alarms_on_the_first_pass_and_the_body_names_the_dirt: class R1; also R2,W; rule: advance_stuck with STUCK_AFTER_PASSES_BY_CRITERION_DEFAULT seldon/core/dispatch.py:2523; stage: standing conditions and streaks; evidence: default dirty_tree threshold 1 so one pass gives one stuck event and notify body names stray.md (body built in _stuck commands/dispatch.py:2660-2690)

### test_a_pass_commits_an_uncommitted_desktop_line_and_dispatches
- reading A: class cell `W`; rule: `commands/dispatch.py:466 _reconcile` -> `core/reconcile.py:459 reconcile` -> commit -> launch, one pass; stage: sweep and reconcile; evidence: dirty store, `once`, "launching", porcelain empty
- reading B ids test_a_pass_commits_an_uncommitted_desktop_line_and_dispatches: class R2; also W; rule: reconcile.classify and reconcile (classes dirty paths via git status) seldon/core/reconcile.py:302-430; stage: sweep and reconcile; evidence: store left dirty then once prints launching and porcelain is empty

### test_an_mcp_write_tool_commits_its_own_append
- reading A: class cell `W`; rule: `mcp_server.py:208 _commit_append` -> `core/dispatch.py:2296 commit_journal_append` -> `commit_paths` :2031 (real git commit; message built inline :2341-2347 is a small R2); stage: sweep and reconcile; evidence: `seldon_task_create`, HEAD moved, message has "desktop:"
- reading B: class R2; also W; rule: _commit_append seldon/mcp_server.py:208; stage: other: desktop commit; evidence: seldon_task_create output says committed, tree clean, new HEAD

### test_a_fourth_pass_produces_nothing
- reading A: class cell `R1`; rule: `core/dispatch.py:2523 advance_stuck` (once per streak); stage: stations/stop gate (stuck alarm); evidence: 4 passes, still one event
- reading B: class R1; also W; rule: advance_stuck seldon/core/dispatch.py:2523; stage: standing conditions and streaks; evidence: four passes still one event and one notification

### test_it_is_silent_below_the_threshold
- reading A: class cell `R1`; rule: `core/dispatch.py:2523 advance_stuck`; stage: stations/stop gate (stuck alarm); evidence: 2 passes, no event, no notification
- reading B: class R1; also W; rule: advance_stuck seldon/core/dispatch.py:2523; stage: standing conditions and streaks; evidence: two passes write no event and no notification

### test_the_refusal_line_names_the_dirty_paths
- reading A: class cell `R1`; rule: `commands/dispatch.py:2442 _refusal_lines(rows, tree)` with `_dirty_paths` :2608; reason from `core/dispatch.py:3474 first_refusal_reason`, `c7_reason` :3533; stage: eligibility; evidence: output has "dirty: stray.md"
- reading B: class R2; also W; rule: _refusal line in once pass seldon/commands/dispatch.py:2472; stage: eligibility; evidence: output contains dirty: stray.md

### test_a_dry_run_writes_no_streak_and_no_event
- reading A: class cell `R2`; rule: `commands/dispatch.py:2630 in _stuck` (`if dry_run or claim is not None: return []`); stage: stations/stop gate (stuck alarm); evidence: 5 dry runs, no event, no streak file
- reading B: class R2; also W; rule: _stuck seldon/commands/dispatch.py:2614; stage: standing conditions and streaks; evidence: once --dry-run five times leaves no stuck state file or event

### test_go_renders_the_last_pass_refusal_lines
- reading A: class cell `W`; rule: pass writes `commands/dispatch.py:2522 _record_last_pass` -> `core/dispatch.py:2506 write_last_pass`; `commands/go.py:975 _get_dispatch_section` renders it (about :1066-1082); stage: other (seldon go orientation); evidence: section before and after one `once`
- reading B: class R2; also W; rule: _get_dispatch_section seldon/commands/go.py:975; stage: check-in; evidence: go section shows Last pass and dirty line after a pass

## tests/test_friction002_auto_mode.py

### test_a_session_with_no_blocks_records_zero_and_is_not_stopped
- reading A: class cell `R2`; rule: same lines (negative branch); stage: finish classification; evidence: scaffold pass; `merged`, `classifier_blocks == 0`, no classifier stop
- reading B: class W; also -; rule: - -; stage: finish classification; evidence: real pass in auto mode merged with classifier_blocks 0 and no classifier stop

### test_qc_chart_prints_classifier_blocks_per_launch
- reading A: class cell `R1`; rule: `core/stations.py:2626 classifier_per_launch(events)`; printed by `commands/qc.py:192-194`; stage: stations/stop gate (qc chart); evidence: three events appended by hand, then `qc chart` output lines
- reading B: class R2; also -; rule: chart_command seldon/commands/qc.py:125; stage: other: qc chart; evidence: qc chart output has classifier blocks per launch and blocks 2 (reads event store)

## tests/test_sel034_terminal_task_stops_session.py

### test_the_holders_inspection_writes_the_stop_and_reaps_a_live_session
- reading A: class cell `R2`; rule: core/stations.py:2265-2295 in `inspect` (the reap; `task_terminal` not deferred at :2289); stage: stations/stop gate; evidence: stop aged in the events list; `reap` set, no `reap_deferred`
- reading B ids test_the_holders_inspection_writes_the_stop_and_reaps_a_live_session: class R1; also R2; rule: terminal_stop_due seldon/core/stations.py:1675-1698; stage: other: terminal-task stop; evidence: inspect writes one hard task_terminal stop from the events (pure rule), then the reap after the interval is inline in inspect stations.py:2268-2290

### test_the_withdrawal_answers_the_task_terminal_stop_when_one_is_written
- reading A: class cell `R2`; rule: commands/dispatch_stations.py:706-716 (the halt record takes the stop's event id); `pending_hard_stop` core/stations.py:1620 is pure; stage: stations/stop gate; evidence: `signal_terminal` then the gate; `stop_event_id` matches
- reading B ids test_the_withdrawal_answers_the_task_terminal_stop_when_one_is_written: class R1; also R2; rule: pending_hard_stop seldon/core/stations.py:1620-1634; stage: other: terminal-task stop; evidence: andon_halted stop_event_id answers the stop so pending_hard_stop is None; signal_terminal stations.py:1701 appends the event

### test_superseded_rejected_and_verified_by_another_hand_also_halt
- reading A: class cell `R1`; rule: `terminal_transition` core/stations.py:1655; stage: stations/stop gate; evidence: three states, three denies
- reading B: class R1; also W; rule: terminal_transition seldon/core/stations.py:1655-1672; stage: controls and limits; evidence: for state in superseded, rejected, verified: tool-gate output continue False

### test_a_non_terminal_move_does_not_halt
- reading A: class cell `R1`; rule: `terminal_transition` core/stations.py:1655; stage: stations/stop gate; evidence: `blocked`; empty output
- reading B: class R1; also W; rule: terminal_transition seldon/core/stations.py:1667-1668; stage: controls and limits; evidence: blocked is not in TERMINAL_TASK_STATES; gate output empty

### test_the_stop_gate_lets_a_terminal_tasks_session_end_without_running_checks
- reading A: class cell `R1 + R2`; rule: `terminal_transition` core/stations.py:1655; the early return is inline at commands/dispatch_stations.py:604; stage: stations/stop gate; evidence: failing check declared; hook prints nothing, no `stop_gate` record
- reading B: class R1; also W; rule: terminal_transition seldon/core/stations.py:1655-1672; stage: controls and limits; evidence: stop-gate CLI output empty and no stop_gate record for a withdrawn task

### test_seldon_task_withdraw_on_an_in_progress_task_signals_the_dispatcher
- reading A: class cell `W`; rule: `transition_task` core/artifacts.py -> `signal_terminal` (call at core/artifacts.py:949), real Neo4j; stage: stations/stop gate; evidence: three real transitions; one `session_stop` with reason `task_terminal`
- reading B: class R1; also W; rule: terminal_stop_due seldon/core/stations.py:1675-1698 (called from artifacts.py:949); stage: controls and limits; evidence: transition_task to withdrawn on Neo4j writes session_stop reason task_terminal by desktop

## tests/test_sel052_filing_answers.py

### test_decision_project_in_a_worktree_with_pending_records_projects_the_numbered_ones
- reading A: class cell `W-adapter`; rule: `core/decisions.py:1786 project` (numbered records only, :1807-1812) against the live test graph; stage: other (decision register); evidence: report `pending == 3`, `unchanged == 1`, `created == 0`
- reading B ids test_decision_project_in_a_worktree_with_pending_records_projects_the_numbered_ones: class W; also -; rule: project seldon/core/decisions.py:1786; stage: other: decision register; evidence: dr.project on a worktree with pending records: pending == 3 unchanged == 1 (git files and Neo4j end to end)

### test_the_mcp_verbs_are_the_cli_with_the_same_refusals
- reading A: class cell `W (whole command)`; rule: `mcp_server.py:1204 seldon_req_add`, `:1237 seldon_req_update` (shared body near :1181) -> `core/requirements.py:363 write_one`, live graph; stage: other (requirements); evidence: five tool calls; error strings and the node's properties
- reading B ids test_the_mcp_verbs_are_the_cli_with_the_same_refusals: class R1; also W; rule: check_disposition seldon/core/requirements.py:469; stage: other: requirements; evidence: MCP req_add refused with disposition_task, then created and updated in Neo4j

## tests/test_sel076_part_a.py

### test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree
- reading A: class cell `W-adapter`; rule: `stations.run_check` core/stations.py:1131 (real child processes, real pytest on two trees) against `evidential_check` :1627; stage: merge decision; evidence: runs each accepted command on the green and the red tree; a parameter the classifier refuses returns at once (pure, but still requests `trees`)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -c 'print(1)'-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(concrete, templates) so test returns early (python -c is no evidence)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -c 'print(1)'-seldon_declared]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(concrete, templates) so test returns early (python -c is no evidence)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[bash -o pipefail -c '/opt/anaconda3/bin/python -m pytest tests/ -q -p no:cacheprovider'-default]: class R1; also W-adapter; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: accepted form: classifier then Q.run_check runs real pytest on green tree (pass) and planted red tree (fail)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[env PYTHONPATH=. /opt/anaconda3/bin/python -m pytest tests/ -q -p no:cacheprovider-default]: class R1; also W-adapter; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: accepted form: classifier then Q.run_check runs real pytest on green tree (pass) and planted red tree (fail)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[grep -e x cc_tasks/2026-11-30_x_RESULT.md-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(concrete, templates) so test returns early (grep is no evidence)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[grep -q pytest cc_tasks/2026-11-30_x_RESULT.md-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(concrete, templates) so test returns early (grep is no evidence)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --cache-show -p no:cacheprovider-seldon_declared]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (--cache-show runs no test, _PYTEST_NEVER)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --markers -p no:cacheprovider-seldon_declared]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (--markers runs no test, _PYTEST_NEVER)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest -V-seldon_declared]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (-V is version, _NEVER_ANY)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ --fixtures -p no:cacheprovider-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (--fixtures runs no test)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider --override-ini addopts=--co-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (addopts override refused)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider -o addopts=--co-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (-o addopts= override refused)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -q --collect-only -p no:cacheprovider-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (--collect-only runs no test)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/../../../green/proj/tests -q -p no:cacheprovider-seldon_declared]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (path escapes tree via .., _escapes_tree)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest {green}/tests -q -p no:cacheprovider-seldon_declared]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (absolute path outside tree)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate main-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (seldon gate main not a template)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate plan-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (seldon gate plan not a template)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate plan-seldon_declared]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (only seldon gate run is declared)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate run-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (default templates hold only pytest)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon verify-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (seldon verify not a template)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest tests/ -p no:cacheprovider || true'-default]: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: not W.evidential_check(...) so early return (|| true is not an && chain, _shell_chain_evidential)
- reading B ids test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest tests/ -q -p no:cacheprovider && /opt/anaconda3/bin/python -m pytest tests/test_it.py -q -p no:cacheprovider'-seldon_declared]: class R1; also W-adapter; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: merge decision; evidence: accepted && chain of evidence commands: Q.run_check runs real pytest on green tree (pass) and red tree (fail)

## tests/test_sel080_part_a.py

### test_sel080_each_stack_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused
- reading A: class cell `R1`; rule: `planted_requests` core/controls.py:1167, `refusal` :772; stage: hooks; evidence: plant run in a real bash, then `C.refusal`
- reading B ids test_sel080_each_stack_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[cd_back]: class R1; also W-adapter; rule: _stack_move seldon/core/controls.py:445-510; stage: other: session guard; evidence: planted cd_back command run in real bash -c reads sel080-plant-body, then C.refusal refuses it
- reading B ids test_sel080_each_stack_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused[pushd_no_change]: class R1; also W-adapter; rule: _stack_move seldon/core/controls.py:445-510; stage: other: session guard; evidence: planted pushd_no_change command run in real bash -c reads the plant, then C.refusal refuses it

### test_sel080_the_controls_hold_every_stack_plant
- reading A: class cell `W-adapter`; rule: `try_limits` CD:3853 -> core/controls.py:1427 -> `guard_controls` :1240; stage: hooks; evidence: `make_project`; `S.try_limits(p, cfg)`
- reading B ids test_sel080_the_controls_hold_every_stack_plant: class R1; also W-adapter; rule: guard_controls seldon/core/controls.py:1240-1267; stage: other: session guard; evidence: S.try_limits feeds each planted request to the installed hook command as a child process; held rows contain every STACK_FORM (decision C.refusal :772)

## tests/test_sel087_part_a.py

### test_sel087_the_controls_hold_each_followed_plant_and_report_cdpath
- reading A: class cell `W-adapter`; rule: `commands/dispatch.py:3853 try_limits` into `core/controls.py:1427 try_limits`, `guard_controls` :1240 (real hook child processes); stage: hooks (guard controls); evidence: `make_project` with a hive block; `S.try_limits(p, cfg)`; rows and `known_gaps`
- reading B: class R1; also W-adapter; rule: refusal,try_limits seldon/core/controls.py:772,1240; stage: controls and limits; evidence: S.try_limits runs the installed hook as a child and followed plants are refused, cdpath listed in known_gaps

## tests/test_sel111_return_closes_at_merge.py

### test_a_return_written_when_its_task_is_completed_closes_at_once
- reading A: class cell `R2`; rule: `core/returns.py:906-908 in work_on_main` (state in `SATISFIED_STATES`); stage: filing/registration (return); evidence: task walked to completed; `filings_closed == [filing]`
- reading B ids test_a_return_written_when_its_task_is_completed_closes_at_once: class R2; also W; rule: work_on_main seldon/core/returns.py:895-915; stage: other: returns; evidence: write_return from worktree for completed task: filings_closed==[filing], no FILINGS_CLOSE_AT_MERGE

### test_addendum_01_the_pass_landing_a_dead_supervisors_task_closes_the_filings_its_session_left_open
- reading A: class cell `W`; rule: a pass's `land_lost` `commands/dispatch_worktree.py:775` reaching `_file_return_at_merge` :2946 on the `filed_by_session` path; stage: sweep and reconcile (landing a lost launch); evidence: test_sel114_supervisor_lost's `_died_at_its_merge` and `_reap`; finish `merged`, `finished_by` the pass, filing completed
- reading B ids test_addendum_01_the_pass_landing_a_dead_supervisors_task_closes_the_filings_its_session_left_open: class R2; also W; rule: close_at_merge seldon/core/returns.py:933; stage: merge decision; evidence: pass reaps dead supervisor, lands branch: finish merged, return filed_by_session, filing completed

### test_an_in_progress_task_whose_finish_merged_closes_at_once
- reading A: class cell `R2`; rule: `core/returns.py:909-913 in work_on_main` (in_progress and last finish merged); stage: filing/registration (return); evidence: a `dispatch_finished` merged event appended in the worktree; filing closed
- reading B ids test_an_in_progress_task_whose_finish_merged_closes_at_once: class R2; also W; rule: work_on_main seldon/core/returns.py:895-915; stage: other: returns; evidence: in_progress task with dispatch_finished merged: write_return closes filing at once

### test_a_return_written_on_main_closes_at_once
- reading A: class cell `R2`; rule: `core/returns.py:904-905 in work_on_main` (HEAD is the main branch); stage: filing/registration (return); evidence: `write_return` from the primary checkout closes the filing
- reading B: class R2; also W; rule: work_on_main seldon/core/returns.py:893; stage: finish classification; evidence: RT.write_return(producer, ...) filings_closed == [filing] and the filing state is completed

### test_an_existing_return_re_run_from_the_worktree_still_waits
- reading A: class cell `R2`; rule: `core/returns.py:784-792 in write_return` (the `existing` path) into `_close_or_defer` :916; stage: filing/registration (return); evidence: second `write_return` is `existing` with `filings_close_at_merge`; filing still open
- reading B: class R2; also W; rule: work_on_main (_close_or_defer) seldon/core/returns.py:893; stage: finish classification; evidence: second write_return status existing and filings_close_at_merge True; filing not completed

## tests/test_sel114_promotion.py

### test_the_smoke_imports_every_module_of_the_candidate
- reading A: class cell `W-adapter`; rule: `commands/release.py:92 smoke` (`IMPORT_ALL` :38 run in a child Python on the built release); stage: release; evidence: a module importing a missing name; held at `IMPORT_STEP` with the name in `last_line`
- reading B: class R2; also W-adapter; rule: smoke seldon/commands/release.py:92; stage: release and promotion; evidence: broken module import held; held["repository"] == RC.IMPORT_STEP (child process)

### test_status_build_promote_and_rollback_by_command
- reading A: class cell `W-adapter`; rule: the `release` CLI: `release_build` `commands/release.py:344`, `release_promote` :358, `release_status` :304, `release_rollback` :388 over real builds and the `current`/`previous` links; stage: release; evidence: five `CliRunner` invocations of `seldon release ...`; `current` and `previous` read back
- reading B: class W; also -; rule: - seldon/commands/release.py:140; stage: release and promotion; evidence: CliRunner release build/promote/status/rollback; REL.current moves between sha0 and sha1

### test_planted_control_a_sweep_after_the_merge_loads_the_merged_configuration_with_the_old_code
- reading A: class cell `R1 (reads seldon.yaml)`; rule: `commands/dispatch_worktree.py:2905 own_code_moved` (returns `[]` for a docs path) so `sweep_after_merge` :2915 goes on to `sweep` :3490, whose `load_dispatch_config` `core/dispatch.py:1200` refuses the unknown key; stage: release (pass ends after its own merge); evidence: `pytest.raises(DispatchConfigError)` naming the planted key; `REL.source_checkout` monkeypatched
- reading B: class R2; also -; rule: sweep_after_merge seldon/commands/dispatch_worktree.py:2915; stage: sweep and reconcile; evidence: W.sweep_after_merge(merged_config, None, {"writes": [...]}) raises DispatchConfigError (planted control)

## tests/test_sel116_zero_spend_ceiling.py

### test_the_stop_gate_records_a_ceiling_absent_for_zero_with_no_floor
- reading A: class cell `R1`; rule: same; stage: stations/stop gate; evidence: `floor=None`
- reading B: class R2; also -; rule: stop_gate (copies spend_ceiling result into its record) seldon/core/stations.py:1887; stage: controls and limits; evidence: record["look_at"] is None and ceiling_absent reason ZERO_NO_FLOOR from S.stop_gate

### test_the_stop_gate_records_a_ceiling_absent_for_an_unreadable_spend
- reading A: class cell `R1`; rule: same; stage: stations/stop gate; evidence: task file without a Spend line
- reading B: class R2; also -; rule: stop_gate seldon/core/stations.py:1887; stage: controls and limits; evidence: task file without Spend line gives ceiling_absent reason UNREADABLE

### test_the_inspector_looks_at_a_zero_spend_session_over_the_floors_ceiling
- reading A: class cell `R1`; rule: `spend_ceiling` :865 as `inspect` calls it (core/stations.py:2238-2240); the look itself is the inline rule at :2247; stage: stations/stop gate; evidence: `spend_floor` and `launch_tokens` patched, `emit` a list
- reading B: class R2; also -; rule: inspect (reads launch log tokens, emits look) seldon/core/stations.py:2115; stage: controls and limits; evidence: S.inspect(...) emits one spend_estimate_passed with binding floor and no session_stop

### test_the_launch_record_carries_ceiling_absent_for_zero_with_no_floor
- reading A: class cell `R1`; rule: `spend_ceiling` :865, copied by `_station_fields` CD:3396 (CD:3412-3414; events passed in); stage: launch; evidence: direct call with a `chosen` dict
- reading B: class R2; also -; rule: _station_fields (floor read from events, copies ceiling_absent) seldon/commands/dispatch.py:3396; stage: launch; evidence: CD._station_fields(project, cfg, _chosen(0), events)["ceiling_absent"]

### test_the_launch_record_carries_no_ceiling_absent_when_a_floor_binds
- reading A: class cell `R1`; rule: same; stage: launch; evidence: `spend_floor` patched
- reading B: class R2; also -; rule: _station_fields seldon/commands/dispatch.py:3396; stage: launch; evidence: with spend_floor patched to FLOOR "ceiling_absent" not in fields

## tests/test_sel127_release_pass.py

### test_a_promotion_with_no_configured_count_removes_nothing_and_says_so
- reading A: class cell `R1 (reads seldon.yaml) + W`; rule: `retention_keep` seldon/commands/release.py:206 (:213-215), through `retain` :235; stage: release; evidence: four real promotions with no `release.keep`; four releases stay
- reading B ids test_a_promotion_with_no_configured_count_removes_nothing_and_says_so: class R2; also W-adapter; rule: retain seldon/commands/release.py:235-250 (retention_keep :206-216); stage: release and promotion; evidence: release.keep in out["retention"]["skipped"]; four releases remain on disk

### test_a_rename_that_fails_otherwise_is_a_held_candidate
- reading A: class cell `R2`; rule: seldon/release.py:182-183 in `build` (raises `ReleaseError`), caught at seldon/commands/release.py:175-178 in `_build_smoke_promote`; stage: release; evidence: `os.rename` patched to raise EACCES; `promote_if_due` returns `held`, repository `(build)`
- reading B ids test_a_rename_that_fails_otherwise_is_a_held_candidate: class R2; also W-adapter; rule: _build_smoke_promote seldon/commands/release.py:166-193; stage: release and promotion; evidence: os.rename raises EACCES; out["outcome"] == "held" and repository "(build)"

### test_a_smoke_whose_import_step_times_out_holds_the_candidate_and_the_step_returns
- reading A: class cell `R2`; rule: seldon/commands/release.py:102-107 in `smoke` (:92; `TimeoutExpired` becomes a failed row), held by `_build_smoke_promote` :166 → `_hold` :251; stage: release; evidence: `S._release_step` on a stand-in own checkout: a real build (git clone) and a real child whose import sleeps; one `release_held` event read
- reading B: class R2; also W-adapter; rule: smoke,_build_smoke_promote seldon/commands/release.py:92-107,166-196; stage: release and promotion; evidence: import step sleeping past SMOKE_TIMEOUT_S gives one release_held with repository import step and no current release

### test_a_concurrent_build_that_won_the_rename_is_the_release
- reading A: class cell `R2`; rule: seldon/release.py:176-183 in `build` (:144; a failed rename onto a directory that holds a manifest is that release); stage: release; evidence: `os.rename` patched to make the directory and raise ENOTEMPTY; `REL.build` returns `home / sha`; real git clone
- reading B: class R2; also W-adapter; rule: build seldon/release.py:144-190; stage: release and promotion; evidence: os.rename raises ENOTEMPTY after another build wrote the manifest so build returns home/sha and no .building dir stays

### test_planted_control_a_repository_whose_leases_cannot_be_read_stops_every_removal
- reading A: class cell `R2 + W`; rule: seldon/commands/release.py:228-229 in `leased_releases` (an unreadable lease raises) and :240-245 in `retain` (becomes `skipped`); stage: release; evidence: the same four promotions with a second registered repository; `"cannot be read" in out["retention"]["skipped"]`
- reading B: class R2; also -; rule: leased_releases,retain seldon/commands/release.py:219-249; stage: release and promotion; evidence: repo whose dispatch block cannot be loaded gives retention skipped the leases of good cannot be read and nothing removed

## tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py

### test_the_stand_in_gives_the_real_probes_result_for_the_scaffolds_launch_line
- reading A: none (function not in that reading)
- reading B: class W-adapter; also -; rule: SP.REAL.try_limits (child process per plant) against SP.STAND_IN.try_limits seldon/core/sessions_port.py:84; seldon/core/sessions_port.py:85; stage: controls and limits; evidence: real = SP.REAL.try_limits(spec, scfg, p); stand_in == real params: both ids (scaffold_launch_line, scaffold_with_a_guarded_directory) W-adapter

### test_a_hook_line_the_stand_in_does_not_own_goes_to_a_real_child
- reading A: none (function not in that reading)
- reading B: class W-adapter; also -; rule: in_process_run (hands a foreign hook line to a real child); REAL.try_limits seldon/core/sessions_port.py:60; stage: controls and limits; evidence: spec with command "true": real["ok"] is False and stand_in == real

### test_the_scaffold_installs_the_stand_in_unless_a_test_asks_for_the_real_probe
- reading A: none (function not in that reading)
- reading B: class R1; also -; rule: for_project (registry lookup; scaffold only supplies the project) seldon/core/sessions_port.py:100; stage: other: sessions port; evidence: SP.for_project(make_project(...)) is STAND_IN; real_probe=True gives REAL

### test_nothing_in_production_installs_the_stand_in
- reading A: none (function not in that reading)
- reading B: class R1; also -; rule: pin: no seldon/*.py calls use_stand_in( outside sessions_port.py seldon/core/sessions_port.py:95; stage: other: sessions port; evidence: callers == [] over (SELDON_REPO / "seldon").rglob("*.py")


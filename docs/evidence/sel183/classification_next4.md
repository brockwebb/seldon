# SEL-183 Part B step 2, files 2–5: where each test's rule lives today

2026-12-07. This covers the four scaffold files that cost the most test-seconds after `test_dispatch_launch`. Method: I read each test, then the code it reaches in the worktree checkout (`seldon/core/dispatch.py`, `seldon/commands/dispatch.py`, `seldon/commands/dispatch_worktree.py`, `seldon/core/{worktree,optimistic,edge_writes,gate_record,hive,controls}.py`), and classified it by its primary claim (its name or docstring). The per-test seconds come from `data/top5_per_test_seconds_sel172_junit.md`. Written by a subagent of the SEL-183 session. Nothing was run.

Classes: **R1** means the rule is already pure (it does no git, file, DB, process or clock I/O, or it only takes such facts as arguments). **R2** means the rule sits inline in an effectful function and needs extracting. **W** means the test checks wiring and stays a whole-pass test. **W-adapter** means the test checks the behaviour of one real adapter.

## 1. tests/test_dispatch_parallel.py (15 tests, 889 s)

| test | s | class | where the rule lives | note |
|---|---|---|---|---|
| test_overlapping_tasks_serialize[two_neo4j_tasks] | 114.6 | R1 | `core.dispatch.plan_launches` :694 (overlap branch :786-797), `touches_overlap` :678 | Primary claim: the second task "waits (overlap) on …". Secondary: a's end comes before b's start, and both complete (W). |
| test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones | 91.4 | R1 | `core.dispatch.plan_launches` :776-785 (`exclusive_waits`), :786-788 (`exclusive`) | Secondary: x runs in a worktree and the marks are ordered (W). |
| test_main_moving_under_the_write_set_reruns_the_gate[green] | 80.5 | R2 | `commands/dispatch_worktree.py:2200-2219 in _merge` | Would become `regate_needed(moved, writes, union, gate_command) -> none / regate / regate_unavailable`. Secondary: the gate log exists and the merged text is right (W). |
| test_a_duplicate_event_id_in_a_union_file_is_merge_blocked | 74.6 | R1 | `core.worktree.check_union_text` :381; the call is `union_bad` in `_merge` :2122-2131, block at :2221-2223 | `union_bad` reads blobs with `git show`; the verdict itself is pure. |
| test_a_conflicting_rebase_ends_merge_blocked_with_an_issue | 72.6 | W | `_merge` :2202-2205 calls `WT.rebase` :318 | The claim spans a real rebase conflict, the abort leaving a clean tree, an Issue in the graph and main not moving. |
| test_a_supervisor_killed_alone_has_its_orphaned_session_terminated | 63.6 | W | `dispatch_worktree._reap_stale` :572, `_terminate_orphaned_session` :848 | Real SIGKILL, flock probe and killpg. |
| test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge | 62.1 | W | (`plan_launches` decides "launch 2") | Real overlap through a rendezvous, two merges, branches kept, main pushed. |
| test_union_merge_of_two_event_appends_is_valid | 60.5 | W-adapter | git `merge=union` driver plus `check_union_text` | Checks git's union merge of the event store. |
| test_status_shows_a_running_worktree_and_why_the_next_task_waits | 55.7 | W | status render `commands/dispatch.py:941` (lease alive); c6 from `plan_launches` through `dispatch_worktree._plan`/`_apply_plan` :522-540 | The "(alive)" half needs a live holder. The wait-reason half is R1 (`plan_launches`). |
| test_overlapping_tasks_serialize[overlapping_paths] | 54.0 | R1 | `plan_launches` :694, `globs_may_overlap` :646 | Same as the neo4j case. |
| test_main_moving_under_the_write_set_reruns_the_gate[red] | 49.1 | R2 | `dispatch_worktree.py:2209-2219 in _merge` | Red path: `regate_red` with the overlap files. |
| test_a_killed_supervisor_is_marked_by_the_next_pass_and_its_worktree_kept | 49.0 | W | `_reap_stale` :572-641 (`holder_gone` vs `released_unfinished` at :599) | Primary claim is detecting a killed process. The :599 choice is a one-line R2. |
| test_a_busy_shared_ledger_does_not_cost_a_merge_attempt | 41.8 | R2 | `dispatch_worktree.py:2305-2312 in _merge` | Would become `main_move(arrived, union_files, shared_paths) -> rebase_in_lease / new_round`. The same rule is duplicated in `_regate_unchanged` :3790-3798. |
| test_an_unparseable_declaration_refuses_with_the_grammar_and_status_shows_waits | 19.4 | R1 (reads the task file) | `core.dispatch.parse_concurrency` :566, through `evaluate` c10 :3396-3417 | Secondary: `status --json` row (W). |
| test_the_wait_reads_a_holder_that_died_holding_its_lease_as_dead_and_a_release_as_not | 0.4 | W-adapter | `D.worktree_leases` :2859 / `flock_held` :2827 | Tests the test's own helper `_dead_holders`. Not a scaffold test. |

Counts: R1 5 / 354.0 s; R2 3 / 171.4 s; W 5 / 303.0 s; W-adapter 2 / 60.9 s.

## 2. tests/test_sel054_identity_and_controls.py (21 tests, 616 s)

| test | s | class | where the rule lives | note |
|---|---|---|---|---|
| test_a_failed_control_refuses_every_launch_and_is_recorded_once | 188.1 | R2 | `commands/dispatch.py:3886-3931 in _controls_gate`; record-once `:3880-3883 in _record_limits` | Would become `controls_verdict(state, fingerprint) -> try / admit / refuse_untried / refuse_failed` and `limits_record_due(prior, out)`. The cost is the real hook plants (`CT.try_limits`) run on every pass. Secondary: launches resume once the limits hold (W). |
| test_the_controls_command_prints_each_limit_and_exits_nonzero_on_a_failure | 140.7 | W | `dispatch_controls` :4010-4042 | CLI output and exit code. Runs the real plants twice. The verdict-word mapping :4027-4030 is a small R2. |
| test_a_guard_whose_path_never_reaches_the_hook_fails_its_control | 118.2 | W | `_session_settings` :3043 → `CT.guard_controls` :1240 (real hook subprocess) | The control of the control: launch line to hook. The aggregation `CT.try_limits` :1427 / `_went_wrong` :1389 is pure. |
| test_every_installed_limit_refuses_its_planted_request | 79.3 | W-adapter | `core.controls.try_limits` :1427 → `guard_controls` :1240, `network_controls` :1358 | Contract test of the real `tool-gate` hook. |
| test_a_dispatched_session_gets_its_minted_token_in_its_environment_and_nowhere_else | 59.6 | W | `_hive_env` :3992, `H.session_env`, `H.record` | The child's env, the store and the log text. |
| test_the_guard_lets_every_other_call_through | 4.5 | R1 | `core.controls.refusal` :772 (via in-process `tool-gate` CLI) | Path resolution touches the filesystem (realpath). `make_project` is only there to provide a directory. |
| test_the_launch_line_writes_no_file_path_rule_so_fac31s_syntax_failure_cannot_reach_it | 4.1 | R1 (reads seldon.yaml) | `core.dispatch._load_allow` :1429 via `load_dispatch_config` :1200 | `make_project` only supplies the config. |
| test_the_tool_gate_carries_every_guarded_path_on_its_own_command_line | 3.2 | R1 | `commands.dispatch._session_settings` :3043, `core.controls.guard_paths` :221 | Pure but lives in the commands module. `release.hook_argv` reads `release.running()`. |
| test_a_relative_secrets_dir_is_refused_at_load | 2.9 | R1 (reads seldon.yaml) | `core.hive.load_hive` :144 (:166-168) | |
| test_the_notices_hook_goes_on_every_launch_line_as_a_post_tool_use_hook | 2.7 | R1 | `commands.dispatch._session_settings` :3079-3083 | As above. |
| test_hive_and_guard_are_absent_unless_declared | 2.7 | R1 (reads seldon.yaml) | `load_dispatch_config` :1200 → `hive.load_hive` :144, `controls.load_guard` :206 | |
| test_the_guard_refuses_a_call_that_names_a_guarded_path[Grep] | 2.6 | R1 | `core.controls.refusal` :772 | |
| test_the_guard_refuses_a_call_that_names_a_guarded_path[Bash] | 2.5 | R1 | `core.controls.refusal` :772 (`command_paths` :662) | |
| test_the_guard_refuses_a_call_that_names_a_guarded_path[Read] | 2.4 | R1 | `core.controls.refusal` :772 | |
| test_the_guard_refuses_a_call_that_names_a_guarded_path[Edit] | 2.1 | R1 | `core.controls.refusal` :772 | |
| test_the_mint_runs_outside_the_session_and_its_token_is_never_recorded | 0.2 | R1 | `core.hive._parse` :207, `session_env` :225, `record` :232 | `mint` :178 runs a subprocess (adapter). The claim "never recorded" is `record`'s. |
| test_a_mint_that_prints_more_than_a_token_is_refused_not_guessed | 0.1 | R1 | `core.hive._parse` :207 | |
| test_a_failed_mint_is_recorded_and_gives_the_session_no_token | 0.1 | R2 | `core/hive.py:193-199 in mint` | Would become `mint_result(returncode, stdout, stderr)`. Already cheap. |
| test_no_mint_configured_mints_nothing | 0.1 | R1 | `core.hive.mint` :184-185 (returns before any I/O) | |
| test_the_band_stops_its_planted_session | 0.0 | R1 | `core.controls.spend_control` :1320 | Inspector over planted numbers, in-process. |
| test_a_home_relative_spelling_is_refused_too | 0.0 | R1 | `core.controls.refusal` :772 | |

Counts: R1 15 / 30.1 s; R2 2 / 188.2 s; W 3 / 318.5 s; W-adapter 1 / 79.3 s.

## 3. tests/test_sel098_kept_hold.py (13 tests, 442 s)

| test | s | class | where the rule lives | note |
|---|---|---|---|---|
| test_a_waiting_merge_proceeds_as_soon_as_the_holder_ends | 196.7 | W | `_kept_hold` :2374 in `_merge` :2181-2187 → `OP.KeptHold.wait` | A graph change made by the test is seen by a supervisor's re-measure across processes. The rule is already tested pure (below). |
| test_a_merge_meeting_a_held_path_waits_then_proceeds_and_records_the_lapse | 155.5 | W | `_merge` :2181-2187, merge record :2357-2359 | Wiring of `KeptHold` into the round and the finish record. Repeats the pure tests' rule. |
| test_the_holders_redrive_goes_first_among_launches | 80.2 | R1 | `core.dispatch.fifo` :3549 with `first` from `core.optimistic.redrive_first` :326 (optimistic) / `core.dispatch.finished_first` :3568 (declared); `plan_launches` for exclusivity | `redrive_first` measures branches with git. `finished_first` takes `branch_exists` as an argument. The wiring is `commands/dispatch.py:296-312 _redrive_first`. |
| test_a_kept_branch_holds_its_non_union_paths_measured_as_the_edge_audit_measures_them | 2.4 | W-adapter | `core.edge_writes.measured_writes` :95 (git merge-base/diff), `optimistic.held_paths` :294 | Measurement on real git. Not a scaffold test. |
| test_an_ended_holder_holds_nothing[rejected] | 1.8 | R2 | `core/optimistic.py:306-316 in held_paths` | Would become `holds(candidates, measurements, states, union_of)`. `held_paths` interleaves `measured_writes` (git) with the ended-state filter. |
| test_an_ended_holder_holds_nothing[verified] | 1.4 | R2 | same | |
| test_an_ended_holder_holds_nothing[completed] | 1.4 | R2 | same | |
| test_an_ended_holder_holds_nothing[superseded] | 1.1 | R2 | same | |
| test_an_ended_holder_holds_nothing[withdrawn] | 0.9 | R2 | same | |
| test_a_holder_that_landed_or_whose_branch_is_gone_holds_nothing | 0.9 | R2 | `held_paths` :306-316 | The landed half is `kept_candidates` :281 (R1). The branch-gone half is the `rev-parse` in `measured_writes` :111 (adapter). |
| test_a_merge_meeting_a_held_path_waits_until_the_hold_is_gone | 0.1 | R1 | `core.optimistic.KeptHold.wait` :356, `meets` :319 | Injected clock and sleep. |
| test_a_merge_proceeds_after_kept_hold_s_and_records_the_lapse_with_the_paths | 0.0 | R1 | `KeptHold.wait` :356, `record` :384 | |
| test_a_merge_with_no_common_path_or_only_a_union_ledger_in_common_is_not_held | 0.0 | R1 | `optimistic.meets` :319, `edge_writes.non_union` :126 | |

Counts: R1 4 / 80.3 s; R2 6 / 7.5 s; W 2 / 352.2 s; W-adapter 1 / 2.4 s.

## 4. tests/test_sel024_gate_record.py (24 tests, 415 s)

| test | s | class | where the rule lives | note |
|---|---|---|---|---|
| test_fixture_a_regate_whose_gate_outlasts_lock_wait_does_not_refuse_a_concurrent_filing | 69.3 | W | `record_ready_under_lock` :2550, `record_pending` :2576, `record_pass` :2454 | Ordering across the filing lock with a concurrent thread. Secondary R2: the pending decision at :2556-2573. |
| test_fixture_a_tip_without_a_record_is_refused[fail-recorded_fail] | 63.6 | R2 | `commands/dispatch_worktree.py:2521-2547 in _ensure_record` | Would become `record_verdict(cov_before, run_row, dirt, cov_after, run_record, last) -> ok / refusal(reason)`. Secondary: nothing on main, and the "MERGE BLOCKED" line (W). |
| test_fixture_branch_line_discard_merges_the_recorded_commit_and_no_line | 62.5 | W | `record_pass` :2491-2495 (`branch_line: discard`), `GR.coverage` with `read` lines | What reaches main: the judged commit, and no ledger line. |
| test_no_declaration_merges_as_today | 60.3 | R2 | `dispatch_worktree.py:2238-2245 in _merge` (`if gr:`) | A negative control over a trivial branch. It could be kept as a W baseline instead. |
| test_fixture_a_tip_with_a_record_merges | 58.7 | W | `_ensure_record` :2521 → `record_pass` :2454 → `GR.commit_ledger` :325 | The ledger line is committed on the branch and lands on main, and the main diff is right. The verdict part is the R2 above. |
| test_fixture_a_gate_with_ruff_absent_is_gate_unrunnable_and_opens_a_huddle | 35.7 | R2 | `record_pass` :2486-2489 and :2503-2510 (unrunnable → no commit, huddle); `_ensure_record` :2533-2534 | Would become part of `record_verdict` plus `huddle_for(row)`. |
| test_fixture_a_tip_without_a_record_is_refused[none-no_line] | 35.5 | R2 | `_ensure_record` :2541-2544 | As for `[fail]`. |
| test_a_malformed_declaration_refuses_at_load[bad7-branch_line] | 4.0 | R1 (reads seldon.yaml) | `core.gate_record.parse` :115 via `load_dispatch_config` :1200 | `GR.parse` alone covers it. `make_project` only feeds the load half. |
| test_a_malformed_declaration_refuses_at_load[bad1-missing] | 3.4 | R1 (reads seldon.yaml) | same | |
| test_a_malformed_declaration_refuses_at_load[bad2-repository-relative] | 3.2 | R1 (reads seldon.yaml) | same | |
| test_a_malformed_declaration_refuses_at_load[bad5-unrunnable_exits] | 3.0 | R1 (reads seldon.yaml) | same | |
| test_a_declaration_loads_and_parses_again_unchanged | 2.7 | R1 (reads seldon.yaml) | `GR.parse` :115 | |
| test_a_malformed_declaration_refuses_at_load[bad3-positive] | 2.4 | R1 (reads seldon.yaml) | same | |
| test_a_malformed_declaration_refuses_at_load[yes-mapping] | 2.4 | R1 (reads seldon.yaml) | same | |
| test_a_malformed_declaration_refuses_at_load[bad4-requires] | 2.2 | R1 (reads seldon.yaml) | same | |
| test_a_malformed_declaration_refuses_at_load[bad6-unknown] | 2.2 | R1 (reads seldon.yaml) | same | |
| test_declared_tree_paths_scope_what_a_pass_covers | 1.0 | R2 | `core/gate_record.py:245-258 in coverage` | Would become `covers(lines, diff_of, ledger, tree_paths, housekeeping)`. Git reads are `ledger_lines` :183 and `tree_differences` :219. Real git repo, no scaffold. |
| test_a_pass_line_covers_the_commit_it_names_and_the_ledger_commit_on_top | 0.9 | R2 | same | |
| test_a_newer_fail_for_the_same_tree_is_not_a_pass | 0.7 | R2 | same (newest line decides, :247) | |
| test_a_line_naming_an_unknown_commit_covers_nothing | 0.6 | R2 | same (`diff is None` → skip, :249) | Relies on `git diff` failing on an unknown commit (adapter fact). |
| test_a_code_change_after_the_record_is_a_tree_nobody_recorded | 0.6 | R2 | same | |
| test_a_missing_module_and_a_declared_exit_are_unrunnable | 0.1 | R2 | `core/gate_record.py:307-321 in run` | Would become `classify_gate_row(row, decl)`. It runs real subprocesses. |
| test_absent_or_none_asks_for_no_record | 0.1 | R1 | `GR.parse` :115 | |
| test_a_gate_with_ruff_absent_is_unrunnable_and_names_it | 0.0 | R2 | `core/gate_record.py:291-295, 318-320 in run` | The `requires` probe goes through `shutil.which` (an environment read). |

Counts: R1 10 / 25.6 s; R2 11 / 199.0 s; W 3 / 190.5 s; W-adapter 0 / 0 s.

## Overall (73 tests, 2,362.9 s)

| class | tests | s | share of s |
|---|---|---|---|
| R1 | 34 | 490.0 | 20.7 % |
| R2 | 22 | 566.1 | 24.0 % |
| W | 13 | 1,164.2 | 49.3 % |
| W-adapter | 4 | 142.6 | 6.0 % |

| file | R1 n / s | R2 n / s | W n / s | W-adapter n / s |
|---|---|---|---|---|
| test_dispatch_parallel | 5 / 354.0 | 3 / 171.4 | 5 / 303.0 | 2 / 60.9 |
| test_sel054_identity_and_controls | 15 / 30.1 | 2 / 188.2 | 3 / 318.5 | 1 / 79.3 |
| test_sel098_kept_hold | 4 / 80.3 | 6 / 7.5 | 2 / 352.2 | 1 / 2.4 |
| test_sel024_gate_record | 10 / 25.6 | 11 / 199.0 | 3 / 190.5 | 0 / 0 |

## Stages (R1 and R2 tests only, 56 tests, 1,056.1 s)

| stage | s | tests |
|---|---|---|
| eligibility (criteria, static checks) | 19.4 | unparseable declaration (c10, `parse_concurrency`) |
| launch planning (plan_launches, lanes, parallel) | 340.2 | overlapping_tasks_serialize ×2 (168.6), exclusive waits (91.4), holder's redrive goes first (80.2) |
| launch (session env/command) | 5.9 | notices hook (2.7), tool gate carries guarded paths (3.2) |
| finish classification | 0 | — |
| gate planning/recording | 224.6 | gate_record parse ×10 (25.6), coverage ×5 (3.8), `GR.run` classification ×2 (0.1), tip without record ×2 (99.1), ruff-absent huddle (35.7), no declaration (60.3) |
| merge decision | 253.6 | main moving reruns gate ×2 (129.6), duplicate event id (74.6), busy shared ledger (41.8), KeptHold pure ×3 (0.1), held_paths ×6 (7.5) |
| held/stuck alarms and streaks | 0 | — (the controls refusal joins the stuck streak, but its claim is the controls gate) |
| sweep/reconcile | 0 | — |
| release/promotion | 0 | — |
| controls/limits/identity | 212.4 | failed control refuses launches (188.1), guard refusal ×6 (14.1), hive/guard/allow config ×3 (9.7), mint ×4 (0.5), band (0.0) |

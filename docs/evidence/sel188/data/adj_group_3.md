## tests/test_disp002_breaker.py

### test_a_breaker_trip_with_the_gate_unpassed_stays_blocked
- reading A: class cell `R1 + R2`; rule: `is_green` seldon/commands/dispatch_worktree.py:3656; the routing to `classifier_breaker` and the classifier stop is seldon/commands/dispatch_worktree.py:1238-1254 in `finish_session`; stage: finish classification; evidence: one launching pass; `outcome == "classifier_breaker"`, one classifier `session_stop`, no RESULT on main
- reading B ids test_a_breaker_trip_with_the_gate_unpassed_stays_blocked: class R1; also W; rule: is_green seldon/commands/dispatch_worktree.py:3656-3660 (call 1238); stage: finish classification; evidence: outcome classifier_breaker, state blocked, no RESULT on main

## tests/test_dispatch_disk.py

### test_a_pass_launching_several_worktrees_measures_again_before_each
- reading A: class cell `R2 + W`; rule: `commands/dispatch_worktree.py:414-424 in pass_parallel` (c12 again before each later launch), `disk_recheck` :480; stage: launch planning; evidence: `D.free_bytes` replaced by a shrinking fake; one "launching" line, `disk_short` names b
- reading B ids test_a_pass_launching_several_worktrees_measures_again_before_each: class W; also -; rule: disk_state seldon/core/dispatch.py:3028; stage: eligibility; evidence: two worktree launches in one pass: only one launches the other disk_short

### test_a_shortfall_refuses_cleanly_and_names_need_free_and_path
- reading A: class cell `R1 + W`; rule: `commands/dispatch.py:2442 _refusal_lines(rows, tree)` (:2488-2493, pure), `first_refusal_reason` `core/dispatch.py:3474`; "no claim, no event, no log" is the pass; stage: eligibility (c12 disk); evidence: free faked to 1; output has `disk_short`, "need N bytes", "free 1 bytes"; store bytes unchanged; task still proposed
- reading B: class R2; also W; rule: disk_state seldon/core/dispatch.py:3028-3069; stage: eligibility; evidence: nothing eligible disk_short, log bytes unchanged, no claim, nothing launched

### test_a_shortfall_is_counted_by_the_stuck_streak
- reading A: class cell `R1`; rule: `core/dispatch.py:2523 advance_stuck`, `commands/dispatch.py:2892 _stuck_refusals(rows)`; stage: other (stuck streak); evidence: `STUCK_AFTER_PASSES_DEFAULT` passes; one `dispatch_stuck` with criterion `disk_short`
- reading B: class R1; also W; rule: advance_stuck seldon/core/dispatch.py:2523-2560; stage: standing conditions and streaks; evidence: three passes then exactly one stuck event criterion disk_short

## tests/test_friction001_registration_premises.py

### test_a_false_premise_refuses_registration_with_its_output
- reading A: class cell `R1 (reads the task file; `run` injectable) + W`; rule: `core/stations.py:2751 premises_registration_refusal`, `review_premises` :2436; "nothing created" is the order in `cc register` (`commands/cc.py:1613`); stage: filing/registration; evidence: `cc register` exits non-zero; `premise_false` with the command, "is false (exit 1)"; zero ResearchTask nodes
- reading B ids test_a_false_premise_refuses_registration_with_its_output: class R2; also W; rule: premises_registration_refusal seldon/core/stations.py:2751-2790; stage: other: registration; evidence: cc register exit nonzero naming premise_false and output; no ResearchTask created in graph

### test_an_unrunnable_premise_refuses_too
- reading A: class cell `R1 (reads the task file; runs the check as a child process by default)`; rule: `core/stations.py:2751 premises_registration_refusal`, `check_outcome` :2424; stage: filing/registration; evidence: direct call in tmp_path; "is unrunnable (exit 127)"; None with no premises
- reading B ids test_an_unrunnable_premise_refuses_too: class R2; also -; rule: premises_registration_refusal seldon/core/stations.py:2751-2790; stage: other: registration; evidence: premises_registration_refusal runs the check, exit 127 reported unrunnable

### test_true_premises_register
- reading A: class cell `R1 (reads the task file; `run` injectable) + W`; rule: `core/stations.py:2751 premises_registration_refusal` returning None; the rest is the whole `cc register`; stage: filing/registration; evidence: the named file created; exit 0 and "Registered"
- reading B: class W; also -; rule: premises_registration_refusal seldon/core/stations.py:2751; stage: other: registration; evidence: register command exit 0 and "Registered" with true premises

### test_qc_chart_prints_the_toil_reading
- reading A: class cell `R1 (reads files) + W`; rule: `core/toil.py:128 toil` with `core/reconcile.py:229 governed_paths`; the printing is `seldon qc chart` (`commands/qc.py:251 _toil`, :199); stage: other (qc toil chart); evidence: hand-made project directory (no git); `qc chart` output rows parsed
- reading B: class R1; also -; rule: toil seldon/core/toil.py:128-146; stage: other: toil measure; evidence: qc chart prints toil per week rows from the dispatch log (reads log)

## tests/test_gate_record_computed_limit.py

### test_a_pass_that_prints_nothing_for_longer_than_the_stall_interval_is_stopped_as_stalled
- reading A: class cell `W-adapter + R2`; rule: the runner's stall stop (`Q.run_check`, called at core/gate_record.py:304); the `stalled` outcome is inline at core/gate_record.py:309-314 in `run`; stage: gate record; evidence: child sleeps 20 s; stopped under 6 s as `stalled`
- reading B ids test_a_pass_that_prints_nothing_for_longer_than_the_stall_interval_is_stopped_as_stalled: class R2; also W-adapter; rule: _run_watched seldon/core/stations.py:1331-1357; stage: gate plan and record; evidence: real python child sleeps silent; outcome stalled under stall_s=1 via the age >= gap_stop_s branch inside the watcher loop; GR.run gate_record.py:276

### test_record_pass_runs_the_command_under_the_computed_limit_and_records_the_looks
- reading A: class cell `W`; rule: `record_pass` DW:2454 (calls `GR.pass_limit` at DW:2475 and `GR.run` at DW:2482); stage: gate record; evidence: `make_project`; `read_events`, `_emit` and `GR.run` patched or spied; asserts the limit passed and the events' call site
- reading B: class R1; also W; rule: pass_limit seldon/core/gate_record.py:261; stage: gate plan and record; evidence: W.record_pass passes limit hand_s 1 stop_s>=6 and emits recorded and look events

## tests/test_sel040_addendum_files_and_launch_premises.py

### test_an_addendum_still_may_not_carry_a_candidacy_header
- reading A: class cell `R1`; rule: `core/dispatch.py:195 addendum_header_refusal(text)`, called at `core/filing.py:891` before anything is written; stage: filing/registration; evidence: header inserted, `FilingError` match `ADDENDUM_CARRIES_HEADER`
- reading B ids test_an_addendum_still_may_not_carry_a_candidacy_header[**Network:** api.example.com]: class R1; also W; rule: addendum_header_refusal (decision called by filing.file_task) seldon/core/dispatch.py:194-215; stage: other: registration; evidence: file_task raises FilingError addendum_carries_header and file not left in cc_tasks; all four params same
- reading B ids test_an_addendum_still_may_not_carry_a_candidacy_header[**Spend:** est. 5M tokens.]: class R1; also W; rule: addendum_header_refusal (decision called by filing.file_task) seldon/core/dispatch.py:194-215; stage: other: registration; evidence: file_task raises FilingError addendum_carries_header and file not left in cc_tasks; all four params same

### test_the_dispatcher_re_checks_every_premise_at_launch_today
- reading A: class cell `W`; rule: static: `inspect.getsource` of `commands/dispatch.py:2056 _pass`, `review_launches` :325, `commands/dispatch_stations.py:170 premise_review`; runs nothing; stage: launch planning; evidence: asserts call names in source text
- reading B ids test_the_dispatcher_re_checks_every_premise_at_launch_today: class R1; also -; rule: premise_review seldon/commands/dispatch_stations.py:170; stage: eligibility; evidence: pin: inspect.getsource contains review_launches( and review_premises( and no stage=

### test_an_addendum_to_a_task_that_does_not_exist_is_refused_and_removed
- reading A: class cell `R2`; rule: `core/filing.py:893-899 in file_addendum` (`addendum_without_task`; base file existence and the graph lookup read inline); stage: filing/registration; evidence: `FilingError` match `ADDENDUM_ORPHAN`, nothing written
- reading B: class R2; also W; rule: file_addendum seldon/core/filing.py:894-899; stage: other: filing; evidence: F.file_task raises ADDENDUM_ORPHAN, file absent and tree clean

### test_a_launch_premise_is_evaluated_by_station_a_before_the_session_starts
- reading A: class cell `W`; rule: `commands/dispatch.py:3603 _premise_review` -> `_premise_wait` :3692 in a whole pass; the verdict is `review_premises` (R1, test 7); stage: launch planning; evidence: one pass, `premise_waiting` refusal, no launch
- reading B: class R1; also W; rule: review_premises seldon/core/stations.py:2436; stage: launch planning; evidence: once pass writes dispatch_refused premise_waiting and no dispatch_launched

### test_an_issue_created_without_project_dir_says_the_default_chose_its_repository
- reading A: class cell `R2`; rule: `mcp_server.py:156` (the reply's project line, built inline in an effectful tool), reached from `seldon_issue_create` :1075; stage: other (MCP reply); evidence: `SELDON_DEFAULT_PROJECT` set, reply names the project
- reading B: class R1; also -; rule: _written_to seldon/mcp_server.py:143; stage: other: mcp reply text; evidence: reply names project and 'SELDON_DEFAULT_PROJECT chose it' (reads env)

## tests/test_sel040_interrupted_session_resumed.py

### test_an_interrupted_task_resumes_in_its_kept_worktree_once_the_api_answers
- reading A: class cell `W`; rule: three passes: `_auto_redrive` commands/dispatch.py:605 (probe gate) -> `interruption.resume_plan` :292 (git reads) -> relaunch -> merge; stage: launch; evidence: three `once` passes with `INT.probe` patched; asserts redrive event, resume payload, command text, merged file on main
- reading B ids test_an_interrupted_task_resumes_in_its_kept_worktree_once_the_api_answers: class R2; also W; rule: resume_plan seldon/core/interruption.py:292; stage: other: interrupted session resume; evidence: probe-gated automatic redrive then relaunch in kept worktree; launch command carries RESUMED clause and task merges

### test_no_resume_without_a_redrive_or_without_the_kept_tree
- reading A: class cell `R1 (one `is_dir`)`; rule: `interruption.resume_plan` :292 (:303-320 return before any git; the later branch/HEAD checks :321-323 are adapter reads); stage: launch; evidence: event dicts in; both cases return None before git
- reading B ids test_no_resume_without_a_redrive_or_without_the_kept_tree: class R2; also -; rule: resume_plan seldon/core/interruption.py:292; stage: other: interrupted session resume; evidence: resume_plan returns None without redrive or when worktree dir is gone (is_dir and git reads)

### test_a_third_interruption_blocks_with_interrupted_thrice
- reading A: class cell `R2`; rule: commands/dispatch_worktree.py:1292-1293 in the finish cascade (`resumes_before < MAX_RESUMES`), fed by `interruption.prior_interruptions` :269 (pure); "waits for a person" is the automatic redrive's reason list (core/redrive.py); stage: finish classification; evidence: up to five `once` passes; outcomes list and 3 launches
- reading B: class R2; also W; rule: finish (interrupted branch) seldon/commands/dispatch_worktree.py:1287-1293; stage: finish classification; evidence: outcomes == [interrupted, interrupted, interrupted_thrice], no fourth launch

### test_the_host_power_log_is_parsed_for_sleeps_in_the_window
- reading A: class cell `R1`; rule: `interruption.host_sleeps` :184 (`run` is an argument); stage: finish classification; evidence: fake `run` returning a log string
- reading B: class R2; also -; rule: host_sleeps seldon/core/interruption.py:184-209; stage: finish classification; evidence: host_sleeps with injected run returns Clamshell Sleep in window

### test_the_probe_reports_an_unreachable_host_and_never_raises
- reading A: class cell `R1`; rule: `interruption.probe` :276 (`connect` is an argument); stage: sweep and reconcile (redrive); evidence: fake `connect` raising / returning
- reading B: class R2; also -; rule: probe seldon/core/interruption.py:276-289; stage: finish classification; evidence: connect injected raises OSError so ok False; else True

## tests/test_sel062_part_c.py

### test_part_c_task_close_meets_r41_on_a_blocked_task
- reading A: class cell `W`; rule: `core/artifacts.py:804-805` (the task transition calls `core/completion_gate.py:347 guard`) for `walk_to_completed` :953 and `transition_task` :908; the verdict is `r41_held` :75 (R1); stage: other (completion gate); evidence: scaffold project, Neo4j, `R41Refused` on two walks
- reading B: class R2; also W; rule: r41_completion (via walk_to_completed and transition_task, Neo4j) seldon/core/completion_gate.py:250; stage: merge decision; evidence: walk_to_completed raises R41Refused blocked_ungated on a blocked task; in_progress to completed also refused

## tests/test_sel069_r50_desktop_write_reconciled.py

### test_a_quiet_untracked_design_addendum_is_committed_alone_through_commit_governed
- reading A: class cell `W-adapter`; rule: `reconcile.reconcile` core/reconcile.py:459 (:490-496 desktop branch) -> `_commit_desktop_write` :521 -> `desktop_commit.commit_governed` core/desktop_commit.py:574 (real commit); stage: sweep and reconcile; evidence: spy on `commit_governed`; exactly one commit holding the file; subject text
- reading B: class R2; also W-adapter; rule: classify seldon/core/reconcile.py:416-420,459-498; stage: sweep and reconcile; evidence: commit_governed called once for addendum, one commit

### test_two_quiet_writes_are_two_commits
- reading A: class cell `W-adapter`; rule: same; the one-commit-per-file loop is core/reconcile.py:491-495; stage: sweep and reconcile; evidence: two files, two commits, two subjects in `git log`
- reading B: class R2; also W-adapter; rule: reconcile seldon/core/reconcile.py:489-495; stage: sweep and reconcile; evidence: two quiet writes give two desktop_write commits

### test_a_refused_write_stays_on_c7_with_the_refusals_reason
- reading A: class cell `W-adapter`; rule: `desktop_commit.commit_governed` :574 with a real scanner child; refusal carried by core/reconcile.py:493-494; stage: sweep and reconcile; evidence: scanner script exits 1; nothing committed or staged; `why` holds `secret_found`
- reading B: class R2; also W-adapter; rule: reconcile seldon/core/reconcile.py:489-497; stage: sweep and reconcile; evidence: secret scan refuses, nothing committed or staged, why names aws_key

### test_the_pass_leaves_a_fresh_desktop_write_on_c7_with_its_reason
- reading A: class cell `R1 + R2`; rule: R1: `evaluate` c7 core/dispatch.py:3377-3387 given `unreconciled`. R2: `classify` :406-424 (the quiet-period reason); stage: eligibility; evidence: file aged 5 s, one `once`; `dirty_tree`, "unreconciled: ...: a Desktop write"
- reading B: class R2; also W; rule: classify seldon/core/reconcile.py:422-424; stage: sweep and reconcile; evidence: fresh write stays dirty_tree with unreconciled reason and no launching

## tests/test_sel070_part_b.py

### test_part_b_a_deletion_under_the_governed_roots_is_refused
- reading A: class cell `R1`; rule: `deletion_refusal` seldon/core/desktop_commit.py:485 (governed-root branch :488-492, returns before any graph read); reached from `commit_governed` :574 after `_tracked` :459 (git); stage: other (Desktop commit); evidence: tracks and unlinks a file in the `repo` fixture, `DC.commit_governed` refuses `DELETION_REFUSED`
- reading B: class R2; also -; rule: deletion_refusal seldon/core/desktop_commit.py:485-492; stage: other: desktop commit; evidence: DC.commit_governed refusal DELETION_REFUSED for cc_tasks, RESULT, AD note, handoff (real git) params: all four ids R2

### test_part_b_a_deletion_with_no_deletable_declared_is_refused
- reading A: class cell `R1`; rule: `deletion_refusal` seldon/core/desktop_commit.py:493-497 (no pattern matches; before any graph read); stage: other (Desktop commit); evidence: `"deletable" in out.detail`
- reading B: class R2; also -; rule: deletion_refusal seldon/core/desktop_commit.py:494-499; stage: other: desktop commit; evidence: refusal DELETION_REFUSED and "deletable" in detail

### test_part_b_a_declared_deletable_path_is_committed_as_a_deletion
- reading A: class cell `R1 + W-adapter`; rule: `deletion_refusal` seldon/core/desktop_commit.py:493 (`WM.match` on the declared patterns); the committed deletion is `commit_governed` :574 on real git; stage: other (Desktop commit); evidence: a move to `done/` is committed (`out.deleted`), then an undated file's deletion is refused
- reading B: class R2; also W; rule: commit_governed seldon/core/desktop_commit.py:494-499, commit_governed 574; stage: other: desktop commit; evidence: out.committed and out.deleted == [item]; notes.md refused by pattern (real git commit)

## tests/test_sel091_neo4j_tests_start_on_an_empty_graph.py

### test_sel091_a_dispatcher_claim_left_by_an_earlier_test_does_not_stop_a_later_tests_pass
- reading A: class cell `W`; rule: no function under `seldon/`: the cleaner fixture in tests/conftest.py (`_neo4j_tests_start_on_an_empty_graph`, named in the docstring; not read); stage: other (test infrastructure); evidence: a child `pytest` runs one polluter and two victim scaffold tests in fixed order and must print "3 passed"
- reading B ids test_sel091_a_dispatcher_claim_left_by_an_earlier_test_does_not_stop_a_later_tests_pass: class W-adapter; also -; rule: - tests/conftest.py (_neo4j_tests_start_on_an_empty_graph); stage: other: test harness; evidence: child pytest -p no:randomly runs polluter then victims; "3 passed" in out

## tests/test_sel114_release_pin.py

### test_a_child_started_through_the_release_pin_survives_the_merge_and_runs_the_commit_it_started_with
- reading A: class cell `W-adapter`; rule: `release.build` seldon/release.py:144, `promote` :239, `resolve` :324, `child_env` :343, with a real child; stage: release; evidence: child prints `commit <sha0>` after the merge; a second child runs sha1
- reading B: class W; also -; rule: build, promote, resolve, child_env seldon/release.py:144-352; stage: other: release pin; evidence: child imports events, merge lands, child still prints its start commit; second child runs new commit

### test_a_release_is_built_under_a_temporary_name_renamed_read_only_and_returned_as_it_is
- reading A: class cell `W-adapter`; rule: `release.build` :144 (git clone, rename, `_read_only` :191); stage: release; evidence: directory listing, manifest, `os.access(..., W_OK)` false, mtime unchanged on rebuild
- reading B: class W; also -; rule: build seldon/release.py:144; stage: other: release pin; evidence: build under home, manifest sha, read-only, rebuild keeps mtime (real git and files)

### test_promote_replaces_current_atomically_and_keeps_previous_and_rollback_returns_to_it
- reading A: class cell `W-adapter`; rule: `release.promote` :239, `rollback` :254, `_point` :230, `current` :221, `previous` :226 (links on disk); stage: release; evidence: build, promote twice, rollback; link targets compared
- reading B: class W; also -; rule: promote, rollback seldon/release.py:239-267; stage: other: release pin; evidence: promote, previous, rollback links on disk and 'no release' refusal

### test_seldon_release_names_a_release_other_than_current
- reading A: class cell `R1 (reads the releases directory) + W-adapter`; rule: `release.resolve` :324 (:330-334; `env` and `home_dir` are arguments, one `is_file`); reached through the console child; stage: release; evidence: child with `SELDON_RELEASE=<a>` imports from release a
- reading B: class R2; also W-adapter; rule: resolve seldon/release.py:324-340; stage: other: release pin; evidence: SELDON_RELEASE=a runs release a though b is current (child process)

### test_with_no_release_promoted_the_process_runs_live_and_says_so
- reading A: class cell `R1 (reads the releases directory) + W-adapter`; rule: `release.resolve` :335-338 (no `current`); the stderr line is in `repin` :388; stage: release; evidence: console child, "release: unpinned (" on stderr
- reading B: class R2; also W-adapter; rule: resolve, repin seldon/release.py:331-338, seldon/release.py:412-415; stage: other: release pin; evidence: no release then stderr 'release: unpinned (' and exit 0

### test_a_pinned_process_is_not_touched
- reading A: class cell `R2`; rule: the early return in `release.repin` seldon/release.py:402 (function at :388; `os.environ.get(PINNED_ENV)`, read inline beside `_started_as_console_script` :371); stage: release; evidence: console child with `SELDON_RELEASE_PINNED=1`; no "release:" on stderr
- reading B: class R2; also W-adapter; rule: repin seldon/release.py:402-403; stage: other: release pin; evidence: SELDON_RELEASE_PINNED=1 then no 'release:' on stderr

### test_python_dash_m_seldon_is_never_repinned
- reading A: class cell `W-adapter`; rule: `release._started_as_console_script` :371 (reads `__main__.__spec__` and `sys.argv[0]`, facts only a real process has); stage: release; evidence: child `python -P -m seldon --version`; no "release:" on stderr
- reading B: class R2; also W-adapter; rule: _started_as_console_script seldon/release.py:371-376; stage: other: release pin; evidence: python -P -m seldon --version prints no 'release:' on stderr

### test_the_execd_process_exits_2_when_it_does_not_import_the_release
- reading A: class cell `W-adapter`; rule: `release._assert_imports_release` :378 (where `import seldon` resolves in a real process); stage: release; evidence: child with `SELDON_RELEASE_ASSERT` at another path exits 2
- reading B: class R2; also W-adapter; rule: _assert_imports_release seldon/release.py:378-386; stage: other: release pin; evidence: SELDON_RELEASE_ASSERT elsewhere then exit 2 naming both paths

### test_a_release_reads_the_checkouts_data_from_the_checkout
- reading A: class cell `W-adapter`; rule: `release.source_checkout` seldon/release.py:135 and four module-level readers (`qc.SELDON_ROOT`, `adopt._kit_dir`, `ontology._seldon_repo_dir`, `models.models_home`), probed in a child run from a copied package; stage: release; evidence: `copytree` of `seldon/`, child prints the four paths
- reading B: class R2; also W-adapter; rule: source_checkout seldon/release.py:135-141; stage: other: release pin; evidence: copy of package with RELEASE.json source then four readers name the worktree (child python)

## tests/test_sel115_network_gate.py

### test_an_admitted_call_and_a_planted_call_write_nothing
- reading A: class cell `R2`; rule: same (`launch is not None` guard :735-736; admitted call never reaches it); stage: hooks (tool gate, network); evidence: no `network_refused` in the store
- reading B ids test_an_admitted_call_and_a_planted_call_write_nothing: class R1; also R2; rule: network_refusal seldon/core/controls.py:938; stage: controls and limits; evidence: admitted fetch not denied; call with no SELDON_SESSION_ID writes no network_refused (_record_network_refused dispatch_stations.py:723-745)

### test_the_finish_reads_the_sessions_log_against_its_header_and_records_it
- reading A: class cell `R2`; rule: `commands/dispatch.py:3290-3307 _read_egress_of` (launch lookup, read from `offset`, emit), called at the end of `:3185 _run` (a real child process); stage: finish classification (egress reading); evidence: `S._run` of a python script that prints the planted log; only this session's lines recorded
- reading B ids test_the_finish_reads_the_sessions_log_against_its_header_and_records_it: class R1; also R2,W-adapter; rule: egress_outside seldon/core/controls.py:1110; stage: controls and limits; evidence: S._run runs a child and records network_outside_header from the log offset

### test_the_network_is_tried_by_planted_calls_and_holds
- reading A: class cell `W-adapter`; rule: `commands/dispatch.py:3853 try_limits` -> `core/controls.py:1427 try_limits` -> `:1358 network_controls` (real hook child processes); stage: hooks (planted controls); evidence: `S.try_limits` on a `make_project`; every network plant tried, refused or admitted as planted
- reading B: class R1; also W-adapter; rule: network_refusal seldon/core/controls.py:938; stage: controls and limits; evidence: S.try_limits rows for network: refused is (not admit) for each planted spelling (hook run as child)

### test_a_launch_line_that_drops_the_network_flag_fails_its_network_control
- reading A: class cell `W`; rule: `_session_settings` -> `_limits_spec` :3845 -> `network_controls` :1358 with the flag removed; stage: hooks (planted controls); evidence: control of the control; failed rows are all `network`
- reading B: class R2; also W-adapter; rule: network_controls seldon/core/controls.py:1358; stage: controls and limits; evidence: _session_settings patched to drop the flag; not out["ok"], failed limits == {"network"}

### test_a_gate_that_refuses_every_fetch_fails_its_admitted_plant
- reading A: class cell `W`; rule: same path with a swapped deny-all hook script; the verdict is `core/controls.py:1389 _went_wrong` (pure); stage: hooks (planted controls); evidence: control of the control, other direction; failed rows are all `admit`
- reading B: class R2; also W-adapter; rule: network_controls seldon/core/controls.py:1358; stage: controls and limits; evidence: swapped hook command denies everything; failed rows all have admit

### test_a_session_the_dispatcher_did_not_launch_is_not_read
- reading A: class cell `R2`; rule: `commands/dispatch.py:3294-3296 in _read_egress_of` (`launch is None -> []`); stage: finish classification (egress reading); evidence: `S._run` with an unknown session id; no event, log ends `EXIT=0`
- reading B: class R2; also W-adapter; rule: _read_egress seldon/commands/dispatch.py:3185-3279; stage: controls and limits; evidence: S._run of a child python printing a curl tool_use; no network_outside_header event, log ends EXIT=0

## tests/test_sel128_evidence_env_and_task.py

### test_sel128_part_a_the_gate_reading_uses_the_declared_names
- reading A: class cell `R2`; rule: `commands/dispatch.py:2411-2413 in _gate_reading` (counts evidential checks of the last `stop_gate`, after reading the store itself); stage: merge decision (merge evidence); evidence: two events appended to a store in tmp_path; `checks_evidential` 0 by default, 1 with FOO declared
- reading B ids test_sel128_part_a_the_gate_reading_uses_the_declared_names: class R1; also -; rule: evidential_check seldon/commands/dispatch_worktree.py:1627; stage: gate plan and record; evidence: _gate_reading checks_evidential 0 by default and 1 with declared FOO (reads store and .env)

## tests/test_sel135_landed_sweep_and_finish_path.py

### test_a_kept_tree_whose_branch_later_landed_is_left_to_the_merged_sweep
- reading A: class cell `R2`; rule: seldon/commands/dispatch_worktree.py:3587-3594 and :3601 in `sweep_stale_kept` (:3561; a kept tree whose finish landed is skipped); stage: sweep and reconcile; evidence: planted `worktree_kept` and landed finish events, `_state_of` patched; `sweep_stale_kept(...) == []`
- reading B ids test_a_kept_tree_whose_branch_later_landed_is_left_to_the_merged_sweep: class R2; also W-adapter; rule: sweep_stale_kept seldon/commands/dispatch_worktree.py:3593-3601; stage: sweep and reconcile; evidence: W.sweep_stale_kept(p, None, "db") == [] and tree still exists (finish_landed finish)

### test_a_parts_not_in_merge_write_set_is_measured_from_its_fast_forward
- reading A: class cell `W-adapter`; rule: `measured_writes` seldon/core/edge_writes.py:95 (reflog through `fast_forward_base` :73, then `git diff`); stage: merge decision; evidence: a real fast-forward, one planted finish; `source == SOURCE_FAST_FORWARD`, paths `["measured.txt"]`
- reading B: class R2; also W-adapter; rule: measured_writes (finish_landed branch then git diff inline) seldon/core/edge_writes.py:95; stage: sweep and reconcile; evidence: EW.measured_writes(...) source SOURCE_FAST_FORWARD and paths == ["measured.txt"]

### test_a_store_lock_timeout_while_recording_egress_still_returns_the_sessions_exit
- reading A: class cell `R2`; rule: seldon/commands/dispatch.py:3278-3287 in `_read_egress` (:3262; any failure becomes a `network_read_failed` row), called from `_run` :3185 at :3258; stage: launch; evidence: `S._run` runs a real child script (exit 7) with `_emit` patched to raise for one event type; returns 7 and one failure row
- reading B: class R2; also W-adapter; rule: _run (egress audit failure caught and recorded inline, child process) seldon/commands/dispatch.py:3185; stage: launch; evidence: S._run(cmd, ...) == 7 with one network_read_failed row naming StoreLockTimeout and EXIT=7 in the log

### test_when_even_the_failure_record_cannot_be_written_it_is_said_and_the_exit_returned
- reading A: class cell `R2`; rule: seldon/commands/dispatch.py:3282-3286 in `_read_egress`; stage: launch; evidence: `_emit` always raises; the event name is on stderr and `_run` returns 7
- reading B: class R2; also W-adapter; rule: _run seldon/commands/dispatch.py:3185; stage: launch; evidence: S._run(...) == 7 and stderr has network_read_failed and no lock at all

## tests/test_sel153_the_dispatchers_record_commits_wait_for_a_held_index.py

### test_the_wait_is_bounded_by_filings_index_lock_wait_s_and_the_index_is_left_as_found
- reading A: class cell `R1 + W-adapter`; rule: `git_index_waiting` seldon/core/filing.py:698 (deadline :712, :718); the unstage is seldon/core/dispatch.py:2090 in `commit_paths`; stage: sweep and reconcile; evidence: bound 0.4 s, lock held until the reset; `git_commit_failed`, store left ` M`, not staged
- reading B: class R2; also W-adapter; rule: commit_paths seldon/core/dispatch.py:2031-2100; stage: other: record commit; evidence: index.lock planted until reset, commit gives up past index_lock_wait_s with git_commit_failed and store left modified not staged

### test_a_deletion_waits_for_a_held_index
- reading A: class cell `R1 + W-adapter`; rule: `git_index_waiting` seldon/core/filing.py:698; the `rm --cached` goes through `run` at seldon/core/dispatch.py:2081; stage: sweep and reconcile; evidence: lock present at the start and removed by a timer; at least one failed `rm`, then committed
- reading B: class R2; also W-adapter; rule: commit_paths seldon/core/dispatch.py:2086-2090; stage: other: record commit; evidence: rm --cached waits for a held index.lock freed by a timer and the deletion commits

## tests/test_stop_gate_dirt_after_checks.py

### test_a_check_that_writes_a_tracked_file_fails_the_gate_and_is_named
- reading A: class cell `R1 + R2`; rule: `DirtWatch.step` and `.attributed` core/stations.py:1836-1867 (pure, `read` injected); the failing rows are inline at :2017-2024 in `stop_gate`; stage: stations/stop gate; evidence: second check appends to a tracked file; `dirt_by_check` names it alone
- reading B ids test_a_check_that_writes_a_tracked_file_fails_the_gate_and_is_named: class R1; also R2,W-adapter; rule: DirtWatch seldon/core/stations.py:1828-1858; stage: other: stop gate; evidence: dirt_by_check names the writing check alone (set difference over readings); failed list and verdict block assembled inline stations.py:2010-2049; Stop hook child process

### test_a_writing_check_at_the_ceiling_is_held_like_a_failing_check
- reading A: class cell `R2`; rule: core/stations.py:2047-2049 and :2097-2100 in `stop_gate`; stage: stations/stop gate; evidence: usage at the band; verdict `ceiling`, stop `band` naming the check
- reading B ids test_a_writing_check_at_the_ceiling_is_held_like_a_failing_check: class R2; also W-adapter; rule: stop_gate seldon/core/stations.py:2040-2049; stage: other: stop gate; evidence: tokens >= band with a writing check gives verdict ceiling and a band hard stop naming the check; verdict computed inline after running checks

### test_both_kinds_of_dirt_are_reported_each_as_its_own
- reading A: class cell `R2`; rule: core/stations.py:2007-2024 in `stop_gate`; stage: stations/stop gate; evidence: stray file plus a writing check
- reading B ids test_both_kinds_of_dirt_are_reported_each_as_its_own: class R1; also R2,W-adapter; rule: DirtWatch seldon/core/stations.py:1828-1858; stage: other: stop gate; evidence: stray.txt reported as before-dirt and ledger.txt attributed to the writer check; unnamed split inline stations.py:2010-2033; hook child process

### test_a_check_that_writes_nothing_leaves_the_answer_unchanged
- reading A: class cell `R1`; rule: `DirtWatch` core/stations.py:1836; stage: stations/stop gate; evidence: negative control; verdict `pass`, no dirt
- reading B: class R2; also W-adapter; rule: stop_gate_evaluate (dirt watch) seldon/core/stations.py:2035-2058; stage: other: stop gate; evidence: hook passes, dirt [] and dirt_by_check []

### test_dirt_present_before_the_checks_is_reported_as_before_without_naming_a_check
- reading A: class cell `R2`; rule: core/stations.py:2007-2016 in `stop_gate` (`unnamed`); stage: stations/stop gate; evidence: stray file before the checks; `dirt_before` set, `dirt_by_check` empty
- reading B: class R2; also W-adapter; rule: stop_gate_evaluate (dirt watch) seldon/core/stations.py:2035-2058; stage: other: stop gate; evidence: stray.txt dirt reported, dirt_by_check empty, no check named

### test_outside_a_dispatched_worktree_dirt_is_not_judged
- reading A: class cell `R2`; rule: commands/dispatch_stations.py:550-552 in `_session_dirt` (def :542); stage: stations/stop gate; evidence: hook run in the primary checkout; record has no `dirt` key
- reading B: class R2; also W-adapter; rule: _session_dirt seldon/commands/dispatch_stations.py:542-565; stage: other: stop gate; evidence: stop in project dir passes, no dirt key in gate record


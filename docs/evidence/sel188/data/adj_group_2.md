## tests/test_dispatch_parallel_held.py

### test_a_worktree_is_named_by_its_primary_checkout
- reading A: none (function not in that reading)
- reading B ids test_a_worktree_is_named_by_its_primary_checkout: class R1; also R2; rule: parallel_findings seldon/core/qc.py:441-465; stage: controls and limits; evidence: repository_name(wt)==proj via git rev-parse; parallel_findings with readings (reads seldon.yaml)

## tests/test_friction001_reconcile.py

### test_a_cc_line_is_committed_and_the_task_launches
- reading A: class cell `R2 + W`; rule: same (`classify` :302; subject from `_event_store_message` :431, pure); stage: sweep and reconcile; evidence: appends a `cc` line, one `once`; subject "written by cc"
- reading B ids test_a_cc_line_is_committed_and_the_task_launches: class W; also -; rule: _reconcile seldon/commands/dispatch.py:468; stage: sweep and reconcile; evidence: cc line left dirty; once pass commits it ("written by cc") and launches

### test_a_non_append_only_store_change_refuses_and_is_named
- reading A: class cell `R2`; rule: `reconcile.classify` :302 with `appended_rows` :177 (compares against HEAD's bytes via git); stage: sweep and reconcile; evidence: truncates the store then appends; "not append-only against HEAD", HEAD unchanged
- reading B ids test_a_non_append_only_store_change_refuses_and_is_named: class R2; also W; rule: appended_rows seldon/core/reconcile.py:177; stage: sweep and reconcile; evidence: store truncated in place; pass output names "not append-only against HEAD" and HEAD unmoved (startswith(base) check inline over file/git reads)

### test_a_dirty_source_file_still_refuses_and_is_named
- reading A: class cell `R1 + R2`; rule: R1: `evaluate` c7 core/dispatch.py:3377-3387 given the tree facts (incl. `unreconciled`). R2: `classify` :302 names the path "not machine-written governed state"; last-pass lines (`read_last_pass` :2514) are W; stage: eligibility; evidence: hand-edits controls.yaml, one `once`; `dirty_tree`, "unreconciled: controls.yaml" in output and last pass
- reading B: class R2; also W; rule: classify seldon/core/reconcile.py:420-428; stage: other: reconcile; evidence: controls.yaml dirty gives unreconciled: not machine-written governed state and no launch

### test_one_commit_per_class_naming_the_class_and_the_writers
- reading A: class cell `W-adapter`; rule: `reconcile.reconcile` core/reconcile.py:459 with the real `commit_paths` core/dispatch.py:2031; the subject text is `message_for` :442 (pure, an R1 half); stage: sweep and reconcile; evidence: bare git repo; `git show --name-only` of each commit equals the class's paths
- reading B: class R2; also -; rule: reconcile,message_for seldon/core/reconcile.py:431-456,459-518; stage: other: reconcile; evidence: R.reconcile commits event_store then task_files, subjects name class and writers, src.py unreconciled

### test_a_refused_commit_is_named_and_leaves_the_index_clean
- reading A: class cell `W-adapter`; rule: `reconcile.reconcile` :459 (:513-517 names the refusal) against a real failing pre-commit hook; `commit_paths` :2031; stage: sweep and reconcile; evidence: installs a failing hook, asserts `committed False`, reason text, empty `git diff --cached`
- reading B: class R2; also W-adapter; rule: reconcile seldon/core/reconcile.py:505-516; stage: other: reconcile; evidence: pre-commit hook exits 1 so the path is unreconciled with git_commit_failed reason and index clean

## tests/test_friction002_stop_hook_gate.py

### test_a_session_let_go_with_its_gate_unpassed_is_never_merged
- reading A: class cell `R2 + W`; rule: `commands/dispatch_worktree.py:1298-1303 in finish_session` (`not gate["passed"]` -> `stop_gate_unpassed`), reading `commands/dispatch.py:2381 _gate_reading`; the hook running in the worktree is W; stage: finish classification; evidence: whole pass with `stop_hook: True`; passing merges, failing keeps the branch
- reading B ids test_a_session_let_go_with_its_gate_unpassed_is_never_merged[passing]: class W; also -; rule: - -; stage: finish classification; evidence: whole once pass with stub CLI and Stop hook; gate verdict pass then outcome merged and task completed

### test_a_session_the_dispatcher_did_not_launch_ends_untouched
- reading A: class cell `R2`; rule: `commands/dispatch_stations.py:600-602 in stop_gate_command` (`_hook_launch` :494 -> `core/stations.py:1524 launch_for_session`, which is pure); stage: hooks; evidence: unknown `SELDON_SESSION_ID`, no `stop_gate` record
- reading B ids test_a_session_the_dispatcher_did_not_launch_ends_untouched: class R2; also W-adapter; rule: stop_gate_command (launch is None early return) seldon/commands/dispatch_stations.py:590-605; stage: other: hooks; evidence: hook run as child with unknown SELDON_SESSION_ID returns None and no stop_gate record

### test_a_failing_check_keeps_the_session_alive_and_the_record_names_it
- reading A: class cell `R2`; rule: `core/stations.py:2049 in stop_gate` :1887 (verdict `block`; the function also reads the task file :1961 and the log :2043, `run` is injectable); stage: stations/stop gate; evidence: hook subprocess, decision `block`, record names `test -f done_a.txt`
- reading B: class R2; also W-adapter; rule: stop_gate seldon/core/stations.py:2040-2049; stage: finish classification; evidence: _stop runs hook child; decision block, gate["failed"] == ["test -f done_a.txt"]

### test_a_passing_session_ends_on_its_first_stop
- reading A: class cell `R2`; rule: `core/stations.py:2049 in stop_gate` (verdict `pass`); stage: stations/stop gate; evidence: `done_a.txt` written, hook prints nothing, verdict pass
- reading B: class R2; also W-adapter; rule: stop_gate seldon/core/stations.py:2049; stage: finish classification; evidence: _stop(project) is None; verdict pass and one stop_gate record

### test_past_the_estimate_a_failing_session_keeps_working
- reading A: class cell `R2`; rule: `core/stations.py:2044-2049 in stop_gate` (`look_at` from `spend_ceiling` :865, ceiling is the band); stage: stations/stop gate; evidence: 1300 tokens in the log, still `block`, `look_at == 1200`
- reading B: class R1; also W-adapter; rule: spend_ceiling seldon/core/stations.py:866-890; stage: controls and limits; evidence: gate["look_at"] == 1200 for 1000 x 1.2; verdict block under band

### test_the_milestone_station_reads_the_gate_record_and_runs_no_check
- reading A: class cell `R1 + W-adapter`; rule: `core/stations.py:2115 inspect` with `gate_reading` :2104 (events passed in, `run` injected; it reads the task file :2137); the middle step runs the real hook; stage: stations/stop gate; evidence: `Q.inspect(..., run=no_check)` before and after one `_stop`
- reading B: class R2; also W-adapter; rule: inspect seldon/core/stations.py:2115-2190; stage: standing conditions and streaks; evidence: Q.inspect with run=no_check; milestone checks_source stop_gate; hook child run

## tests/test_friction002_worktree_only.py

### test_a_write_to_the_primary_from_inside_the_session_is_refused_recorded_probe
- reading A: class cell `unknown`; rule: none under seldon/ (reads `docs/evidence/friction002/isolation_probe_*.jsonl`); stage: launch; evidence: fits no class: asserts strings in recorded vendor-CLI transcripts
- reading B ids test_a_write_to_the_primary_from_inside_the_session_is_refused_recorded_probe: class W-adapter; also -; rule: - docs/evidence/friction002/isolation_probe_bypass.jsonl; stage: launch; evidence: reads the recorded vendor CLI probe jsonl for the isolated worktree refusal text; no seldon rule

### test_an_unmerged_task_keeps_its_worktree_and_branch_with_a_worktree_kept_record
- reading A: class cell `R2 + W`; rule: `_record_kept` DW:3409 called at DW:3095 in `_finish_unmerged` (W); the sweep's selection of landed finishes only, DW:3513 (R2); stage: finish classification; evidence: stub exits 1; asserts `worktree_kept`, branch holds the file, second pass leaves it
- reading B: class W; also -; rule:  -; stage: finish classification; evidence: failing stub session exit 1 leaves worktree and branch with one worktree_kept record over two passes

## tests/test_merge_commit_refused_at_finish.py

### test_part_complete_on_a_linear_branch_records_as_before
- reading A: class cell `R2`; rule: `commands/dispatch_stations.py:321-325 in part_complete_command` (negative control); stage: stations/stop gate; evidence: exit 0, one `part_complete`
- reading B ids test_part_complete_on_a_linear_branch_records_as_before: class R2; also W; rule: part_complete_command (merge refusal inline before record) seldon/commands/dispatch_stations.py:294-335; stage: other: part-complete station; evidence: run_cli part-complete exit 0 and one part_complete event on a linear branch

### test_the_filings_case_is_refused_at_the_finish_not_blocked_after_the_round
- reading A: class cell `W-adapter`; rule: `core/worktree.py:318 rebase` and `branch_merge_commits` :334 against a real conflicting merge, plus the hook; stage: stations/stop gate; evidence: real conflict, `WT.rebase` fails on the merge form and succeeds on the replayed form
- reading B ids test_the_filings_case_is_refused_at_the_finish_not_blocked_after_the_round: class R2; also W-adapter; rule: stop_gate with merges (SEL-143 refusal in verdict) fed by _session_merges seldon/core/stations.py:2079-2092; stage: gate plan and record; evidence: Stop hook blocks naming merge sha; also real git rebase conflict reproduction and cherry-pick remedy

### test_a_linear_branch_passes_exactly_as_before
- reading A: class cell `R2`; rule: `core/stations.py:2033-2049 in stop_gate` (negative control); stage: stations/stop gate; evidence: linear worktree, verdict pass, `merge_commits == []`
- reading B: class R2; also W-adapter; rule: stop_gate seldon/core/stations.py:2079-2092;seldon/commands/dispatch_stations.py:567-585; stage: other: stop gate; evidence: linear branch returns None and record has merge_commits []

### test_the_primary_checkout_is_not_judged
- reading A: class cell `R2`; rule: `commands/dispatch_stations.py:577 in _session_merges` (None outside a dispatched worktree); stage: stations/stop gate; evidence: merge on main, record has no `merge_commits`
- reading B: class R2; also W-adapter; rule: _session_merges seldon/commands/dispatch_stations.py:577-580; stage: other: stop gate; evidence: primary checkout returns None and no merge_commits key

### test_part_complete_refuses_a_branch_carrying_a_merge_commit
- reading A: class cell `R2`; rule: `commands/dispatch_stations.py:321-325 in part_complete_command`; stage: stations/stop gate; evidence: `part-complete` exits nonzero, no `part_complete` event
- reading B: class R2; also W; rule: part_complete_command seldon/commands/dispatch_stations.py:322-326; stage: other: stop gate; evidence: exit_code != 0 and no part_complete event recorded

## tests/test_sel018_relative_dispatch_paths.py

### test_a_declared_interpreter_resolves_at_the_primary
- reading A: class cell `W-adapter`; rule: `core/stations.py:248 resolve_interpreter` (`anchor`, existence and exec bit); stage: other (config path resolution); evidence: fake `.venv/bin/python` in the primary only
- reading B ids test_a_declared_interpreter_resolves_at_the_primary: class R2; also W-adapter; rule: resolve_interpreter (anchor join inline with exists and access checks) seldon/core/stations.py:248-268; stage: other: config path resolution; evidence: gitignored .venv python exists only in primary and resolves from the worktree

### test_negative_control_an_absent_sibling_still_refuses_naming_the_primary
- reading A: class cell `R2`; rule: `core/dispatch.py:1632-1636 in resolve_standing_band` (refusal text; file existence read inline); stage: other (config path resolution); evidence: sibling file removed, message names the primary checkout
- reading B ids test_negative_control_an_absent_sibling_still_refuses_naming_the_primary: class R2; also W-adapter; rule: resolve_standing_band (file read and refusal inline) seldon/core/dispatch.py:1622-1637; stage: other: config path resolution; evidence: sibling spend.yaml unlinked then DispatchConfigError names the primary checkout

### test_the_plant_the_reference_does_not_exist_beside_the_worktree
- reading A: class cell `unknown`; rule: none: asserts only the fixture's own files; no rule under `seldon/` to class; stage: other (test fixture); evidence: two `is_file()` checks on fixture paths
- reading B: class W-adapter; also -; rule: anchor seldon/core/worktree.py:47-71; stage: other: path resolution; evidence: not (wt / REF).is_file() while the primary has it (real linked git worktree)

### test_standing_band_resolves_from_the_worktree
- reading A: class cell `W-adapter`; rule: `core/worktree.py:71 anchor` (git) through `core/dispatch.py:1603 config_path` and `resolve_standing_band` :1622; stage: other (config path resolution); evidence: resolves the cap from the worktree and from the primary
- reading B: class R2; also W-adapter; rule: resolve_standing_band seldon/core/dispatch.py:1603-1622; stage: other: path resolution; evidence: D.resolve_standing_band(wt, REF) == CAP; join goes through git common dir

### test_an_absolute_path_is_left_alone
- reading A: class cell `R1`; rule: `core/dispatch.py:1603 config_path` (the absolute branch returns before any git); stage: other (config path resolution); evidence: absolute path returned unchanged
- reading B: class R2; also -; rule: config_path seldon/core/dispatch.py:1603; stage: other: path resolution; evidence: D.config_path(wt, absolute) == absolute

### test_every_path_key_of_the_block_resolves_at_the_primary
- reading A: class cell `W-adapter`; rule: `core/dispatch.py:1603 config_path`, `worktree_lease_path` :2822, `stuck_state_path` :2350 over `anchor`; stage: other (config path resolution); evidence: six path keys compared to the primary
- reading B: class R2; also W-adapter; rule: config_path seldon/core/dispatch.py:1603; stage: other: path resolution; evidence: each key of load_dispatch_config(wt) resolves under primary_checkout(wt)

### test_per_worktree_leases_are_listed_from_a_worktree_relative_to_the_primary
- reading A: class cell `W-adapter`; rule: `core/dispatch.py:2859 worktree_leases` (lease files, `anchor`); stage: other (config path resolution); evidence: planted `s.lock`, one row with a primary-relative path
- reading B: class R2; also -; rule: worktree_leases seldon/core/dispatch.py:2859; stage: other: path resolution; evidence: (row,) = D.worktree_leases(wt, cfg); row["path"] == ".seldon/leases/s.lock"

### test_environment_siblings_resolve_beside_the_primary
- reading A: class cell `W-adapter`; rule: `core/stations.py:2301 environment_repositories` (`anchor`, reads `kit.yaml`); stage: other (config path resolution); evidence: sibling path resolved beside the primary
- reading B: class R2; also -; rule: environment_repositories seldon/core/stations.py:2301; stage: other: path resolution; evidence: S.environment_repositories(wt, {}, ...) == {"sibling": resolved path}

### test_dispatch_status_reads_the_cap_from_a_worktree
- reading A: class cell `W`; rule: `commands/dispatch.py:847 dispatch_status` run from a worktree (`make_project`, Neo4j); stage: other (status); evidence: `status --json` from the worktree, `standing_band == CAP`
- reading B: class R2; also W; rule: resolve_standing_band seldon/core/dispatch.py:1622; stage: other: path resolution; evidence: run_cli(wt, dispatch_group, ["status","--json"]); st["standing_band"] == CAP

### test_dispatch_status_from_a_worktree_still_fails_with_the_sibling_absent
- reading A: class cell `W`; rule: `commands/dispatch.py:847 dispatch_status`; rule repeated from test 3; stage: other (status); evidence: `DispatchConfigError` naming the primary
- reading B: class R2; also W; rule: resolve_standing_band seldon/core/dispatch.py:1622; stage: other: path resolution; evidence: status from worktree raises DispatchConfigError naming primary checkout

## tests/test_sel020_project_new_state_and_commit_paths.py

### test_the_ignore_step_accepts_a_tracked_rule_written_another_way
- reading A: class cell `W-adapter`; rule: `_tracked_ignore_rule` core/project_new.py:216 (`git check-ignore -v --no-index`); stage: other (project new); evidence: `.seldon` without the slash is accepted by git
- reading B: class R2; also -; rule: _tracked_ignore_rule seldon/core/project_new.py:216-225; stage: other: project new; evidence: .seldon rule already ignored so status ok

### test_the_copied_scan_program_keeps_the_venvs_symlink
- reading A: class cell `R1 (reads seldon.yaml)`; rule: `environment_text` core/project_new.py:293 (lexical re-rooting near :313); stage: other (project new); evidence: symlinked venv python; asserts the command path
- reading B: class R2; also -; rule: environment_text seldon/core/project_new.py:293-322; stage: other: project new; evidence: command[0] re-rooted lexically, symlink kept

### test_a_declared_path_holding_a_planted_secret_is_refused_by_the_scan
- reading A: class cell `W-adapter`; rule: `_scan` core/desktop_commit.py:339 (the scanner as a child process); stage: other (governed commit); evidence: shell scanner greps AKIA; refusal `secret_found`
- reading B: class R2; also -; rule: _scan seldon/core/desktop_commit.py:339-358; stage: other: desktop commit; evidence: docs/leak.md refused SECRET_FOUND, nothing staged (scan_all for declared paths)

## tests/test_sel054_launch_path.py

### test_a_false_project_premise_refuses_every_launch_once_per_episode_and_clears_itself
- reading A: class cell `R2`; rule: `_project_premise_gate` commands/dispatch.py:3934, lines 3954-3982 ( once per episode by `episode_identity`, cleared when true; reads the store through the standing-condition helpers); stage: eligibility; evidence: three `once` passes with a flag file; one refused event for two passes, no Issue, then `completed`
- reading B: class R2; also W; rule: _project_premise_gate seldon/commands/dispatch.py:3975-3990; stage: standing conditions and streaks; evidence: one dispatch_refused per episode (identity compare against state file), nothing launched, clears when check passes

## tests/test_sel058_hazbrief_filings.py

### test_a_worktree_resolves_imported_registers_against_the_primary_checkout
- reading A: class cell `R2`; rule: `core/decisions.py:858 settings` (sibling resolution against `worktree.anchor`, :879-884; a git read); stage: other (decision register); evidence: two hand-made repos and a real linked worktree; `s.repositories` paths
- reading B ids test_a_worktree_resolves_imported_registers_against_the_primary_checkout: class R2; also W-adapter; rule: settings seldon/core/decisions.py:877-899; stage: other: decision register; evidence: dr.settings(wt) resolves seldon to the primary sibling via anchor (real git worktree)

### test_completion_evidence_is_a_passing_clean_gate_of_the_branch_tip
- reading A: class cell `R2`; rule: `core/gate_plan.py:1046-1052 in completion_evidence` (one `git rev-parse <branch>^{tree}`, then full-tier filter and `:1027 passing_record`, which is pure); stage: finish classification (completion gate); evidence: hand-made git repo; five event lists, None or the event
- reading B: class R1; also -; rule: passing_record seldon/core/gate_plan.py:1027-1036; stage: other: completion guard; evidence: reads git tree; fail dirty and other-tree runs give None

### test_a_lease_wait_rings_once_at_its_threshold_and_clears
- reading A: class cell `R1 + R2`; rule: `core/dispatch.py:2523 advance_stuck`, `:2493 stuck_threshold` (pure); the identity (holding window) rule and the emit/notify are inline in `commands/dispatch.py:1772-1808 _standing_streak` (:1783-1785), called by `:3759 _environment_wait`; cleared by `:1810 _standing_cleared`; stage: other (stuck alarms and streaks); evidence: `make_project` with a real `notify` command; `_environment_wait` called need+3 times, one `dispatch_stuck`, one notify line, new window rings again
- reading B: class R1; also R2,W-adapter; rule: advance_stuck seldon/core/dispatch.py:2523-2557;seldon/commands/dispatch.py:1772-1810; stage: standing conditions and streaks; evidence: rang == [False]*(need-1)+[True]+[False]*3 and one notify line

### test_verify_fix_ends_a_binding_to_a_decision_no_longer_accepted
- reading A: class cell `W-adapter`; rule: `core/decisions.py:1908 non_binding_decision_edges` (Cypher), `:1944 prune_non_binding_decision_edges` (`remove_link`) against the live test graph; stage: other (seldon verify --fix); evidence: nodes and edges created in Neo4j; one edge removed, one `link_removed` event
- reading B: class R2; also W-adapter; rule: prune_non_binding_decision_edges seldon/core/decisions.py:1944-1962; stage: other: register projection; evidence: superseded edge removed and live edge kept, one link_removed

## tests/test_sel062_part_a.py

### test_part_a_the_fingerprint_covers_the_code_that_enforces_the_limits
- reading A: class cell `R1 (reads the enforcing files)`; rule: `core/controls.py:1416 limits_spec`, `:1402 enforcing_code_digest` (reads file bytes), `:1423 spec_fingerprint`; stage: launch (controls gate); evidence: no project; patches `enforcing_files` to one tmp file and compares fingerprints
- reading B ids test_part_a_the_fingerprint_covers_the_code_that_enforces_the_limits: class R2; also -; rule: enforcing_code_digest seldon/core/controls.py:1402-1413; stage: controls and limits; evidence: limits_spec code digest changes when an enforcing file's bytes change (file reads)

### test_part_a_the_probe_spellings_are_planted_controls
- reading A: class cell `W-adapter`; rule: `commands/dispatch.py:3853 try_limits` -> `core/controls.py:1427 try_limits` -> `:1240 guard_controls` (real `tool-gate` hook child processes); the list itself is `C.PLANTED_SPELLINGS`; stage: hooks (planted controls); evidence: `S.try_limits(p, cfg)` on a `make_project`; asserts every planted spelling held
- reading B: class R1; also W-adapter; rule: planted_requests, guard_controls seldon/core/controls.py:1167, seldon/core/controls.py:1240; stage: controls and limits; evidence: try_limits ok and rows carry every PLANTED_SPELLINGS (real hook child run)

### test_part_a_a_guard_that_misses_one_spelling_fails_its_control
- reading A: class cell `W`; rule: `_session_settings` :3043 -> `_limits_spec` :3845 -> `guard_controls` :1240 with a swapped real hook script; stage: hooks (planted controls); evidence: control of the control: fake text-only gate run as a child; `cd_relative` must fail (aggregation `_went_wrong` :1389 is pure)
- reading B: class R1; also W-adapter; rule: try_limits seldon/core/controls.py:1427; stage: controls and limits; evidence: text-only fake gate script then out not ok and failed has cd_relative (real child)

## tests/test_sel072_part_b.py

### test_part_b_evidence_the_completion_would_refuse_never_reaches_main
- reading A: class cell `R2 + W`; rule: seldon/commands/dispatch_worktree.py:2263-2270 in `_merge` (:2062; unrecordable evidence is dropped, and with no gate command the round is blocked `ungated`); stage: merge decision; evidence: one launching pass with `gate_evidence` patched and `gate_command: None`; `merge_blocked`/`ungated` and the file not on main
- reading B: class R1; also W; rule: evidence_refusal seldon/core/completion_gate.py:313; stage: merge decision; evidence: merge_blocked UNGATED and out/a.txt not on main after a whole once pass

### test_part_b_a_premise_that_times_out_waits_twice_and_is_unrunnable_on_the_third
- reading A: class cell `R2 + W`; rule: seldon/commands/dispatch.py:3678-3689 in `_premise_timeouts` (:3662; counts against the limit split into waiting and unrunnable), over R1 `premise_timeout_streaks` seldon/core/stations.py:2530; stage: eligibility; evidence: three passes with a `sleep 5` premise check and a 0.3 s timeout; two `premise_waiting` refusals then one `premise_false` with an Issue; nothing launched
- reading B: class R1; also W; rule: premise_timeout_streaks seldon/core/stations.py:2530; stage: eligibility; evidence: two passes premise_waiting then third premise_false unrunnable with Issue (whole once passes)

## tests/test_sel073_part_b.py

### test_part_b_a_malformed_block_does_not_stop_the_event_store_commit
- reading A: class cell `R2`; rule: seldon/core/reconcile.py:324-326 in `classify` (:302; the quiet period is read only when `desktop_write` is asked about), reached through `reconcile` :459; stage: sweep and reconcile; evidence: a bare git repository with one appended event; `R.reconcile(..., classes=("event_store",))` commits it
- reading B ids test_part_b_a_malformed_block_does_not_stop_the_event_store_commit[unknown]: class R2; also W; rule: classify seldon/core/reconcile.py:325-326 (reconcile :459); stage: sweep and reconcile; evidence: R.reconcile(repo, cfg, set(), classes=("event_store",)) commits the store under a bad reconcile block

### test_part_b_the_merge_rounds_record_commits_the_store_under_a_malformed_block
- reading A: class cell `R2`; rule: same lines, through `_record_own_lines` seldon/commands/dispatch.py:625 (asks for `event_store` alone at :657); stage: sweep and reconcile; evidence: `S._record_own_lines(repo, cfg, {"branch": "main"})` returns committed
- reading B: class R2; also W; rule: reconcile (block read only when desktop_write asked); _record_own_lines commits seldon/core/reconcile.py:459; seldon/commands/dispatch.py:625; stage: sweep and reconcile; evidence: S._record_own_lines(...) committed True and git status of the store is clean

### test_part_b_a_task_file_the_reconciler_commits_is_registered_under_the_lease
- reading A: class cell `W-adapter`; rule: `reconcile` seldon/core/reconcile.py:459 → `_commit_desktop_write` :521 → `_register_committed` :554 (git commit, then Neo4j registration); stage: filing/registration; evidence: `make_project`, an aged task file, `R.reconcile`; the file is in the graph's `source_file` set
- reading B: class W; also -; rule: reconcile with registration (commit then register_committed_tasks, git and Neo4j end state) seldon/core/reconcile.py:459; stage: sweep and reconcile; evidence: R.reconcile(proj, cfg, set()) commit registered path and rel in the graph source files

### test_part_b_a_refused_registration_is_printed_by_the_pass
- reading A: class cell `R2 + W-adapter`; rule: seldon/commands/dispatch.py:498-508 in `_reconcile` (:466; the unregistered rows are printed); stage: filing/registration; evidence: `S._reconcile` on a task file with no headers; stderr names it "committed and NOT registered"; git tracks it
- reading B: class W; also -; rule: S._reconcile pass step (commit, registration, stderr line) seldon/commands/dispatch.py:527; stage: sweep and reconcile; evidence: err contains desktop_write_unregistered: ... is committed and NOT registered; file tracked

## tests/test_sel103_cut_over.py

### test_refuses_a_held_pass_lease
- reading A: class cell `W-adapter`; rule: `Lease` seldon/core/dispatch.py:2664 (flock), refused at seldon/core/event_ref.py:538-544 in `cut_over`; stage: other (event store cut-over); evidence: the test holds `D.Lease` on the pass lease file while the command runs
- reading B ids test_refuses_a_held_pass_lease: class R2; also -; rule: cut_over seldon/core/event_ref.py:532-542; stage: other: event store cut-over; evidence: with D.Lease(...): _cut(p) exit_code != 0 and "lease" in output

### test_dry_run_prints_the_steps_and_writes_nothing
- reading A: class cell `R1 (reads seldon.yaml and the git common dir)`; rule: `cut_over_plan` seldon/core/event_ref.py:499; the dry-run branch is seldon/commands/events.py:440-444 in `events_cut_over`; stage: other (event store cut-over); evidence: `--dry-run` output holds "seal", "copy", "commit", "push"; HEAD and placement unchanged
- reading B: class R2; also W; rule: cut_over_plan seldon/core/event_ref.py:499; stage: other: event store cut-over; evidence: --dry-run prints seal, copy, commit, push; HEAD and store unchanged

### test_refuses_a_store_that_is_not_an_append_to_the_ref
- reading A: class cell `R2 + W-adapter`; rule: seldon/core/event_ref.py:161-166 in `seal` (:137; the append-only proof against the ref's blob), surfaced at :566-569 in `_forward`; stage: other (event store cut-over); evidence: the ref is sealed from another file first (real git objects), then the cut-over refuses with "append"
- reading B: class R2; also -; rule: cut_over seldon/core/event_ref.py:567-569; stage: other: event store cut-over; evidence: ref sealed from another store then 'append' refusal and ref unchanged

### test_a_straggler_append_to_the_tracked_path_is_carried_into_the_common_store
- reading A: class cell `W-adapter`; rule: `_stragglers` seldon/core/event_ref.py:481, called at :604-606 in `_forward`; stage: other (event store cut-over); evidence: `_commit_cut` wrapped to append a line to the removed tracked path; the line is in the common store once and the ref's blob equals the store
- reading B: class R2; also W; rule: cut_over seldon/core/event_ref.py:482-496; stage: other: event store cut-over; evidence: late line appended after _commit_cut is carried into the common store, tree clean

### test_refuses_a_kept_worktree_whose_lines_main_lacks_and_reports_branches_that_change_the_store
- reading A: class cell `R2 + W-adapter`; rule: seldon/core/event_ref.py:418-424 in `_check_ready`, fed by `kept_trees` :428 (`git worktree list`, merge-base, diff); stage: other (event store cut-over); evidence: a real linked worktree with one unreconciled store line; refused naming `reconcile-kept`; after main takes the line the cut-over names the branch
- reading B: class R2; also -; rule: _check_ready seldon/core/event_ref.py:419-425; stage: other: event store cut-over; evidence: kept worktree line main lacks then 'kept (1)' and reconcile-kept, later names worktree-kept

## tests/test_sel113_held_to_one_lane.py

### test_above_the_first_max_with_only_an_opt_in_is_held_to_one_lane
- reading A: class cell `R1 + R2`; rule: finding: `core/qc.py:454 parallel_findings`, `parallel_cap` :292; `held_by: first_max` in `commands/dispatch.py:3445 parallel_hold`; stage: launch planning; evidence: `max_parallel: 3`, finding says "comparison record"
- reading B: class R2; also -; rule: _held_to_one_lane seldon/commands/dispatch.py:2038; stage: standing conditions and streaks; evidence: ev["held_by"] == "first_max" with max_parallel 3; one lane pass

### test_status_prints_the_held_state
- reading A: class cell `R1`; rule: `commands/dispatch.py:3502 _held_line(config, hold)`, reached through `parallel_hold` :3445; stage: launch planning; evidence: `hold["line"]` starts "held to one lane"; `max_parallel: 1` not held
- reading B: class R2; also -; rule: parallel_hold seldon/commands/dispatch.py:3445; stage: standing conditions and streaks; evidence: hold["held_to_one"] is True and line starts "held to one lane"

## tests/test_sel158_a_passed_estimate_is_a_look_not_a_stop.py

### test_the_look_rings_the_notifier_once_per_launch_not_once_per_poll
- reading A: class cell `W`; rule: `inspect_in_flight` commands/dispatch_stations.py:68 -> `ring_spend_look` :119 -> the operator's notify command; stage: check-in (ooda); evidence: notify is a shell `echo >> file`; three polls, one line
- reading B ids test_the_look_rings_the_notifier_once_per_launch_not_once_per_poll: class R2; also W-adapter; rule: inspect seldon/core/stations.py:2245-2256; stage: check-in; evidence: three inspect_in_flight polls ring the notify shell command once (ring_spend_look dispatch_stations.py:120-140); echo output file has one line

### test_finish_spend_carries_estimate_actual_ratio_and_class_whether_or_not_passed
- reading A: class cell `R1 (reads the task file and log)`; rule: `spend_measure` core/stations.py:912 (pure) through `finish_spend` :920; stage: finish classification; evidence: direct call, two readings, then no file
- reading B: class R2; also -; rule: finish_spend (reads task file and log inline) seldon/core/stations.py:920; stage: finish classification; evidence: S.finish_spend(...) == {estimate, actual, ratio, class: T, passed_estimate}

### test_the_planted_controls_hold_a_runaway_and_admit_a_passed_estimate
- reading A: class cell `R1`; rule: `spend_control` core/controls.py:1320, `spend_look_control` :1338, `_went_wrong` :1389; stage: other (controls); evidence: in-process inspector over planted numbers
- reading B: class R2; also -; rule: spend_control; spend_look_control (run the inspector over a planted session) seldon/core/controls.py:1320; seldon/core/controls.py:1338; stage: controls and limits; evidence: C.spend_control(scfg)["refused"] is True and C.spend_look_control(scfg)["admit"] is True

### test_the_factor_key_is_kept_and_its_comment_says_it_is_where_the_look_is_taken
- reading A: class cell `unknown`; rule: none under seldon/ (reads the comment above `spend_ceiling_factor:` in the repository's own seldon.yaml); stage: other; evidence: fits no class: asserts words in a config comment
- reading B: class R1; also -; rule: pin: seldon.yaml comment above spend_ceiling_factor seldon.yaml; stage: controls and limits; evidence: LOOK in body and "SEL-158" in body and "band" in body


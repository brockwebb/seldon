## tests/test_cadence_pass.py

### test_a_hand_cleared_last_instance_still_creates_nothing
- reading A: class cell `R2`; rule: same lines; "the check is the file" is `core/cadence.py:298 existing_instance` feeding `evaluate_entry` :469 (config `last_instance` only reported, :479); stage: other (cadence); evidence: clears `last_instance` in seldon.yaml, commits, second pass creates nothing
- reading B ids test_a_hand_cleared_last_instance_still_creates_nothing: class R2; also W; rule: existing_instance seldon/core/cadence.py:298; stage: other: cadence; evidence: two passes; the check is the file glob not the config field

### test_a_second_pass_in_the_same_period_creates_nothing
- reading A: class cell `R2`; rule: `commands/dispatch.py:1909-1945 in _cadence` (`if not row["due"] or row["instance"]: continue` :1911); the fact is `core/cadence.py:298 existing_instance` (directory glob) via `:461 evaluate_entry`; stage: other (cadence); evidence: two passes; one `cadence_created`, HEAD unchanged (HEAD half is W)
- reading B: class R2; also W; rule: _cadence seldon/commands/dispatch.py:1912-1913; stage: other: cadence; evidence: two once passes then git HEAD and cadence_created count unchanged

### test_a_template_that_cites_no_design_note_is_refused_and_the_instance_is_removed
- reading A: class cell `W`; rule: `_create_instance` :1989-2002 (real `seldon.commands.cc.register_task_file` raises, then `git rm --cached` and unlink); stage: filing/registration; evidence: registration refusal comes from the real register path; asserts no file, no event, clean tree
- reading B: class R1; also R2; rule: references_a_design_note seldon/core/governed.py:1557; stage: other: cadence; evidence: template without Implements then 'registration failed, instance removed' (removal at commands/dispatch.py:1998-2003)

### test_status_reports_the_cadence_and_writes_nothing
- reading A: class cell `W`; rule: `commands/dispatch.py:847 dispatch_status` (`_cadence_rows` :858, render :956-961) over `core/cadence.py:461 evaluate_entry`; stage: other (status); evidence: `status` output lines and store bytes unchanged; the row values are R1-ish (`evaluate_entry` reads one directory)
- reading B: class R2; also W; rule: dispatch_status seldon/commands/dispatch.py:956-962; stage: other: cadence; evidence: status output 'DUE, no instance' and store bytes unchanged

## tests/test_desk004r_tool_commits_what_it_writes.py

### test_a_refused_hook_commit_raises_and_leaves_the_index_as_found
- reading A: class cell `W-adapter`; rule: `core/hooks.py:288-292 in commit_hooks` (refusal -> `git reset`, `HookError`); stage: hooks (commit hook install); evidence: a failing interpreter makes the real hook refuse; index empty, file left on disk
- reading B ids test_a_refused_hook_commit_raises_and_leaves_the_index_as_found: class W; also -; rule: commit_hooks seldon/core/hooks.py:286-292; stage: other: hooks install; evidence: install with a failing interpreter raises HookError; index unstaged (real git commit)

### test_install_is_idempotent_and_commits_nothing_twice
- reading A: class cell `W-adapter`; rule: `install` :296, `commit_hooks` :283-284 (nothing to commit); stage: hooks (commit hook install); evidence: second install: no commit, HEAD unchanged
- reading B ids test_install_is_idempotent_and_commits_nothing_twice: class W; also -; rule: install seldon/core/hooks.py:296-325; stage: other: hooks install; evidence: second install leaves HEAD unchanged and commits nothing (real git end state)

### test_a_fresh_install_leaves_the_tree_clean
- reading A: class cell `W-adapter`; rule: `core/hooks.py:296 install` -> `:274 commit_hooks` (real git add/commit through the installed hooks); stage: hooks (commit hook install); evidence: scratch git repo; porcelain empty, HEAD holds the three hook files alone
- reading B: class W; also -; rule: install seldon/core/hooks.py:296; stage: other: hooks; evidence: H.install then porcelain empty and HEAD holds the hook files alone

### test_the_cli_install_leaves_the_tree_clean_and_names_the_commit
- reading A: class cell `W-adapter`; rule: `commands/hooks.py:32 hooks_install` -> `H.install` :296; stage: hooks (commit hook install); evidence: `run_cli(hooks_group, ["install"])` output and clean tree
- reading B: class W; also -; rule: install seldon/core/hooks.py:296; stage: other: hooks; evidence: hooks install CLI exit 0, output names commit, tree clean

### test_an_untracked_hook_an_earlier_install_left_is_committed
- reading A: class cell `W-adapter`; rule: `core/hooks.py:262 uncommitted_hooks` (git status + exact bytes) -> `commit_hooks` :274; stage: hooks (commit hook install); evidence: `install(commit=False)` then `install()`; nothing written, tree clean
- reading B: class W; also -; rule: install seldon/core/hooks.py:296; stage: other: hooks; evidence: re-run install writes nothing and commits the untracked hook

### test_ensure_installed_does_not_commit_outside_the_lease
- reading A: class cell `W-adapter`; rule: `core/hooks.py:486 ensure_installed` (`install(commit=False)` :504), then `core/reconcile.py:459 reconcile` commits class `hooks`; stage: hooks (commit hook install) + sweep and reconcile; evidence: HEAD unchanged after `ensure_installed`; `R.reconcile` makes one `hooks` commit; tree clean
- reading B: class R2; also W; rule: ensure_installed seldon/core/hooks.py:486; stage: other: hooks; evidence: HEAD unchanged after ensure_installed; reconcile commits class hooks

### test_an_untracked_addendum_to_a_tracked_base_is_reconciled
- reading A: class cell `R2`; rule: `core/reconcile.py:380-383 in classify` (untracked addendum whose base is registered -> `task_files`), committed by `reconcile` :459; stage: sweep and reconcile; evidence: `R.reconcile` with `registered={"cc_tasks/t.md"}`; one `task_files` commit holding the addendum alone
- reading B: class R2; also W; rule: classify seldon/core/reconcile.py:302; stage: sweep and reconcile; evidence: untracked addendum to tracked base admitted as task_files then committed alone

## tests/test_disp004r_cross_repo_push.py

### test_a_session_committing_in_two_repositories_is_pushed_in_both
- reading A: class cell `W`; rule: `cross_repo_launch` D:2239 at launch, `push_cross_repo` D:2251 at the merged finish; stage: other (cross-repo push at finish); evidence: `dispatch once`; launch and finish events carry `push_repos`, origin of sibling caught up
- reading B: class R2; also W; rule: push_cross_repo seldon/core/dispatch.py:2251; stage: other: cross-repo push; evidence: dispatch once; finish push_repos push == pushed, evidence repo stays ahead by 1, sibling on origin

### test_a_named_repository_whose_head_did_not_move_is_not_pushed
- reading A: class cell `R2`; rule: D:2262-2265 in `push_cross_repo` (HEAD read with `WT.rev`, then the comparison); stage: other (cross-repo push at finish); evidence: sibling ahead before launch; asserts `push == "unmoved"`
- reading B: class R2; also W; rule: push_cross_repo seldon/core/dispatch.py:2251; stage: other: cross-repo push; evidence: push["push"] == "unmoved" and _ahead(other) == 1 after a whole pass

### test_an_unmerged_finish_pushes_nothing_elsewhere_and_says_what_it_held
- reading A: class cell `R2`; rule: `held_cross_repo` DW:3056-3063 (reads HEAD, then decides), called at DW:3073-3074 in `_finish_unmerged`; stage: other (cross-repo push at finish); evidence: stub exits 1; asserts `held_unmerged`
- reading B: class R2; also W; rule: held_cross_repo seldon/commands/dispatch_worktree.py:3056-3063; stage: other: cross-repo push; evidence: session_failed finish; held["push"] == "held_unmerged"; _ahead(other) == 1

## tests/test_dispatch_premises.py

### test_a_task_with_no_premises_block_launches_and_its_launch_lists_the_review
- reading A: class cell `R1 + W`; rule: `core/stations.py:2436 review_premises`, `parse_premises` :683 (declared False, outcomes true / not_evaluated); the launch payload carrying it is the pass; stage: stations/stop gate (station a, premises); evidence: two launches; `premises.declared is False`; outcomes `["true","not_evaluated"]`; `inspection_reserve.share == 0.1`
- reading B ids test_a_task_with_no_premises_block_launches_and_its_launch_lists_the_review: class W; also -; rule: review_premises seldon/core/stations.py:2436; stage: eligibility; evidence: two real passes: dispatch_launched payload carries premises review and inspection_reserve share

### test_plant_a_held_lease_in_a_named_sibling_repository_refuses
- reading A: class cell `R1 + R2 + W-adapter`; rule: hold reason: `core/stations.py:2331 _holds(body, consumer, reads)` (pure); `environment_premise` :2370 takes `lease_held` but reads kit.yaml and git pins (`environment_pin` :2349); once per window: `commands/dispatch.py:3614-3628 in _premise_review`; stage: stations/stop gate (station a, environment premise); evidence: real `D.Lease` held on sibling; two passes write one `environment_in_flight`; after release a launch
- reading B ids test_plant_a_held_lease_in_a_named_sibling_repository_refuses: class W; also -; rule: environment_repositories seldon/core/stations.py:2301; stage: eligibility; evidence: real Lease held in sibling: pass refuses environment_in_flight once, launches after release

## tests/test_sel023_filing_kind_hand_dispatch_file_and_push.py

### test_a_refused_cc_file_leaves_the_tree_as_it_was
- reading A: class cell `W (whole command)`; rule: `core/filing.py:835-852 in file_task` (refusal -> `_remove_unborn` :727); stage: filing/registration; evidence: `FilingError` no_header; file gone, `git status` empty
- reading B ids test_a_refused_cc_file_leaves_the_tree_as_it_was: class R1; also W; rule: static_checks seldon/core/dispatch.py:1792; stage: other: registration; evidence: file_task raises FilingError no_header; tree clean (real git and Neo4j end state)

### test_fixture_a_headerless_filing_registers_and_every_pass_lists_it_as_a_filing
- reading A: class cell `W`; rule: `commands/cc.py:1394 register_task_file` (records `task_kind`, `filed_by`, commits) then a pass: `core/dispatch.py:3294 evaluate` (:3315 reads the recorded kind); stage: filing/registration + eligibility; evidence: real registration, graph properties, clean tree, then `once` output "not_a_candidate: filing"
- reading B: class R1; also W; rule: static_checks seldon/core/dispatch.py:1823-1829; stage: eligibility; evidence: register filing then pass prints not_a_candidate: filing

### test_a_filing_registered_before_the_header_is_retagged_by_one_task_update
- reading A: class cell `W`; rule: `commands/task.py:460 _retag` (CLI `task update --kind filing`) then `evaluate` :3315 in the next pass; stage: filing/registration + eligibility; evidence: pass, CLI retag, pass; the refusal line changes from `source_file_missing` to `filing`
- reading B: class R2; also W; rule: _retag seldon/commands/task.py:460-480; stage: other: registration; evidence: task update --kind filing then pass lists filing

### test_cc_file_writes_commits_and_registers_under_the_lock_a_pass_cannot_enter
- reading A: class cell `W (whole command)`; rule: `core/filing.py:778 file_task` (lock :821, write, register) against `commands/dispatch.py:765 _filing_guard` (:776-782 `skipped`); stage: filing/registration; evidence: probe inside `register_task_file` sees the untracked file and a skipped guard; tree clean and node registered after
- reading B: class R2; also W,W-adapter; rule: _filing_guard seldon/commands/dispatch.py:765-790;seldon/core/filing.py:778-800; stage: other: registration; evidence: probe inside window sees guard skipped; tree clean after cc file

### test_a_pass_that_finds_the_filing_lock_held_evaluates_nothing
- reading A: class cell `R2`; rule: `commands/dispatch.py:776-782 in _filing_guard` and `:1117-1120 in dispatch_once` (skip the pass, record `refused`/`filing_lock`); the lock is a real `D.acquire_waiting` flock; stage: other (pass entry); evidence: holds `F.filing_lock` around `once`; "filing lock:" and "evaluated nothing", no dirty_tree
- reading B: class R2; also W; rule: _filing_guard seldon/commands/dispatch.py:765-790; stage: other: registration; evidence: output has filing lock and evaluated nothing, no dirty_tree

### test_commit_governed_registers_an_unregistered_task_file_in_the_same_call
- reading A: class cell `W (whole command)`; rule: `core/desktop_commit.py:574 commit_governed` -> `:537 register_committed_tasks` (base files only: `:533 is_base_task_file`, R1); stage: filing/registration (governed commit); evidence: real commit + graph node; addendum not registered; tree clean
- reading B: class R2; also W; rule: register_committed_tasks seldon/core/desktop_commit.py:537-570; stage: other: desktop commit; evidence: registered only base task file never an addendum, status clean

### test_commit_governed_keeps_the_commit_when_registration_refuses
- reading A: class cell `W (whole command)`; rule: `commit_governed` :653-662 (commit first, then `register_committed_tasks` :537-571 returns an `unregistered` row); stage: filing/registration (governed commit); evidence: committed and `unregistered[0].refusal` has no_header; tree clean
- reading B: class R2; also W; rule: commit_governed seldon/core/desktop_commit.py:662-666; stage: other: desktop commit; evidence: committed with unregistered row no_header and tree clean

### test_the_holders_tick_pushes_a_commit_made_while_its_session_runs
- reading A: class cell `R2`; rule: `commands/dispatch.py:814-822 _pushing` -> `:825-837 _push_unless_tried`; no pass is run, the push is real; stage: sweep and reconcile (push); evidence: calls `S._pushing(inspector, p, cfg)()` directly; origin head == new commit
- reading B: class R2; also W-adapter; rule: _pushing seldon/commands/dispatch.py:814-838; stage: other: push; evidence: tick passes inspector answer through and origin head moved

## tests/test_sel025_dispatcher_cannot_dirty_its_own_tree.py

### test_a_filing_by_kind_or_by_status_is_its_own_class_and_scratch_is_not
- reading A: class cell `R2`; rule: `core/reconcile.py:390-395 in classify`, `filing_path` :266 (reads the file), `is_filing_text` :256 (pure half); stage: sweep and reconcile; evidence: files written in a bare git repo; `R.classify` classes and `unreconciled` compared
- reading B: class R1; also R2; rule: is_filing_text seldon/core/reconcile.py:256; stage: sweep and reconcile; evidence: classes filing paths by Kind or Status header; nested and scratch unreconciled (reads files)

### test_each_filing_is_its_own_path_limited_commit_with_the_dispatcher_subject
- reading A: class cell `R1 + W-adapter`; rule: `core/reconcile.py:569 _filing_groups`, `message_for` :442 (pure); the commits are `reconcile` :459 through `commit_paths` `core/dispatch.py:2031` (real git); stage: sweep and reconcile; evidence: `R.reconcile`; two commits, each one path, subject `dispatcher: filing: <name>`; `src.py` unreconciled
- reading B: class R2; also W-adapter; rule: _filing_groups seldon/core/reconcile.py:569; stage: sweep and reconcile; evidence: one commit per filing, subject dispatcher: filing: <basename>

### test_an_untracked_filing_is_committed_by_the_pass_and_the_next_candidate_launches
- reading A: class cell `W`; rule: `_reconcile` `commands/dispatch.py:466` then c7 then a launch in one pass; stage: sweep and reconcile; evidence: `make_project`; `once` prints `filing_committed:` and "launching", no `dirty_tree`; subject in git log
- reading B: class R2; also W; rule: reconcile seldon/core/reconcile.py:459; stage: sweep and reconcile; evidence: pass prints filing_committed, launching, no dirty_tree

### test_an_untracked_scratch_file_still_refuses_and_is_named
- reading A: class cell `R1 + R2`; rule: the line: `commands/dispatch.py:2442 _refusal_lines` (:2470-2476, pure); the reason: `core/reconcile.py:398-421 in classify` (quiet period from `time.time()` and file mtime); stage: sweep and reconcile; evidence: `once`; no launch, `dirty_tree`, "unreconciled: cc_tasks/scratch.md: a Desktop write inside its quiet period"; HEAD unmoved
- reading B: class R2; also W; rule: classify seldon/core/reconcile.py:302; stage: sweep and reconcile; evidence: scratch.md refused dirty_tree, unreconciled named, HEAD unchanged

## tests/test_sel034_kept_worktree_events.py

### test_a_kept_tree_of_a_live_task_union_merges_its_events_into_mains_log
- reading A: class cell `R2 + W-adapter`; rule: `commands/dispatch_worktree.py:3233-3249 in reconcile_kept_events` (missing lines, then `state not in K.DISCARD_STATES` -> append and record); facts from `core/kept_events.py:63 worktree_lines`, `:110 missing_from_main` (git, files) and the graph state; stage: sweep and reconcile (kept events); evidence: log vs live graph disagree before, agree after; one `kept_events_reconciled`; second call returns None
- reading B ids test_a_kept_tree_of_a_live_task_union_merges_its_events_into_mains_log: class W; also -; rule: reconcile_kept_events seldon/commands/dispatch_worktree.py:3217; stage: sweep and reconcile; evidence: kept tree events union-merged into main log, log and live graph agree, rerun idempotent (git and Neo4j)

### test_a_reconciled_branch_still_merges_its_copies_dropped
- reading A: class cell `W-adapter`; rule: `core/kept_events.py:272 reconciled_ids` (reads the store file), `:299 drop_reconciled` (commits in the worktree), `core/worktree.py:318 rebase`, `:381 check_union_text` on real git; stage: merge decision (union store); evidence: real rebase keeps both copies; drop, union check ok, fast-forward, unique event ids
- reading B: class R2; also W; rule: drop_reconciled seldon/core/kept_events.py:299-340; stage: sweep and reconcile; evidence: after rebase drop_reconciled drops duplicates; ff merge leaves one line per id

## tests/test_sel042_verify_pending_and_name_limit.py

### test_registration_warns_when_the_stem_leaves_little_room_for_an_addendum
- reading A: class cell `R1`; rule: `commands/cc.py:1916 stem_room_warning` (limit read from `pathconf`); stage: filing/registration; evidence: three stems, warning text
- reading B ids test_registration_warns_when_the_stem_leaves_little_room_for_an_addendum: class R2; also -; rule: stem_room_warning (reads fs name limit and room check inline) seldon/commands/cc.py:1916-1928; stage: other: registration; evidence: warning for 180-char stem leaves 48 bytes below 60 and none for HB207 stem

### test_verify_reports_the_pending_records_and_does_not_raise
- reading A: class cell `R1 + W-adapter`; rule: summary line: `commands/verify.py:287 _pending_line`; the read is `commands/verify.py:206 check_decisions` over a real register in a linked worktree and its Neo4j projection; stage: other (seldon verify); evidence: three pending record files, result `pass` with the pending line
- reading B ids test_verify_reports_the_pending_records_and_does_not_raise: class R2; also W; rule: check_decisions (pending line inline in the check) seldon/commands/verify.py:206-286; stage: other: verify; evidence: check_decisions in a worktree with 3 pending records passes and summary holds the pending line

### test_at_the_limit_a_name_fits_and_one_byte_over_is_refused_with_the_room_left
- reading A: class cell `R1 + W-adapter`; rule: `core/filing.py:123 name_refusal`, `addendum_slug_room` :118 (the limit comes from `name_limit`); the real writes probe the file system; stage: filing/registration; evidence: 255-byte and 256-byte names, message text
- reading B: class R2; also W-adapter; rule: name_refusal (limit read from the volume inline) seldon/core/filing.py:123-141; stage: other: registration; evidence: F.name_refusal(tmp_path, over) says is 256 bytes; the file system takes the 255 byte name and OSError on over params: both ids (ascii, two_byte_utf8) R2 also W-adapter

### test_a_task_name_over_the_limit_names_the_room_after_the_date
- reading A: class cell `R1`; rule: `core/filing.py:123 name_refusal` (limit read from `pathconf`); stage: filing/registration; evidence: 259-byte name, message text
- reading B: class R2; also -; rule: name_refusal seldon/core/filing.py:123-141; stage: other: registration; evidence: msg has 259 bytes and 241 byte(s) are left for the slug

## tests/test_sel052_stop_gate_dirt.py

### test_a_clean_worktree_ends_on_its_first_stop
- reading A: class cell `R2`; rule: same lines (negative control); stage: stations/stop gate; evidence: committed work; verdict `pass`
- reading B ids test_a_clean_worktree_ends_on_its_first_stop: class R2; also W-adapter; rule: _session_dirt seldon/commands/dispatch_stations.py:542-565; stage: other: stop gate; evidence: Stop hook run as a child process in a clean committed worktree returns None and verdict pass; dirt from WT.dirty_paths worktree.py:267

### test_a_session_that_leaves_an_untracked_path_is_held_to_remove_it
- reading A: class cell `R2`; rule: core/stations.py:2007-2016 in `stop_gate`; the path's spelling (`graphs/`) is git's own collapse, read by `_session_dirt` commands/dispatch_stations.py:542 (adapter fact); stage: stations/stop gate; evidence: real Stop hook child process in a worktree; block, then pass after removal
- reading B ids test_a_session_that_leaves_an_untracked_path_is_held_to_remove_it: class R2; also W-adapter; rule: _session_dirt seldon/commands/dispatch_stations.py:542-565; stage: other: stop gate; evidence: untracked archive:inbox dir blocks the stop naming 'graphs/'; verdict pass after removal; hook child process

## tests/test_sel055_scheduled_gate.py

### test_the_scheduled_run_checks_out_main_records_it_and_leaves_no_checkout
- reading A: class cell `W-adapter`; rule: `commands/dispatch_gate.py:197 run_scheduled` (real `git worktree add --detach`, `GP.run`, `_clear` :172); stage: gate record; evidence: temp git repo, no `gate_main` worktree left
- reading B: class W; also -; rule: run_scheduled seldon/commands/dispatch_gate.py:197-300; stage: gate plan and record; evidence: command ran in main checkout, gate_run recorded, no gate_main worktree left

### test_a_red_scheduled_run_rings_once_per_closure_and_a_pass_lifts_it
- reading A: class cell `R2`; rule: `commands/dispatch_gate.py:274-298 in run_scheduled` (`opened`/`closed` from `was_red` :247 and the result); stage: gate record; evidence: three runs, one `main_red` notify line, then `main_green`
- reading B: class R2; also W; rule: run_scheduled seldon/commands/dispatch_gate.py:197-300; stage: standing conditions and streaks; evidence: second red opens nothing, one notify line; pass closes

### test_an_idle_pass_runs_the_scheduled_gate_and_a_red_one_opens_an_issue
- reading A: class cell `W`; rule: `commands/dispatch.py:2150 in _pass` -> `commands/dispatch_gate.py:323 maybe_run` -> `run_scheduled` -> `_open_issue` :302 -> commit; stage: gate record; evidence: `once`, one scheduled `gate_run`, one `main_red` Issue in Neo4j, store committed
- reading B: class R1; also W; rule: scheduled_due seldon/core/gate_plan.py:424-452; stage: gate plan and record; evidence: idle pass runs scheduled gate, opens main_red Issue, record committed, not due again

### test_under_a_red_main_a_branch_that_selects_tests_is_closed_and_a_fix_merges
- reading A: class cell `W`; rule: `_merge` passes `closure=red` to `_gate` (`commands/dispatch_worktree.py:2272`); the rule is `plan` :641-663 (R2, tests 9-11) and `closure_admits` :486 (R1); stage: merge decision; evidence: two tasks, two passes, `regate_red` then merged
- reading B: class R2; also W; rule: plan seldon/core/gate_plan.py:514-689; stage: merge decision; evidence: merge_blocked regate_red with failed files selected; fix merges

### test_under_a_red_main_an_inert_branch_merges
- reading A: class cell `W`; rule: same wiring; rule repeated from test 10; stage: merge decision; evidence: docs-only branch merges, `applied == "inert"`
- reading B: class R2; also W; rule: plan seldon/core/gate_plan.py:514-689; stage: merge decision; evidence: docs-only branch merges, main_red applied inert

### test_a_lane_branch_with_no_evidence_merges_on_its_selected_gate_and_the_record_says_so
- reading A: class cell `W`; rule: lane supervisor -> `_merge` (`is_lane`, `lane=is_lane` to `_gate`) -> `record_payload(lane=True)`; stage: merge decision; evidence: lane task, waits for finish, `merge.lane` and `gate_run.lane`
- reading B: class R2; also W; rule: plan seldon/core/gate_plan.py:514-689; stage: merge decision; evidence: lane branch merges on scoped declared_none gate, record lane True

## tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py

### test_a_deletion_outside_the_roots_or_never_tracked_is_still_refused
- reading A: class cell `R2`; rule: `core/desktop_commit.py:599-628 in commit_governed` (OUTSIDE_ROOTS :605-607; NOT_FOUND :627-628, after `is_file`/`_tracked` reads); stage: filing/registration (governed commit); evidence: two `commit_governed` calls on the `repo` fixture; refusal codes
- reading B ids test_a_deletion_outside_the_roots_or_never_tracked_is_still_refused: class R2; also W-adapter; rule: commit_governed seldon/core/desktop_commit.py:604-628; stage: other: desktop commit; evidence: refusal == OUTSIDE_ROOTS then NOT_FOUND (real git, tracked-ness read)

### test_an_operators_move_is_one_governed_commit
- reading A: class cell `W-adapter`; rule: `core/desktop_commit.py:574 commit_governed` -> `core/dispatch.py:2031 commit_paths(deletions=...)` against real git; the admit decision is inline at desktop_commit.py:613-626 with `:485 deletion_refusal` (R2); stage: filing/registration (governed commit); evidence: `git show --name-status` is A + D in one commit, tree clean, unrelated file untouched
- reading B: class R2; also W; rule: commit_governed (deletable decision inline, then git commit) seldon/core/desktop_commit.py:574; stage: other: desktop commit; evidence: DC.commit_governed(...) committed, HEAD shows A done/ and D item, out.deleted

### test_a_glob_takes_the_items_and_leaves_done_out
- reading A: class cell `R1 + W-adapter`; rule: `core/desktop_commit.py:302 kind_of` (glob via `WM.match`), `:318 message_for`; the commit itself is real git; stage: filing/registration (governed commit); evidence: commits the item, refuses `done/` as OUTSIDE_ROOTS naming the pattern
- reading B: class R2; also W; rule: commit_governed (OUTSIDE_ROOTS decision inline) seldon/core/desktop_commit.py:574; stage: other: desktop commit; evidence: for_operator/[0-9]*.md commits the item; the done/ copy refusal == DC.OUTSIDE_ROOTS

### test_every_exact_path_and_directory_works_as_before
- reading A: class cell `R1 + W-adapter`; rule: `core/desktop_commit.py:211 _declared_paths` (one `is_dir` probe), `:302 kind_of`, `:318 message_for`; stage: filing/registration (governed commit); evidence: one real commit; asserts the message text
- reading B: class R2; also W; rule: commit_governed seldon/core/desktop_commit.py:574; stage: other: desktop commit; evidence: paths friction-log.md, docs/x.md, odd[1].md commit with message desktop: file: ...; docs: x.md

### test_a_renumbered_task_carries_its_new_number_into_its_own_checks_and_addendum_glob
- reading A: class cell `R1`; rule: `core/ooda.py:520 rereferenced`, `:488 retitled`, `:478 renumbered_name`; reached through `:621 retry_registration` -> `:564 repair` with register/holders/allocate/review injected (repair renames and writes the file); stage: filing/registration (registration retry); evidence: tmp dir, no git, no graph; asserts the rewritten text and the change lines
- reading B: class R2; also -; rule: retry_registration (renumbering rewrite inline over the task file) seldon/core/ooda.py:621; stage: other: registration; evidence: O.retry_registration(...) rewrites cc_tasks file; NEW RESULT path in text and OLD not in text

## tests/test_sel114_supervisor_lost.py

### test_planted_control_a_holder_that_is_alive_is_left_alone
- reading A: class cell `W-adapter`; rule: `D.worktree_holder_alive` D:2844 (pid liveness), called at DW:596 in `_reap_stale`; stage: sweep and reconcile; evidence: lease names a live `sleep 60` pid; asserts task returned as live, still `in_progress`
- reading B ids test_planted_control_a_holder_that_is_alive_is_left_alone: class R2; also W-adapter; rule: _reap_stale seldon/commands/dispatch_worktree.py:572-584; stage: sweep and reconcile; evidence: live sleep child pid in the lease so _reap_stale returns it live; no supervisor_lost and task stays in_progress (liveness core/dispatch.py:2844)

### test_planted_control_a_session_that_did_not_exit_0_is_blocked
- reading A: class cell `R2`; rule: DW:721-725 in `lost_landing` (reads the log through `session_exit` DW:661); stage: finish classification; evidence: log's `EXIT=0` rewritten to `EXIT=1`; asserts blocked, no `supervisor_lost`
- reading B ids test_planted_control_a_session_that_did_not_exit_0_is_blocked: class R2; also W; rule: lost_landing seldon/commands/dispatch_worktree.py:691-725; stage: sweep and reconcile; evidence: log EXIT=0 rewritten to EXIT=1 so code != 0 missing and the task is blocked as before; fixture ran a stub session pass

### test_a_finished_task_whose_supervisor_died_is_landed_by_the_next_pass
- reading A: class cell `W`; rule: `_reap_stale` DW:572 -> `lost_landing` DW:691 -> `land_lost` DW:775 -> `_merge`; stage: sweep and reconcile; evidence: real pass with `_merge` made to raise, then `_reap_stale`; asserts `supervisor_lost`, finish `merged`/`finished_by: pass`, file on main
- reading B: class R2; also W; rule: lost_landing seldon/commands/dispatch_worktree.py:691-760; stage: sweep and reconcile; evidence: supervisor_lost then merged finished_by pass and task completed

### test_planted_control_a_branch_without_a_committed_result_is_blocked
- reading A: class cell `R2`; rule: DW:726-729 in `lost_landing` (`WT.show` on the branch); stage: finish classification; evidence: RESULT `git rm`ed on the branch; asserts blocked as before
- reading B: class R2; also W; rule: lost_landing seldon/commands/dispatch_worktree.py:726-729; stage: sweep and reconcile; evidence: RESULT removed from branch so blocked as before

### test_planted_control_an_unpassed_stop_gate_is_blocked
- reading A: class cell `R2`; rule: DW:730-737 in `lost_landing` (`is_green` DW:3656 is already pure); stage: finish classification; evidence: a `block` stop-gate event appended; asserts blocked
- reading B: class R2; also W; rule: lost_landing seldon/commands/dispatch_worktree.py:733-737; stage: sweep and reconcile; evidence: stop gate verdict block so blocked as before

## tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py

### test_the_merge_round_runs_the_deferred_full_gate_and_merges_on_its_gate_run
- reading A: class cell `W`; rule: `_merge` :2098-2099 (`owes_full`), :2272-2277 (`_gate(..., full=owes_full)`), then merge; stage: merge decision; evidence: scaffold pass with `_gate_reading` patched; `fulls == [True]`, evidence `merge_gate`, file on main
- reading B: class R1; also W; rule: deferred_full_tier seldon/commands/dispatch_worktree.py:2098-2099; stage: merge decision; evidence: once pass asks planner full=True, merges on merge_gate gate_run, file on main

### test_the_merge_round_blocks_when_the_deferred_full_gate_fails
- reading A: class cell `R2`; rule: `commands/dispatch_worktree.py:2268-2276 in _merge` (no evidence -> run gate -> `regate_red`, `evidence_gate=True`); stage: merge decision; evidence: scaffold pass, `gate_command: false`; `merge_blocked`/`regate_red`, not on main
- reading B: class R2; also W; rule: merge round (owes_full re-gate) seldon/commands/dispatch_worktree.py:2098-2099, seldon/commands/dispatch_worktree.py:2252-2254; stage: merge decision; evidence: gate_command false then merge_blocked regate_red, file not on main

## tests/test_sel145_own_code_merged_routes.py

### test_a_pass_step_that_reports_every_exception_passes_own_code_merged_through
- reading A: class cell `W`; rule: seldon/commands/dispatch.py:598-603 in `_record_pending` (:593; its `except Exception` does not contain the signal); stage: release; evidence: `W.record_pending` patched to raise; `S._record_pending(None, {}, ...)` raises it; in-process, no project
- reading B ids test_a_pass_step_that_reports_every_exception_passes_own_code_merged_through: class R1; also -; rule: OwnCodeMerged seldon/commands/dispatch.py:1148; stage: other: own-code merge signal; evidence: S._record_pending(...) raises S.OwnCodeMerged through its except Exception (BaseException subclass)

## tests/test_worktree_shared_state.py

### test_two_worktrees_register_and_complete_concurrently
- reading A: class cell `W-adapter`; rule: no single rule: `seldon cc register` and `seldon cc complete` as child processes in two worktrees against one Neo4j database, then git's union merge of the store checked by `check_union_text` seldon/core/worktree.py:381; stage: filing/registration; evidence: graph rows counted per `source_file`; both branches rebased and fast-forwarded; main's store holds every event once
- reading B: class W; also -; rule: - seldon/core/worktree.py:381; stage: other: event store; evidence: two concurrent seldon subprocesses in two worktrees, then rebase and ff-merge; graph and store hold every event


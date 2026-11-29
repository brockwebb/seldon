# RESULT: SEL-068, the worktree station is live, so a parallel supervisor inspects its session as the serial pass does

**Task:** `cc_tasks/2026-11-29_SEL-068_the_worktree_station_is_live_so_a_parallel_supervisor_inspects_its_session.md`
(`0862d1d4`). **Branch:** `worktree-linked-wishing-brook`. Not merged and not completed: the dispatcher does both.
**Addenda to the task:** none found (glob `*SEL-068_the_worktree_station*ADDENDUM*.md`, 2026-11-29).
Recall used: seldon:AD-038-R4, seldon:AD-037-R25

(AD-038-R4 and AD-037-R25 are why the session's `part_complete`, `stop_gate`, `stop` and `huddle` already reach the
primary's store from a linked worktree. So the work was only the inspection, with no store routing. The red test
showed it: `part_complete` and `stop_gate` were in the primary's store, and no `milestone`.)

## What was done (Part A)

1. **Red test first** (`tests/test_dispatch_parallel_held.py::test_a_session_a_parallel_pass_launched_is_inspected_by_its_supervisor`).
   It runs a real `seldon dispatch once` at `max_parallel: 2`, with a scratch accepted opt-in record anchored at
   AD-037-R9 that names the scaffold project and is read by the real `parallel_opt_ins`. A real detached supervisor
   runs the stub session in a real worktree. The stub declares Part A, writes its `part_complete` and runs its Stop
   hook, then stays alive until a `milestone` appears in the primary's store. A new scaffold step, `await_event`,
   does this wait under a ceiling, and it is not a sleep. No pass runs while the test waits, so only the supervisor
   can write the milestone. The test asserts that the milestone answers the `part_complete`, is written before
   `dispatch_finished`, and that the branch merges.
   - Red on the base: the pass refused (`held by the station(s) not live: worktree`).
   - Red with only the literal flipped to True: the session's wait ran out. The task's events were `dispatch_launched,
     part_complete, stop_gate, dispatch_worktree_named, dispatch_finished, worktree_removed`, with no milestone.
2. **The supervisor inspects** (`seldon/commands/dispatch_worktree.py` `_supervise`). `S._run` now gets the same
   `inspector`, `inspect_every_s=cfg["poll_interval_s"]` and `on_reap` (`ST.record_reap`) as the serial worktree
   launch. The inspector is `SUPERVISOR_INSPECTOR(project_dir, cfg, task_id)`, and `SUPERVISOR_INSPECTOR` is bound to
   `dispatch_stations.holder_inspector`.
3. **The flag is read from the code path** (`seldon/core/stations.py` `stations_live`). `"worktree"` is
   `dispatch_worktree.SUPERVISOR_INSPECTOR is dispatch_stations.holder_inspector`.
   `test_the_worktree_station_is_read_from_the_supervisors_inspector` rebinds it and sees `worktree` and `all` go
   False.
4. **No opt-in record was written** for any project. `parallel_hold` on seldon now reads `held_by: opt_in`: "every
   station is live; held only by the absence of an accepted record anchored at AD-037-R9 naming this project (one
   written now takes effect)".

### Decisions taken on the grounding (L4), for the operator to override

1. **The inspected session gets its own process group, and the lease records it.** `_run` starts an inspected
   session with `start_new_session=True`, so a reap (`_reap_group`) ends its children. The serial holder has always
   done this. Before, a supervisor's session ran in the supervisor's `setsid` group, and
   `_terminate_orphaned_session` killed that group when a supervisor died alone. To keep that guarantee, `_run` gains
   an `on_spawn` callback, and the supervisor writes `session_pgid` into its worktree lease. The orphan path now
   signals both `pgid` and `session_pgid`. `test_a_supervisor_killed_alone_has_its_orphaned_session_terminated` passes
   unchanged. `test_a_killed_supervisor_is_marked_by_the_next_pass_and_its_worktree_kept` simulated "the supervisor
   and its session killed" with one `killpg` of the supervisor's group, so it now kills both recorded groups. What it
   asserts after the kill is unchanged.
2. **The supervisor's tick does not push.** The serial holder wraps its inspector in `_pushing` (AD-038-R21) because
   no pass runs while its session runs. Passes do run beside a supervisor, and they push, so `_pushing` is not used
   here.
3. **Concurrent supervisors share the stations lock.** `inspect_in_flight` takes it non-blocking. A supervisor that
   finds it held skips that tick and inspects at the next one. Every answer is keyed by the event it answers, so no
   record is answered twice (`stations.inspect`).

### Other edits

- `tests/test_sel065_seven_filings.py::test_status_names_the_station_that_holds_parallel_dispatch` pinned
  `worktree` as not live. It now takes the station down by rebinding `SUPERVISOR_INSPECTOR`, and still asserts the
  status line names it.
- `tests/dispatch_scaffold.py`: the stub's `await_event` step (see 1).

## Evidence

- `check: python -m dotenv -f .env run -- python -m pytest tests/test_dispatch_parallel_held.py -q`: 8 passed.
- `check: python -c "from seldon.core.stations import stations_live; assert stations_live()['worktree'] is True"`:
  exit 0.
- Neighbouring suites (`test_dispatch_parallel`, `test_disp004r_cross_repo_push`, `test_dispatch_concurrency`,
  `test_sel065_seven_filings`, `test_dispatch_milestone`, `test_friction002_stop_hook_gate`, `-n 4`): 127 passed and
  1 failed before the killed-supervisor test was updated (decision 1). The 2 killed-supervisor tests pass after it.
- Full suite (`-n 6`, before the commit): `2 failed, 3923 passed, 8 skipped in 3549.41s`. Neither failure is this
  change's:
  - `test_dispatch_stuck_and_journal::test_a_project_with_no_dispatch_block_is_left_alone` asserts the seldon tree
    is clean, and the edits were still uncommitted when it ran. After the commit it passes.
  - `test_dispatch_parallel::test_union_merge_of_two_event_appends_is_valid` failed with `merge_blocked`
    (`main_kept_moving`). SEL-047 recorded this flake at 2 of 20 runs on main. It was measured here with
    `/tmp/sel068_scripts/flake.sh`, 4 runs in each tree, both trees side by side under the same load: this branch 3
    of 4 failed, and a clean `git archive main` copy also 3 of 4 failed. Nothing this change does can move main
    during that test. The inspection ticks every `poll_interval_s` (300 s there), and the test's sessions take about
    15 s. The `session_pgid` write goes to the gitignored `.seldon/`.

## Spend

131,506 agent tokens at Part A's `part_complete` (its own reading), against the task's 0.45M estimate. Zero model
calls in code.

## Open

- AD-037-R9's demand condition is still unmet: no opt-in record exists. An accepted record anchored at AD-037-R9
  that names a project now takes effect for it.

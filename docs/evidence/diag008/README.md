# DIAG-008 evidence: why every seldon merge gate since SEL-199 ran the whole suite

Written by Claude Code, DIAG-008, 2026-12-09 (times UTC). Read-only: nothing here changed code, configuration or
another task's file. The store read is seldon's sealed-outside-the-tree event store
(`<git common dir>/seldon/events.jsonl`, 22,670 lines at the read); line numbers below are its lines.

## Files

| file | what it holds | made by |
|---|---|---|
| `gate_records.txt` | every `gate_run` record since 2026-12-07 with its tier, tests, seconds, fork, table commit, load and ALL its reasons | `tools/gate_records.py` |
| `stop_gate_plans.txt` | each session's Stop-gate plan, launch, redrive and finish since 12-08 22:00 | `tools/stop_gate_plans.py` |
| `schedule_replay.txt` | R38's schedule replayed over the record since 11-27: every anchor and how long it stood; the table's age limit | `tools/schedule_replay.py` |
| `passes.txt` | the dispatcher's passes since 12-01 by whether a session was in flight | `tools/passes.py` |
| `changed_paths.txt` | for each gate the stale table made whole, whether its change had a path the table plans | `tools/changed_paths.py` |
| `red_test_history.txt` | the four red tests in every gate junit since 12-05: outcome, seconds, the gate's size and wall | `tools/red_test_history.py` |
| `machine_load.txt` | sessions and gates of six repositories overlapping each seldon gate since 12-08 22:00 | `tools/machine_load.py` |
| `alone_runs.jsonl`, `alone_progress.txt` | the four red tests run alone on main's head `10fbb5af`, three times each | `tools/alone_run.py` |
| `kept_worktree_runs.txt`, `kept_worktree_runs.jsonl` | each blocked code task's one red test run alone in that task's own kept worktree, three times | `tools/alone_run.py`, run from each worktree |
| `machine_memory.txt` | the machine's memory as read at 12:08 to 12:25 | commands named in the file |

## 1. The rule that makes a plan full, and the rule that would have prevented it

`seldon/core/gate_reach.py` `load` (lines 274 to 303), called by `gate_plan.plan` for EVERY plan where a coverage map
is declared (`gate_plan.py` 567 to 571, `reasons.extend(stale)`, before any changed path is looked at):

    t_table, t_fork = _commit_time(tree, table.commit), _commit_time(tree, fork)
    ...
    elif t_fork - t_table > cmap["max_age_s"]:
        stale.append(f"coverage_map_stale: {rel} was recorded on {table.commit[:10]}, {t_fork - t_table} s before "
                     f"the fork {fork[:10]}; max_age_s is {cmap['max_age_s']}")

The clock is the COMMIT TIME OF THE COMMIT THE TABLE WAS RECORDED ON (`38a53fb0`, 2026-12-07T02:36:47Z), against the
commit time of the branch's fork from main. It is not the time the table file was committed (`cb8ea887`,
2026-12-07T05:33:47Z), which is the time the coordinator's hypothesis used; that is the three hours it did not fit by.
`max_age_s` is 172,800, so any fork committed after **2026-12-09T02:36:47Z** makes the plan full.

The only thing that re-records the table is R38's scheduled run on main (`seldon/commands/dispatch_gate.py`
`run_scheduled` 235 to 243, `record_reach`). When it is due is `gate_plan.scheduled_due` (424 to 451):

    stamps = [x for x in (_ts(last_scheduled(events) or {}), _ts(last_full_pass(events) or {})) if x is not None]
    ...
    anchor = max(stamps)
    age = (now - anchor).total_seconds()
    if age > gcfg["full_overdue_s"]:   ... overdue (any pass)
    if idle and age > gcfg["full_every_s"]:   ... due (a pass with nothing eligible)

`last_full_pass` (333 to 339) is the newest passing full gate AT ANY CALL SITE, so a task's own whole-suite merge
gate moves the anchor. And the pass asks at all only with no session in flight (`dispatch_worktree.py` 333,
`if inplace_claim is None and not running and not dry_run`; the serial pass, `dispatch.py` 2153, `not lane_running`).
Nothing in the launch path reads the schedule (`grep -n "overdue\|scheduled_due" seldon/commands/dispatch_worktree.py
seldon/commands/dispatch_lane.py`: no line), so with a session in flight an overdue run does not hold the next launch.

So there are two clocks with different anchors. The table's runs from the commit it was recorded on and is reset only
by a scheduled run. The schedule's runs from the newest passing full gate and is reset by any task's whole-suite gate,
which re-records nothing.

## 2. Is / is not

| | the five gates before 03:06 (SEL-194 to SEL-198) | the gates from 03:06 on (SEL-199 to SEL-166) |
|---|---|---|
| what ran the tests | the Stop gate in the session, call site `stop_gate` (store lines 21953, 22040, 22158, 22200, 22203) | the merge round, call site `merge_gate` (lines 22293, 22371, 22431, 22469, 22538, 22563, 22588, 22610, 22650) |
| the Stop gate's plan | scoped, run in the hook (`stop_gate_plans.txt`, e.g. line 22201 `"tier": "scoped", "reason": "scoped: documents, task_records, reach"`) | full, not run: `"tier": "full", "reason": "coverage_map_stale: ... 173145 s before the fork cebf56a310; max_age_s is 172800", "deferred": "merge_round"` (line 22289 and every Stop gate after it) |
| the plan's reasons | none (tier `scoped`, `budget` applied) | `requested: --full` (the merge round paying the deferred full gate, SEL-132, `dispatch_worktree.py` 2101 and 2211) and `coverage_map_stale` on all nine; `conftest: tests/conftest.py` as well on the last (SEL-166) |
| fork commit time against 2026-12-09T02:36:47Z | before it: the newest fork is `3fcf1b2f`, 02:14:47Z, 171,480 s after the table's commit | after it: the oldest fork is `cebf56a3`, 02:42:32Z, 173,145 s; then 174,527 up to 199,562 s |
| the table the plan read | `38a53fb045` | `38a53fb045`, the same |
| what the change touched | documents, task records, code, tests | the same kinds; five of the nine changed NO path the table plans (`changed_paths.txt`: SEL-199, SEL-200, DIAG-003, DIAG-004, SEL-159) |
| tests, wall | 182 to 629 tests, 4.5 to 13.7 min | 5,667 to 5,712 tests, 35.6 to 68.2 min |
| outcome | 7 pass, 1 fail that passed on its re-run (SEL-194 round 1, `test_sel175...`) | 5 pass, 4 fail, each on one test of timing |
| other whole suites at the same time | none | from 05:14 on, one or two more (seldon's other lane, factory's merge gates of 2,655 and 2,668 tests) and squiddy's kit pass throughout (`machine_load.txt`) |

Is not: a change to the gate code or configuration (`seldon.yaml`'s gate block last changed in SEL-186, 12-08 05:42;
the nine plans name no `gate_config_changed`); a different table; anything the tasks themselves changed (DIAG-003
and DIAG-004 changed documents only and were full).

## 3. The table-age hypothesis: confirmed, with the clock corrected

Confirmed by the records' own words: all nine whole-suite gates carry `coverage_map_stale: state/reach_table.json.gz
was recorded on 38a53fb045, <N> s before the fork <sha>; max_age_s is 172800`, N from 173,145 to 199,562
(`gate_records.txt`). The last scoped plans forked 171,480 s after the table's commit. The boundary is the rule's own
number to the second.

## 4. Every scheduled whole-suite run on main since 2026-12-07: there is none

`schedule_replay.txt`, over the whole store since 2026-11-27 (R38 was built that day, SEL-055):

- `gate_run` records with call site `scheduled`: **2**, at 2026-12-05T01:12:49Z and 04:02:22Z (lines 19737, 19935),
  both `scheduled: requested: seldon gate main`, that is, run by hand. Both passed. Both are before the table existed.
- `gate_reach_recorded` records (one is written by every scheduled run that passes where `record` is declared): **0**.
- `gate_scheduled_error` records: **0**. No pass in the logs since 12-01 printed a `scheduled gate:` line (`passes.txt`).
- `logs/dispatch/scheduled.gate.log` was last written 2026-12-05T04:02Z.

So the table in use is the one SEL-175's own session recorded by hand (`cb8ea887`). The dispatcher has never started
a scheduled run in seldon, and the re-record SEL-175 built has never run. Nothing stopped it: it was never due.

Why it was never due (`schedule_replay.txt`, the anchors): since 2026-12-04 no anchor stood 24 hours. In the table's
life the anchors were SEL-175's own whole-suite merge gate (12-07 06:08, `gate_config_changed`), SEL-172's (12-07
15:46, `conftest`), SEL-186's (12-08 05:42, `gate_config_changed`), and then SEL-199's (12-09 03:41,
`coverage_map_stale`). The longest stood 21.99 h: SEL-186's, due on an idle pass from 12-09 05:42:24Z. The table went
stale at 02:36:47Z, three hours before that; SEL-199's whole-suite gate passed at 03:41:46Z and moved the anchor.

It sustains itself: a stale table makes every gate whole, and every whole gate that passes moves the anchor. The newest
anchor is SEL-159's gate, 12-09 10:02:39Z; by it the run is next due on an idle pass after 12-10 10:02Z, unless a
whole gate passes first, and every merge is now a whole gate.

And a due run would have found no pass to start on: on 2026-12-09, 0 of 75 passes had no session in flight
(`passes.txt`; the last such pass was 12-08 22:49:47Z).

What the proposed rule would have done on the same record: the table turned 24 h old (`full_every_s`) at
12-08 02:36:47Z; the pass at **12-08 02:37:46Z** had no session in flight and nothing eligible, and 30 passes that
day after it had no session in flight.

## 5. The red tests

`red_test_history.txt`: since 2026-12-05 each of the three tests the task names ran in 40 to 42 gates and failed once,
in three different whole-suite gates on 2026-12-09 between 07:15 and 10:59. None failed in a smaller gate.

| test | runs | failed | usual seconds in a gate (median, largest pass) | seconds when it failed | how it failed (the gate log) |
|---|---|---|---|---|---|
| `test_sel098_kept_hold` ... `records_the_lapse` | 41 | 1 (DIAG-004) | 120, 273 | 669 | `not settled after 120 s`; `could not take the pass lease in 60s` |
| `test_sel098_optimistic_launch` ... `both_merge` | 40 | 1 (SEL-155) | 93, 237 | 210 | `not settled after 90 s`; both tasks had completed |
| `test_dispatch_parallel` ... `orphaned_session_terminated` | 42 | 1 (SEL-162) | 29, 64 | 920 | the session was not yet terminated when the test read the finish |
| `test_sel175` ... `wall_ceiling_starts_no_new_unit` (SEL-166, a fourth blocked task) | 40 | 2 (SEL-191's Stop gate of 423 tests on 12-08 16:19, which passed on its re-run; SEL-166) | 3.9, 16.9 | 1.1 | `ran == 0`: a 0.1 s wall ceiling passed before the first unit started; the gate's record has `asleep_s 1472` |

Each failure is a bound in seconds that the machine did not meet. Alone on main's head: section 7.

## 6. What ran on the machine during those gates

`machine_load.txt` (sessions are launch to finish; a session's own test runs are inside it and are not separate rows):

- SEL-199's gate (03:06 to 03:41) had no other gate of 1,000 tests or more beside it: 35.6 min, load 6.3, pass.
- From 03:53 squiddy's SQ-206 session ran throughout; its kit pass (`pytest .../record_pass/.../squiddy/tests`, pid
  33470) was 6 h 33 min old at 12:08 and held 5.5 GB.
- The four red gates each overlapped: 5 sessions at once (seldon's two lanes, factory's two, squiddy's one), and one
  or two other whole suites (seldon's other lane's gate at `-n 6`; factory's merge gates of 2,655 tests 07:46 to 08:07
  and 2,668 tests 10:37 to 10:55). Load at their start or end was 14.1 to 16.0 on 10 cores. They took 55 to 62 min
  against 35.6 min for the one that ran alone.
- The four whole-suite gates that passed under the same conditions (SEL-200, SEL-201, DIAG-003, SEL-159) took 55.6
  to 68.2 min.

## 7. The four red tests alone, and the machine's memory

- `alone_runs.jsonl`: on main's head `10fbb5af`, each of the four tests passed 3 of 3 alone, at load 3.8 to 9.5. The
  first run of each took 4 to 12 times its later runs (102, 424, 207 and 60 s, then 60 to 270, 17 to 19, and 5 to 6 s).
- `kept_worktree_runs.txt`: SEL-155's, SEL-162's and SEL-166's red test, each in that task's own kept worktree, passed
  3 of 3 at load 12.6 to 16.2. The worktrees were clean afterwards.
- `machine_memory.txt`: swap 36.35 of 36.86 GB at 12:20Z; `fseventsd` 24 GB, 23 GB of it compressed; up 68 days.
- No whole-suite run was made on a quiet machine: none was to be had, and one more suite would have added to the load.

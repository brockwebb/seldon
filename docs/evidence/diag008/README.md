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

Added by the second launch (2026-12-09 23:45 to 2026-12-10 00:30, after the operator's restart; ADDENDUM 01):

| file | what it holds | made by |
|---|---|---|
| `gate_records_after_restart.txt` | every `gate_run` record from 12-09 11:30 on: the whole suites after the restart, the scheduled run, the first scoped plans | `tools/with_store.py tools/gate_records.py STORE 2026-12-09T11:30` |
| `machine_after_restart.txt` | boot time, swap, `fseventsd`'s memory and CPU time, the largest holders, then Spotlight, Time Machine and the processes that commonly subscribe to file events | `tools/machine_now.sh`, `tools/watchers.sh` |
| `fseventsd_in_the_record.txt` | every mention of `fseventsd` in the repositories' task records and documents | `tools/mentions.py fseventsd` |
| `file_counts_sample.json` | what a one-in-twenty sample of the suite left in its temporary root | `tools/file_counts.py` |
| `fse_churn.jsonl` | `fseventsd`'s memory before, during and after files are made and removed, with and without a subscriber that has stopped reading | `tools/fse_churn.py`, `tools/stuck_subscriber.c` |

`tools/with_store.py` runs a tool with the store's path filled in (the worktree guard refuses a command line that
names a path under `.git/`); `tools/task_timeline.py` prints one line per store record naming a task.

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

## 8. Second launch: what the record shows after the first launch ended (12-09 12:51 on)

`gate_records_after_restart.txt`; store lines in brackets.

- The first launch's own merge gate was a whole suite and went red on `tests/test_sel054_identity_and_controls.py`
  [22755, 13:51:22Z, 3,564 s, load 15.8 at its start]. The task was blocked `regate_red` and redriven at 22:49Z
  [22961]. This launch carries the first launch's three commits (cherry-picked) and adds to them.
- The operator restarted the machine at **2026-12-09T14:08:58Z** (`sysctl kern.boottime`).
- Five more whole-suite merge gates ran after the restart, all `coverage_map_stale` [22801, 22808, 22898, 22933,
  22941]; two went red on tests the first launch did not name (`test_sel171...`, then `test_sel014r...`,
  `test_sel054...` and `test_sel184...` in one gate that started at a load of 133).
- **SEL-208 merged at 16:11:47Z** [22903; `eb7cccf2` on main].
- **A scheduled run on main passed at 22:10:56Z** [22957]: 5,754 tests, 1,180 s. Its reason is `scheduled: requested:
  seldon gate main`, the words of a run started from the command line (`seldon/commands/gate.py` 171), and the pass
  log has no `scheduled gate:` line: it was run by hand. SEL-208's rule has not yet started a run itself.
- **The re-record ran for the first time and worked** [22959, `gate_reach_recorded`, outcome `recorded`, 343 units,
  3,202 rows, 2,702.6 s, committed as `8194e7a9`, recorded on `899a5d73`].
- **Every plan since is scoped and budgeted**, reading the table of `899a5d73`: DIAG-004's redrive, 670 tests, 267 s
  [23010]; SEL-162's, 188 tests, 260 s [23042]; SEL-155's, 177 tests, 269 s [23067]. DIAG-004 and SEL-162 completed
  [23015, 23047].

## 9. `fseventsd` in the record: three large readings, two processes

`fseventsd_in_the_record.txt`. The readings:

| read at (UTC) | process | MEM (`top`) | its CPU time | record |
|---|---|---|---|---|
| 11-14 03:00 | not recorded | 9.7 GB | not recorded | squiddy `cc_tasks/2026-11-14_SQ-140_..._RESULT.md` line 293 |
| 11-18 18:06 | pid 340, elapsed 47 d 07:16:30, so started with the boot of about 10-02 | 22 GB (20 GB compressed) | 87:46:25 | hazbrief-mcp `docs/evidence/hb202/memory_top.txt` lines 3, 21 |
| 12-09 12:21 | pid 31576 (the machine up 68 days: the same boot, a different process) | 24 GB (23 GB compressed) | 49:36:23 | `machine_memory.txt` |
| 12-10 00:03 | pid 337, 9.9 h after the restart | 4,976 K | 24:07 | `machine_after_restart.txt` |

- "The second time" in the operator's words fits 11-18 and 12-09. The first occurrence is in the record (HB-202,
  which told the operator that restarting the process or the machine would return the swap).
- The process was replaced between 11-18 18:06Z and 12-09 without a restart of the machine. When is not recorded.
  The one dated trace: on 11-18 swap fell from 28 to 30 GB to 16 to 18 GB between 18:06Z and 20:56Z (hazbrief-mcp
  `docs/evidence/hb203/disk_account.md` lines 27 to 37, "12.2 GB more is swap given back").
- Growth is not steady: 9.7 GB in the first 42.7 days (0.23 GB a day), then 12.3 GB in 4.6 days (2.7 GB a day). The
  second process reached 24 GB in at most 20.8 days.
- **Did the first occurrence follow a run of whole-suite gates?** It followed heavy suites, of other repositories:
  11-14 was squiddy's record passes run side by side (SQ-140: "the cause is memory"), and 11-18 was hazbrief's gates
  of about 8,000 tests at six workers on a volume that had filled (HB-202; factory DIAG-014). Seldon's reach table
  did not exist then; seldon's own whole-suite gates were the rule before SEL-186 (12-08). So both large readings
  came in weeks of whole suites, and so did every other week: the record cannot separate them by that.
- Memory per hour of the process's own CPU time: 0.25 GB (pid 340) and 0.48 GB (pid 31576). At those rates pid 337
  would hold 100 to 195 MB after 24 minutes of CPU. It holds 5 MB.

## 10. What one whole-suite gate writes, and how many ran

- No record holds a count: the suite removes its temporary root when it ends (`tests/pytest_basetemp.py`).
- Measured on a sample (`file_counts_sample.json`): every 20th test file, 17 of 339, 472 tests, 308 s at 2 workers,
  all passed, left **6,734 files and 4,700 directories** (6.4 MB) under the root. A lower bound: files a test made and
  removed, and files outside the root, are not in it.
- Scaled to a gate of 5,754 tests: by tests (x 12.2) 82,000 files and 57,000 directories; by test files (x 19.9)
  134,000 and 94,000. So **at least 140,000 to 230,000 entries made and then removed by one gate**, from one sample.
- Not in that count: each dispatched session's worktree (4,162 tracked files, made at launch and removed at merge);
  the folders tests leave in `$TMPDIR` itself (2,166 entries there at 00:05Z: 552 `seldon-r9*`, 468 `seldon-sel172*`,
  224 `seldon-models-probe*`); squiddy's record-pass clones (`~/.cache/squiddy/record_pass/` holds 199 folders, one
  a commit; a finished pass's clone is removed, the one read held 4 entries).
- **Gates between 12-09 03:06 and 13:00Z:** seldon 11 whole suites started (9 ended before 12:00; `gate_records.txt`
  and `gate_records_after_restart.txt`), about 63,000 tests, so 1.5 to 2.5 million entries made and removed. Factory:
  6 merge gates of 2,632 to 2,668 tests (`machine_load.txt`). Squiddy: one kit pass throughout.
- **After the restart, to 12-10 00:03Z:** seldon 6 whole suites [22801 to 22957] and the re-record, which ran every
  test file once more. `fseventsd` at 5 MB.

## 11. Two experiments (`fse_churn.jsonl`), on macOS 26.5.2, `fseventsd` pid 337

`tools/fse_churn.py` makes 50,000 files in 500 directories under a private folder in `$TMPDIR` and removes them (one
round), and reads `fseventsd`'s MEM around each round.

| run | subscriber | files made and removed | MEM before | after each round | 15 s later | after the subscriber is killed |
|---|---|---|---|---|---|---|
| `control_pilot` | none of this session's | 50,000 | 4.922 MB | 4.938 | 4.906 | |
| `stuck_3` | `tools/stuck_subscriber.c`: one stream on the folder, per-file events, no latency; its callback took the first batch (32 events) and never returned | 150,000 | 4.953 MB | 4.938, 4.953, 4.891 | 4.922 | 4.875 (5 s), 4.828 (30 s) |

- **Files made and removed do not grow it** (the control, and section 10's six gates).
- **A subscriber that has stopped reading does not grow it, in this form.** The coordinator's hypothesis is refuted
  for one stuck stream and 150,000 files. Not tested: many streams, a stream asking for history from an old event
  id, a subscriber stuck for days, a process weeks old, a full volume.
- Apple's header for the interface says the same of the design: when buffering fails, events are coalesced or dropped
  and the subscriber is told to scan again (`FSEvents.h` in the macOS 26.5 SDK, lines 385 to 414:
  `kFSEventStreamEventFlagMustScanSubDirs`, `kFSEventStreamEventFlagUserDropped`,
  `kFSEventStreamEventFlagKernelDropped`).

## 12. Who subscribes, and what could not be read

`machine_after_restart.txt`:

- Spotlight indexing is enabled on the data volume; none of `~/GitHub`, `~/.cache`, `$TMPDIR` carries a
  `.metadata_never_index` mark. (Spotlight's privacy list is root-only and was not read.)
- Time Machine has no destination configured. `~/GitHub` and `~/.cache` are not excluded; `$TMPDIR` is.
- No git file monitor (`core.fsmonitor` unset; no `fsmonitor--daemon`, `watchman` or `fswatch` process).
- Running, and of a kind that opens file-event streams: Spotlight (`mds`, `mds_stores`), Finder, iCloud Drive
  (`bird`, `fileproviderd`, `cloudd`), `revisiond`, Claude Desktop (16 processes), Claude Code sessions (6 `claude`,
  11 `node`), Chrome, one `com.apple.Virtualization` machine.
- Docker Desktop's virtual machine was running on 11-18 (hazbrief `memory_top.txt`: 3.4 GB) and is not now (only
  `com.docker.vmnetd`). Whether it ran on 12-09 before the restart is not in `machine_memory.txt`'s fourteen rows.
- `/System/Volumes/Data/.fseventsd` (the on-disk event log) holds 5,839 entries; its contents are root-only.

Not readable from this session:

- which process actually holds a stream on which folder (root: `lsof -p`, `fs_usage`);
- the system log: `log show` answers "Could not open local log store: Operation not permitted";
- the system's diagnostic reports (`/Library/Logs/DiagnosticReports`: permission denied);
- anything published on the web, or held in Wintermute: the task's `Network: none` is held at the tool gate and the
  one call tried (Wintermute's search) was refused and recorded as `network_refused`. To read what Apple and others
  have published, a task's header has to allow it.

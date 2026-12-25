# RESULT: DIAG-014. Factory's queue is not stuck. The raise that filed this was a five-second misreading by the watch; the raises that followed it the same day are real, and they come from a machine running several times more work than it has cores for, with a finish holding the one dispatch lock while it deletes two folders

**What keeps producing this kind.** Two different things, which began on the same day.

1. **This raise was a misreading.** At 06:48:26Z factory's watch said the queue had waited 0.59 h, from 05:29:54Z.
   Nothing had waited. Both of factory's slots were taken until that second. FAC-594 had just left `in_progress`, and
   seldon wrote its finish event five seconds later. The tick read the store inside those five seconds. It saw a free
   slot and no finish, so it dated the wait from the last launch, 79 minutes back. The count already reads a build's
   first closing event (FAC-205); the live watch was never changed to match. This needs two slots to happen often,
   and factory got its second slot 95 minutes earlier.
2. **The five raises after it are real waits, and nothing is broken in them.** A build finished, work was ready, and
   13 to 30 minutes later no build had launched. The dispatcher ended every one by itself. The time went in two
   places, both made slow by load:
   - the finish held the dispatch lock while it removed the merged tree and its scratch folder (20 s on a quiet day;
     126 s at the median on 2026-12-25; 430 s in the last raise);
   - the next pass then took about 4 minutes to launch a task, and up to 12 (40 s on a quiet day).
   The machine's load at launches was 6 to 11 from 2026-12-12 to 12-21. It was 18, 31, 49 and 86 on the four days
   after, on 10 cores. Sessions running at once across all repositories went from under 2 to 5.2 on average, and to
   10 at most.

The count that made this a diagnosis ("3rd of its kind since 2026-12-22T05:19Z") held two earlier events. One was a
task held by a premise that named no date (2026-12-23, a true catch, acted on by a check-in). The other was the first
of the load waits (2026-12-24, still one slot).

**What I am sure of.**

- The misreading. Factory's own code, replayed at that tick, gives no episode with the store cut at 06:48:26Z, the
  raise as made (start 05:29:54Z, 0.588 h) with it cut at 06:48:30Z, and a wait of 0 h with it cut at 06:48:33Z. Of
  21 raises on record for factory it is the only one whose start is a launch.
- The later raises are not the two misreadings factory DIAG-042 fixed the same day. The last raise (20:03:05Z) was
  made after both of its fixes had merged.
- Where the time went in the last raise: lock held 519 s by the finish, then a pass that took 618 s to claim a task.
- Throughput did not fall. Merged finishes per day went from 44 to 65 (2026-12-20 to 12-23) to 84 and 103. The
  median session took 2 to 5 times longer on the clock. The machine is slow, not stalled.

**What I am not sure of.**

- What a pass does in the minutes between taking the lock and claiming a task. Its log has no times. SEL-314 is the
  sensor for it.
- What the load is made of. I took one sample (21:11Z: load 138; squiddy's own processes and seven pytest runs were
  the two largest groups). That is one reading, not a profile.
- Whether SEL-313 alone ends these raises. It would not have prevented the last one: the pass that followed still
  took 11 minutes. It removes the part of the wait that is a rule; the rest is load.
- The SFV reading below is mine, not a measured one.

**The one observation that would settle the rest.** SEL-314's record over its first 20 launching passes on a loaded
day: whether one step holds most of the time before a task is claimed. If one does, that step is the next fix. If
none does, the load itself is the whole cause and only running less at once will shorten the waits.

**SFV class:** factory:queue | sfv: none (deterministic rules in the watch's and the dispatcher's code, and a machine running more than its cores carry; no state of the pipeline was lost, invented or superseded)

**Failure class:** factory:queue | seen before: 6 (seldon:SEL-217, seldon:SEL-218, factory:FAC-373, factory:FAC-397, seldon:SEL-237, factory:FAC-407) | cause: the live watch dates a queue's wait from a build's `dispatch_finished` event alone, so a tick that reads between a build's move out of `in_progress` and that event dates the wait from the last launch; and since 2026-12-23 the time from a finish to the next launch really exceeds the point to look, because a finish holds the dispatch lock while it removes the merged tree and its scratch folder and the pass that follows takes minutes to claim a task, both on a machine loaded 2 to 9 times past its cores (record: seldon docs/evidence/diag014/replay_this_raise.txt; factory event store lines 39537 and 39539; factory scripts/age_watch.py `last_build_move`; seldon docs/evidence/diag014/segments_per_day.txt, lock_per_raise.txt and sessions_at_once.txt; seldon seldon/commands/dispatch_worktree.py `_finish_merged`) | change: removes the cause | sfv: none (deterministic rules in the watch's and the dispatcher's code, and a machine running more than its cores carry; no state of the pipeline was lost, invented or superseded)

Recall used: seldon:2026-12-22_DIAG-013_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only_RESULT, seldon:2026-12-09_DIAG-007_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only_RESULT, seldon:LESSON-002, seldon:LESSON-003, seldon:LESSON-004

- DIAG-013 gave the order of work: list what the repeat count is made of first, then replay the watch's own code on
  the record cut at the raise. Both tools were reused.
- DIAG-007 stated the class's cause (five minutes added by every pass that launches nothing) and showed where pass
  and lock times are recorded. That is where the lock journal reading started.
- The class the task named, `predecessor_unfinished`, does not hold this kind. No task in these raises waited on a
  predecessor. `factory:queue` is the class of factory's queue waits (`class_lookups.txt`).

**Date:** 2026-12-25 (UTC). One addendum (ADDENDUM 01: a task filed into squiddy asks for no kit pass); nothing was
filed into squiddy. **Evidence:** `docs/evidence/diag014/`, `README.md` first.

## The conditions

### 1. The live watch reads a build's finish later than the count does

- factory `scripts/age_watch.py` `last_build_move` (line 2525): finishes come from `t.finishes`, which
  `scripts/plan_page.py` fills on `dispatch_finished` only. `queue_view` reads the slot as free from the state change.
- factory `scripts/silent_intervals.py` `queue_history` (docstring, line 3348): "a build holds its slot from its move
  into a running state until its first closing event".
- factory's event store: line 39537, FAC-594 `in_progress` to `completed` at 06:48:27Z; line 39539, its
  `dispatch_finished` at 06:48:32Z.
- `replay_this_raise.txt`: the three cuts. `raise_starts.txt`: 1 of 21 raises starts at a launch.
- `segments_per_day.txt`, "left -> finished": the gap was 1 s at the median until 2026-12-22 and 6 s on 2026-12-25.
- Where it could have been caught: FAC-205, which changed the count and not the watch. F-069 item 2 asks for one
  rule for both.
- **Fix, in factory:** FAC-650.

### 2. A finish holds the dispatch lock while it deletes the merged tree and its scratch folder

- seldon `seldon/commands/dispatch_worktree.py` `_finish_merged` (line 3437): after the `dispatch_finished` record
  come the notice, `sweep_after_merge` and `_record_and_push`, all under the lock.
- `segments_per_day.txt`: finish record to release, median / 80th percentile: 21 to 24 / 24 to 26 s (2026-12-20 to
  12-22); 42 / 49 (12-23); 76 / 100 (12-24); 126 / 217 (12-25). Of the 126 s, 60 s is the tree and 52 s the scratch
  folder. The scratch folder became a step on 2026-12-24 (SEL-283).
- `lock_per_day.txt`: finishes held the lock for at most 1.8 % of any day until 2026-12-24, and for 12.3 % of
  2026-12-25. Passes refused for the lock, on record: 0 to 5 a day from 2026-12-12 to 12-24, 20 on 2026-12-25.
- `lock_per_raise.txt`, raise 9: held 19:48:11Z to 19:56:51Z, 519 s. Raise 6: 583 s.
- `hold_without_removals.txt`: with the two removals taken out, the 51 holds of 2026-12-25 fall from a median of
  147 s to 33 s, and from 10,441 s in all to 2,092 s.
- seldon already has one case where the tree outlives the hold and the next pass removes it (AD-037-R29).
- **Fix, in seldon:** SEL-313.

### 3. A pass that launches takes minutes to claim its task, and no record says where

- `segments_per_day.txt`: lease taken to task claimed, median / 80th percentile: 19 to 28 / 32 to 53 s (2026-12-20
  to 12-22); 62 / 210 (12-23); 147 / 1608 (12-24); 199 / 437 (12-25).
- `passes_2026-12-25_1929Z_to_2017Z.txt`: the pass of 19:57:14Z claimed FAC-642 at 20:07:32Z. Its lines: a sweep,
  the order, one premise read, a context call that "timed out after 30 s", a seal, a push. None has a time.
- The lock is one. A finish waits for a pass as a pass waits for a finish: at 12:26:20Z a finish got the lock after
  waiting 549 s behind a pass (`lock_per_raise.txt`, raise 6).
- Cause not established. **Fix, in seldon:** SEL-314, a sensor.

### 4. The machine runs several times more than its cores carry

- `sessions_at_once.txt`: session-hours per day 16 to 41 (2026-12-20 to 12-22), then 68, 91 and 108. Mean at once
  0.7 to 1.7, then 2.8, 3.8 and 5.2; most at once 10. Six repositories ran on 2026-12-25.
- Load at launches, median: 6.1, 8.7, 18.1, 31.2, 48.7, 85.7 (2026-12-20 to 12-25). Highest 336.5.
- `tick_load.txt`: on 2026-12-25 the load at 86 ticks had a median of 115. It was above 10 in 98 % of them and
  above 50 in 79 %.
- `session_pace.txt`: wall seconds per 1,000 tokens 2.7 to 3.8 (2026-12-20 to 12-23), 5.3, then 6.2. Median session
  381 to 716 s, then 1,268 and 1,798 s.
- seldon, factory and critical-thinking-ai each went to two lanes on 2026-12-25 (UTC). The load had already
  tripled by 2026-12-23, before any of them did: four repositories were each running most of the day.
- seldon records the load at each launch and finish and nothing judges it (`seldon/core/host_load.py`, SEL-094).
- The held source (SRE chapter 6, `sre_ch6_read.txt`): "many systems degrade in performance before they achieve
  100% utilization, so having a utilization target is essential", and "Latency increases are often a leading
  indicator of saturation".
- **Fix:** none filed. See "For the next check-in".

### 5. A task held by a premise with no date (2026-12-23)

- FAC-573 waited on a launch premise that named no date. The watch raised the queue at 21:18:21Z, a check-in
  superseded the task with FAC-573R at 21:33Z, and it launched at 21:34:46Z (`moves_per_raise.txt`, `queue_rows.md`).
- The watch did what it is for. Seen once in this window. **Fix:** none.

## Is / is not

| | Is | Is not |
|---|---|---|
| What | The queue read as waiting 13 to 30 minutes after a build finished; once, 79 minutes after a launch | A task that cannot launch; a stopped dispatcher; a held lock nobody releases |
| Where | Factory with two slots, one of them running (10 of 44 such rows in the count are past the point) | Factory with one slot before 2026-12-23 (3 of 264 rows) |
| When | From 2026-12-23, and six times on 2026-12-25 | 2026-12-17 to 12-22: one raise, DIAG-013's |
| How it ends | The dispatcher launches the next build by itself | By a hand (except 2026-12-23, a different condition) |
| What changed | Sessions at once tripled; a second slot; a scratch-folder removal added to the finish | The watch's point to look (0.19 h throughout) |

## Hypotheses, one at a time

| # | Hypothesis | Test | Result |
|---|---|---|---|
| 1 | Work could launch and nothing acted | Who ended each wait, in the count | Refuted. The dispatcher ended each by itself; on 2026-12-23 a check-in acted |
| 2 | This raise is the board read between a build's two closing events | Replay with the store cut before, inside and after the gap | Confirmed |
| 3 | The later raises are DIAG-042's overlap reading (FAC-630) | The count with FAC-630 in; the raise after it merged | Refuted. Ten two-slot rows are still past the point, and raise 9 came after |
| 4 | They are DIAG-042's gate reading (FAC-631) | The lock's holder at raise 9 | Refuted for raise 9. A pass held it, in its `pass` phase |
| 5 | The time from a finish to the next launch grew with the machine's load | Each segment per day beside load at launches | Held. Every segment rises with the load, day by day. Which step of a pass carries it is not on record |
| 6 | More sessions at once lowered what gets done | Merged finishes per day | Refuted. They rose by about 60 % |

## Fixes already filed by others

- none

## Filed

- factory: cc_tasks/2026-12-25_FAC-650_the_live_watch_dates_a_queue_s_wait_from_a_build_s_first_closing_event.md
- seldon: cc_tasks/2026-12-25_SEL-313_a_finish_gives_the_dispatch_lock_back_before_it_removes_the_merged_tre.md
- seldon: cc_tasks/2026-12-25_SEL-314_a_pass_and_a_finish_record_how_long_each_of_their_steps_took.md

## About the tasks filed

- FAC-650 is task `48a5be6f`, commit `eef60def`, est. 0.4M. SEL-313 is task `b1ce4084`, commit `05e15b19`, est. 0.9M.
  SEL-314 is task `50fcaf0c`, commit `2b4f7f74`, est. 0.6M. Each is under the 1.8M ceiling. The drafts and each
  registration's output are in `docs/evidence/diag014/drafts/` and `filed.txt`.
- Each carries its hypothesis, what refutes it, the replay or trial to run before the change counts, and the number
  to read afterwards. Each `check:` line only reads.
- Each waits for this branch to reach seldon's main, because it reads this evidence (a premise marked `at: launch`).
  Until then a pass refuses it `premise_waiting`. That is intended and ends at this task's merge.
- SEL-313 and SEL-314 name files SEL-310 also names, so seldon's planner keeps them apart. SEL-313 and SEL-314 name
  the same two files and will run one after the other.
- SEL-314 says `cause: not established` and `change: catches its effects`. Its step 6 states the line again with
  the cause found. DIAG-005's filing tool refuses a line with no cause record, so this folder's `tools/file_fix.py`
  adds that one case and nothing else.
- FAC-637 (open, by a check-in) changes the same two scripts as FAC-650 for a different reading. It is not a fix
  for any condition here, so it is not listed above. Its addendum 01 covers the wrong "ended by a hand" on the
  raise of 13:49:22Z.
- Not filed: any limit on launches by load. A stop or a hold needs a source and a record that shows the need
  (the fixing-a-fault skill). The record shows slower work, not less of it. The sources on overload are not held
  (below).

## For the next check-in

- **A raise of this shape needs nothing done to it.** Two slots, one running, a build finished 13 to 30 minutes ago,
  work ready: the next pass launches it. Until the load falls or SEL-313 lands, expect more of them. Each one
  counts toward another diagnosis of this kind; the three tasks under `## Filed` hold the kind while they are open.
- **F-083 item 3's bar is already passed.** It reads median load at launches on 2027-01-01 against a baseline of
  20.1. The median on the first day at two lanes was 84 for factory and 86 over all repositories. FAC-618 and
  SEL-311 make that reading on 2027-01-01. Reading it earlier is a check-in's call. The lane count is the
  operator's word (F-083 item 4) and nothing here changes it or asks him.
- **The load is the machine's, not factory's.** Six repositories ran at once. No repository's lane count sees the
  others. If a limit is ever wanted, it belongs in seldon, read over the whole machine.
- **The prior art for such a limit is not held.** The Library answered 0 works for Denning's "Thrashing: its causes
  and prevention", his working-set paper, and the SRE book's "Handling Overload" and "Addressing Cascading
  Failures" (`library_finds.txt`). I recall them as the named sources for admitting work by load; that is recall
  and requires verification. Acquiring them needs a task with network access. The held chapter 6 does say a
  utilization target is essential.
- **The point to look will drift.** It is the 80th percentile of waits that cleared by themselves, plus one poll.
  As these waits lengthen it rises (0.191 h at 06:48Z, 0.196 h by 20:03Z). That is the rule working, and it will
  slowly hide the load from this watch.

## Checks

- `sh -c "ls cc_tasks/*DIAG-014_*_RESULT.md"`, the changed-paths check and `coordinator_tick.py verify-diag`: run
  after this file was committed; their output is in `docs/evidence/diag014/checks.txt`.
- No test suite was run. The branch holds no code seldon runs: this file and `docs/evidence/diag014/`.
- Each draft was read by factory's `touches_lint` and `failure_classes.parse_line` before it was filed (`filed.txt`).

## Not checked

- FAC-146's page and the copy of the debugging method held in factory's graph were not opened. The installed
  `systematic-debugging` skill was followed, phases 1 to 3.
- The context manager was not called. The task is `Network: none`.
- Nobody was asked anything. No code, configuration or other task's file was changed.
- The load sample is one moment. No profile of what fills the cores was taken.
- The replay was run for this raise only. The other raises were read from the lock journal and the event store.

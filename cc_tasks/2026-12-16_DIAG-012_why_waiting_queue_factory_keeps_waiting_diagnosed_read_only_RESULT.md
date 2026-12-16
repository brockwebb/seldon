# RESULT: DIAG-012. Factory's queue was not stuck. It held a task that waits for 18:03Z today, and seldon's date reader cannot read a date that has a time after it, so factory's watch counted that task as work ready to launch

**What keeps producing this kind.** The three events have three different causes, and two of the three were not real
waits.

1. *This event (06:19:55Z, 2026-12-16) was false.* FAC-468 was filed early and waits for 2026-12-16T18:03Z. The
   dispatcher held it correctly. The watch asks seldon's `premise_until` when such a wait ends, and that function
   answers "no date" for `2026-12-16T18:03Z` and for `202612161803`. So the watch read FAC-468 as ready since 05:33Z
   and the queue as still for 457 s. The only task that could launch, FAC-471, had been registered 16 s earlier.
   Nothing had fixed this. It is filed as SEL-261.
2. *The event of 17:09:30Z on 2026-12-15 was false.* The watch read a bare date as UTC midnight while the check runs
   on the machine's clock, five hours behind. FAC-465 fixed it at 00:44Z on 2026-12-16.
3. *The event of 11:57:04Z on 2026-12-15 was a real stall.* `seldon cc return` had put FAC-462 behind OODA-381, a
   check-in that had been blocked for three days. A check-in freed it at 12:53Z. The rule is unchanged, and factory's
   filing `79ef7fd2` in seldon reports it.

Behind the two false events is one pattern. A launch check is a shell command, and the moment its wait ends is guessed
from the command's text by code. Each fix so far taught that code one more detail: which date (SEL-247), which record
(FAC-429), which time zone (FAC-465), the count as well as the watch (FAC-470). The time of day is the next one.
Nothing tells an author, when a task is registered, that its date cannot be read.

**What I am sure of.**

- The cause of this event. Replaying the watch's own code on the record cut at 06:27:33Z gives 457 s. Reading the
  time gives 15 s, far below any point to look.
- It is still happening, and I predicted the next one. At 06:39Z I wrote that FAC-468 alone would be raised at the
  first tick more than 0.12 h after FAC-471 finished. The 06:48:47Z tick raised it, at 0.207 h.
- 2 of the 8 dated launch checks on disk are misread this way: FAC-468's and FAC-341's. FAC-341 caused none of the
  ten raises I replayed, because other work was waiting too.

**What I am not sure of.**

- Whether another unread form exists outside the task files now on disk. SEL-261 prints a line at registration for
  any it cannot read.
- Whether a return has already been put behind FAC-468. The code would do it; I saw none.
- The SFV code below is my reading of the taxonomy, not a measured one.

**The one observation that would settle the rest.** After SEL-261 merges, the next factory task that waits for a time
of day and is alone in the queue past the point to look: I expect no raise, with the task listed under "cannot
launch". A raise means a reader is still missing.

**SFV class:** queue_not_moving:queue_not_moving | sfv: none (a pattern in seldon's code that does not match a form its callers write; no state of the pipeline was lost, invented or superseded)

**Failure class:** queue_not_moving:queue_not_moving | seen before: 8 (factory:FAC-256, factory:FAC-344, factory:FAC-429, seldon:SEL-247, factory:FAC-452, factory:FAC-465, factory:FAC-469, factory:FAC-470) | cause: `seldon/core/stations.py` `premise_until` reads a date only when a word boundary follows the day, so a date with a time after it (`2026-12-16T18:03Z`, `202612161803`) is read as no date, and factory's age watch counts a task waiting for that time as build work that could launch (record: seldon/core/stations.py lines 2765 to 2793 at 9e6c592d; factory `.seldon/dispatch_last_pass.json` of 2026-12-16T06:25:15Z, FAC-468 `waiting[0].until: null`; seldon docs/evidence/diag012/evidence.md sections 2 to 4) | change: removes the cause | sfv: none (a pattern in seldon's code that does not match a form its callers write; no state of the pipeline was lost, invented or superseded)

Recall used: seldon:2026-12-09_DIAG-007_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only_RESULT, seldon:2026-12-13_DIAG-011_why_dispatcher_refused_api_key_present_keeps_waiting_diagnosed_read_only_RESULT

- DIAG-007 gave the ordinary length of a factory queue wait, against which the rows here were read. DIAG-011 gave the
  form of the filed task. The other hits were not opened.
- What changed the approach most was not a hit: factory DIAG-028's RESULT (the kind's last diagnosis), and the RESULTs
  of SEL-247, FAC-465, FAC-469 and FAC-470.

**Date:** 2026-12-16 (UTC). No addenda (globbed). **Evidence:** `docs/evidence/diag012/`, `evidence.md` first.

## The conditions

### 1. A date followed by a time is read as no date

- `seldon/core/stations.py` lines 2765 to 2793: both patterns need a word boundary after the day, and `T` or a digit
  is not one.
- factory `.seldon/dispatch_last_pass.json` of 06:25:15Z: FAC-415 has `until: "2026-12-20"`, FAC-468 has
  `until: null`. The raise's own words list FAC-468 under "wait" and FAC-415 under "cannot launch".
- `replay.txt`: 457 s as it is and 15 s with the time read, at 06:27:33Z; FAC-468 alone, then no waiting work, at
  06:48:47Z.
- The same answer makes `seldon cc return` treat FAC-468 as live work, so a return could be put behind it
  (`consumers.txt`).
- Where it could have been caught: SEL-247, which rewrote this function while FAC-341's form was already on disk, and
  tested whole days only; and registration, which accepts a dated check without saying its date cannot be read.
- **Fix, in seldon:** SEL-261.

### 2. A bare date was read in the wrong zone

- factory OODA-464's RESULT: the watch released FAC-349 and FAC-414 at 00:00Z; their checks pass at 05:00Z.
- The wait is dated 17:09:30Z because the queue's clock then went back to the last build move. FAC-470 changed that.
- **Fix:** FAC-465, merged 00:44Z. On today's code the replay at 00:03:12Z reads no waiting work.
- What FAC-465 left open, a whole day under `date -u`, is in SEL-261.

### 3. A return is put behind a blocked task

- factory OODA-455's RESULT and event `da330ba1`: FAC-462 was written `After:` OODA-381, blocked `session_failed`
  since 2026-12-12T08:25:37Z.
- `queue_rows.txt`: 0.868 h, the longest row since the last fix closed. The watch was right to raise it.
- **Fix:** none built. Filing `79ef7fd2` is in seldon with no task answering it yet. I filed nothing beside it.

### 4. The point to look was a day old

- FAC-469 merged at 05:58:33Z and raises the point from 0.12 h to 0.203 h. The watch read the cached 0.12 h until its
  daily recompute, due about 14:02Z.
- It did not decide this: the 06:48:47Z raise was past 0.203 h too.
- **Fix:** FAC-469. Its lag is accepted in its own RESULT, and I filed nothing for it.

## Is / is not

| | is | is not |
|---|---|---|
| What stood when the raise was false | only tasks waiting for a date or time, or one registered seconds before | build work the dispatcher passed over |
| Which dated wait is misread now | one whose check compares hours or minutes | one whose check compares whole days: 6 of 6 read |
| Who is wrong | the date reader, and so the watch and `cc return` | the dispatcher: it held FAC-468 on every pass |
| How the real stall ended | a check-in superseded the blocked task | the dispatcher, or a person |
| The nine rows that cleared by themselves | 0.018 to 0.107 h, ended by the next launching pass | past the point to look |

## Hypotheses, one at a time

1. Work that could launch stood waiting in event 3. Refuted, but for FAC-471's first 16 s.
2. The watch read FAC-468 as live. Confirmed by the raise's words and the replay.
3. It did so because `premise_until` gives no date. Confirmed: changing only that answer removes the raise.
4. FAC-468 alone will be raised next. Confirmed at 06:48:47Z.
5. The stale point to look caused the raise. Refuted as the cause (condition 4).
6. FAC-341 caused raises on 12-09 and 12-10 the same way. Refuted for the ten replayed.

## Fixes already filed by others

- factory: cc_tasks/2026-12-16_FAC-465_a_dated_premise_is_read_in_the_zone_its_check_runs_in.md
- factory: cc_tasks/2026-12-16_FAC-469_the_queue_s_point_to_look_is_read_past_the_poll_interval_it_is_quantiz.md
- factory: cc_tasks/2026-12-16_FAC-470_the_count_reads_a_dated_wait_from_the_task_s_own_file_with_the_watch_s.md
- seldon: cc_tasks/2026-12-15_filing_from_factory_a_return_is_sequenced_after_a_blocked_task.md

## Filed

- seldon: cc_tasks/2026-12-16_SEL-261_a_waiting_premise_whose_check_compares_a_time_is_read_to_that_time_in.md

## About the task filed

- SEL-261 is task `76a968ec`, commit `d79aeb17`, est. 0.3M, `Exclusive: no`. Its hypothesis is the two replays above
  with their numbers. Its lint gave 0 findings before filing.
- It waits for this branch to merge, because it runs this task's replay tool. That wait names no date, so the tick of
  06:48:47Z raised seldon's queue for it (since 06:40:37Z). That raise ends when this branch merges and SEL-261
  launches.
- Factory needs no change. Its own reader already accepts a moment with a time (`consumers.txt`), and its watch
  imports seldon from the primary checkout, so it reads the fix once it merges.

## For the next check-in

1. FAC-468 needs nothing. Until 18:03Z or until SEL-261 merges, factory's queue will be raised again after each build
   finishes, with FAC-468 as the waiting work.
2. Until then, check the `After:` line of any return filed into factory. One that names FAC-468 waits for 18:03Z for
   no reason.
3. Filing `79ef7fd2` is the one condition here that no task is answering. It caused the only real stall of the three.

## Checks

- `sh -c "ls cc_tasks/*DIAG-012_*_RESULT.md"`, the changed-paths check and `coordinator_tick.py verify-diag`: each
  exit 0 at 2026-12-16T06:53:24Z, on the commit that first held this file (`docs/evidence/diag012/checks.txt`). This
  sentence and that file were added after the run.
- No test suite was run: the branch holds no code seldon runs.
- FAC-146's page was read in section 7 only. The held copy of `systematic-debugging` in factory-kg was not opened
  (`Network: none`); the installed skill's phases 1 to 3 were followed.

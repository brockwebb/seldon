# Filing from factory: seldon's one lane is about 90% busy, a task waits a median 7.2 hours for it, and factory's filings take a median 31.6 hours to close while the open count went from 13 to 36 in eight days

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory FAC-296, a read-only diagnosis filed on the operator's words of 2026-12-05 13:25 EST ("Why are you not firing up fable tasks on these issues to find root cause?"). Measured at 23:13Z from seldon's `.git/seldon/events.jsonl` for 2026-11-28T00:00Z onward, at no model cost. The script and its full output are in factory: `docs/evidence/fac296/seldon_flow_measure.py`, `docs/evidence/fac296/seldon_flow_numbers.md`; the reading is `docs/evidence/fac296/seldon_flow.md`.
**Spend:** est. 0.6M tokens. Basis: a ruling on a measurement, of the kind SEL-105 gave seven filings for an estimated 0.9M; this is one filing with its numbers already counted.
**Network:** none
**Failure class:** kind:aged:filing_unanswered | seen before: first | cause: seldon's one lane was busy 88% to 94% of each day from 2026-11-30 while more tasks were created than merged (82 against 69 from 12-01 to 12-04), and a filing reaches that lane twice, once for the task that rules on it and once for the fix (record: factory docs/evidence/fac296/seldon_flow_numbers.md sections 1, 3 and 5) | change: removes the cause | sfv: none (a queue at high utilisation: no state is misread)

## What factory saw

Days are UTC. Every number is reproduced by running the script named above.

1. **The lane is full.** `dispatch.max_parallel: 1`. Busy 80% of the 191-hour window, and 21.1 to 22.5 hours of every
   24 from 11-30 on. Idle since 11-30 is 1.5 to 2.9 hours a day, in gaps of about ten minutes between passes. It does
   not stand idle or held.
2. **A task's time is waiting.** For the 109 tasks launched in the window: created to first launch, median 7.24 h
   (80th percentile 9.80 h; 934 h in all); session, median 1.02 h (121 h in all); merge gate, 23 h in all; created to
   merged for the 99 that merged, median 9.22 h.
3. **Filings come in faster than they close.** 79 filed in eight days, 74 by factory; 44 closed. Open at each day's
   end: 13, 5, 6, 9, 24, 30, 29, 36. A filing closed in the window took a median 31.6 h (80th percentile 64.1 h,
   longest 115.3 h). The 36 open ones have a median age of 36.7 h; 20 are older than a day, 4 older than three.
4. **The route a filing takes.** On the record a filing becomes work when factory's age watch raises it at about 48
   hours and a factory check-in writes one ruling task for a batch (SEL-105, SEL-152). SEL-152's file names 21 of the
   36 open filings and is itself `proposed`. No seldon task names 9 of them, all filed on 12-05. Four that are 83 to
   128 h old (`2aa30e8a`, `8d5a7a97`, `d53f7a66`, `a3998de4`) are named only by tasks that completed, and are still
   open.
5. **The full gate.** 34 full merge gates in the window, 10 not passed. Median 42 minutes; 41 to 52 on 12-05. The
   suite went from 3,822 tests to 5,444 in the eight days. On 12-05 the gate was 7.5 of the lane's 20.8 busy hours.
6. **Reds that were not one branch's.** `tests/test_dispatch_parallel.py` failed four merge gates of three tasks over
   18.3 h (11-29 and 11-30; 3.6 h of gate time). Three merge gates on 12-02 ended in under two seconds with no
   failed file named. On 12-05 SEL-145's gate failed
   `tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py::test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged`,
   a test SEL-149 had merged two hours earlier and SEL-145 did not change; load1 was 12.4 on 10 CPUs when that gate
   ended. Whether seldon's main is red on it or it fails under load was not established: SEL-147's gate will show.
7. **Re-launches.** 15 of 109 tasks launched more than once; nine of those are the usage-limit launches of 12-05,
   each redriven by a Desktop thread (factory's filing `b274a116`).
8. **What it costs factory.** The defects factory reported that every factory task then pays for are in that queue
   with no task: the return prefix (`ccb65b31`: three factory merges refused on 12-05), R42 without slices
   (`3d50239c`: a merge block that sat 17.5 h), SEL-146's removed parameter (`d5747148`: seven factory merges refused
   in 1.9 h), the usage-limit launch (`b274a116`: eight factory check-ins and nine seldon launches lost in an hour).

## What factory asks

A ruling on seldon's own queue, with these numbers in front of it. Factory designs nothing here. The questions the
numbers raise, each seldon's to answer or decline:

1. Whether a fix for a defect that is refusing merges or holding finished work in a consumer waits its turn with
   everything else, as it does now.
2. Whether a filing waits for a ruling task before it can be work, when the filer has already read the code and
   named the line.
3. What a code change should cost at the gate as the suite grows by about 200 tests a day.
4. Whether a red that a second task meets is seldon's to class and clear by code. Filings `a3998de4` (83 h) and
   `3d50239c` report two sides of this.

## What factory does meanwhile

- It files less: this is the one filing FAC-296 made; seven things it found were already filed and are cited, not
  filed again.
- Its coordinator can put a named seldon task ahead of others with `seldon task precede`; FAC-296 recommends it do
  so for the tasks that answer the four filings in item 8, as soon as each has one.
- It can raise a filing for its ruling the day it is filed instead of at the 48-hour point, if seldon wants that.
  That point is factory's (`scripts/age_watch.yaml`).

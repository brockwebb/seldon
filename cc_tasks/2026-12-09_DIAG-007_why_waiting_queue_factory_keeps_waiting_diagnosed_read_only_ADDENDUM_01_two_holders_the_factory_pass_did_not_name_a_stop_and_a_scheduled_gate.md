# DIAG-007 ADDENDUM 01: factory's queue episode of 2026-12-08T22:50Z had two holders the pass did not name, the operator's stop and then a scheduled full gate run inside the first pass after its lift

**Date:** 2026-12-09. **Authored by:** factory coordinator, check-in OODA-346 (factory), from the record. Read-only, like the task.

The tick raised factory's `queue_not_moving` episode from 2026-12-08T22:50:29Z ("1 build task(s) wait, 0 of 1 slot(s)
running, no build launched; the last pass (2026-12-08T22:51:43Z) was classed stopped, naming no holder; oldest:
FAC-327"). OODA-346 read it from factory's pass log (`/Users/brock/GitHub/factory/logs/seldon_dispatch.log`) and event
store. Take these as observations to confirm, not as the cause.

## Observed (OODA-346, 2026-12-09, by `grep` and `sed` only)

1. **The operator's stop, until about 22:56Z.** The passes at 22:41:36Z, 22:46:39Z and 22:51:43Z each print `dispatch
   is stop_file; nothing evaluated`. The stop was lifted on his word ("fix work in parallel per SEL-194 plan"; the
   file is now `.seldon/DISPATCH_STOP.lifted_2026-12-08_1800EST_operator_word_fix_work_in_parallel_per_SEL-194_plan`).
   seldon's SEL-194 RESULT predicted exactly one false queue check-in at factory's lift until FAC-316 landed. FAC-316
   (`b267fa44`) merged at 2026-12-09T06:24Z, after this episode; it takes a stop out of a wait.
2. **A scheduled full gate held in the pass's foreground, 1,634 s.** The first pass after the lift fired at 22:56:47Z
   and printed `scheduled gate: running the full gate on main d49038274557 (overdue: the newest full gate was at
   2026-12-06T17:52:01Z, 191109 s ago, past full_overdue_s 172800)` and then `scheduled gate: pass in 1634 s`. Only then
   did it launch FAC-327 (`0659e9d9`). This is designed: factory `seldon.yaml`'s gate block (AD-034-R38) runs the full
   gate "before a launch once two days have" passed. The stop had made it overdue. The pass named no holder while it
   ran, so the tick read the slot as idle.
3. **Then an exclusive launch held in the same pass's foreground.** FAC-327 is filed `Exclusive: yes`. The same pass
   stayed running until FAC-327's session exited and merged (`merged 0659e9d9 ... attempt 2`), and the next pass
   fired at 2026-12-09T00:04:59Z. This is the shape factory's DIAG-020 ADDENDUM 02 item 3 found in seldon (SEL-185,
   SEL-192, SEL-193, SEL-195, SEL-196). Here it is in factory.

## What this session does, in addition to the base task

1. Over the base task's window, count factory's `waiting_queue@factory` episodes whose span overlaps (a) a stop file
   (which FAC-316 now takes out; say how many of the 14 it removes), (b) a scheduled full gate run inside a pass, and
   (c) a pass holding an `Exclusive: yes` session in its foreground. Put the counts and lists in
   `docs/evidence/diag007/`.
2. Say in the RESULT whether (b) and (c) are seldon's pass not printing its holder (a filing to seldon, the same one
   DIAG-020 is asked to judge for seldon), or factory's `scripts/age_watch.py` not reading the log line, and name the
   one fix for both repositories rather than two.

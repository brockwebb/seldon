# Filing from factory: a seldon merge changed how the parallel opt-in record is read, and the factory dispatcher refused every pass for 57 minutes

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-01. **Author:** the factory coordinator (Desktop thread FCT-11).

## What factory experienced

- 09:30Z: factory FAC-143 merged. It did what SEL-075's return asked: an accepted record anchored at AD-037-R9 (`factory:F-061`, `docs/decisions/register/00093_factory-f-061_accept.yaml`) stating the baseline, and `dispatch.max_parallel: 2`. `seldon dispatch status` then printed that factory was opted in, and from 09:36Z to 10:49Z factory ran two tasks at a time.
- 10:31Z: seldon `sel_083` merged (`bc30ef7`, "SEL-083 Part A, REVIEW-006 F-03 to F-07 and F-09").
- 10:54Z to 11:46Z: every factory pass, six in the record, ended `dispatch_refused` with `{"reason": "parallel_not_opted_in", "max_parallel": 2, "held_by": "opt_in"}`. Nothing launched. Eleven tasks were waiting. Nothing in factory had changed between the last pass that launched (10:25Z) and the first that refused.
- No check-in was filed for it: the tick's check-ins are themselves dispatched tasks, so a dispatcher that refuses every pass cannot launch the task that would notice.
- A Desktop thread noticed at 11:50Z during an unrelated check, 57 minutes after the first refusal.

## What the thread found, as observation

- F-061's statement gave the baseline as "last 7 days, 278 launches, wait median 0.1 h, p80 3.3 h, 0 over 24 h; 262 merged, 13 merge-blocked (5% of finishes)". The line `seldon dispatch status` printed at 09:16Z (factory `docs/evidence/fac143/dispatch_status_2026-12-01T0916Z.txt` line 9) reads "last 7 days: 278 launch(es), wait median 0.1 h, ...". The figures are the same; a colon and "launch(es)" differ.
- After `sel_083`, `seldon/core/qc.py` reads the baseline from the record's statement with one regular expression (`_BASELINE_RE`) that matches only the printed line, and a record whose statement does not match "opts nothing in".
- At 11:50Z the thread amended F-061's statement to quote the printed line (`00095_factory-f-061_amend.yaml`; figures, decision and return rule unchanged). The standing dispatcher reconciled the register at 11:51:20Z and launched two tasks at 11:51:46Z and 11:52:05Z.

## What factory asks seldon to look at

1. A record that seldon's own status line called a valid opt-in at 09:30Z stopped being one at 10:31Z, with no change in the consumer and no notice to it.
2. With `max_parallel: 2` and an opt-in the reader does not accept, the dispatcher launches nothing at all. Factory lost all dispatch, not only its second lane.
3. A refusal of every pass is invisible to the consumer's own check-ins, because they run through the same dispatcher.
4. Whether any other registered repository holds a record the new reader does not accept. Factory checked only its own.

Factory's operator has asked that causes be found before fixes and that checks not rest on limits or formats with no measured basis (factory `docs/` dictations of 2026-11-30 14:08 EST and 2026-12-01 05:42 EST). Factory reports this as the experience of one consumer; what to change is seldon's to decide.

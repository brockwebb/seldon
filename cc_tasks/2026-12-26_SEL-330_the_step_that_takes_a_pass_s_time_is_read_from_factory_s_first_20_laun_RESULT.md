# RESULT: SEL-330, no single step takes factory's pass time

**No step is named. SEL-314's hypothesis is refuted by its own limits.** Over factory's first 20 launching passes with step times, the largest step's share of the time from
the lease to the claim is 28.5 % at the median. Above 50 % would have named a step; below 30 % refutes.

**It is a near thing, and one part of SEL-314's conclusion does not hold.** SEL-314 said a refutation would mean that the machine's load is the whole account and that no
change to a pass would shorten it. Load matters a great deal, but at like load factory's passes now take more than twice as long as on 2026-12-22.

**Done: Part A.** The reading is `docs/evidence/pass_step_times/factory_reading.md`. No code that a pass runs was changed.

**Date:** 2026-12-27. **Task:** `cc_tasks/2026-12-26_SEL-330_the_step_that_takes_a_pass_s_time_is_read_from_factory_s_first_20_laun.md`, no addendum.

Recall used: seldon:2026-12-25_SEL-314_a_pass_and_a_finish_record_how_long_each_of_their_steps_took_RESULT, seldon:2026-12-25_DIAG-014_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only_RESULT

## What the reading says

- **Three steps share the time almost equally:** `premise_review` 25 %, `launch_gates` 23 %, `evaluate_queue` 22 %. Together they hold 73 % of a median 67 s.
- **How near:** the largest step passed 30 % in 8 of the 20 passes, and 50 % in none.
- **The days were quieter than the one SEL-314 was written about:** median load 24, against 80 on 2026-12-25. In the 8 passes at a load above 30 the largest share is 33.5 %,
  between the limits.
- **At like load a pass has slowed.** At a load of 30 or less: 26 s at the median on 2026-12-22 (24 passes), 61 s on 2026-12-27 (11 passes). At 15 or less: 23 s, then 54 s,
  but the second is only 5 passes. The rise shows from 2026-12-23. No step was timed then, so the record cannot say which one grew.
- **For comparison, largest share at the median:** seldon 66.6 % (18 passes), squiddy 49.4 % (14 passes). Seldon's is most often `release_step`, its own release build, which
  factory's passes do not do.

## What follows

- **By SEL-314's rule, no task follows,** because no step was named. I filed none.
- **The open question is a different one:** what made a factory pass slower at like load from 2026-12-23. A check-in that wants it answered would ask what changed in
  factory's queue, its premises and seldon's release between 2026-12-22 and 12-23. The number to read is the median time from lease to claim at a load of 30 or less: 26 s
  then, 61 s now. `factory_shares.py` prints it per day.
- **DIAG-014's question is only half settled.** It said that if no step holds the time, the load is the whole cause and only running less at once would shorten the waits. The
  first half of that sentence was met; the second does not follow from this record.
- **SEL-314's failure-class line is not stated again,** because no cause was found.

## Files and checks

- **One file outside Touches:** `docs/evidence/pass_step_times/factory_shares.py`, a read-only script. `read_steps.py` rounds the share to 29 % and prints no load, and the
  answer sits close enough to 30 % to need both.
- `test -s docs/evidence/pass_step_times/factory_reading.md`: passes. No test was run, since nothing seldon runs was changed.
- **Not looked into:** the code of the three steps beyond a first look, since step 3 asks for that only when one is named; and why two of seldon's passes ran a `session`
  step before their claim.

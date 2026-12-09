# DIAG-007 ADDENDUM 02: factory's queue episode of 2026-12-09T01:59:40Z had a holder the pass printed and the age watch did not read

**Date:** 2026-12-09. **Authored by:** factory coordinator, check-in OODA-348 (factory) change 3, from the record. Read-only, like the task.

The tick raised factory's `queue_not_moving` episode from 2026-12-09T01:59:40Z: "the last pass (2026-12-09T02:11:06Z)
was classed refused, naming no holder: no reason was read". Unlike ADDENDUM 01's episode, this pass printed its holder.

## Observed (OODA-348, by `grep` and `sed` on factory's `logs/seldon_dispatch.log`)

1. The passes at 02:05:02Z and 02:11:06Z each refused whole: `refused: environment_in_flight: seldon:
   dispatcher:HexagonMBP.local:98073 holds it, task eaf02d89, phase merge` (seldon merging SEL-196) and then `... task
   none, phase pass`. factory's dispatcher depends on seldon's primary checkout, so it waits while seldon writes it.
2. The pass at 02:17:03Z printed `environment_in_flight cleared after 1 refused pass(es)` and launched OODA-341; the pass
   at 02:24:43Z launched FAC-309. The episode ended by the machine, about 25 minutes after it started.
3. `silent_intervals.read_passes` keeps the reason (`Pass.refused`) and the line (`Pass.first_line`); factory's
   `scripts/age_watch.py` `pass_reading` reads only per-task lines, so it said "no reason was read".

## What this session does, in addition to the base task and ADDENDUM 01

1. Count this kind, (d) a pass refused whole for `environment_in_flight` or `lease_held`, among factory's
   `waiting_queue@factory` episodes in the base task's window, beside ADDENDUM 01's (a) to (c), in
   `docs/evidence/diag007/`.
2. Its fix is factory's, filed as factory FAC-344 (`59fbc654`): the age watch reads the refusal line. Do not file it
   again; say in the RESULT whether (b) and (c) can take the same route (a pass line the age watch reads) or need
   seldon's pass to print a holder.

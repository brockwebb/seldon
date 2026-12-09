# ADDENDUM 03 to 2026-12-09_DIAG-007_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only: seldon's scheduled run now comes due by the reach table's age, and holds seldon's pass for about 1.5 h

**Author:** OODA knowledge source on cbbc822a (AD-038-R16)
**Date:** 2026-12-09. Read-only, like the task. Source: seldon SEL-208's RESULT
(`cc_tasks/2026-12-09_SEL-208_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_a_due_run_is_not_starved_by_sessions_in_flight_RESULT.md`)
and AD-034 ADDENDUM 35 (Amendment 35.1 of AD-034-R38), both on seldon's main.

## What changed after this task was filed

SEL-208 merged on 2026-12-09. Before it, seldon's scheduled full gate on main almost never came due. A task's passing
whole-suite gate reset its clock, and the pass asked only when no session was in flight, which on 2026-12-09 was true on
0 of 75 passes. After SEL-208, where `dispatch.gate.coverage_map` declares `record` (seldon does; factory's
`seldon.yaml` declares no `coverage_map`), the run comes due by the reach table's age:

- **Due past `full_every_s`,** on any seldon pass with no session in flight.
- **Past `max_age_s`,** seldon's passes launch nothing new. They print
  `refused: scheduled_run_held: ... (AD-034-R38 as amended by AD-034 ADDENDUM 35)` and record one `dispatch_refused`
  per episode with reason `scheduled_run_held`, until the run is made.
- **The run itself** is the scheduled gate followed by the reach-table re-record. The RESULT puts it at "about 1.5 h
  under the lease", inside seldon's pass.

The RESULT says the first such run starts once a release holding SEL-208 is promoted. When it starts, the live table
is already past `max_age_s`.

## Why it bears on this task

ADDENDUM 02's holder (d) is factory's pass refused whole for `environment_in_flight` while seldon's dispatcher holds its
pass (`... holds it, task none, phase pass`). A seldon scheduled run of about 1.5 h, inside seldon's pass, would be
the same holder for about 1.5 h. That is far past factory's point to look of 0.198 h. The cadence is set by
`full_every_s`, so this is expected on a schedule, not once. ADDENDUM 01's (b) is factory's own scheduled gate. This
one is seldon's, seen from factory through the shared environment.

## What this session does, in addition to the base task and ADDENDA 01 and 02

1. In the base task's window, and in any window after SEL-208's promotion that the store holds when you run, list
   factory's `waiting_queue@factory` episodes whose span overlaps a seldon `gate_run` with call site `scheduled` or a
   seldon `gate_reach_recorded` record. Count them as (e), separate from (d), in `docs/evidence/diag007/`. Read from
   factory's pass log whether factory's refusal named seldon's `phase pass` while that run was in progress. Do not
   assume it did.
2. In the RESULT, say whether (e) is a designed wait the age watch should read as a named holder: the same route as
   FAC-344, the refusal line. Or say whether factory's dependence on seldon's primary checkout should not include
   seldon's scheduled run, which works in a detached checkout of main and not in the primary. Say which repository the
   answer belongs to. Do not file a seldon change to the schedule: SEL-208 and AD-034-R38 as amended own it.
3. FAC-344's refusal reader should also see `scheduled_run_held` among the whole-pass refusal reasons. This matters
   wherever a project declares `record`. Say whether FAC-344 as filed covers it. If it does not, list it under
   `## Fixes already filed by others` with that gap named. Do not file a second task.

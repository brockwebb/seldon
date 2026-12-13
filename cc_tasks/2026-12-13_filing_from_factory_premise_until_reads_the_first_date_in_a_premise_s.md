# Filing from factory: `premise_until` reads the first date in a premise's statement, so a wait whose statement names an earlier reference date is recorded as already past

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-13. **Author:** factory FAC-429 (a dated premise wait is read from the task's own file), its replay.
Governing: seldon SEL-137 (a waiting premise gives its slot; its `until` is shown under `premise_waits`); factory FAC-189 and FAC-422R, which read `until` with `seldon.core.stations.premise_until` because it is the dispatcher's own reading.

**Failure class:** first | seen before: first | cause: `seldon/core/stations.py` `premise_until` returns the first date that `_ISO_DATE_RE` or `_COMPACT_DATE_RE` finds in the premise's statement, then in its command, so a statement that names a reference date before the due date yields the reference date (record: factory's event store, the `dispatch_refused` of factory FAC-349 at 2026-12-09T21:05:16Z, `waiting[0].until: 2026-12-08`) | change: removes the cause | sfv: unclassed

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What the factory saw

- factory FAC-349 (`cc_tasks/2026-12-09_FAC-349_seven_days_after_seldon_opened_its_second_lane_factory_reads_seldon_s.md`,
  line 15) has the premise `seven full days have passed at two lanes since SEL-181 opted seldon in on 2026-12-08
  (2026-12-16 or later) | check: sh -c "test $(date +%Y%m%d) -ge 20261216" | at: launch`.
- The dispatcher refused it `premise_waiting` on 2026-12-09 with `until: 2026-12-08`. With seldon at its current main,
  `premise_until` on that premise returns `2026-12-08`. The check itself waits until 2026-12-16.
- `premise_until`'s docstring says the date is "display only". Factory reads it to decide whether a waiting task is
  held off (FAC-189's `premise_waits`; FAC-429 reads it from the task's file). Its tick settles a dated wait only when
  the date it reads matches `premise_until` (FAC-422R). FAC-349's date reads as past, so the age watch counts FAC-349
  as live queue work until 2026-12-16. The task it was filed in, FAC-429, could not hold it off without a second
  parser, and FAC-429's task file forbids writing one (`docs/evidence/dated_premise_from_file/replay.md` in factory).
- FAC-414 and FAC-415, whose statements name only the due date, read correctly.

## 2. What factory would want answered

Which date `premise_until` should give when a premise's statement and command name different dates, given that the
command is what the dispatcher checks. Whichever date seldon gives is the one factory then reads, with no change on
factory's side.

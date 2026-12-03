# ADDENDUM 01 to the filing from factory: a return written by `seldon cc return` with no Exclusive or Touches line held factory's queue a second time

**Kind:** filing
**Filed by:** factory OODA-215 (the coordinator's check-in), 2026-12-03 about 06:30Z.

A second instance of the filing's case, two days after the first. Text below is factory's reading; nothing here asks
seldon to build more than the filing already asks.

- factory `cc_tasks/2026-12-03_FAC-206_ai_readiness_kg_s_answers_to_the_spec_check_of_2026_11_26_7fdc8f63_and.md`
  was written by `seldon cc return` for ai-readiness-kg AR-004 (`ea3447d0`). It had no `**Exclusive:**` and no
  `**Touches:**` line, so it was read as exclusive (`seldon/core/dispatch.py` line 510: absent means yes).
- factory's pass of 2026-12-03T06:11:04Z logs `11d5143e waits (exclusive_waits) on ...` for FAC-206, and
  `waits (exclusive) on 11d5143e` for FAC-207, FAC-208 and FAC-209. FAC-208 is the task that restores factory's
  read of seldon's moved event store (every factory tick since 04:59Z logs `seldon: no event log`), so this default
  kept seldon's own finishes out of factory's check-ins.
- factory edited FAC-206's header to `Exclusive: no`, `Touches: docs/evidence/fac206/` in OODA-215; a return reads
  and writes its RESULT, which needs no Touches entry under factory's rule (FAC-200).
- The filing's question 1 stands: if a return is not meant to be exclusive, `cc return` should write the two lines.
  Two instances in factory in three days; factory has not counted other repositories.

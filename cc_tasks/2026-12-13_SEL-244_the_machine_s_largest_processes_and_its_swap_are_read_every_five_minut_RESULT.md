# RESULT: SEL-244, factory reads the machine every 6.5 minutes and keeps it; the filing is closed and nothing in seldon changes

**Date:** 2026-12-13. **Returns:** factory FAC-403 (`a9d3c552`), which answered seldon's filing `b36776b5`
(DIAG-008). **Addenda read:** none exist (`ls cc_tasks | grep SEL-244` lists only the task file).
**Spend:** no model calls. Agent tokens are the dispatcher's `part_complete` reading for Part A (est. 0.1M).
**Network:** none beyond local git and the local Neo4j.
**Not done, per the dispatcher's launch instructions:** merge, push, `seldon cc complete`.

Recall used: none

None of the recalled hits changed the approach. The SEL-242, SEL-225 and DIAG-008 RESULTs and the AD-036-R16,
AD-034-R26, AD-034-R18 and AD-038-R16 decisions describe how the return is framed, its Spend constant, the original
diagnosis, and how the merge is gated. The task file already says all of that. The method was SEL-230's (a return
read from the live record) and was taken from the code and evidence, not from the recall list.

## Part A: apply it

I read FAC-403's RESULT in full. The readings are in `docs/evidence/sel244/`: `applied.md` summarizes them, and
`state.txt` and `primary_readings.txt` hold the raw output.

1. **factory's change is on its main.** `71ba5461` is an ancestor of factory's `main`.
2. **It is running.** `com.brock.factory-pages` is loaded (last exit 0). factory's primary
   `state/machine_reading.jsonl` held 6 lines from 08:29:19Z to 09:01:49Z, all without errors. In every line
   `fseventsd` is pid 576 at 5.4 to 5.5 MB and swap is 11.0 of 12.0 GiB used. The file is gitignored there.
3. **The filing is closed.** In `seldon-factory`, `b36776b5` is `completed`, with `closed_by_return` set to this
   task and `closed_by_task: factory:a9d3c552` (AD-036-R17).
4. **Something the return does not say.** The readings are 387 to 399 s apart, not 300 s. That matches the spacing
   of the pages' builds, even though the job's `StartInterval` is 300. So a growth is dated to within about 6.5
   minutes, not five. That still meets what the filing asked for, which was dating to the hour. It is below the
   reading's own 15-minute staleness level. Both settings belong to factory. This is recorded in `applied.md`, and
   nothing was filed for it.

## What was not applied

- No seldon code, test, configuration or decision changed. The return asks for none.
- No diagnosis of the cause was filed. The return defers that to the first growth the reading dates (a `[machine]`
  WARNING at 2 GB, seen at a check-in).
- The return's document line belongs to factory's `docs/architecture.md`, which FAC-403 owns.
- The full suite was not run. This branch adds only evidence files and this RESULT. The dispatcher's gate is the
  merge evidence (AD-034-R26).

## Checks

- `git -C factory merge-base --is-ancestor 71ba5461 main`: exit 0.
- `python docs/evidence/sel164/tools/filing_state.py seldon-factory b36776b5 a9d3c552` (from `/tmp`): both
  `completed`, with the closure fields above.
- The tail of `factory/logs/factory_pages.log` has one `machine_reading: read at` line for each line in the file.

**Failure class:** kind:resource:fseventsd_growth | seen before: 3 (11-14, 11-18, 12-09; seldon DIAG-008) | cause: unknown, awaiting the first dated growth | change: adds the sensor (in factory, FAC-403); seldon only reads it | sfv: unclassed

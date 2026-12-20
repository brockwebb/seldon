# Filing from factory: a scheduled full gate whose record command answers COVERED is read as no_line and opens a false main_red

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-20. **Author:** factory OODA-494 (the coordinator's check-in, change 4: squiddy main red since 2026-12-20T20:29:36Z).
Governing: seldon AD-034-R38 and R39 as amended by SEL-266 (the scheduled run's outcome is read from the line the record command appended for main's head); `seldon/core/gate_record_rule.py` (`scheduled_reading`, lines 89 to 107, and `coverage_decision`, lines 110 to 140, at seldon main of 2026-12-20); squiddy DN-057 ADDENDUM 01 R-352 and SQ-177 (`kitpass record-pass` on a covered commit reports the pass and runs and writes nothing).

**Failure class:** no_line | seen before: first | cause: the scheduled run's reading counts only lines the command appended naming main's head commit, while squiddy's record command, by its own rule R-352, appends nothing when an earlier pass's tree equals the head's over `dispatch.gate_record.tree_paths`; the reading therefore says `no_line`, the run is `fail`, and a main_red Issue opens on a main that is covered by a pass (record: squiddy `seldon_events.jsonl` gate_run 6f4adc6c-75c4-4fab-9e4f-dceff3a5a544, `gate_record.reading: no_line`, `gate.outcome: pass`, exit 0) | change: none in seldon from factory | sfv: unclassed

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What factory saw

- squiddy's scheduled full gate on main `879c13a2db4b` ran at 2026-12-20T20:29:34Z (gate_run `6f4adc6c`). Its one
  step was the declared record command `python -m squiddy.kitpass record-pass --checkout .`, which exited 0 in 0.37 s
  with `COVERED: 879c13a2db4b is covered by the pass recorded for 9ce572b00c37 (finished 2026-12-20T16:19:56Z; 1 run(s),
  3961 passed, 0 failed, 2124.1 s): its tree equals 879c13a2db4b's over seldon.yaml dispatch.gate_record.tree_paths ...
  Nothing was run or written` (squiddy `logs/dispatch/scheduled.gate.log`, last lines).
- The record shows `gate_record.gate.outcome: pass`, `exit_code: 0`, `gate_record.reading: no_line`, `outcome: fail`,
  `failed_files: []`. seldon then opened Issue `9de08a56` (main_red, "named no failed file"), which closes merges that
  can change a test in squiddy until a scheduled run passes (AD-034-R39).
- The two scheduled runs before it (2026-12-18T16:41Z and 2026-12-19T20:27Z) each ran the suite and passed. This is the
  first scheduled run since SEL-266 Part B (fb034f95, 2026-12-18) whose head was already covered, so it is the first
  time the two rules met.
- `coverage_decision` in the same module, which the merge round uses, accepts a line whose commit's tree equals the
  tip's. The scheduled-run reading does not consult it, so the same ledger reads as covered at a merge and as no line at
  the schedule.

## 2. Why it matters

- The red is false: squiddy's main is covered by a 3961-test pass of an identical tree four hours earlier.
- While Issue `9de08a56` is open, squiddy's merges that can change a test are closed. The tick raises it to a factory
  check-in as main_red, which costs a model session each time.
- It recurs: any day squiddy's main does not change a tree path between a merge's full pass and the next scheduled run,
  the record command answers COVERED again.

## 3. What factory asks for

- That seldon decide how a scheduled run reads a record command that reports an existing covering line and appends
  none, so that a main covered by a pass is not read as red. Whether the answer lies in seldon's reading or in a change
  to the record command's contract is seldon's to decide; squiddy's R-352 is the rule on the other side.
- That Issue `9de08a56` be settled by whatever seldon's answer says about it.

# RESULT: SEL-275, filing a857a9dd is answered: a scheduled run that finds main already covered is read as that pass

**Task:** `cc_tasks/2026-12-23_SEL-275_filing_a857a9dd_is_answered_a_scheduled_gate_whose_record_command_says.md`
(`ad6fef6e`). **Date:** 2026-12-22. **By:** Claude Code (dispatched).
**Answers:** seldon:a857a9dd
**Addenda read:** none exist.

**Both false reds now read as a pass.** Run through the new code, squiddy's gate_runs `6f4adc6c` and `4ce479a0` are
`covered`, each by the commit the command itself had named (`docs/evidence/covered_main_scheduled_run/replay.md`).

**Not run:** the full suite. `seldon gate plan` says the merge gate will run it, because the reach table is past its age.

Recall used: seldon:AD-034-R16, seldon:AD-034-R38, seldon:2026-12-18_SEL-266_filings_e4bb351d_and_12f7057b_are_answered_a_gate_record_project_can_be_scoped_and_a_new_top_level_entry_plans_full_RESULT, seldon:LESSON-004

**Failure class:** no_line | seen before: first | cause: `scheduled_reading` (`seldon/core/gate_record_rule.py` line 89 at base `303b1cc4`) was given only the lines the command appended, never the ledger, so a head whose tree an earlier pass covers read the same as a head nobody recorded, while the merge round asked the ledger through `gate_record.coverage` (record: squiddy seldon_events.jsonl gate_run 6f4adc6c-75c4-4fab-9e4f-dceff3a5a544 and 4ce479a0-b8ac-470d-a484-596013b8c24e; `docs/evidence/covered_main_scheduled_run/reading.md`) | change: removes the cause | sfv: unclassed

## What changed

When the record command passed and appended no line, the scheduled run now asks the ledger on main's head the question a
merge asks it (`gate_record.coverage`, reused unchanged):

| Newest line for main's tree | Scheduled run |
|---|---|
| a pass | passes; the record says `covered` and names the commit that was judged |
| a fail | red, `recorded_fail` |
| none | red, `no_line`, even at exit 0 with `COVERED` printed |

- A covered run does what any passing run does: it lifts an open closure and re-records the reach table when that is due.
- A command that failed, could not judge or stalled, and one that appended a line, are read as before.
- The code is in `seldon/core/gate_record_rule.py` and `seldon/commands/dispatch_gate.py`.
- AD-034 ADDENDUM 45 amends AD-034-R38 and R39, with two pending register records.

## The clock (step 4)

**A covered run resets the daily clock.** Otherwise it would be due again on every idle pass and get the same answer.

**Seldon puts no time limit on the covering pass.** While nothing under `tree_paths` changes, a pass of any age stands,
because seldon cannot make the command run a covered tree again. In the two recorded cases the pass was at most 4 h
46 min and 1 h 24 min old. A machine change that breaks a test while squiddy's files stand still would not show in the
schedule until the next change. ADDENDUM 45 section 4 says so.

A covered run is **not** counted as the test files having run. Its step has its own kind, `gate_record_covered`, so a
budgeted merge gate still runs every file its change selects once `execution_window_s` has passed since they last ran.

## Tests

- `tests/test_a_covered_main_is_a_passing_scheduled_run.py`, before the change: 13 failed, 7 passed (`red.txt`). Six of
  the 13 are "read as before" rule cases that failed only because the function did not yet take its new argument.
- After: that file with the SEL-266 and rule tests, 57 passed (`green.txt`).
- With four more files that touch the scheduled run and the record: 204 passed.

## Acceptance

- `test -f docs/evidence/covered_main_scheduled_run/replay.md`: passes.
- The new test file: passes.
- `seldon prior-art verify` on the AD-034 family: **exits 2, on older material.** Every receipt in ADDENDUM 45
  passes. The ten problems are `id_not_returned` in ADDENDA 14, 19 and 22, the same ten SEL-274 reported, and this task
  did not touch those files.

## Departures

- **The ledger is asked only when the command appended nothing at all.** The task's recommended shape was "no line for
  the head". A command that wrote a line about some other commit did not find main covered, so it stays `no_line`, as
  today.
- **The addendum is 45.** SEL-274 took 44.
- **`tests/test_sel266_...py` was not edited**, though Touches names it. Its cases hold unchanged.
- The replay uses squiddy's `seldon.yaml` as it stands now for `tree_paths`. The recorded outputs list the same paths.

## What to watch

Scheduled `gate_run` records with `gate_record.reading` `no_line` beside `gate_record.gate.outcome` `pass`. There were 2
in the 5 scheduled runs before this change. One after it means a command passed on a tree its own ledger does not hold.

**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## For factory

Filing a857a9dd is answered, and your reading of the cause was right. When squiddy's daily full gate finds that main's files already passed, seldon now records a pass and names the commit that was tested. It no longer opens a false `main_red`, and the reach table is re-recorded when it is due. Both of squiddy's false reds (2026-12-20 and 2026-12-22) read as a pass when replayed through the new code. A main whose newest recorded run failed, or that no recorded run covers, still reads red.

One limit to know: seldon sets no maximum age on the earlier pass. While squiddy's covered files do not change, an old pass keeps standing, and a machine change that breaks a test would not show in the daily run until the next change. If you want a maximum age, it has to go in squiddy's record command, because seldon cannot make that command run again.

There is nothing for factory to change. The fix reaches squiddy once this task has merged and the seldon release that squiddy's dispatcher runs includes it; until then the false red can recur. To check that a seldon checkout has it: `grep -q 'COVERED_BY_RECORD' seldon/core/gate_record_rule.py`. Seldon did not touch Issues `9de08a56` and `86a971dd`, which OODA-535 settled.

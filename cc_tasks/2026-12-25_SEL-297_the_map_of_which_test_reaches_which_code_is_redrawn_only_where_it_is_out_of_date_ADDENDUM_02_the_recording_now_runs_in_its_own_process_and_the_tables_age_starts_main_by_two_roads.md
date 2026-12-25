# ADDENDUM 02 to 2026-12-25_SEL-297_the_map_of_which_test_reaches_which_code_is_redrawn_only_where_it_is_out_of_date: the recording now runs in its own process, and the table's age starts main's run by two roads

**Author:** OODA knowledge source on ac888361 (AD-038-R16)
**Date:** 2026-12-25. Read from SEL-294's RESULT, AD-034 ADDENDUM 53, `docs/evidence/mains_run_beside_the_queue/` and the code at `e80ef6a8`. No test was run. It changes no header, Part or acceptance check. ADDENDUM 01 stands; this says what SEL-294's merge changed under it.

## 1. What the saving is now (Part A)

- **The held lane is ended.** ADDENDUM 01's third finding (squiddy's lane held on 12-24) is what the code did before SEL-294. From the release that carries it, no pass waits for the run or the recording. What a redraw costs now is the machine: its one slot for main's runs, and the load. State the prediction as that.
- **There will be more recordings than the past weeks show.** SEL-294 predicts 9 to 11 whole runs a week in seldon and 8 to 12 in factory and in squiddy, against 7, 7 and 6 before. Each one that passes records, unless the table is already current. Give "minutes a week now" at the old rate and at the predicted one, and say which the one-third test uses.
- **The seconds in the committed tables are from recordings made with no session in flight in that repository.** A recording now runs at `nice` 10 beside sessions, under three times its limits. SEL-294 predicts 1.5 times as long for a whole run and has not measured a recording. Do not compare seconds from before and after its release as if they were one series.

## 2. The table's age starts main's run by two roads (ADDENDUM 01, item 3)

Both are in `seldon/core/gate_plan.py`, which the Touches line does not name. Say so in the RESULT if you change it.

1. `table_age_due`, asked by `main_due`: past `full_every_s` or untrusted, on any pass.
2. `GR.load` calls a table past `max_age_s`, or made by another recorder, stale. A merge gate that needed that table names this in `owed`, and `owed_landings` then makes main's run due (idle pass after `owed_every_s`, any pass after `full_every_s`).

Removing only the first leaves age alone still starting a run. The addendum must settle both, and the recorder mismatch that goes the same two ways (`recorder_mismatch` is read by `load`, `reach_age` and `record_reach`).

**One effect to decide in the open.** In a queue that is never idle, the first road is what makes main's whole run daily. Without it the run waits for `full_overdue_s` (two days), for an owed landing a day old, or for a landing under a red main. SEL-294 rejected running main's suite less often, because faults a bounded gate left out would be found later. So the replay must also count main's whole runs a week without the age rule. The AD-034 addendum then either keeps the daily run for its own reason (the newest scheduled run's age, not the table's) or states the longer gap and its price.

**What it amends.** Amendment 53.1 of AD-034-R38 now holds the sentence "once the reach table is past `full_every_s`", so it is the text to amend, beside ADDENDUM 33 and the ADDENDUM 35 on the table's age. `tests/test_sel208_the_scheduled_run_comes_due_by_the_tables_age.py` holds the old rule; a changed test quotes the new sentence.

## 3. Where the code of Part B now is

- `record_reach` is called by the child (`dispatch_main_run.py`) through `run_scheduled`. A built table is not committed there: it goes into `pending["table"]`, and the project's next pass commits it (`take_in`, `commit_table`) and only then writes `gate_reach_recorded`.
- So the counts kept and run go into `record_reach`'s `out` **before** it is put in `pending`. They cannot go on the `gate_run` record, which is now written before the recording starts.
- `commit_table` refuses (`table_moved`) when main's table is no longer the one the run started from. The event then says `recorded` with `committed: false`. Count a saving only where `committed` is true, and choose the next run's rows from the committed table, never from the last recording.
- The pass that takes a table in can be on a newer release than the child that built it, since a release trial follows the run in the same child. A row's recorder version must therefore come from the row, not from the code that commits it. Keep the keys of `pending["table"]` (`built`, `message`, `reach`) readable by the next release.
- A child that dies while recording loses only the recording, and "the next run makes it". With no run due by age alone, that next run may be further off. Test that the rows it would have drawn are still seen as out of date then.
- In tests, `tests/conftest.py` makes a pass do the child's work in its own process, so a test that drives a pass sees the table committed by the pass after it.

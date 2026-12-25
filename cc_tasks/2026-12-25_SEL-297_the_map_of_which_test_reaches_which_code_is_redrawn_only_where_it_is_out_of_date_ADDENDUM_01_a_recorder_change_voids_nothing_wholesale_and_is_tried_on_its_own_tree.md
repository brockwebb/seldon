# SEL-297 ADDENDUM 01: a recorder change voids nothing wholesale, is tried on its own tree first, and age alone redraws nothing

**Date:** 2026-12-24 23:35 EST. **Authored by:** Desktop thread FCT-39 (the factory coordinator), from the root cause read for the operator's words of 23:15 EST (`../factory/docs/evidence/fct39_root_cause/README.md`).

Where this differs from the task file, this governs. The task's Part B item 3 says the whole map is drawn again when the recorder changes, "as now". That line is withdrawn.

## What the record shows (measured, from seldon's and factory's event stores and git)

1. **Any edit to the recorder voids every row everywhere.** The recorder's version is a hash of its row format and its hook file (`gate_reach.recorder_version`). It changed three times from 12-18 to 12-23 (`edc2b555eda8`, `43dbc503340d`, `82ac04201892`, `df64e9c52664`). On 12-23 and 12-24 (UTC days), 50 merge gates ran the whole suite for that reason alone: seldon 21, factory 26, squiddy 3.
2. **Two fixes to the recorder each lost the next nightly table through their own test file.** SEL-267 (merged 12-18): `tests/test_sel267_the_recorder_runs_under_the_declared_interpreter.py` was the refused row on 12-19, 12-20, 12-21 and 12-22. SEL-280 (merged 12-23): `tests/test_a_helper_that_runs_no_project_code_does_not_spoil_a_recording.py` was the refused row that night. Neither change was recorded on its own tree before it merged.
3. **Age alone holds a lane.** `gate_plan.table_age_due` (SEL-208, 2026-12-09) makes the run due by the table's age whether or not a task is ready. Its reason was that an old table made every merge gate whole. SEL-293 ended that. On 12-24 at 22:24 EST squiddy's lane was held to redraw a table 24.5 hours old, valid for 48, with eight tasks ready.

## What changes in the task

1. A row keeps the recorder version that made it. A row from an older recorder is used until its test file is next recorded. Only a change of the row format itself voids rows. Part A's replay covers this case too: what would have been kept on 12-23 and 12-24.
2. A task that changes the recorder, its hook or the table's rules records its own new and changed test files with the changed recorder before it merges, and a refused row fails that check. The AD-034 addendum says where the check lives.
3. The table's age alone makes no run due. The AD-034 addendum says what replaces `full_every_s` and `max_age_s` for the table, with the replay's numbers beside it.
4. Nothing here makes a merge wait for a table.

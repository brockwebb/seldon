# RESULT: SEL-289, one refused row no longer throws away the reach table

**A refused row is now left out and named, and the table is written from the others.** Replayed on the real recording of
2026-12-23, this gives a table of 408 test files with 1 left out, where the run itself wrote none. Seldon's committed
table is still the one of 2026-12-18 until the next scheduled run.

Recall used: seldon:AD-034-R38, seldon:AD-034-R31, seldon:AD-034-R30

**Failure class:** kind:gate_full:coverage_map_stale | seen before: 4 (seldon:SEL-208, seldon:SEL-209, seldon:SEL-209R, seldon:SEL-209R2) | cause: `table_from_checkpoint` refused the whole table when one test file's row was refused, though the planner always runs a test file the table does not hold, so one bad row kept the old table until it passed its age limit (record: seldon .git/seldon/events.jsonl gate_reach_recorded of 2026-12-20T09:23, 2026-12-21T11:00, 2026-12-22T15:47 and 2026-12-23T22:18; docs/evidence/refused_rows_left_out/replay.md) | change: removes the cause | sfv: none (a rule wider than its reason, a deterministic defect)

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## The field factory has to read

`refused_rows`, in the payload of `gate_reach_recorded`. It is a mapping of test file to reason, for example:

`"refused_rows": {"tests/test_x.py": "timeout after 3600 s"}`

- It is there whenever `outcome` is `recorded` or `current`, and is `{}` when nothing was left out. A `not_recorded` event
  has no such field and gives its `reason`, as before. An event from before this release has no such field.
- **Until factory's tick reads it, a left-out file goes unseen.** `reach_not_recorded` in `scripts/coordinator_tick.yaml`
  takes `recorded` and `current` as good, and the outcome of a table with files left out is `recorded`.
- `current` repeats what the committed table lacks, so a file left out once can appear in several events.
- The table holds the same mapping under the same name.

This task answers no filing, so no return task was filed in factory.

## What changed

- **The table** (`gate_reach.table_from_checkpoint`): what refuses a row is unchanged. No table is written when a test file
  has no row, when the recording crossed its wall ceiling, or when no row is good.
- **No limit on how many may be left out,** because each one only adds a test run.
- **Two readers would have taken a left-out file as reaching nothing. Both are fixed** (all readers:
  `docs/evidence/refused_rows_left_out/readers.md`):
  - `carry_forward`: one refusal would have lost the pairs ADDENDUM 43 keeps for that file, and a faster recording could
    then have narrowed its row. The table now holds them in `held_reach`, which selects nothing, until the row is back.
  - The planner found files missing from the table through `test_globs`, but the recorder uses `unit_glob`. A recorded file
    outside `test_globs` would not have run. No project has one today.
- **The ruling:** AD-034 ADDENDUM 50 amends AD-034-R38. It also amends AD-034-R30, which the task did not ask for, because
  its earlier amendments say such a unit "makes no table". Its prior-art verify passed.
- **The recorder's version is unchanged** (`df64e9c52664`), so no project's table goes stale for this.

Two files outside the task's Touches changed: `seldon/core/gate_plan.py`, for the planner fix above, and
`tests/test_a_reach_re_record_does_not_hold_a_consumer.py`, whose stand-in table needed the new field.

## Evidence

| Check | Result |
|---|---|
| New tests before the change (`red.txt`) | 15 failed, 4 passed (the 4 hold behaviour that stays) |
| New tests after it (`green.txt`) | 19 passed |
| Acceptance: new file, SEL-175, SEL-267 | 43 passed |
| Acceptance: SEL-274, SEL-280, SEL-277 files | 111 passed |
| The 34 other test files that use the gate modules | 549 passed |

The replay (`replay.md`) planned two recent one-file changes to `seldon/core/` from the new table:

| Change | Plan | Test files selected |
|---|---|---|
| `filing_look.py` (012ad7df) | scoped | 25 of 416 |
| `prior_art.py` (cb4efce7) | scoped | 296 of 414 |

The left-out file is in both. The primary's checkpoint was copied out, and nothing was written into the primary.

Of the existing tests, SEL-175's and SEL-274's now expect the row left out. SEL-267's, SEL-277's and SEL-280's are unchanged:
each records only units that are all refused, so there is still no good row and no table.

## What to watch

Seldon's next `gate_reach_recorded` event reads `recorded`, and the merge gates after it plan as `scoped`. This is not
proven until then: no full recording was made here, as the task asks. A file that stays in `refused_rows` over several
recordings has a fault of its own.

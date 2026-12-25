# RESULT: SEL-297, the reach map is drawn whole every five days instead of after every run

**Redrawing only the stale rows does not pay, so it was not built.** The replay saves 11% of the minutes; the task's line
was a third. Nearly every test file runs something that changed that day.

**Built instead: the whole map is drawn every five days, and between two drawings only the test files it cannot speak for
are recorded.** On the same replay that takes 388 minutes in place of 1,347, 71% less. Today it would run 80 of 1,130 test
files in the three repositories.

**A change to the recorder no longer voids any map, and the map's age no longer starts a run.**

It has not run in production. It starts with the release that carries it, and the savings are predictions until then.

Recall used: seldon:2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current_RESULT, seldon:2026-12-20_SEL-268_filing_499060fd_is_answered_a_re_record_keeps_the_reach_a_faster_run_dropped_from_unchanged_code_RESULT, seldon:2026-12-23_SEL-289_one_test_file_whose_recording_is_refused_no_longer_throws_away_the_oth_RESULT, seldon:2026-12-24_SEL-293_no_merge_gate_falls_back_to_the_whole_suite_what_the_planner_cannot_judge_runs_a_bounded_set_RESULT, seldon:LESSON-004

**Addenda read:** 01 and 02, both answered below. **Model calls from code:** zero. **Network:** none.

## Part A: what the record showed

Replayed over the 25 recordings from 2026-12-11 to 12-25, written up in `prediction.md` before any code:

| Rule | Minutes | Saved |
|---|---:|---:|
| As it was: every file, every passing run | 1,347 | |
| The task's: only rows that are out of date | 1,197 | 11% |
| The merge gate's own selection, used as the rule | 1,164 | 14% |
| **Whole every five days, new and changed test files between** | **388** | **71%** |

The task's rule was refused on the saving alone. The rows it kept were good: 1,240 kept, 6 of them lacked something, and no
later change touched what they lacked.

**Why five days.** Over 72 real commits, an older map lost 0.2 to 0.5% of the test files the newest one chose, at every age
up to seven days, and 3.3% past seven. Two days are left for a run that fails.

### Predicted

| | Now | Predicted | Refuted when |
|---|---:|---:|---|
| Minutes a week drawing the map, three repositories, at the old number of runs | 670 | 195 | over 445 |
| The same at the 25 to 35 runs a week SEL-294 predicts | 1,350 to 1,900 | 340 to 380 | over 900 |
| Whole drawings a week in each repository | 2 to 6 | 1 to 2 | over 2 |
| Test files a gate loses to the map's age | 0.2% | 0.3% | over 1% |
| Gates or runs caused by a change to the recorder | 50 gates on 12-23 and 12-24 | 0 | any |

The one-third test uses the old number of runs. These are minutes of the machine: since SEL-294 no queue waits for them.

## Part B: what was built

- **What a passing run on main records.** The whole map when the last whole drawing is `reach_redraw_s` old (432,000 s), or
  the map cannot be read or compared. Otherwise only test files that are new, changed, refused or failing last time.
- **The map says so.** Each newer row names its own commit and recorder, and the map holds the count kept and why each
  other row was run.
- **The event says so.** `gate_reach_recorded` gains `drawn`, `why`, `rows_run` and `rows_kept`.
- **The decision** is AD-034 ADDENDUM 54: AD-034-R73 and AD-034-R74, and amendments of AD-034-R38, R32 and R30. Their five
  register records are pending on this branch.

### ADDENDUM 01

1. **A recorder change voids nothing.** Only another row format does.
2. **A recorder change is tried on its own tree first.** The check lives in seldon's `seldon.yaml`, slice
   `reach_recorder`. It records the branch's new and changed test files with the branch's recorder, and a refused row makes
   the gate red. On this branch: 8 recorded, 0 refused, 699 s at a machine load over 100.
3. **Age makes no run due.** For the map, `reach_redraw_s` replaces both `full_every_s` and `max_age_s`, and only a run that
   happens anyway reads it.

### ADDENDUM 02

- **Both roads are closed:** `table_age_due` is gone, and age and recorder are no longer causes in `owed`.
- **No daily rule replaces it.** In the replayed week main runs 8 to 12 times in each of the three repositories with or
  without one, at most 31 hours apart. The price is in a queue that is never idle: up to two days between runs
  (`full_overdue_s`), not one.
- **A lost recording is not forgotten.** The next one reads the committed map, so the same rows are still out of date.
  There is a test for it.

## For factory

- **To measure the saving,** read `gate_reach_recorded`: sum `payload.wall_s` by week, with `rows_run` and `rows_kept`
  beside it. Count a saving only where `payload.committed` is true. Records from before this release have none of the new
  fields.
- **Do not compare seconds across SEL-294's release.** Recordings now run beside sessions. Compare counts.
- **`coverage_map.max_age_s` is read by nothing now.** Leave it in each `seldon.yaml` until every repository runs this
  release, because an older one refuses a map without it.

## Outside the task's Touches

- `seldon/core/gate_plan.py`: the age rule lived there.
- `seldon/core/gate_defaults.yaml` (the new parameter), `seldon.yaml` (the new slice) and `seldon/commands/dispatch.py` (the
  status line).
- `state/prior_art_*.jsonl`, written by the prior-art search, and the seven test files below.
- `dispatch_main_run.py` is in Touches and did not need to change.

## Tests that pinned the old rule

"Age" is Amendment 54.1's *"The reach table's age makes no run due."* "Format" is Amendment 54.2's *"Only another row format
voids a row"*. "Cause" is its *"A table's age is no cause in `owed`"*.

| File | What changed | Sentence |
|---|---|---|
| test_sel208 | rewritten: an old map starts nothing | Age |
| test_sel171 | a map three days old still selects, and is no longer named in `owed` | Cause |
| test_no_merge_gate, test_sel209 | the cases of an old map, or another recorder's, now use another row format | Cause, Format |
| test_sel274 | another recorder's map is used; one of another row format is named in `owed` | Format |
| test_sel273 | the stand-in for the removed age rule is gone | Age |
| test_sel268 | sets `reach_redraw_s` to 0, so that every run draws the whole map as it did | AD-034-R73 |

## Evidence

- **Red first:** 16 of the 20 new tests failed on the base code (`red.txt`). The other 4 check that a bad `reach_redraw_s`
  is refused, and the base refuses it as an unknown key.
- **The acceptance check** passes, inside a run of 41 related test files (614 passed). The seven changed files, the new one
  and three the gate plan names pass too (304).
- **`seldon verify` exits 2,** for 3 changed file hashes and 1,164 governed documents never cataloged. None is a file this
  branch changed.
- **Prior-art verify of the addendum:** passes, exit 0.

## Not verified

- No real recording has been made under this rule. The count of 80 comes from asking the new code about today's committed maps.
- Whether a test file lost to an old map would have failed. Main's whole run is what finds that.
- The whole suite was not run, as the task says.
- A test file that fails when run alone is recorded again each time main moves. That is a few files a run.

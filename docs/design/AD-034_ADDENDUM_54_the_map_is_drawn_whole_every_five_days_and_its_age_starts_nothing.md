# AD-034 ADDENDUM 54: the reach table is drawn whole every five days, and its age starts nothing

**Date:** 2026-12-25. **Status:** Accepted. Decided in the task that builds it, SEL-297
(`cc_tasks/2026-12-25_SEL-297_the_map_of_which_test_reaches_which_code_is_redrawn_only_where_it_is_out_of_date.md` and its
ADDENDA 01 and 02), on the operator's words of 2026-12-24 22:45, 22:51 and 23:15 EST: why does it take that long, and
seldon cannot be a bottleneck for the projects. The operator may override it afterwards.
**Adds:** AD-034-R73, AD-034-R74.
**Amends:** AD-034-R38 (Amendment 54.1: as ADDENDA 33, 35 and 53 left it); AD-034-R32 (54.2: as ADDENDA 44 and 51 left
it); AD-034-R30 (54.3).
**Code:** `seldon/core/gate_reach.py`; `seldon/core/gate_plan.py`; `seldon/commands/dispatch_gate.py`;
`seldon/commands/dispatch.py`; `seldon/core/gate_defaults.yaml`; `seldon.yaml`.
**Tests:** `tests/test_the_map_is_redrawn_only_where_it_is_out_of_date.py`.
**Evidence:** `docs/evidence/map_redrawn_where_out_of_date/` (`prediction.md`, `replay.jsonl`, `drift.txt`,
`runs_a_week.txt`, `red.txt`).

## 1. Why

Every passing whole run on main ran every test file again, alone and with coverage, to redraw the map. In the 14 days to
2026-12-25 that took 1,347 minutes in three repositories. Any edit to the recorder also voided every row everywhere: 50
merge gates ran whole for that on 12-23 and 12-24. And the map's age alone started runs.

## 2. Prior art

### External

- **Gligoric, Eloussi and Marinov 2015** (Ekstazi, `gligoric2015ekstazi`, as SEL-169's note section 3 read it) and
  **pytest-testmon** (its source, the same note, section 4.1): the dependencies of a test are collected again only when that
  test runs because something it depends on changed. The task took this as its hypothesis. *Departed from*, on evidence:
  here it saves 11% of the minutes (section 3), because a day's merges change something nearly every test file runs.
  *Followed* in part: a test file that is new or changed is recorded on the next run.
- saved receipt: 4177558dad117fe2

  The graph hits share words with the query and are about other things.

### Internal

- ADDENDUM 33 (every passing run re-records) and ADDENDUM 35 (the run comes due by the table's age): *amended.* The
  reason for the second was that an old table made every gate whole, which ADDENDUM 51 ended.
- ADDENDUM 43 (`carry_forward`) and ADDENDUM 50 (refused rows): *followed*, row by row.
- ADDENDUM 44, Amendment 44.2 (another recorder's table is stale): *amended*, by SEL-297's ADDENDUM 01.
- ADDENDUM 53 (the recording runs beside the queue): *followed.* What a redraw costs now is the machine, not the queue.
- saved receipt: cb18a32642d64a51

## 3. What was measured

- **Redrawing only the stale rows does not pay.** Replayed over 25 recordings it saves 11% (seldon 11%, factory 36%,
  squiddy 2%). The task had set a third as the line. Not built.
- **An old map loses little, up to a week.** Over 72 real commits an older table lost 0.2 to 0.5% of the test files the
  newest one chose, at every age up to seven days, and 3.3% past seven.
- **Drawing it whole every five days, and only new, changed, refused and failing test files between, costs 388 of the
  1,347 minutes.**
- **The age rule was not what kept main's run daily.** In the replayed week main runs 8 to 12 times in each repository with
  or without it, at most 31 hours apart, because a queue goes idle at some time every day.

## 4. Rulings

- <a id="AD-034-R73"></a>**AD-034-R73. The whole reach table is drawn again only when it is old enough; between two drawings a recording runs only the test files the table cannot speak for.** After a passing run on main the whole table is drawn when there is no readable table, its rows are of another format, the declared copies or roots changed, its last whole drawing is not in main's history, or main's head is `dispatch.gate.reach_redraw_s` (five days by default, 0 for every run) past that drawing's commit. Otherwise only these test files are recorded: those the table does not hold, those whose own file changed since their row was made, and those whose row was refused or whose tests failed last time, once main has moved. Every other row is kept as it is. The table keeps the commit of its last whole drawing, names the commit and the recorder of each newer row in `later`, and says in `drawn` how many rows were kept and why each of the others was run. What to run is read from the committed table, so a recording that was lost leaves its rows out of date. The `gate_reach_recorded` event carries `drawn`, `why`, `rows_run` and `rows_kept`; a saving counts only where `committed` is true.
- <a id="AD-034-R74"></a>**AD-034-R74. A change to the recorder is tried on its own tree before it merges.** A change to the recorder, its hook or the table's rules runs, in its merge gate, `python -m seldon.core.gate_reach try .`: the branch's added and changed test files are recorded with the branch's own recorder, and a row it refuses makes the gate red. The check is the slice `reach_recorder` in seldon's `seldon.yaml`, since only seldon holds the recorder.
- <a id="AD-034-R38-SEL-297"></a>Amendment 54.1, of AD-034-R38: The reach table's age makes no run due. The clause of Amendment 53.1 "once the reach table is past `full_every_s`" ends, and so does what is left of Amendment 35.1. Nothing replaces it. Main's run is due by the age of the newest full gate, by a landing with `owed` causes, and after a change that landed under a red main, as Amendment 53.1 says. In a queue that is never idle the longest gap between two runs is therefore `full_overdue_s` (two days), not one. A passing run re-records the table as AD-034-R73 says, and no longer draws it whole each time (ADDENDUM 33).
- <a id="AD-034-R32-SEL-297"></a>Amendment 54.2, of AD-034-R32: A table's age is no cause in `owed`, and neither is a changed recorder. Only another row format voids a row: a row keeps the recorder that made it and is used until its test file is next recorded. A table that is missing, unreadable, off the branch's history, of another row format or recorded with another `copies` list is a cause as before. In a table with newer rows, a function that did not exist at the last whole drawing selects every test file that ran its module's import block, even where a newer row names it.
- <a id="AD-034-R30-SEL-297"></a>Amendment 54.3, of AD-034-R30: `coverage_map.max_age_s` is optional and nothing reads it. It is accepted because a release before this one refuses a map without it.

## 5. What follows from it

- **Why five days and not seven.** The loss starts at seven. Seven of main's last 32 runs were red, and a red run draws
  nothing, so two days are left for one that fails.
- **Why new test files are recorded at once.** A test file the table does not hold is wanted at every gate, inside the
  budget. Seldon added or changed 9 between two recordings at the median and up to 44; over five days they would crowd it.
- **What it costs.** A gate loses 0.3% of what a fresh table would have chosen. Main's whole run finds what that lets by.
- **A format change still voids every table once.** That is right: the rows do not say the same thing.
- **A table of a repository that has none, or whose rows are void, is drawn at main's next passing run.** That run comes
  as any other does. A gate that needed the table says so in `owed`, which brings it forward.
- **Rejected: a daily rule in place of the age rule.** It changes nothing in the replay.
- **Rejected: naming a very old table in `owed`.** It would let age start a run by the second road (SEL-297's ADDENDUM 02).
  `seldon dispatch status` shows the age.

## 6. What to watch

Minutes a week drawing the map in the three repositories, from `gate_reach_recorded` (`wall_s`): 670 before, 195
predicted at the same number of runs, 340 to 380 at the number SEL-294 predicts. Beside it `rows_run` and `rows_kept`, since
the seconds before and after ADDENDUM 53 are not one series.

# AD-034 ADDENDUM 60: a new test is charged what it took

**Date:** 2026-12-26. **Status:** Accepted. Decided in the task that builds it, SEL-329
(`cc_tasks/2026-12-26_SEL-329_a_new_test_file_is_charged_the_time_it_took_not_the_average_of_all_fil.md`), from factory's
OODA-610 and FAC-671. The operator may override it afterwards.
**Amends:** AD-034-R56 (Amendment 60.1: the cost of a file outside the reach table, and the order within class 4). No new ruling.
**Reads, does not amend:** AD-034-R58 as amended by Amendment 51.7 (what escapes is recorded); AD-034-R38 (main's whole run).
**Code:** `seldon/core/gate_budget.py` (`scoped_run_costs`, `Costs`, `costs_of`, `apply`); `seldon/core/gate_plan.py` (`plan`,
`unplanned`).
**Tests:** `tests/test_a_new_test_is_charged_what_it_took.py`.
**Evidence:** `docs/evidence/new_test_cost/` (`times.md`, `estimators.md`, `replay.md`, `red.txt`, and their scripts).

## 1. Why

On 2026-12-26 FAC-668's merge gate chose a guard test, had no room for it, and merged a change that broke it. The test takes
about 2 s. It was charged 37.8, the mean of every file in factory's reach table, because the table did not hold it yet.

This was no single case. In 21 gates over four hours, new files were left out 334 times of 447. All 22 of those files had
been timed by the end of that window, in the logs of factory's own gates, which the planner did not read.

## 2. Prior art

### External

- **Elbaum, Rothermel and Penix 2014** (`elbaum2014cirts`, as ADDENDA 34 and 51 read it): a new test suite runs before the
  submit. *Followed* as far as the budget allows, as Amendment 51.5 left it. They give no way to estimate a suite's time.
- **Tsafrir, Etsion and Feitelson 2007**, on forecasting a job's running time for a scheduler: the mean of the user's last two
  jobs forecasts better than longer histories. *Followed* in reading recent runs only. *Departed from* in taking one run, not
  two: section 3. From memory, not from a held text; requires verification.
- **pytest-split**, a plugin that divides a suite by recorded durations, takes the mean of the known durations for a test with
  none. *Departed from:* that is the rule that failed here. From memory; requires verification.
- saved receipt: 771e485888dbf01a
- saved receipt: 4ad8d41814fbe00e

  By the lines the two searches printed, no held row is about forecasting a test's time. The task's Network line is `none`, so
  nothing was fetched.

### Internal

- ADDENDUM 51 (SEL-293): a cost is read from the newest whole run's per-test record where the table has none. *Followed,* and
  carried one step on, to the scoped gates' records.
- SEL-274 (`ran_tests`): a gate that did not finish is no evidence. *Followed.*
- SEL-259 and SEL-284 (`source_readers`): a declared reader of a changed path is chosen for it. *Followed.*
- saved receipt: a50bfd5d6047ebba

## 3. What the records say

- **Which run.** Over 32,791 forecasts in five projects, the newest run, the mean of the last two and the medians of the last
  three to ten have about the same typical error. The budget is a total, and the newest run's total is 0.97 to 1.07 of the
  actual. The medians' totals are 0.82 to 0.95. So the newest is taken.
- **A file with no run.** The table's mean was 1.4 to 6.4 times the total of new files' first times. The median of the other
  new files' newest times has the smallest typical error in all four projects that have new files, 2.0 to 26.4 s. Its total is
  short, 0.14 to 0.84. That is accepted: the file's first run times it.

## 4. The ruling, as amended

<a id="AD-034-R56-SEL-329"></a>Amendment 60.1, of AD-034-R56: A test file's cost is its unit seconds in the reach table; without a row there, its seconds in the newest whole run on record that kept its per-test record; without either, its seconds in the newest scoped gate that ran it to its end. A gate that timed out, whose per-test record is not whole, or whose pytest was interrupted is not read, nor is a file's time from a gate it failed in. A file with none of the three is charged the median of the costs read from scoped gates for the plan's other candidates, or, with none read, the median of the table's and the whole run's costs. Where neither a table nor a whole run has timed the suite it is charged `file_cost_s`. Within class 4 of Amendment 51.5, the files that the change itself names come first: a declared `source_readers` file whose glob matches a changed path. They are inside the budget like the rest of the class, and the shuffled order stands within each group.

## 5. What follows from it

- **Gates take longer.** The reach table's unit seconds include the recorder and a process start for each file, and in factory
  add up to about 12 times what the same files take in a gate. A new file is now charged in the gate's own seconds. So 250
  test-seconds hold more real work: in the replay the median gate goes from 52 s of tests to 222 s. It stays under the 250.
- **The two clocks are not reconciled here.** Charging the tabled files in the gate's seconds would let still more run. It
  would change what 250 means for every plan, and this task may not do that.
- **A file that must run whatever it costs can still fill the budget** before class 4 is reached. One replayed gate did.
- **A log that was cleared** costs an estimate, not an error: the next older run is read.

## 6. The replay

The old code makes all 21 recorded plans exactly. With this change FAC-668's gate runs the guard test, as predicted, and the
guard fails on that gate's commit. New files left out go from 334 of 447 to 60.

## 7. What to watch

- **`gate_budget_escape` events whose file was new** (in the gate's `always.not_in_table`). Before: 0 in six projects. That
  is no comfort: R58 writes an escape only from a red scheduled run, and FAC-668's was found by a release trial. After:
  expected 0. One whose file had a scoped run on record refutes this rule.
- **New files left out, per budgeted gate**, from the same `gate_run` events. This is the number that can move. Before: 334 of
  447. Expected: under 60 of 447, or 13%, over factory's first 20 budgeted gates on the release that holds this.

# AD-034 ADDENDUM 34: the merge gate runs a budgeted share of the selected tests, and the scheduled run on main runs the rest

**Date:** 2026-12-07. **Status:** Accepted. Decided in the task that builds it, SEL-174R
(`cc_tasks/2026-12-06_SEL-174R_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest_as_the_field_does.md`
and its ADDENDA 01 to 03), on the operator's words of 2026-12-06 19:48 and 20:19 EST quoted there ("Do what Google and
the others said. ... we just have sensors that can see if something happens that shouldn't. And it doesn't have to be a
stop"; "Budget is a parameter, but we need to use statistics to find what the best range is"). The operator may
override it afterwards.
**Adds:** AD-034-R56 (the budget step), R57 (its windows), R58 (the escape record), R59 (the reading: range, drift,
monitor). **Reads, does not amend:** AD-034-R30 to R32 as amended by ADDENDUM 32 (what is selected: the budget trims
only that), R31 (what always runs: kept whole), R38 as amended by ADDENDUM 33 (the scheduled whole suite on main, where
what the budget leaves out runs), R39 (a red scheduled run closes merges; section 6 states what the sources say of it).
**Code:** `seldon/core/gate_budget.py` (the configuration, the plan step, the history, the sensors);
`seldon/core/gate_plan.py` (`load_gate_config`, `plan`, `record_payload`); `seldon/commands/dispatch_gate.py`
(`budget_records`, called by `run_scheduled`). **Tests:** `tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py`.
**Evidence:** `docs/evidence/sel174/` (`budget_replay.md` is the table and the experiment).

## 1. Why

SEL-169 measured that safe selection alone still runs most of the suite for a typical code change: SEL-171's built
planner gives a median share of 0.71 of the test-seconds over the week to 2026-12-06. This addendum's own long run
(section 3) gives the same picture over a month: of 102 code changes the planner scopes, the median selects 10,835 of
the table's 18,682 unit-seconds. Most test files drive a whole dispatcher pass, so a change to that pass reaches most
of them. The field's answer is on record in SEL-169's note (sections 3 and 7 (c)): run a limited set before merge and
everything after it. seldon already runs everything after merge (R38). This addendum builds the limited set before
merge, the way Elbaum 2014 describes it, and puts sensors where the operator asked for them, not stops.

## 2. Prior art

Every source below is a held copy, read at the PDF page for this addendum (text extracted from the copies in factory's
library, `factory/corpus/inbox/<id>.pdf`, and the kg-archive copy named for Ananthanarayanan 2019). SEL-169's note
section 2 holds the library receipts for the testing sources; Shewhart's copies are factory-kg OCR records
(`shewhart1931economic`, `shewhart1939statistical`), held as SEL-157's after-action notes record
(`docs/reviews/2026-12-06_after_action/evidence/published_work_notes.md`, finding 1).

### 2.1 How the sources choose tests before merge (Part A step 1)

- **Elbaum, Rothermel and Penix 2014 (`elbaum2014cirts`), Algorithm 1, SelectPRETests (p. 5).** From the suites a
  change needs, it selects "all test suites that (1) have been observed to fail within window Wf, (2) have not been
  executed within window We, or (3) are new", and the windows "are assessed relative to both prior pre-submit and prior
  post-submit testing results". The three signals are: failed recently, not run recently, new. It uses no distance
  from the change and no coverage: "keeping coverage data up to date is not feasible" at Google's churn (p. 4).
- **Elbaum 2014, Algorithm 2, PrioritizePOSTTests (p. 6),** after merge: the same three conditions give priority 1,
  everything else priority 2, and within a level "we employ no such secondary criterion; thus, the orders ... are fully
  deterministic"; it names the alternative, "traditional coverage-based prioritization techniques often randomly sort
  test cases that are judged to have equivalent priorities". Window values studied: We in {1, 24, 48} hours, Wf in
  {0.25 ... 96} hours; Wf = 12 and We = 24 are "the median values for those windows" (p. 6).
- **Elbaum 2014 does not set a time budget before merge.** It cites Marijan et al. as a prioritization that "assumes a
  limit on time allotted for test execution" and Walcott, Zhang and Alspaugh for prioritization "in the presence of time
  constraints" (p. 3). None of these is held: **requires verification**. The budget in R56 is therefore Elbaum's
  selection with one addition the task asks for (a limit on the rest), and section 4 marks each choice the held sources
  do not settle.
- **Memon et al. 2017 (`memon2017googletesting`), TAP.** Before submit, a developer runs "presubmit tests"; TAP
  integrates changes in milestones "typically cut every 45 minutes", so a developer "has to wait for at least one
  milestone before being notified of test failures" (p. 1). Its signal for what will fail is distance in the dependency
  graph: "test targets that are more than a distance of 10 ... from the changed code hardly ever break" (p. 2), plus
  file change frequency and the number of developers. It rejects "rerun tests that failed recently" because "we would
  end up mostly re-running flaky tests" (p. 2). seldon's record cannot feed distance (the reach table records which
  functions a test file executed, not how far they are from the change), so no ranking here uses it.

### 2.2 What they do when the after-merge run is red (Part A step 4)

- **Elbaum 2014:** "Since delayed test suites are eventually executed during post-submit testing, delayed faults are
  still detected later" (p. 9); with post-submit prioritization, "Engineers can then use information on failures to
  determine whether to continue a system build, or to return to the drawing board" (p. 5).
- **Memon 2017:** the developer is notified after the milestone (p. 1); breakages are attributed to the change list by
  the pass-to-fail transition, exactly when no other change list lies between (p. 6).
- **Ananthanarayanan et al. 2019 (`ananthanarayanan2019green`):** post-submit testing must "(1) perform tests ... upon
  every commit, (2) quickly identify patches introducing regressions, and (3) ultimately roll back the faulty patch in
  case of a breakage" (p. 2), and "since several patches could have been committed in the meantime, detecting and
  reverting the faulty patch is tedious and error-prone" (p. 2).

### 2.3 What they measure to know it works

- **Elbaum 2014** (p. 7): for selection, "the percentages of test suites that are selected, the percentage of execution
  time required, and the percentages of failures detected ... relative to the baseline"; for prioritization, "the time
  it takes for the test suites to exhibit a failure". Its result: at Wf = 96 h selection detected "between 70% and
  80%" of failing suites before submit; random selection of the same size "performed approximately six times worse".
  It names what it did not measure: "costs of delaying fault detection" (p. 7), and that "the parameters can be
  dynamically tuned based on data gathered while testing is ongoing" (p. 9).

### 2.4 Flaky failures in the history (ADDENDUM 03 item 4)

- **Elbaum 2014** (p. 10): RTS and TCP "must distinguish between true failures and flaky failures, or risk the chance of
  actually magnifying the effect of flaky test suites by promoting their execution"; it anticipates a "flakiness index"
  from reruns "used as a threshold" in Wf, untested. **Memon 2017** (p. 2) gave up the failed-recently signal for this
  reason. **Luo et al. 2014** (`luo2014flakytests`, SEL-169 note section 7): flaky failures are 4.56% of Google's.
- Neither settles how to treat a flake in Wf. Section 4.3 states the choice and its cost.

### 2.5 Statistical process control (ADDENDUM 01 section 1.1)

- **Shewhart 1931** (`shewhart1931economic`), held as OCR: limits on a statistic are set at its expected value plus and
  minus t standard deviations, and "Experience indicates that t = 3 seems to be an acceptable economic value" (p. 277),
  justified through Tchebycheff's inequality, which holds for any distribution shape; outside the limits "looking for an
  assignable cause is worth while" (p. 148). **Shewhart 1939** (`shewhart1939statistical`): the action on a point
  outside is "looking for an assignable cause", and the order of the data matters ("The importance of order").
- **The estimate of the standard deviation of individual values** from the mean moving range (Wheeler's individuals
  chart, 2.66 times the mean moving range) is what seldon already computes (`stations.xmr_limits`, AD-037-R8). No copy
  is held: **requires verification**. FAC-324 (factory) specifies the control display's per-event table; it is not yet
  written, so the rows here follow ADDENDUM 01 section 3's columns.

## 3. The long run, the range, and the point (ADDENDUM 01 section 1)

`docs/evidence/sel174/budget_replay.md` holds the tables; `docs/evidence/sel174/tools/long_run.py` made the data.

- **Record.** 126 `gate_run` records (2026-11-21 to 2026-12-07); 76 per-test JUnit files; every fast-forward main's
  reflog holds, 152 merges (2026-11-06 to 2026-12-07), each planned by the built planner against the current table
  (`state/reach_table.json.gz`, 38a53fb0; staleness off, as SEL-171's replay did). Cost of a test file: its unit seconds
  in the table (one pytest process each; the 322 files total 18,682).
- **The distribution of selected test-seconds per scoped code change** (n = 102; 26 more were full by R32's named
  causes, which the budget never touches): mean 9,098, median 10,835, quartiles 2,701 and 13,048, range 0 to 17,676.
  **Shape: two humps**, 26 changes at 0 to 3,000 (they reach no dispatcher pass) and 64 at 9,000 to 17,676 (they
  do), 12 between. Two causes of variation, not one.
- **Limits** (Shewhart's three sigma, sigma from the mean moving range): centre 9,098, natural limits -6,855 and
  25,052. Floored at 0 and capped by the suite (18,682), the limits **span every value a budget can take**. Read
  plainly: the process's own variation does not narrow the parameter, and any value between 0 and the suite is
  inside common-cause variation. The range is therefore **0 to 18,682 unit-seconds**, with the reason that below the
  lower limit the budget binds on every change and above the upper on none.
- **The point: the centre line, 9,098 unit-seconds.** It caps the changes above the process average (in the long run
  64 of 102 scoped code changes: the dispatcher-pass hump) and leaves the lower hump unchanged. A point in the lower
  hump would bind on nearly every change and move more failures after merge; one in the upper hump would save little.
  This is a choice of where in common-cause variation to cut, which the statistics do not make: it is marked as the
  starting value, to be re-read by R59.
- **The recent window, for drift: 7 days** (the week SEL-169 and SEL-171 measured, and seven of R38's daily cadences).
  77 scoped code changes, centre 9,416, inside the long run's limits: no drift in the selected seconds.
- **Windows.** Wf = 12 h (Elbaum's median value, where failures detected "begin to level off", p. 7). We = 48 h, the
  largest of Elbaum's three values and R38's `full_overdue_s`: every file runs at least once in that window when R38
  keeps its own bound, so We forces files only when the scheduled run is late. Both are starting values Elbaum's
  dataset gives; neither is re-derived from seldon's record here (marked).

## 4. Rulings

<a id="AD-034-R56"></a>
- **AD-034-R56. Where a project sets `dispatch.gate.budget` (with `seconds`, `failure_window_s`, `execution_window_s`, `recent_window_s` and `min_points`, each required, and an optional `hypothesis`; `none`, the default, leaves every plan as AD-034-R30 to R32 make it) and names a reach table, a scoped plan whose selected test files cost more than `seconds` (each file's unit seconds in the table) runs the always-run set whatever it costs, then the other selected files in an order shuffled by a seed from the change set, each taken while the total stays within `seconds`; the always-run set is R31's and R39's files the plan holds, every selected file the table does not hold, and AD-034-R57's; a plan that costs no more than `seconds`, a full plan, and the markers and commands a slice declares are unchanged; and the plan and its `gate_run` record carry a `budget` block naming the budget, the selected, always-run and planned seconds, why each always-run file runs, the predicted gate seconds, and every file left out, by name.**

  Elbaum 2014's SelectPRETests is R56 with `seconds` at 0: the always-run set alone. The task asked for the selected
  tests "most likely to fail within a budget", so the rest fills the budget instead of being dropped.
  - **Marked: the order within the rest.** Elbaum used none and named random ordering as the traditional one (p. 6). A
    shuffle seeded by the change set is random across changes and the same for one change, so a re-gate plans the same
    files. The record cannot feed Memon's distance (section 2.1).
  - **Marked: the fill.** A file that does not fit is skipped and the next is tried. The sources set no budget, so they
    set no fill rule; Alspaugh's knapsack prioritization (requires verification) is the field's name for doing better.
  - **The predicted gate seconds** are the planned unit-seconds times the median, over the record's passing scoped gate
    runs, of their seconds over the table seconds of what they ran. That is the estimate ADDENDUM 01 section 3 asks to
    watch against the actual.

<a id="AD-034-R57"></a>
- **AD-034-R57. Among the files a plan selected, a file that failed in any recorded gate (every call site, the scheduled run included) within `failure_window_s`, and a file no recorded gate ran within `execution_window_s` (a full gate runs every file, a scoped gate the files its record lists), always runs under R56; a failure is counted as a failure whether or not it later passed on retry.**

  Elbaum's priority 1 (p. 5), read on seldon's record. Read relative to both sides of the merge, as Elbaum does, so a
  scheduled run's failure promotes the file in every plan that selects it. A plan that selects nothing is not touched,
  so R39's inert branches stay inert.
  - **Marked: a flake in the history** (ADDENDUM 03 item 4). Counted. Its cost is that the flaky file runs in the
    plans that select it during Wf. Its benefit is that no true failure is missed for having been mistaken for a flake.
    Elbaum's flakiness index (p. 10) is anticipated there and untested: **requires verification**. In the record,
    `test_dispatch_parallel` (13 failures, the `union_merge` flake SEL-078 diagnosed) is that cost's largest case.
  - **The empty record is the fail-safe case:** nothing has run within We, so every selected file runs.

<a id="AD-034-R58"></a>
- **AD-034-R58. Every scheduled run on main that is not green writes one `gate_budget_escape` record per test file it failed that a budgeted gate of a change left out, where the change landed on main after that gate and the gate ran after the newest green scheduled run: the test file, the change's task and branch, the budgeted gate's record, the budget in force, and the scheduled run. It is a row for the control display; nothing reads it to stop, hold, alert or check in.**

  This is the escape series of Part B step 3, and the sources' step "(2) quickly identify patches introducing
  regressions" (Ananthanarayanan 2019, p. 2), done from the record: the escape names the change whose gate left out
  the test that failed. It is a candidate, not a verdict; Memon's pass-to-fail attribution (p. 6) needs no change
  between, and R38 batches a day's merges.

<a id="AD-034-R59"></a>
- **AD-034-R59. Where a budget is set, every scheduled run writes one `gate_budget_reading` record: the selected test-seconds per change from the budgeted gate records, long run and within `recent_window_s`, each with its centre and natural process limits (three sigma, sigma from the mean moving range) once `min_points` changes are recorded; the budget's range read from the long run (its lower and upper limits, floored at 0) and whether `seconds` lies inside it; whether the recent centre lies inside the long run's limits; the predicted-against-actual chart of R56's estimate (one row per budgeted gate, the difference, its own limits, each row in or out); and, where `hypothesis` is set, once its `after_merges` changes are recorded, their actual gate seconds' centre and limits beside the predicted ones. A move outside any limit is recorded; it stops nothing.**

  ADDENDUM 01 sections 1.4 and 3. The scheduled run is the stated period: daily at R38's cadence. The difference between
  predicted and actual should shrink as the record grows (the estimate is the record's median) and never reach 0.

## 5. Hypothesis and experiment (ADDENDUM 01 section 2), written before the experiment ran

- **Observed.** SEL-171's built planner: median 0.71 of the week's test-seconds per code change (its RESULT); this
  addendum's long run: 64 of 102 scoped code changes select more than the centre of 9,098 unit-seconds.
- **Cause, from the record.** SEL-169's note section 6.2: "Most test files drive a whole dispatcher pass", so a change to
  that pass selects most of the suite, correctly (S04 breaks 68 files).
- **Hypothesis, at `seconds` 9,098, Wf 12 h, We 48 h.**
  - H1, gate time. Over the week's scoped code merges the mean predicted gate wall time falls to at most 0.80 of the
    same merges unbudgeted (the long run predicts 0.74: 1,147 s against 1,555 s at the record's median 0.171 wall
    seconds per unit-second), and every merge's predicted wall time lies inside the long run's predicted limits,
    0 to 2,627 s.
  - H2, failures before merge. At least 21 of SEL-169's 22 real seeds (S16 as ADDENDUM 03 sets it) are caught before
    merge: the budgeted plan, in the planner's own order, holds at least one test file the seed breaks. Failing files
    left out are found after merge by the scheduled run; their count is reported, not bounded.
- **What refutes it.** H1: a mean ratio above 0.85, or any week merge's predicted wall time above 2,627 s. H2: 20 or
  fewer seeds caught. Either one: the parameter is not switched on.
- **Experiment.** `docs/evidence/sel174/tools/budget_replay.py`: the 22 seeds (plans from
  `tools/seed_plans.py`, against the current table) through `gate_budget.apply` with a record holding one full run an
  hour before and no failure (the conservative reading: a seed's tests have no failure history to promote them); and
  the week's merges walked in order through `gate_budget.apply` with Wf fed by the real recorded failures and We by a
  simulated record (a full run at the week's start and every 86,400 s, R38's cadence, and each budgeted plan's own
  files at its merge). The same at other budgets, for the table Part A step 2 asks for.

## 6. The closure on a red main, read against the sources (Part A step 4)

- **What R39 does today:** a red scheduled run rings `dispatch.notify` once, opens one `main_red` Issue, and closes the
  merges that can change a test's outcome until a scheduled run passes or a branch merges on a passing full gate;
  under the closure, every merge-round plan also runs the red run's failed files.
- **What the sources do** (section 2.2): notify the developer (Memon), let engineers decide whether to continue (Elbaum),
  identify the change and roll it back (Ananthanarayanan). None describes closing merges.
- **Supported:** the notification (R39's ring and Issue) and the reason for acting at all: a red main collects further
  changes that make the culprit "tedious and error-prone" to find (Ananthanarayanan, p. 2), which is R39's own stated
  reason (ADDENDUM 13 section 2). **Not in the sources:** the closure as the action. Its source is Chromium's tree
  closure, cited from memory in ADDENDUM 13 and not held: **requires verification**. **Contradicted:** nothing; the
  sources do not say merges must stay open on a red main. The field's action is culprit-finding and rollback, which R58
  makes the first half of on the record. No amendment of R39 is proposed; whether the closure stays, or gives way to a
  rollback of the change R58 names, is the operator's.
- **Recorded either way:** the red scheduled run is its `gate_run` record (R38), and R58 adds the escapes. This
  addendum adds no stop, hold, alert or check-in.

## 7. Result of the experiment

Run after section 5 was committed (70c39465); `docs/evidence/sel174/budget_replay.md` has the tables and
`docs/evidence/sel174/data/budget_replay.json` every row.

| | predicted | result | refuted? |
|---|---|---|---|
| H1: mean predicted gate wall, budgeted over unbudgeted, the week's 77 scoped code merges | at most 0.80 | 1,132 s / 1,609 s = 0.70 | no |
| H1: every merge's predicted wall inside 0 to 2,627 s | inside | worst 1,830 s | no |
| H2: seeds caught before merge | at least 21 of 22 | 22 of 22 (22.00 expected over 2,000 orders) | no |
| failing files of the seeds found only after merge | reported | 150 of 536 | not bounded |

- At every budget from 2,000 up, all 22 seeds are caught before merge; at 1,000 (5% of the suite) S17 is missed (4
  failing files of 66 selected). The seeds that select the most break the most, so trimming them leaves a failing
  file in the plan.
- The week's worst merge at 9,098 is one whose always-run set alone was 10,708 unit-seconds (files that failed within
  Wf); the always-run set's median is 94.
- **What the result does not show.** The wall times are predictions at 0.171 wall seconds per unit-second, a ratio
  whose spread in the record is 0.117 to 0.684; scoped runs carry start-up that full runs share. R59's monitor
  measures the difference once the budget is on, and the hypothesis block in the switch-on (SEL-174R's RESULT) compares
  the first 20 budgeted merges against 0 to 2,627 s.

The hypothesis stands, so the condition ADDENDUM 01 sets for switching on holds; ADDENDUM 02 puts the switch-on in its
own change.

## 8. What each project does

- **seldon**: the code is on main with the budget `none` (ADDENDUM 02: a configuration value must not land before the
  release that understands it). The switch-on is its own change, given in SEL-174R's RESULT.
- **factory, squiddy, hazbrief-mcp**: a budget needs a reach table (R56), which none of them names yet; each keeps
  today's plans. SEL-174R's RESULT gives each the steps.

## 9. What this does not do

- It changes no test, no selection (R30 to R32), and no part of R38 or R39.
- It adds no stop, hold, alert or check-in. R58's and R59's records are read by people and the control display only.
- It does not tune Wf or We from seldon's record; R59 reads the budget's range only.

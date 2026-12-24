# AD-034 ADDENDUM 51: no merge gate falls back to the whole suite

**Date:** 2026-12-24. **Status:** Accepted. Decided in the task that builds it, SEL-293
(`cc_tasks/2026-12-24_SEL-293_no_merge_gate_falls_back_to_the_whole_suite_what_the_planner_cannot_judge_runs_a_bounded_set.md`),
on the operator's words of 2026-12-24 10:52 EST: a merge must not run the whole suite for a small change. The operator
may override it afterwards.
**Amends:** AD-034-R32 (Amendment 51.1), R37 (51.2), R38 (51.3), R39 (51.4), R56 (51.5), R57 (51.6), R58 (51.7),
R31 (51.8), R26 (51.9). No new ruling.
**Reads, does not amend:** R26's rule that nothing merges without a gate that ran and passed; R41 (what completes a
blocked task); AD-037-R34 (the release trial).
**Code:** `seldon/core/gate_plan.py`, `seldon/core/gate_budget.py`, `seldon/core/gate_defaults.yaml`,
`seldon/commands/dispatch_gate.py`, `seldon/commands/dispatch_worktree.py`, `seldon/commands/dispatch_stations.py`,
`seldon/core/adopt.py`.
**Tests:** `tests/test_no_merge_gate_falls_back_to_the_whole_suite.py`.
**Evidence:** `docs/evidence/bounded_gate/` (`prediction.md`, `paths.md`, `replay.md`).

## 1. Why

From 2026-12-06 to 12-24, 263 merge gates in four repositories ran the whole suite: 108.6 hours. Nearly all did so
because the reach table was too old or because the project had declared nothing
(`../factory/docs/evidence/fct38_bounded_gate/README.md`, sections 1 and 2). SEL-208, SEL-209R2, SEL-267, SEL-277,
SEL-280, SEL-288 and SEL-289 each repaired one way the table fails. The next way would cost the same, because R32 made
"the planner cannot judge this" mean "run everything, now, before the merge". `paths.md` lists 22 roads to a whole
gate, read from the code.

## 2. Prior art

### External

- **Elbaum, Rothermel and Penix 2014** (`elbaum2014cirts`, read in factory's held copy). Algorithm 1 (p. 5) selects
  before a submit "all test suites that (1) have been observed to fail within window Wf, (2) have not been executed
  within window We, or (3) are new". It needs no coverage record: "keeping coverage data up to date is not feasible"
  (p. 4). A suite left out runs after the submit: "they will be executed then anyway" (p. 5). *Followed:* this is the
  choice where no table can be used. *Departed from:* a limit on the seconds, as ADDENDUM 34 section 2.1 marks.
- **Memon and others 2017** (`memon2017googletesting`, held, p. 1): "it is not cost effective to test each code commit
  individually", since the cost grows with the rate of submissions and with the size of the suite. *Followed:* the whole
  suite runs on main, over many changes at once.
- **Fail-safe defaults** (Saltzer and Schroeder 1975, as ADDENDA 11 and 12 cite it). *Answered* in section 3.
- saved receipt: 2073270ded70d68c

  By the lines the search printed, `memon2017tap` is on this subject and is named above by its held copy. The other
  rows share words with the query and are about other things.

### Internal

- ADDENDUM 12: R32 and its reason. *Departed from.*
- ADDENDUM 13: the whole suite on main on a schedule. *Followed;* this rests on it.
- ADDENDUM 34: Elbaum's windows, the budget and the seeded order. *Followed,* and made to hold for every plan.
- ADDENDUM 35: the hold on launches. *Departed from:* section 4.
- ADDENDUM 37: a stale table makes whole only a change it plans. *Departed from:* a stale table makes nothing whole.
- Factory FCT-38's replay of 105 gates, run again and extended (`prediction.md`).
- saved receipt: a39e94fa16062cac

## 3. The fail-safe argument, answered

ADDENDUM 12 gave R32's reason: "skipping a test needs a declaration that permits it". Fail-safe defaults say that where
nothing permits an access, deny it. The access here is the merge, and R26 still denies a merge with no gate that ran and
passed. What R32 denied was something else: leaving a test out of that gate. When it was written (2026-11-21), a test
left out ran at no certain time. Since ADDENDUM 13 (2026-11-27) the whole suite runs on main on a schedule, so a test
left out of a merge gate is late, not skipped, and R39 closes main while that run is red.

The safe default for "I cannot judge this change" is therefore to run what is likeliest to fail, say what was not judged,
and make main's whole run come sooner. The price is that a fault can reach main and be found there. It is counted
(Amendment 51.7), and `prediction.md` states how many are expected and what number refutes this.

## 4. The rulings, as amended

<a id="AD-034-R32-SEL-293"></a>Amendment 51.1, of AD-034-R32: A merge gate runs a bounded set, always. When the planner cannot judge a change, the gate runs the bounded set, its plan and its `gate_run` record name each cause in `owed`, and main owes a whole run (Amendment 51.3). The whole suite runs before a merge only when the task's own header asks for it (`**Gate:** full`). The causes are: the project declares neither slices nor a reach table; a changed path matches no slice and no reach table is named; the change alters the gate's own configuration, a dependency lock or project file (`dispatch.gate.full_paths`), any `conftest.py`, the reach table itself, a path in the map's `forced` globs, or the root's listing; a slice's tests match no file; a deleted test file is imported by a `conftest.py`; a changed path is planned from a reach table that is missing, unreadable, older than the branch's fork by more than `max_age_s`, off the branch's history, or made by another recorder or with another `copies` list; main's scheduled run is red and named no failed file; or the plan could not be made. A table that is stale in any of those ways but can be read still chooses the tests and still gives their costs. For every other cause the candidates are what the slices and the table select and then the rest of the suite's test files, or, for a `conftest.py`, the test files under its directory. A cause in `owed` is never in `reasons`, which sets the tier.

<a id="AD-034-R37-SEL-293"></a>Amendment 51.2, of AD-034-R37: The selection mechanism is seldon's, and a project gets it with nothing declared. Every key of `dispatch.gate` has a default in `seldon/core/gate_defaults.yaml`, the budget included, and a key the project declares wins. Where no `test_command` is declared, it is derived from `dispatch.gate_command` when that is one pytest call on one test directory. A project's gate is planned when it declares slices or has a test command; where a ruling of AD-034 says "where a project declares slices", read "where the project's gate is planned". Where the gate command is anything else, or no test file is found, the gate command runs as it is and its record carries `unbounded` with the reason, so that such gates can be counted. `budget: none` is the default budget, not the absence of one. `seldon dispatch adopt` and `seldon project new` write the block.

<a id="AD-034-R38-SEL-293"></a>Amendment 51.3, of AD-034-R38: The scheduled run on main is also due when a change has landed on a gate whose record carries `owed`, and no scheduled run has started since the landing: on the first pass with nothing eligible to launch, and on any pass with no session in flight once the oldest such landing is older than `full_every_s`. One run covers every change that landed before it started, whatever its outcome; a red one is R39's. The hold on new launches while the reach table is past `max_age_s` (Amendment 35.1) ends. The rest of R38 stands.

<a id="AD-034-R39-SEL-293"></a>Amendment 51.4, of AD-034-R39: Under closure, a red scheduled run that named no failed file no longer makes the merge round's plans full. It is a cause under Amendment 51.1: the plan is bounded over the whole suite's test files and the record carries `owed` and `main_red`. A plan that selects nothing because every path is declared `tests: none` is still not closed. The closure ends as before: when a later scheduled run passes, or when a branch merges on a passing full gate of its tip, which now happens only when a task's header asked for one.

<a id="AD-034-R56-SEL-293"></a>Amendment 51.5, of AD-034-R56: Every plan is held to `dispatch.gate.budget`, with or without a reach table. Candidate test files are taken in this order: (1) test files the change added, changed, or left importing or reading a test file it deleted; (2) files that failed, in the last gate, within `failure_window_s`, or in main's red run; (3) `must_run`; (4) files outside the reach table; (5) files not run within `execution_window_s`; (6) the other files the slices and the table selected; (7) the rest of the suite, where Amendment 51.1 makes it a candidate. The first two run whatever they cost. Each of the others is taken only while the total stays within `seconds`, in an order shuffled within its class by a seed from the change set. A file's cost is its unit seconds in the reach table; without a row there, its seconds in the newest whole run on record that kept its per-test record; without either, the mean of the known costs; and with none known, `file_cost_s`. When files of classes 3 to 5 are left out, that too is a cause in `owed`. A plan that has candidates always runs at least one. Markers and commands a slice declares run as declared.

<a id="AD-034-R57-SEL-293"></a>Amendment 51.6, of AD-034-R57: A candidate that failed within `failure_window_s` always runs. A candidate no recorded gate ran within `execution_window_s` comes before the files that were run, inside the budget; it no longer runs whatever it costs, because once main's run is overdue that is every file.

<a id="AD-034-R58-SEL-293"></a>Amendment 51.7, of AD-034-R58: Where a landed change's gate record carries `owed`, a test file main's scheduled run failed that the gate did not run is an escape of that change whether or not the budget had listed it as left out, since the gate had said it could not judge the change.

<a id="AD-034-R31-SEL-293"></a>Amendment 51.8, of AD-034-R31: A scoped gate always runs the test files the branch added or changed and the test files that failed in the project's last recorded gate, whatever the slices and the table say. A test file under the table's test roots that the table does not hold is a candidate of every plan the table makes, in class 4 of Amendment 51.5, inside the budget.

<a id="AD-034-R26-SEL-293"></a>Amendment 51.9, of AD-034-R26: The Stop gate defers a plan to the merge round only when the task's header asked for the full tier, or when the plan could not be made. Amendment 28.1's demand for a passing full gate holds for the first. For the second, and for a deferral recorded before this ruling for any other cause, the round makes its own bounded plan, and the Stop gate's own checks are not evidence. R26 is not widened: a gate that ran nothing where a cause was owed is not a pass.

## 5. What follows from it

- Main, not a branch, now lifts the closure of R39. A merge on a full gate was the second exit, and those become
  rare. After any merge under closure the scheduled run is due at once, as before, so main's own run ends it.
- Nothing changes for R41. A blocked task completes on a passing full gate of main's tree. With few full merge gates that
  is the scheduled run or `seldon gate main`.
- **The hold on launches ends, and nothing it protected is lost.** Its reason was that every plan is full until the
  table is recorded. Its second reason was that main's run needs the lanes empty and could starve (0 of 75 passes had
  them empty on 2026-12-09). Since 2026-12-17 the hold fired in none of the four repositories, every one runs one
  session at a time, and factory, squiddy and seldon each made main's run about daily. If a project runs several
  lanes again, `seldon dispatch status` shows the run overdue. SEL-294 takes the run off the queue altogether.
- **A release trial stays whole.** It tests a new seldon against a consumer whose code did not change. There is no
  change to select from, and no later run would find what it misses before the release is in use. SEL-294 moves it off
  the queue.
- **Main's whole run comes more often,** after any landing with `owed` causes, when nothing else is waiting.
- **A bad day on main makes gates longer.** Files that failed within the window run whatever they cost. One red gate
  that failed 16 files gave the book's replay its longest gate, 1,080 s.
- **Rejected: a longer age limit, or one more repair to the table.** Seven tasks did that.
- **Rejected: running only what a stale table selects when a `conftest.py` changed.** The table says nothing about such
  a change, so the budget is filled from the whole suite instead.

## 6. What to watch

Whole-suite gates before a merge that no task header asked for, per repository per week, from `gate_run`. It was 152 in
the week to 2026-12-24 and should be 0. Beside it: gates with `unbounded`, and `gate_budget_escape` per week.

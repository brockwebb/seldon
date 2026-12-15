# SEL-260: filing 17c131ea's three items, decided

**Task:** `cc_tasks/2026-12-15_SEL-260_filing_17c131ea_is_answered_a_budgeted_gate_runs_the_checks_of_records_its_change_must_update.md`
(task `c9e2d511`). **Filing:** `cc_tasks/2026-12-14_filing_from_factory_the_first_red_scheduled_run_under_the_gate_budget.md`
(factory DIAG-029). **Cause:** `cause.md`. **Amends:** AD-034-R56, R58, R59 and R39, recorded through
`seldon decision amend` (section 5).

| Item | Decision |
|---|---|
| 1. A selected test that checks a record the change must update always runs | **Changed.** `dispatch.gate.budget.must_run` |
| 2. R58 charges every change that left the file out, or only the one at the transition | **Changed in part.** Every candidate is still recorded; each record now says how many there are and is attributed only when it is the one. R59 counts escapes by red run and file. |
| 3. Who makes main green after R39's Issue | **Held as designed in who; changed in what seldon names.** The notification and the Issue name R58's candidates. |

## Prior art read

Each source was read where it is held, and this file quotes the pages it uses.

- **Elbaum, Rothermel and Penix 2014.** Read through ADDENDUM 34 section 2.1 (seldon's reading of its held copy) and
  R57's implementation in `gate_budget.py`. Windows Wf and We; Wf from 0.25 to 96 h studied, 12 h the median (p. 6).
- **Memon et al. 2017.** Held at `~/kg-archive/inbox/routed/memon_2017_taming_google_scale_continuous_testing_icse_seip.pdf`,
  read here.
  - p. 2: TAP "could not rely on regression test selection heuristics such as 'rerun tests that failed recently' ...
    as we would end up mostly re-running flaky tests".
  - p. 6: "Any of the N changelists between the P and F may have caused the breakage"; the culprit is known "for sure"
    only for "edge targets that have no AFFECTED outcomes between PASSED and FAILED".
  - p. 7: Hypotheses 2 and 3. Breakages are predicted by properties of the **change**: frequently modified files and
    the file types modified.
- **Machalica et al. 2019, "Predictive test selection"** (arXiv:1810.05286v2). Held at
  `~/kg-archive/inbox/unmatched/arxiv_1810.05286_machalica_2019_predictive_test_selection.pdf`, read here.
  - p. 5: the model's inputs. **Change-level** features are "number of changes made to modified files in the last 3,
    14, and 56 days" and "a fixed-size bit vector to identify extensions of files modified in a change". The
    **target-level** feature is "failure rates in the last 7, 14, 28 and 56 days". The **cross** feature is distance.
  - p. 6: the selected set is the union of LikelyFailing (score over a cutoff) and HighlyRanked (top-N).
  - p. 3: batch testing has the disadvantage that "it is usually not immediately clear which of the diffs was a
    culprit".
  - **Correction to the task's prior-art line.** The held copy has no "must-run set beside the predicted share" in
    those words. What it has is selection conditioned on the change's kind and on a long failure history.
- **Ananthanarayanan et al. 2019.** Read through ADDENDUM 34 section 2.2. Post-submit testing must "quickly identify
  patches introducing regressions" and "roll back the faulty patch" (p. 2).

## 1. A selected test that checks a record the change must update always runs: changed

**Decision.** R56's always-run set gains `must_run`, an optional mapping in `dispatch.gate.budget`:
`{test file: {record, when_changed?}}`.
- A selected file in it is always run, whatever the budget, in either of two cases:
  - it has no `when_changed`;
  - a changed path matches one of its `when_changed` globs (the planner's own glob grammar).
- It never adds a file the selection did not hold. It is a priority among what the change reaches, not a slice.
- Its reason in the plan's `always` block is `must_run`.
- `record` (required) names the hand-kept record the test compares with, so the declaration says why the file is
  there.

seldon declares two entries:
- the transcript (`tests/fixtures/dispatch_serial_transcript.txt`), whenever selected. The reach table already
  selects it for exactly the changes to what the serial pass runs.
- the source-reader check (`coverage_map.source_readers`), when `tests/**/test_*.py` changed. Only a changed test file
  can be a new undeclared reader.

Together they cost 204.7 unit-seconds of the 1,000 when both are selected.

**Why not R57's windows.** `cause.md`: neither file had a failure within any Wf Elbaum studied at the moment it
mattered. Their failures follow a kind of change, not a history. Memon p. 2 is the field's own warning against leaning
on failed-recently: a longer Wf buys flakes. The task rules out raising `seconds`.

**Which prior art.** This implements Memon p. 7 and Machalica p. 5: a change's kind predicts which targets break. It
**departs** from them in one respect, for a stated reason:
- The sources learn the change-to-target relation from a large history: Machalica trains a classifier on its
  features.
- seldon's record holds 2 to 6 failures per file. A learned score has nothing to learn from.
- So the relation is **declared** by the project, for files whose stale-record failure is known by construction. The
  declaration names the record.

This is Elbaum's priority 1 widened by one declared condition, not replaced. It also does not set aside ADDENDUM 34's
"the record cannot feed Memon's distance".

**Measure (the filing's section 3).** `replay.py`, output `replay.txt`, rebuilds each gate's own tree from the
recorded branch, `commit` and `fork`. It runs `gate_plan.plan` with the event store as it stood and the gate's own
clock.
- **Without `must_run`** it reproduces both recorded plans exactly:
  - SEL-236: 28 of 264 files, 998.9 unit-s;
  - SEL-246: 22 of 177 files, 996.3 unit-s.
- **With `must_run`:**
  - change set `d4fd54dc97c92bc3` (SEL-236) plans `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`;
  - change set `9298f2d02d743685` (SEL-246) plans `tests/test_dispatch_serial_transcript.py`.
  - Both have reason `must_run`, and both change sets are recomputed identical. `MEASURE HOLDS`.

**The same escape, a day after the filing: main red on both files on 2026-12-15, found by this session.** This
session's own run of the neighbouring tests found main (`9ec6b72b`) red on both files. Its source is the event store
from line 25566 (the green scheduled run of 12-15T03:31Z) onward.

- **The transcript.**
  - SEL-255 (`fbc2afbf`) added "Write this task's RESULT at ..." to the launch prompt and did not re-record the
    fixture.
  - Its budgeted stop gate (line 25625, change set `86fc940f34a27e3a`) selected the transcript and left it out. So did
    the stop gates of SEL-256, SEL-257 and SEL-258.
  - SEL-259's full merge gate then met it at 13:03Z, `red_alone` classed it main's, and SEL-259 is blocked
    `regate_red`.
  - `replay.txt`'s third block: with `must_run`, SEL-255's change set plans the transcript.
- **The source-reader check.**
  - SEL-258's new test reads both passes with `inspect.getsource` and was not declared.
  - SEL-258's gate did **not** select the check at all, so `must_run` would not have kept it. A reader of test files
    selected when a test file changes is filing `7d2348b1` (SEL-259), not this one.

This session mends both on its branch, as the cause of its own gate's red:
- the fixture is re-recorded; the only difference is SEL-255's sentence, in six lines;
- the SEL-258 test is declared in `coverage_map.source_readers`.

## 2. What R58 charges, and what R59's escape series counts: changed in part

**Decision.** R58 still writes one record per (failed file, change whose landed budgeted gate left it out) since the
last green run. Each record now carries two fields:
- `candidates`: how many changes this red run charged for the same file;
- `attributed`: true exactly when `candidates` is 1.

R59's reading gains `escapes`: `{red_runs, files, records, attributed}`. The escape series is **one per red run and
failed file** (12-14: 2 escapes from 14 records), not one per record.

**Why not charge only the change at the pass-to-fail transition.** The record does not hold the transition. A
left-out file was by definition not run at the change's tree, and R38 runs main once a day over a batch of merges.
Memon p. 6 is explicit:
- with N changes between the pass and the fail, "any of these N" may be responsible;
- the culprit is known "for sure" only when none lies between.

So seldon implements Memon's rule as far as its record reaches:
- the candidate set is kept, and its size is stated on each record;
- a record is attributed only in Memon's certain case, N = 1.

Finding the transition among N > 1 needs runs the record does not have: culprit-finding by running the file at each
candidate's tree (Ananthanarayanan p. 2's step 2). That is **not built here**. It is a scheduled-run cost decision
beyond this filing. The `candidates` count is the input a later decision would read: how often N > 1, and how large.
ADDENDUM 34's own wording for R58 stands: "a candidate, not a verdict".

On 12-14 the transcript's 11 records would each have read `candidates: 11, attributed: false`. The source-reader
check's 3 would each have read `candidates: 3`. Under item 1 neither file would have escaped.

## 3. Who makes main green after R39's Issue: held as designed in who; changed in what seldon names

**Decision.** The red run's `main_red` notification and its Issue description now end with R58's candidates for each
failed file: `<file>: attributed to <task>` or `<file>: N candidates (<tasks>)`. Whoever files the repair can then
name the change it repairs.

Seldon does not itself launch or file a repair session, for three reasons:
- **The field.** It notifies the change's developer (Memon p. 1) and identifies the patch (Ananthanarayanan p. 2).
  In seldon the developer is a session that has ended. The actor that files tasks into seldon from what happens on
  its record is factory's tick and check-in. Factory has filed its own change for this: "the tick offers a red main
  with no fix filed to the check-in" (the filing, section 1, last item).
- **ADDENDUM 34 section 6.** It reserves to the operator whether R39's closure "stays, or gives way to a rollback of
  the change R58 names". A seldon-side automatic rollback or repair launch would decide that reservation by code.
- **The backstop is unchanged.** R57 keeps the red files in every plan that selects them for 12 h after the red run,
  and R39 adds them to every merge-round plan. A session whose plan holds them still cannot pass with main red. That
  is how SEL-252 found and fixed them.

The gap the filing names remains a gap in who acts, not in what seldon says. A next session whose change selects
neither file does not meet the red. The owner of that gap is the check-in that factory's tick now offers the red main
to. Seldon's part is that the Issue now names which change to repair.

## 4. What this does not do

- The budget's `seconds`, Wf and We are unchanged. Factory and every other project's `seldon.yaml` are untouched.
- No culprit-finding runs (item 2), and no automatic repair or rollback (item 3).
- A project that sets no `must_run` plans exactly as before (`test_without_must_run_the_same_file_is_left_to_the_shuffle`,
  and `replay.txt`'s "without" lines).

## 5. Amendments recorded

Through `seldon decision amend --decided-by cc:c9e2d511`, each with this file and the task as receipts:
- **AD-034-R56:** the always-run set includes `must_run`.
- **AD-034-R58:** `candidates` and `attributed`.
- **AD-034-R59:** the reading's `escapes` counts.
- **AD-034-R39:** the red notification and Issue name R58's candidates.

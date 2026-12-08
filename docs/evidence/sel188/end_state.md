# The end state of AD-041's migration, predicted, and what would make it worse (SEL-188R Part B step 3)

**Date:** 2026-12-08. **From:** `data/size.json` (`tools/size.py`), over `classification_all.md` and SEL-186's
whole-suite gate JUnit. That run came after seam 1: 10,194 test-seconds, 1,773 s wall, 5.75 effective workers. Every
figure is marked **computed** (from a record) or **assumed** (a prediction, or a constant carried from elsewhere).

## The corrected figures first

The coordinator told the operator two things: that about 72 % of scaffold tests can move, and that the whole suite ends
near 12 to 15 minutes. Both need correcting.

- **Tests that move: 69 %, but 18 % of the seconds.** 1,084 of 1,579 scaffold tests can leave the scaffold
  (computed). They hold 1,286 of the scaffold's 7,181 test-seconds (computed). 800 of them already run in under 0.5 s,
  26 s between them: they are rule tests already, sitting in files that import the scaffold. The other 495 tests stay,
  holding 5,894 s.
- **The whole suite ends near 24.5 minutes, not 12 to 15, unless two-claim tests give up their pass.** 340 of the
  staying tests are two-claim: a rule claim plus a wiring claim. They hold 3,669 s. The end state depends on them:

| state | test-seconds | wall, min | label |
|---|---:|---:|---|
| today (SEL-186's gate, seam 1 landed) | 10,194 | 29.5 | computed |
| after seam 2 (SEL-187) alone | 9,349–9,429 | 27.1–27.3 | assumed: seam 2's prediction |
| after every rule seam, every two-claim test keeping its pass | 8,448–8,497 | 24.5–24.6 | assumed |
| after every rule seam, every two-claim test giving up its pass (AD-041-R5 consolidation) | 5,127–5,142 | 14.9 | assumed |

The coordinator's 12 to 15 minutes is the last row, at its upper end. It holds only if the wiring claim of every one of
the 340 two-claim tests is already made by a test that stays (a wiring test, or one kept two-claim test per stage).
Nobody has checked that, and `plan_extension.md` makes each seam check it. The honest prediction is a range of **15 to
25 minutes**, from 29.5 today. Where in that range it lands is set test by test, as each seam retires or keeps its
two-claim tests.

**How the rows are computed.** A test that moves costs `min(now, 0.05 s)`. The 0.05 s is SEL-183's trial: three rule
tests in 0.11 s, rounded to `MOVED_S` in `sel183/tools/reach_share.py` (computed). A test that stays costs
`max(now − seam-2 saving, 0.05 s)`. Seam 2's saving is 1.09 to 1.22 s a test, from plan item 2's 1,700 to 1,900 over
about 1,560 tests (assumed, because SEL-187 has not landed). A staying two-claim test also adds one 0.05 s rule test for
its rule half. Non-scaffold tests (3,013 s) are unchanged. Wall time is test-seconds ÷ 5.75, SEL-186's ratio (assumed
to hold).

## The gate for a rule change

The merge gate selects by reach, at the level of test files (`state/reach_table.json.gz`). In the end state, a change
to a rule function selects four things:
- its rule tests;
- every staying whole-pass test in a file that reaches it;
- every non-scaffold test that reaches it;
- nothing else.

| change | today | end, two-claim tests kept | end, two-claim tests retired |
|---|---:|---:|---:|
| **one rule function, median** of the 438 functions the rows cite | 976 s (2.8 min) | 734 s (2.1 min) | 367 s (1.1 min) |
| one rule function, lower quartile | 97 s | 71 s | 23 s |
| one rule function, upper quartile | 5,529 s | 4,485 s | 1,915 s |
| a stage's whole rule module, median stage | 8,247 s (81 %) | 6,560 s (77 %) | 3,338 s (65 %) |

(Computed today; assumed at the end. Wall at 5.75 workers is a floor: a small selection does not fill six workers, and
each worker pays its start-up.)

**What this means for the gate the operator wants**, one that runs what a change touches:
1. **A typical change to one rule function will select about 6 minutes of test-seconds, about 1 minute of wall.**
   That is the median, if the two-claim tests are retired. With the SEL-186 budget of 1,000 unit-seconds, all of it
   runs at merge and none is deferred to the nightly run. Today the median selection is 976 s, so it is just under the
   budget already. The migration's gain at the median is real (976 to 367 s) but small in minutes.
2. **The upper quartile stays large: 1,915 s even at the best end.** These are the functions every pass runs:
   `evaluate`, `load_dispatch_config`, `static_checks`, `plan_launches`, `try_limits`, `_session_settings`. Every
   whole-pass test reaches them, so a reach-based gate selects every whole-pass test whenever one of them changes.
   That is structural: no rule seam removes it. Only fewer, cheaper whole-pass tests lower it, through the R5
   retirements and the port seams (3, 8).
3. **A change to a stage's whole rule module selects 41 % to 81 % of the suite** at the best end (per stage, in the
   table below). A seam that rewrites a whole stage will get a large gate, and should expect one.

| stage | module share today | end, kept | end, retired | one function, median s: today / kept / retired |
|---|---:|---:|---:|---|
| controls and limits | 83 % | 80 % | 68 % | 5,425 / 4,368 / 1,870 |
| eligibility | 83 % | 80 % | 67 % | 4,463 / 3,684 / 1,594 |
| sweep and reconcile | 74 % | 72 % | 64 % | 2,760 / 2,206 / 961 |
| finish classification | 65 % | 61 % | 41 % | 1,270 / 926 / 500 |
| merge decision | 87 % | 84 % | 74 % | 967 / 790 / 226 |
| launch planning | 77 % | 73 % | 56 % | 5,153 / 4,239 / 1,806 |
| gate plan and record | 80 % | 76 % | 61 % | 371 / 252 / 114 |
| standing conditions and streaks | 82 % | 79 % | 66 % | 1,069 / 791 / 496 |
| registration and filing | 87 % | 84 % | 74 % | 426 / 370 / 179 |
| launch | 85 % | 83 % | 72 % | 5,311 / 4,362 / 1,884 |
| check-in (stations) | 67 % | 64 % | 46 % | 448 / 304 / 140 |
| completion and returns | 78 % | 76 % | 62 % | 435 / 314 / 128 |
| the residue (`other`) | 88 % | 85 % | 76 % | 4,436 / 3,657 / 1,468 |
| desktop commit | 71 % | 70 % | 64 % | 575 / 439 / 312 |
| event store | 90 % | 88 % | 81 % | 181 / 163 / 101 |
| hooks | 77 % | 75 % | 62 % | 1,215 / 964 / 841 |
| release and promotion | 89 % | 86 % | 77 % | 73 / 45 / 32 |

The rule functions of a stage are the ones its R1 and R2 rows cite, after the citation check. A seam that extracts a
new function changes the set. The shares are measured against today's functions as a stand-in for the rule module
(assumed).

## What would make it worse

1. **Two-claim tests whose wiring claim is unique.** Each one kept costs its own seconds, and the 340 hold 3,669 s.
   This is the widest uncertainty: it alone spans the 15-to-25-minute range.
2. **Seam 2 delivering less than predicted.** Its 1,700 to 1,900 s is the gap between rows 1 and 2 of the first
   table. It is a prediction, and SEL-187's merge-gate JUnit is the measurement.
3. **New tests entering through the scaffold.** The share of new test files importing the scaffold rose to 49 % in
   December (SEL-183 `data/growth_and_modules.txt`: 0 % before September, 9 %, 31 %, 45 %, 49 %). Every month at that
   rate adds whole-pass seconds faster than a seam removes them. AD-041-R6's first sensor, built with seam 4, reports
   these by name. It reports only; it does not stop anything.
4. **Machine load.** The same suite measured 12,095 test-seconds in SEL-175's gate and 18,734 in SEL-172's. That is a
   factor of 1.55 from load alone. Every wall time here is at SEL-186's load.
5. **The non-scaffold tests become the floor.** At 3,013 s they are 36 % of the suite if two-claim tests are kept, and
   59 % if they are retired. Nothing in the plan touches them. In the best case the suite floor is 3,013 s ÷ 5.75 ≈
   8.7 minutes before any scaffold test runs.
6. **The longest test.** `test_sel054_identity_and_controls.py::test_a_failed_control_refuses_every_launch_and_is_recorded_once`
   takes 151 s and `test_the_controls_command_prints_each_limit_and_exits_nonzero_on_a_failure` 118 s. Both run the
   real controls. As the suite shrinks, wall time cannot fall below the longest worker's share, and these two set it.
   Item R1 (controls) should decide them first.
7. **Classification error.** Each class rests on two independent readings that agreed, or on an adjudication between
   them (`first_pass_check.md`). One boundary was drawn unevenly by the adjudicators: whether "nothing was written"
   after a refusal is a wiring claim. A stricter reading moves tests from stays to moves, which improves these figures.
   The opposite error is bounded by the two-claim column above.
8. **The reach table's age.** It was recorded at `38a53fb0` and predates `test_sel176_*` and `test_sel184_*` (143 s).
   Those are new files to the gate (always run), so they are left out of the selection shares here.

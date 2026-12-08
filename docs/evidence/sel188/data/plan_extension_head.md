# Plan extension: the rule seams for every stage, in order of measured seconds (SEL-188R Part B step 2)

**For:** `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`. This task does not edit
that file; the coordinator appends this text. **Date:** 2026-12-08. **By:** SEL-188R (task `76140824`).
**From:** `classification_all.md` (1,579 scaffold tests, each classed), `by_stage.md`, `data/size.json`
(`tools/size.py`) and a copy of the reach table (`data/reach_table_copy_38a53fb0.json.gz`, recorded at `38a53fb0`).
**Seconds:** from SEL-186's merge-gate JUnit. That was a whole-suite run, after seam 1 landed: 5,592 tests,
10,194 test-seconds, 1,773 s wall, an effective parallelism of 5.75. "In SEL-186's terms" means test-seconds in that
JUnit. Wall time is about test-seconds ÷ 5.75.

## What this changes in the plan

1. **The rule seams cover 17 stage groups, not 8.** Items 4 to 7 and 9 to 12 are re-measured below as R4, R5, R7, R6
   (finish classification and launch planning swap places), R2, R3, R8 and R10. Nine are new: controls and limits,
   registration and filing, check-in (stations), completion and returns, desktop commit, event store, hooks, release
   and promotion, and a residue (`other`, 67 tests in ~30 small concerns).
2. **The rule seams save little unless the two-claim tests give up their pass.** Of the 1,579 scaffold tests, 1,084
   move. Only 1,286 s of 7,181 s move with them, and 800 of those tests already run in under 0.5 s (26 s between them).
   The other 495 tests stay, holding 5,894 s. 340 of the staying tests are *two-claim* tests: a rule claim plus a
   wiring claim. They hold 3,669 s.
   AD-041-R5 keeps wiring in "one or two whole-pass tests per stage". So each two-claim test's wiring half is either
   the stage's one wiring test or a repeat of one. The seconds are in those repeats. Every item below therefore gives
   its saving as a range:
   - the low end: only the tests that move;
   - the high end: every two-claim test of the stage gives up its pass.
   Where a seam lands in that range depends on a per-test reading no one has made yet. The seam makes it (step 3
   below).
3. **Item 4's prediction does not hold as written.** Item 4 predicted 99 to 180 test-seconds for launch planning
   (SEL-183 `prediction.md`). The four tests it moves are all two-claim: each asserts the planner's decision *and* the
   ordering of a real run. So moving their rule claims saves about 4 s. The 99 to 180 s comes only if three of the
   four are retired as whole-pass tests, which item 4 allows ("the stage keeps one or two of them whole-pass").
   Its hypothesis should be re-read on that basis before it is filed.
4. **Every seam task adds one step** to the plan's list "Every seam task does the following":
   - **Decide each two-claim test.** For each two-claim test of the stage, read whether its wiring claim is made by
     another whole-pass test of the stage.
   - **If it is,** the test becomes a rule test (its rule half) and the wiring half is retired. Name the test that
     carries the claim in the retired test's place.
   - **If it is not,** the test stays whole-pass, and its docstring names the wiring claim (AD-041-R5's docstring
     rule).
   - **Record** the count retired and kept in the RESULT.
   This is a reading of tests, not a change of behaviour: AD-041-R8 is untouched.

## The order, with the port seams

Seam 1 landed (SEL-184). Seam 2 (SEL-187) is filed and not landed. Its prediction is used here: 1,700 to 1,900
test-seconds, or 1.09 to 1.22 s a scaffold test. Ports 3 and 8 come before the rule seams they make cheaper, as the plan
already orders. The rule seams follow, ordered by the high end of their range: the measured seconds of the stage's
tests whose rule claims move, after seam 2.

| order | seam | tests rewritten | functions to extract | saving, test-seconds (low–high) | size |
|---|---|---:|---:|---:|---|
| 2 | one scaffold project per test (port; SEL-187, in flight) | – | – | 1,700–1,900 (its prediction) | S |
| 3 | the tree read once per pass state (port; measure first) | – | – | ≥ 7 % of the five files, if step 1 finds repeats | M |
| 8 | seldon's register read through the workspace port (port) | – | – | 2 s a read; count first | S |
| R1 | controls and limits | 267 | 10 | 212–786 | L |
| R2 | eligibility (plan item 9) | 71 | 6 | 86–462 | M |
| R3 | sweep and reconcile (plan item 10) | 106 | 24 | 112–461 | L |
| R4 | finish classification (plan item 7) | 54 | 12 | 16–415 | M |
| R5 | merge decision (plan item 5) | 185 | 16 | 64–356 | L |
| R6 | launch planning (plan item 4) | 55 | 5 | 4–350 | M |
| R7 | gate plan and record (plan item 6) | 178 | 10 | 48–273 | L |
| R8 | standing conditions and streaks (plan item 11) | 46 | 16 | 78–248 | L |
| R9 | registration and filing | 98 | 19 | 21–164 | L |
| R10 | launch (plan item 12) | 23 | 1 | 22–161 | S |
| R11 | check-in (stations) | 38 | 11 | 61–132 | M |
| R12 | completion and returns | 108 | 10 | 52–124 | M |
| R13 | the residue (`other`) | 49 | 18 | 21–118 | L |
| R14 | desktop commit | 34 | 5 | 60–98 | S |
| R15 | event store | 35 | 8 | 18–57 | M |
| R16 | hooks | 39 | 6 | 29–44 | M |
| R17 | release and promotion | 37 | 13 | 16–40 | M |
| | **the 17 rule seams together** | | | **919–4,288** | |

"Tests rewritten" counts the tests that move plus the two-claim tests the seam must decide. "Functions to extract"
counts the distinct functions cited by R2 rows, where the decision sits inline with an effect.

**Size** (`tools/gen_plan.py`): S extracts at most 5 functions and rewrites at most 40 tests; M at most 15 and 120;
L above that. An L seam is a candidate for two tasks: its part a, then its part b.

**R1 only.** No stage is R1 only: every stage has some R2 tests. Each item's **part a** is R1 only. Its tests move to
rule tests that call an existing pure function, and no production code changes, so part a can be filed and merged on
its own. **Part b** extracts the R2 decisions and moves their tests.

**Seeds.** Five SEL-169 seeds fail files in every stage: S04 (`read_stuck_state`), S13 to S15 (the three commit hooks;
run each alone, since they mask each other) and S21 (`install_commit_gate`). Every seam re-runs them. Each item lists
its other seeds: those whose failing files, in `docs/evidence/sel163/data/seeds_judged.json`, include a file the seam
changes.

**Refuted if** (every item). The low end is the bar. It is refuted if the stage's files fall by less than the low end
between two gate JUnits of the same kind, one before and one after. It is also refuted if any hand-made break of a
moved claim is caught only by a whole-pass test. The second condition is not hypothetical: the SEL-183 trial found
one (`test_status_renders_a_non_candidate_without_a_criteria_vector` passed with `evaluate` broken;
`side_findings.md` F-03).

## The items


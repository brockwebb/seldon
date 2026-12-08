# RESULT: SEL-193, seam 4: launch planning's rule claims move to in-process tests

**Tests moved and kept:** all four tests' rule claims are now checked in process. Four in-process tests were added
(two cases of one parametrized test, and two other tests) that compose the existing pure functions with each
scaffold test's own inputs, over its sequence of passes. Of the four two-claim tests, **1 was retired and 3 kept**,
each decided by a hand-made break of its wiring:
- `[two_neo4j_tasks]` was retired. Its wiring is `[overlapping_paths]`', word for word.
- The overlap test (WB1), the exclusive test (WB4) and the redrive test (WB3) each stay. Each is the only whole-pass
  test that catches the break of its wiring.

**Seconds before and after:** saved **about 25.4 test-s in SEL-186's terms**. That is the retired test's 26.45 s less
1.0 s of new in-process tests, about 4.4 s of a six-worker gate's wall. The plain file A/B cannot resolve it: two runs
of the same base differ by 199 test-s.

**Predicted against actual:**
- The decisions and the seconds hold. The saving is inside the predicted 24 to 119 s.
- Two parts are refuted:
  - The 0.5 s bound per new test is refuted for the redrive composition test (0.81 to 1.01 s on real git).
  - My stated reason for keeping the exclusive test was wrong: WB2 is also caught by a sel097 whole-pass test. WB4
    keeps it instead.
- The file-total refutation clause could not be tested. The instrument swings more than the band.
- The plan's original 99 to 180 s is refuted, as SEL-188R point 3 predicted.

**Gate minutes a launch-planning change now costs:**
- A change to `plan_launches` selects **1,731 test-s (17.0 %)**, down from 1,757. At SEL-186's parallelism of 5.75,
  that is **about 5.0 minutes**.
- The 1 to 2 minutes (367 to 734 test-s) is SEL-188R's end-state forecast for a typical rule change. This seam does
  not reach it and was not predicted to: the 21 files that reach `plan_launches` keep whole-pass tests.
- The merge gate's own run is capped by SEL-186's budget of 1,000 unit-s, not by this seam.

**Date:** 2026-12-08. **Task:** `cc_tasks/2026-12-08_SEL-193_seam_4_launch_plannings_rule_claims_move_to_in_process_tests.md`
(no addenda). **Governing:** AD-041-R1, R5, R7, R8; plan item 4; SEL-188R `plan_extension.md`.
**Evidence:** `docs/evidence/sel193/`:
- `prediction.md`, committed before the first change;
- `before_after.md`;
- `hand_made_breaks.txt`;
- `data/`: JUnit for every run, the selection share, the retired list;
- `tools/`.

Recall used: seldon:2026-12-08_SEL-192_seam_3_the_tree_is_read_once_per_pass_state_measured_first_RESULT, seldon:2026-12-08_SEL-188R_every_scaffold_test_is_classed_as_rule_or_wiring_and_the_whole_migration_is_sized_writing_only_its_own_evidence_RESULT, seldon:2026-12-07_SEL-187_seam_2_a_whole_pass_tests_scaffold_project_is_copied_from_a_template_built_once_and_not_built_per_test_RESULT

- **SEL-188R:** I decided each two-claim test by its rule: retire a test only if another whole-pass test carries its
  wiring. I turned "carries" into a hand-made break of the wiring, run over every file that reaches the wired
  function, so each decision rests on a run rather than on reading.
- **SEL-187 and SEL-192:**
  - I counted the tests first.
  - I ran A/B runs one at a time.
  - When the file walls swung, I read the saving from the unit (the retired test's own seconds), not from the
    file totals.

## What was done

1. **Prediction** (`5c49b614`, the first commit on the branch). Written before any change. It holds:
   - the four tests' seconds in three gates and in this session's base run;
   - each test's rule and wiring claim;
   - H1 to H4 with their refutation clauses.
2. **In-process tests added** (rule claims, AD-041-R1; `3b7a0928`, docstrings `7ac8a647`):
   - `tests/test_dispatch_concurrency.py::test_the_later_of_two_overlapping_tasks_waits_while_the_first_runs_and_launches_after_it`
     `[overlapping_paths, two_neo4j_tasks]`. It uses the scaffold's declarations and resources over three plans:
     first pass, while `a` runs, and after it.
   - `tests/test_dispatch_concurrency.py::test_an_exclusive_task_runs_between_the_running_task_and_a_later_disjoint_one`.
     It covers the scaffold test's five plans.
   - `tests/test_sel098_kept_hold.py::test_a_kept_redrive_goes_ahead_of_older_work_into_the_plan_under_both_modes`.
     It runs from `redrive_first` and `finished_first` on a real kept branch, through `fifo`, to `plan_launches`,
     under `optimistic` and `declared`. These two readers had been tested only one at a time.
3. **Whole-pass tests decided** (AD-041-R5, SEL-188R step "Decide each two-claim test"):
   - `[two_neo4j_tasks]` was removed. The parametrize is gone, and the overlap test keeps the `out/**` / `out/b.txt`
     case.
   - The three kept tests' docstrings each name the wiring claim, the break that showed no other test carries it,
     and the rule test that holds the rule claim.
4. **Wiring breaks**, all on `git archive` copies of the base:
   - WB1 was decided by grep.
   - WB2 and WB4 ran over the 18 files that reach `pass_parallel`, using the reach table.
   - WB3 ran over the 11 files that reach `_redrive_first` and name a redrive, a `Lands` edge or `finished_first`.
5. **Rule breaks RB1 to RB5** ran on the base and on the branch. **Seeds** S04, S13, S14, S15 and S21 each ran alone
   on the branch. See `before_after.md` sections 2 and 3.

**No production code changed.** No event, criterion, refusal, exit code or merge outcome changed (R8). Only tests and
evidence changed.
**Test outcomes:**
- Base: 78 of 78 passed.
- Branch: 81 of 81 passed (the three files, `-n 4`).
- The in-process files passed 54 of 54 alone.

## What was not done, and why

- **The plan's item 4 also says "builds the first sensor (AD-041-R6 (a))": per merge, the new tests that enter
  through the scaffold. I did not build it.**
  - This task's Part A names only the test moves.
  - Its `Touches` (`seldon/core/dispatch.py`, `seldon/core/optimistic.py`, `tests/`, `docs/evidence/sel193/`) does
    not cover the gate record or `seldon go`, where R6 says the sensor is shown.
  - Writing there would break the exclusion this task declared.
  - For the coordinator: the sensor needs its own filing. `docs/evidence/sel188/end_state.md` line 103 still assumes
    it lands with seam 4.
- **SEL-188R's re-measured R6 (launch planning: 56 tests, 13 two-claim)** is wider than plan item 4's four tests. This
  task did item 4 as written. The other two-claim tests of the stage are still to be decided, under R6 of the plan
  extension.
- **The reach table was not re-recorded.** That needs a whole-suite run, which this session must not run. The
  after-share is computed by `reach_share.py` with the retired test taken out.

## For the next seam

- **A rule seam saves only the passes it retires.** The rule claims cost almost nothing to move: 0.006 s for three of
  the four new tests. The seconds are in the whole-pass tests that stay because each is the sole carrier of a wiring
  claim.
- **Expect most two-claim tests to stay** unless a port seam makes their pass cheap. Here, 3 of 4 were sole carriers.
- **Decide sole-carrier status by a hand-made wiring break over the reach-table files.** Here it took one break per
  test and about 8 to 10 minutes at `-n 4`. It overturned one of my reasons (WB2).

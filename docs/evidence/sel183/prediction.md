# SEL-183 Part B step 3: the hypothesis for the first seam, written before that seam is built

**Date:** 2026-12-07. **By:** the SEL-183 session.

**Protocol departure, stated first.** The task asks for this file before any trial. It was written after the trial of
step 4 had run (`trial/runs.txt`): the three rewritten tests' time (0.11 s together) and their break results were seen
before this was written. So H1's time bound for a moved test is informed by the trial and is not a blind prediction of
it. What the hypotheses below predict is the first seam's own build, which has not happened: its tests, its saving and
its effect on selection. Those are still untested and are refutable as written.

## 1. Which seam is first, and why

The task defines the first seam as the stage with the most seconds in tests of the first class (R1: the rule already
lives in a function free of effects). From `classification_launch.md` and `classification_next4.md`, gate seconds
from SEL-172's whole-suite JUnit:

| stage | R1 tests | R1 gate s | where the rule lives |
|---|---:|---:|---|
| **launch planning** | 4 | **340.2** | `core/dispatch.py:694 plan_launches`, `touches_overlap` :678, `fifo` :3549, `finished_first` :3568, `core/optimistic.redrive_first` |
| eligibility | 5 | 97 (78 + 19.4) | `static_checks`, `parse_network`, `parse_concurrency`, `evaluate` |
| merge decision | 1 | 74.6 | `core/worktree.py:381 check_union_text` |
| streaks | 1 | 32.0 | `advance_stuck`, `stuck_threshold` |
| controls / identity | 15 | 30.1 | `controls.refusal`, `hive.load_hive`, `_session_settings` |
| gate record | 10 | 25.6 | `gate_record.parse` |

**The first seam is launch planning.** Its four R1 tests are
`test_dispatch_parallel.py::test_overlapping_tasks_serialize[two_neo4j_tasks]` (114.6 s),
`[overlapping_paths]` (54.0 s), `::test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones` (91.4 s) and
`test_sel098_kept_hold.py::test_the_holders_redrive_goes_first_among_launches` (80.2 s); 228 s of SEL-175's gate and
340 s of SEL-172's.

**What reading found:** this stage already has its rule layer. `tests/test_dispatch_concurrency.py` holds 50
in-process tests of `plan_launches`, `parse_concurrency`, `globs_may_overlap` and the parallel config, which take
0.0 s in the gate JUnit, and three of them carry the same names as the scaffold tests above
(`test_two_neo4j_tasks_serialize`, `test_overlapping_tasks_serialize_and_the_later_one_says_why`,
`test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones`). So the first seam extracts nothing. Its work is
to show, assertion by assertion, that each scaffold test's rule claim is held by an in-process test (adding the ones
that are missing, `redrive_first`'s order first), and to keep one whole-pass test for the stage's wiring.

## 2. Hypotheses

**H1 (time).** After the seam, each of the four tests' rule claims is checked in process in **0.02 to 0.5 s** a test
(trial: 0.04 s a test; the upper bound allows a task file on `tmp_path` and a config load). The stage keeps **one or
two** whole-pass tests: one for the overlap path, and the kept-hold redrive test too if its wiring (the holder's own
redrive launched first, across processes) is not shown by the first. Per-test seconds, SEL-175 / SEL-172:
`[two_neo4j_tasks]` 51.4 / 114.6, `[overlapping_paths]` 47.8 / 54.0, the exclusive test 58.6 / 91.4, the redrive test
69.9 / 80.2. Predicted saving: **99 to 180 test-seconds in SEL-175's gate** (227.7 minus the two costliest kept, or
minus the cheapest one kept) and **134 to 286 in SEL-172's** (340.2 minus the same), less up to 2 s for the new
in-process tests. That is **0.7 to 1.5 % of the suite's test-seconds** in either gate.
- *Refuted if* a moved claim's in-process test takes more than 0.5 s, or if the saving measured on the seam's gate
  JUnit falls outside 50 to 300 s (both gates' terms).

**H2 (selection share).** A change to `plan_launches` selects **22.5 %** of the suite's test-seconds today
(21 files, SEL-175's JUnit; 21.2 % in SEL-172's). After the seam it is predicted at **21.0 %** (19.7 %): the share
barely moves, because each of the 21 files that reach `plan_launches` keeps at least one test that runs a whole pass,
and a whole pass reaches every rule. `tools/reach_share.py` with `data/moved_plan_launches.txt`.
- *Refuted if* the re-recorded reach table puts the share below 17 % or above 23 %.

**H3 (safety).** Each claim moved still fails when its rule is broken by hand, and the kept whole-pass test still fails
on a break of the stage's wiring. Trial evidence: the three rewritten tests failed on all three hand-made breaks; the
scaffold tests they stand for failed on two of three (`trial/runs.txt`: the scaffold `status` test passed with
`evaluate` giving a non-candidate a criteria vector, which the rule test caught).
- *Refuted if* any hand-made break of `plan_launches`, `fifo`, `finished_first` or `redrive_first` that one of the four
  scaffold tests catches today is not caught after the seam, or if a SEL-169 seed that failed `test_dispatch_parallel.py`
  or `test_sel098_kept_hold.py` (look up in `docs/evidence/sel163/`) fails no test after it.

**The coordinator's prior**, "tests of the first class fall from about 6 s to under 0.5 s each; refuted if the profile
shows most of a test's time is the rule itself": the profile (`profile.md` section 3) puts the rule under test below 1 %
of a test's time, so the prior is not refuted. It is replaced by H1, which is a statement about the seam's own tests.

## 3. What these predictions say about the gate, plainly

The first seam is small: about 1 % of the suite. Moving rule tests down does not shrink what a change selects (H2),
because selection is driven by the whole-pass tests every file keeps. The gate gets shorter only as the **cost** of the
tests that stay comes down, and the profile says where that cost is: the controls' planted probe (about half of every
launching test), seldon's own register read on every status or parallel check, and git asked one process per question.
Those are port seams, not rule seams; they are ordered by measured seconds in the plan
(`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`), and their own hypotheses are
written there from `data/instrumented_next4.md`.

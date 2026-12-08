# SEL-187: prediction, written before any code (AD-041-R7)

**Task:** `cc_tasks/2026-12-07_SEL-187_seam_2_a_whole_pass_tests_scaffold_project_is_copied_from_a_template_built_once_and_not_built_per_test.md`
and its ADDENDUM 01.
**Source of the hypothesis:** the plan's item 2
(`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`), copied unchanged.

## Hypothesis (the plan's, unchanged)

A project costs **0.1 to 0.4 s** instead of 1.64 s. Over about 1,560 scaffold tests at 0.87 projects a test, that saves
**1,700 to 1,900 test-seconds** (14 % to 16 % of SEL-175's suite of 12,095 test-seconds), assuming the gate's load
scales the fixture like the rest.

## Refuted if

- a copied project costs more than **0.5 s**; or
- any test's outcome differs between a copied project and a built one.

If refuted: stop after measuring, commit the evidence, revert the code change on the branch, and say what the timing
shows (the task's stop condition 1).

## The moved base (ADDENDUM 01 section 2)

SEL-184 landed first. `tests/test_dispatch_launch.py` went from 385.9 s to 335.4 s, and the probe is 0 s in it. The
fixture's 1.74 s a test is therefore about 18 % of that file, not 16 %. "Before" is measured on this branch's base
(SEL-184 merged), not taken from SEL-183's numbers. The hypothesis above does not change.

## How it will be measured

- `make_project` timed alone, built and copied, five runs each (`tools/time_copy.py`).
- SEL-183's five files and SEL-184's contract test file, each run alone and serially, once on the base commit and once
  on this branch, with `--durations=0` and JUnit (`tools/before_after.py`).
- The whole-suite saving is not measured here, because the task forbids running the whole suite. The merge gate's JUnit
  is the measurement. The estimate is the per-project saving times the projects the scaffold builds.

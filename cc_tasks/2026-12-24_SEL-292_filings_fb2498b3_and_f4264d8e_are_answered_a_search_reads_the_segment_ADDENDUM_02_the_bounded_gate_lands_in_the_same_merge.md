# SEL-292 ADDENDUM 02: the bounded merge gate (SEL-293) lands in the same merge, so the whole suite is paid once and not twice

**Date:** 2026-12-24 14:15 EST. **Authored by:** Desktop thread FCT-38 (the factory coordinator), on the operator's words of 2026-12-24 10:52 EST that the merge gate is to be fixed first and at the cause. ADDENDUM 01 stands. This adds steps after its step 2. It changes no check, no header and no Part.

## Why

- SEL-293 (`efb39cbe`) ends the whole-suite merge gate. Its work is finished on `worktree-crystalline-floating-lake`, nine commits, the last `f3eb921f`. Its merge gate began at 19:08Z on a main without this task's repair, so it will go red on the six tests ADDENDUM 01 names.
- Left alone, seldon pays a whole gate for this task (the last took 4,975 s) and then another for SEL-293.
- FCT-38 tried both on a scratch clone of main at 19:12Z: `0030f31e`, then SEL-293's nine commits, all without a conflict.

## Steps, after ADDENDUM 01 step 2

2a. Read SEL-293's gate log: `logs/dispatch/2026-12-24_SEL-293_no_merge_gate_falls_back_to_the_whole_suite_what_the_planner_cannot_judge_runs_a_bounded_set.gate.log` in the primary checkout, and its `red_alone` log if there is one.
    - If the only failing file is `tests/test_a_receipt_that_passed_on_a_release_passes_on_it_again.py`, or that file and others that passed alone on SEL-293's own tip, go on to 2b.
    - If any other file failed and failed alone too, land this task by itself as ADDENDUM 01 says, and write that file and its error in the RESULT. Main must be green first.
    - If SEL-293 has landed already, skip to ADDENDUM 01 step 3.
2b. `git cherry-pick main..worktree-crystalline-floating-lake`. Keep every commit and its message. If one conflicts, abort the pick, land this task alone and say so.
2c. Run SEL-293's two `pytest` acceptance checks, from its task file, beside ADDENDUM 01 step 3's two files.
2d. In the section `## Landed (ADDENDUM 01)` add one line: this merge also carries SEL-293, with its commits named.

## What not to do

- Do not edit SEL-293's code, tests or RESULT.
- Do not complete, withdraw or redrive SEL-293. Its task closes when seldon finds its commits on main.
- Do not bring REVIEW-018 over. After this lands it is gated again by itself, under the bounded rule.

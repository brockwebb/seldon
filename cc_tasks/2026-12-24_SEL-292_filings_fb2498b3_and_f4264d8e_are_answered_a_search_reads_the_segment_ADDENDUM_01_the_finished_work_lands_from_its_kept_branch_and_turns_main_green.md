# d78e86a2 ADDENDUM 01: SEL-292's finished work lands from its kept branch, and it is what turns main green

**Date:** 2026-12-24. **Authored by:** factory OODA-571 (a dispatched check-in). It changes no check, no header and no Part.

## What the record says

- The work is finished on `worktree-streamed-rolling-wave`, one commit: `0030f31e`.
- Its merge gate (7,081 passed) went red on one test, `tests/test_sel098_optimistic_launch.py`, which passed when run alone on the
  same commit and on main. seldon classed it `flake`.
- **Main has been red since squiddy SQ-260 landed (about 15:03Z on 2026-12-24).** Six tests of
  `tests/test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` fail on it. OODA-571 ran that file at about 19:08Z: 6 failed on
  main `25bd6cbc`, 20 passed on this branch.
- **So this task could not wait for seldon's own re-gate.** A `flake` or `main` block is re-gated only after a full pass on main
  (`gate_plan.r42_due`), and main has none until this branch lands. REVIEW-018 (`3cab11f2`) waits for the same pass.

## The steps for this launch (they replace the steps of Part A)

1. `git cherry main worktree-streamed-rolling-wave`. If the line begins with `-`, the work has landed: say so in the RESULT, record
   the Part and stop.
2. `git cherry-pick 0030f31e`. If it is there already, skip this. OODA-571's trial merge onto main had no conflict; name any you meet.
3. Run these two files, at the same time: `tests/test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` and
   `tests/test_sel098_optimistic_launch.py`. If the second fails alone, it is not a flake: find out why and say so.
4. Edit the cherry-picked RESULT; do not write a second one. Add a section `## Landed (ADDENDUM 01)` with step 3's results.
5. Commit, then `seldon dispatch part-complete --part A`.

## What not to do

- Do not build the work again, and do not change an assertion to make a test pass.
- Do not touch REVIEW-018. seldon re-gates it by itself once this has landed on a full pass.
- Do not delete the kept branch or its worktree, and do not merge or push.

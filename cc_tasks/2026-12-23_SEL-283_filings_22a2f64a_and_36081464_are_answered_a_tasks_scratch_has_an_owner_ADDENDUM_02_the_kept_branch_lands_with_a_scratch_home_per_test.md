# SEL-283 ADDENDUM 02: the second gate failed on the same fixture, so this launch lands the kept branch with ADDENDUM 01's change

**Date:** 2026-12-24. **Authored by:** factory OODA-556 (a dispatched check-in; F-044, DN-003), changes 2 and 3. It changes no check, no header and
no Part. ADDENDUM 01 stands; this says how the finished work gets into this launch. Nothing is redone.

## What the record says

- Seldon gated the kept branch again by its own rule, at 2026-12-23T23:36Z, on code with no change to the fixture. Run
  `20261223T233655Z-17f1d6b9` went 1 failed, 6,864 passed.
- It is the same test and the same error as the first red: `tests/test_sel086_part_a.py`, `FileNotFoundError` on the test project's `seldon.yaml`,
  raised from `sweep_after_merge` -> `sweep_scratch` (`logs/dispatch/twinkling-leaping-adleman.gate.log`, lines 126 to 160).
- It passed alone on the merged tip and on main, so it was classed `flake` again. ADDENDUM 01 has the cause, which OODA-552 reproduced: every
  test of a worker shares one scratch home, so the result depends on test order.
- The branch is `worktree-twinkling-leaping-adleman`, seven commits, the last `92f92759` (the RESULT). It merged into main without a conflict when
  read at 2026-12-24T01:20Z.

## The steps for this launch (they replace Part A's steps 1 to 6; step 7 and the Acceptance stay)

1. Check whether the work has already landed: `git cherry main worktree-twinkling-leaping-adleman`. If every line begins with `-` and ADDENDUM
   01's change is on main too, say so in the RESULT, record Part A and stop.
2. Bring the commits over in order: `git cherry-pick main..worktree-twinkling-leaping-adleman`. If you were resumed in the kept tree and they
   are there already, skip this. If the `state/` ledgers conflict, keep both sides' lines. Name any conflict in the RESULT.
3. Do ADDENDUM 01's steps 1 to 4, the failing test first. `tests/conftest.py` is outside Touches; the RESULT already names it as a departure.
4. If another task has taken AD-034 ADDENDUM 48 or a line of the serial transcript on main since, renumber or re-record yours and say so.
5. Run ADDENDUM 01's three files in both orders, and the Acceptance check.
6. Edit the cherry-picked RESULT; do not write a second one. Add a section `## Landed (ADDENDUM 02)` with any conflict, the results of step 5 and
   what ADDENDUM 01 step 4 asks for. In that section, flush left and outside a fence, put this line as well as the one already in the RESULT:

       **Failure class:** test:seldon:tests/test_sel086_part_a.py | seen before: 1 (seldon:SEL-283) | cause: the branch's `_isolated_scratch_home` fixture gives every test of a worker one scratch home, so a test whose project has no `seldon.yaml` fails when an earlier test made a launch folder (record: logs/dispatch/twinkling-leaping-adleman.gate.log:126) | change: removes the cause | sfv: none (a test fixture shared between tests)

7. Commit, then `seldon dispatch part-complete --part A`, because step 3 is a new commit.

This is the one relaunch the reproduction allows (factory F-027 item 2). If the merge gate is red again, the task stays parked.

## What not to do

- Do not edit `tests/test_sel086_part_a.py`, and do not catch the missing file in `sweep_scratch`.
- Do not delete the kept branch or its worktree.

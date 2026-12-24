# ADDENDUM 01 to SEL-282: the kept branch lands with its new test file named in the README

**Date:** 2026-12-23. **Authored by:** factory OODA-555 (a dispatched check-in; F-044, DN-003), change 1. It changes no check, no header and no Part.
This launch lands the finished work and redoes none of it.

## What the record says

SEL-282's first launch finished. Its work is on branch `worktree-mossy-splashing-hippo`, ten commits, the last `1265dc5b` (the RESULT). Its merge
gate (run `20261223T224651Z-25170939`) went 1 failed, 6847 passed:

- The test: `tests/test_sel071_part_b.py::test_sel071_part_b_readme_lists_the_tests_that_need_sibling_checkouts`.
- What it says: `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` is missing from the README.
- Why: that new file imports `tests.squiddy_premise.require`. The README's table under "Some tests need a checkout or an install beside this one"
  must name every test file that does. Neither SEL-282's task file nor its RESULT mentions the table.

The red is the branch's own, and it repeats when the file is run alone. Without this edit a second gate fails the same way.

## The steps for this launch (they replace Part A's steps 1 to 6; step 7 and the Acceptance stay)

1. Check whether the work has already landed: `git cherry main 1265dc5b`. If its line begins with `-`, say so in the RESULT, record Part A and stop.
2. Bring the branch's commits over in order: `git cherry-pick main..worktree-mossy-splashing-hippo`. If you were resumed in the kept tree and they
   are there already, skip this. If the `state/` ledgers or `governed/ledger/events.jsonl` conflict, keep both sides' lines. Name any conflict in the RESULT.
3. In `README.md`, add `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` to the row "squiddy installed in this environment", beside
   `test_pa002_release_resolve.py`. Read `require` in `tests/squiddy_premise.py` first and confirm that the row's third column is true of it.
4. If another task has taken AD-036 ADDENDUM 33 on main since, renumber yours and its references, then verify the note again.
5. Run `tests/test_sel071_part_b.py`, the new test file and `tests/test_prior_art.py`.
6. Edit the cherry-picked RESULT; do not write a second one. Add a section `## Landed (ADDENDUM 01)` with the README line, any conflict and the
   results of step 5. `README.md` is a departure from Touches; say so there. In that section, flush left, put this line as well as the one already in
   the RESULT:

       **Failure class:** test:seldon:tests/test_sel071_part_b.py | seen before: 1 (seldon:SEL-282) | cause: a new test file that needs squiddy was not added to the README's table, and its session did not run the test that compares them (record: logs/dispatch/2026-12-23_SEL-282_a_prior_art_receipt_that_passed_on_a_named_release_passes_again.gate.log:112) | change: removes the cause | sfv: none (an omitted document line)

7. Commit, then `seldon dispatch part-complete --part A`, because step 3 is a new commit.

If the merge gate is red again, the task is parked and not driven a third time (factory F-027 item 2).

## What not to do

- Do not change `tests/test_sel071_part_b.py`. It is right.
- Do not take the import of `require` out of the new test file to avoid the README line.

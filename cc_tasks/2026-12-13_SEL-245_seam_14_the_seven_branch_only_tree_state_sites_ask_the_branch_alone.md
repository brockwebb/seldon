# SEL-245: seam 14, the seven branch-only `tree_state` sites ask the branch alone, not a `git status` they discard, measured first

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-13. **Authored by:** factory coordinator, check-in OODA-396 (change 2: the plan's W15 ready, none of its items open, after SEL-243 landed W14). This is the plan's item 14, as SEL-242 wrote it.
**Plan:** cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md#W15
**After:** 9b9efa73
**Governing:** AD-041 (R1, R2, R7, R8); the plan's section "13. and 14." item 14 in full, with its hypothesis and refutation bound; SEL-192's first slice of the workspace port; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: SEL-242's RESULT and `docs/evidence/unmeasured_seams_release_checkin/` (the discarded status reads: about 24 ms a call, 136 calls and 3.21 s alone in `test_dispatch_launch.py`); SEL-192's RESULT and `docs/evidence/sel192/before_after.md` (the tree read once a pass, which measured these reads and left them); SEL-243's RESULT section "What W15 should re-read first because this seam changed it". The ports-and-adapters split (Cockburn, "Hexagonal Architecture", 2005) is the form AD-041 R1 names. Nothing new is designed.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: SEL-243 (seam 13, the same measure-first shape, est. 0.5M); seams 9 to 12 were estimated at 0.5M each.
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/dispatch.py, seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py, tests/test_seam14_branch_only_sites_read_the_branch_alone.py, docs/evidence/seam14_branch_only_reads/

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch.

Why `Exclusive: no`: the dispatcher runs a promoted release (SEL-114), so a change to `dispatch.py` on a branch does
not change what any launch reads (factory DIAG-020 ADDENDUM 02, OODA-343).

## Part A: measure first, write the hypothesis, refute or predict

1. Write `SEL-245` (or the number this file was registered under) into the plan's W15 `Filed as` cell, and commit it
   alone.
2. Read SEL-243's RESULT section "What W15 should re-read first". Then list the call sites that read only
   `tree_state(...)["branch"]`. At filing, a grep found these seven: `seldon/core/dispatch.py` near line 2385
   (`commit_journal_append`); `seldon/commands/dispatch.py` near lines 709, 888, 953 and 978; and
   `seldon/commands/dispatch_worktree.py` near lines 993 and 2645. Confirm each one by reading it, and name the
   function each sits in. The plan names them as `_reconcile`, `_record_own_lines`, `_record_journals`, `_push`,
   `_commit_shared`, `_merge` and `commit_journal_append`. A site that uses `dirty` or `dirty_paths` is not one of
   them.
3. Re-measure on this task's own base, under the same load as the after-runs:
   - the `git status --porcelain` calls in `test_dispatch_launch.py`, counted and timed;
   - that file's seconds alone, three times.

   Do not take SEL-242's 3.21 s as given: SEL-243 changed the pass's other git calls.
4. Write `docs/evidence/seam14_branch_only_reads/prediction.md` before any change. Give:
   - the seconds;
   - which files run these sites;
   - the saving, with bounds.

   The plan's hypothesis is 88 to 280 gate test-seconds, median 147, and about nine fewer `git status` calls in a
   stub launching pass. **Refuted if** the predicted saving comes to under 50 gate test-seconds (the plan's bound).
   If it is refuted:
   - say so in `prediction.md`;
   - do not build Part B;
   - write `before_after.md` with the one line that it was not built and why, so Part B's check reads the record;
   - write the plan's item 14 note and the W15 row's line in SEL-242's form;
   - say so in the RESULT's first line.
5. Commit, then `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/evidence/seam14_branch_only_reads/prediction.md` passes.

## Part B: the plan's item 14 as written (only if Part A did not refute it)

1. Write the test first, in `tests/test_seam14_branch_only_sites_read_the_branch_alone.py`. It asserts two things on
   the scaffold:
   - the branch the new read returns equals `tree_state(...)["branch"]`, on a branch, on a detached HEAD and on a
     dirty tree;
   - a branch-only site runs no `git status`.

   See it fail before the change, and keep the red output in `docs/evidence/seam14_branch_only_reads/`.
2. Make the confirmed sites ask the branch alone (port: workspace, second slice, in SEL-192's form). That is
   `tree_state`'s own first git call, as one function that `tree_state` also uses. No event, criterion, refusal, exit
   code, read or merge outcome changes (AD-041-R8). `tree_state` and its callers that read `dirty` keep the status
   read.
3. Re-run the SEL-169 seeds that failed the files this seam changes (`docs/evidence/sel163/seeds.md`).
4. Run the touched test files and `test_dispatch_launch.py` on the base and on the branch, each alone. Put the seconds
   before and after, and the `git status` call count, in `docs/evidence/seam14_branch_only_reads/before_after.md`,
   beside the prediction. Compare every test's outcome; any outcome that differs refutes the item. Write the plan's
   item 14 "Landed" note in the form the earlier seams used, the W15 row's line, and the plan's total.
5. Commit, then `seldon dispatch part-complete --part B`. The RESULT is the last commit.

Acceptance:
- `check: test -f docs/evidence/seam14_branch_only_reads/before_after.md` passes.

## What NOT to do

- Do not run the whole suite, and do not re-record the reach table.
- Do not edit test files outside this task's Touches; list them in `before_after.md` for a later task.
- Do not change `tree_state`'s return value or a site that reads `dirty` or `dirty_paths`.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`. It gives:
- the seconds measured, and the prediction against what was found;
- whether the item was refuted or built;
- the seconds before and after;
- whether the plan has a ready item left, or ends with this row.

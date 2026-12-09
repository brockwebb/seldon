# SEL-204 ADDENDUM 03: record again any Part whose recording branch is not in this branch, before the RESULT

**Author:** factory coordinator, check-in OODA-357 (factory), 2026-12-09. From SEL-205's block and this task's dispatch record.
**Amends:** ADDENDUM 01 step 2 and ADDENDUM 02 step 4, where each says not to run `seldon dispatch part-complete` for a Part already recorded. It does not change the Parts, checks or headers.

Why: SEL-205 was resumed the same way, by cherry-picking a kept branch's commits into a fresh worktree, and not
recording Part A again. Its merge landed all the work, but it was blocked `parts_not_in_merge` at 18:02:37Z for
Part A. The dispatcher counts an earlier launch's `part_complete` only when that launch's finish landed, or its
branch is an ancestor of main (AD-034 ADDENDUM 25; `seldon/commands/dispatch_worktree.py` `parts_reading`). A
cherry-picked commit is a new commit, so the old branch never becomes an ancestor. Factory has filed this to seldon.

This task's Parts were recorded:
- A at 14:07:46Z by the launch on `worktree-sprightly-noodling-leaf`. Its finish was `holder_gone`, which does not land.
- B at 16:48:15Z and C at 16:56:39Z by the launch on `worktree-synthetic-sparking-abelson`. Its finish was
  `merge_blocked`, which does not land.

What this session does, after ADDENDUM 02's steps and before writing the RESULT:
1. For each Part, run `git merge-base --is-ancestor <its recording branch> HEAD`. The branches are
   `worktree-sprightly-noodling-leaf` for A and `worktree-synthetic-sparking-abelson` for B and C.
2. For each Part whose command exits non-zero (its branch's commits came in as cherry-picks, or not at all), run
   `seldon dispatch part-complete --part <that Part>`. A Part whose branch is an ancestor of HEAD will count when this
   branch merges, so it needs no second record.
3. In the RESULT, name each Part recorded again and why. Say that the second record's tokens are this launch's, not
   that Part's work, so a Part CPI reading should not add them to the Part.

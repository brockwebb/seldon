# SEL-205 ADDENDUM 02: the work is merged; record Part A in this launch, and do nothing else

**Author:** factory coordinator, check-in OODA-357 (factory), 2026-12-09. From this task's dispatch record.
**Amends:** the base task and ADDENDUM 01. It does not change its Parts, checks or headers. It replaces ADDENDUM 01 step 3.

What is true now (read it, do not take it on trust):
- The launch of 16:32:44Z merged this task's whole work at 18:02:37Z: Part A's commit, cherry-picked as `21f56f37`
  from `a07683f6`, Part B, and the RESULT. It recorded `part_complete` B at 17:29:22Z.
- The task was then blocked `parts_not_in_merge` for Part A. Part A's `part_complete` (14:03:07Z) belongs to the
  launch the restart ended, on `worktree-serialized-forging-koala`. That launch's finish was `holder_gone`, and its
  branch is not an ancestor of main, because its commit came to main as a cherry-pick. So the dispatcher does not count
  it (AD-034 ADDENDUM 25; `seldon/commands/dispatch_worktree.py` `parts_reading`).
- ADDENDUM 01 step 3 ("Do not run `seldon dispatch part-complete --part A` again") was factory's error. It is withdrawn.
  Factory has filed the rule's reading of a cherry-pick to seldon.

What this session does:
1. Confirm the work is on main: `git log --oneline main -- seldon/core/finish_rule.py tests/test_finish_rule.py` is
   not empty, and the RESULT on main has its "Resumed (ADDENDUM 01)" section. If either is missing, stop and say so in
   the RESULT. Do not rebuild anything.
2. Do no other work. Do not redo Part A or Part B, and do not re-run the seam's measurements.
3. Run `seldon dispatch part-complete --part A`. Do not run it for Part B: the merging launch's B counts, because
   its finish landed.
4. Add to the RESULT a short section "Replayed (ADDENDUM 02)". Say that Part A was recorded again in this launch only
   because the earlier record was on a branch the rule does not read as landed. Say also that this second record's
   tokens are this replay's, not Part A's work, so a Part CPI reading should not add them to Part A. Commit it.

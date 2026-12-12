# AD-034 ADDENDUM 42: a Part recorded on a branch whose every patch is on main counts as landed

**Date:** 2026-12-12. **Status:** Accepted. Decided in the task that builds it, SEL-233
(`cc_tasks/2026-12-12_SEL-233_filing_b155487f_is_answered_an_earlier_launch_s_part_counts_as_landed.md`, task
`6ab71f34`, filed by factory OODA-384). Its Part A step 4 asks for this addendum. The operator may override it
afterwards.
**Answers:** factory filing `b155487f`
(`cc_tasks/2026-12-09_filing_from_factory_a_part_recorded_before_a_restart_is_not_counted_when_the_resume_cherry_picked_its_commits.md`,
factory OODA-357, from SEL-205's `parts_not_in_merge` block at 2026-12-09T18:02:37Z).
**Amends:** AD-034-R41 as amended by ADDENDUM 25 (amendment 25.1: "an earlier launch whose branch landed").
**Reads, does not amend:** SEL-135 (REVIEW-012 F-01: one "landed on main" definition, `stations.LANDED_OUTCOMES`,
which this does not change).
**Numbering:** ADDENDUM 41 (SEL-232) is the last on main; the task named 41, so this takes the next free number, 42.
**Code:** `seldon/commands/dispatch_worktree.py` (`parts_reading.contained`), reusing
`seldon/core/completion_gate.py` (`branch_on_main`).
**Tests:** `tests/test_a_part_on_a_cherry_picked_branch_counts_as_landed.py`.
**Evidence:** `docs/evidence/sel233/observed.md` (the readers, their callers, SEL-205's branch read live, and the
prediction written before the change).

## 1. Why

SEL-205's launch `c30397fb` recorded Part A on `worktree-serialized-forging-koala` (commit `a07683f6`); a restart ended
it (`holder_gone`). The resume cherry-picked `a07683f6` as `21f56f37`, recorded B and merged. The merge stood and the
task was blocked `parts_not_in_merge` for A. `parts_reading.contained` read `git merge-base --is-ancestor` alone, which
a cherry-pick never satisfies; `git cherry main worktree-serialized-forging-koala` prints `- a07683f6`, so the work is on
main. R41's own guard (`completion_gate.branch_on_main`) already reads a branch as on main by `git cherry`, so seldon had
two definitions of "on main" for the one rule. The resume by cherry-pick is factory's standing route for a session cut
off on a kept branch, and its workaround (record the Part again in the resume) counts the Part's tokens twice in the
Part CPI readings.

## 2. Prior art

- `git help cherry`: "The equivalence test is based on the diff, after removing whitespace and line numbers.
  git-cherry therefore detects when commits have been "copied" by means of git-cherry-pick(1), git-am(1) or
  git-rebase(1)." Each commit of `<upstream>..<head>` is printed `-` when it has an equivalent upstream, `+` when not.
  This is the patch-based workflow's own test of "has this series been applied" (gitworkflows(7)).
- seldon's own `completion_gate.branch_on_main` (AD-034 ADDENDUM 15, F-21) reads exactly that, and is reused, not
  copied.
- Two-phase commit (Gray and Reuter, *Transaction Processing*, 1993, ch. 7), which `parts_in_merge` cites: the merge is
  the commit. A patch-equivalent commit on main is the recording launch's content committed, so its vote counts.

## 3. Ruling

<a id="AD-034-R41-SEL-233"></a>Amendment 42.1 to AD-034-R41 (amending amendment 25.1's "its branch contained in
main"): an earlier launch's branch is contained in main when it still resolves and either `git merge-base --is-ancestor
<branch> <main>` holds or every commit of `<main>..<branch>` has its patch on main (`completion_gate.branch_on_main`:
`git cherry <main> <branch>` prints no `+` line). A branch with any commit whose patch is not on main, a branch that no
longer resolves, and a `git cherry` that fails are not contained, as before. `LANDED_OUTCOMES` and what a merge gate
runs are unchanged.

So a resume that cherry-picks (or rebases) a cut-off launch's commits does not record that launch's Parts again: the
merge counts them, and no Part's tokens are read twice. A resume addendum no longer needs "record again any Part whose
branch is not in your own"; it still does when the kept branch carries a commit the resume did not take.

## 4. What it does not do

- It does not count a Part whose branch has any commit with no patch on main (a partial pick keeps the Part missing).
- It does not change `LANDED_OUTCOMES`, the after-merge sweep's `branch_in_main` record, or any other ancestry check
  (`docs/evidence/sel233/observed.md` lists them; each asks whether a commit is in a history, not whether a branch's
  work landed).
- It does not reopen SEL-205 or SEL-204; factory's return answers the filing.

# SEL-143 decision: a session branch carrying a merge commit is refused at its own finish

**Date:** 2026-12-05. **Task:** SEL-143
(`cc_tasks/2026-12-04_SEL-143_filing_a9104ae4_is_answered_a_session_branch_carrying_a_merge_commit_is_refused_at_its_own_finish.md`).
**Answers:** factory's filing `a9104ae4`
(`cc_tasks/2026-12-02_filing_from_factory_a_branch_carrying_a_merge_commit_passes_its_stop_gate_and_the_merge_rounds_rebase_drops_the_resolution.md`).
**Rule written:** AD-037-R31, in `docs/design/AD-037_ADDENDUM_12_a_branch_carrying_a_merge_commit_is_refused_at_its_own_finish.md`.

## Choice: (a), refuse at the finish

The Stop gate and `seldon dispatch part-complete` refuse a dispatched session's worktree branch that carries a merge
commit past its fork from the dispatch branch, naming the commit and the replay-or-squash remedy. The merge round is
unchanged.

Why (a) and not (b), "the merge round keeps the resolution":

1. **It tells the session while it can still act.** Both instances in the filing (SEL-045R round three, 2026-11-24;
   SEL-099 ADDENDUM 01's replay, 2026-12-02, merge commit `9a2c5394`) spent the whole session and were then blocked
   `rebase_conflict` after the session had ended, so a second session and a coordinator's addendum were needed. A
   refusal at the session's own boundary costs one more round of the same session. This is the fail-fast principle
   applied at the component's own boundary (Shore, "Fail Fast", IEEE Software 21(5):21-25, 2004): detect the
   defect where it is made, with a message naming the cause, not where its effect surfaces.
2. **It keeps `rebase`'s decision 3** ("A conflict is never resolved here", `seldon/core/worktree.py` `rebase`). Option
   (b) would have the round produce a tree no session or gate ever saw: a squash of the branch's net diff onto main is
   a new merge the round itself performs, which is exactly the conflict resolution decision 3 refuses.
3. **It changes no merge already working.** A linear branch is untouched (the negative control in the test). Only
   branches the round would block anyway are refused, and they are refused earlier.
4. **(b)'s mechanisms do not keep a hand resolution by themselves** (verified below): `--rebase-merges` re-does the
   merge and loses the resolution unless `rerere` recorded it, and `rerere` is per-repository state the round cannot
   assume was enabled when the session merged.

## Prior art, verified against the installed git (2.50.1, Apple Git-155)

- **git-rebase(1), `--rebase-merges`** (`docs/evidence/merge_commit_at_finish/git_rebase_man_excerpt.txt`, read with
  `git help -m rebase`): "By default, a rebase will simply drop merge commits from the todo list, and put the rebased
  commits into a single, linear branch. With --rebase-merges, the rebase will instead try to preserve the branching
  structure within the commits that are to be rebased, by recreating the merge commits. Any resolved merge conflicts
  or manual amendments in these merge commits will have to be resolved/re-applied manually." The filing's reading is
  confirmed on both halves: the round's plain `git rebase -q <main>` drops the merge, and `--rebase-merges` would not
  keep the resolution either.
- **git-rerere(1)** (`git_rerere_man_excerpt.txt`): rerere records "hand resolutions" and re-applies them, but only
  with `rerere.enabled` set, which the session's merge would have had to have on. Not a property the round can rely
  on; not adopted.
- **This repository's own record:** SEL-045R ADDENDUM 02 (2026-11-24) measured the drop and wrote the remedy for one
  task ("the kept branch comes in as replayed commits, not a merge"; `git log --oneline --merges <tip>..HEAD` must
  print nothing). This decision puts that check in code; its range is the merge round's own (`git merge-base HEAD
  <main>`..HEAD), so a merge commit in main's history before the fork is never counted.

## Reproduction (tests/test_merge_commit_refused_at_finish.py)

`test_the_filings_case_is_refused_at_the_finish_not_blocked_after_the_round`: main and a kept branch each add a line
to `conf.txt`; the session merges the kept branch and resolves the conflict in the merge commit; main then moves by
one record commit. `worktree.rebase` of that branch onto main fails with `conflicts == ["conf.txt"]` (the filing's
`rebase_conflict`, reproduced). The Stop gate now blocks it naming the merge's 8-character sha. Replayed with
`git cherry-pick` (the conflict resolved once, in the replayed commit), the branch passes the gate and rebases onto
the moved main clean, with the resolution intact.

Red before the build: `red_before_build.txt` (6 failed, 2 passed: the two tests that pass are the linear part-complete
control and the primary-checkout control, which held before as they must after).

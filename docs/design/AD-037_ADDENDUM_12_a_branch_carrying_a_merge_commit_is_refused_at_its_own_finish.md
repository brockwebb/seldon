# AD-037 ADDENDUM 12: a session branch carrying a merge commit is refused at its own finish

**Date:** 2026-12-05. **Status:** Accepted. Implemented by SEL-143
(`cc_tasks/2026-12-04_SEL-143_filing_a9104ae4_is_answered_a_session_branch_carrying_a_merge_commit_is_refused_at_its_own_finish.md`).
It answers factory's filing `a9104ae4`
(`cc_tasks/2026-12-02_filing_from_factory_a_branch_carrying_a_merge_commit_passes_its_stop_gate_and_the_merge_rounds_rebase_drops_the_resolution.md`).
**Puts in code:** SEL-045R ADDENDUM 02's rule ("the kept branch comes in as replayed commits, not a merge").
**Reads, does not amend:** AD-034 (the merge round: rebase, re-gate, merge on green) and `worktree.rebase`'s decision 3
("a conflict is never resolved here"); AD-037's Stop gate rules (FRICTION-002 Part C, SEL-052, SEL-124), whose ceiling
and no-progress rules this failure joins. One new ruling, AD-037-R31.
**Code:** `seldon/core/worktree.py` (`branch_merge_commits`); `seldon/core/stations.py` (`merge_commit_refusal`,
`stop_gate`'s `merges`); `seldon/commands/dispatch_stations.py` (`_session_merges`, the Stop hook, `part-complete`).
**Tests:** `tests/test_merge_commit_refused_at_finish.py`.
**Evidence and decision:** `docs/evidence/merge_commit_at_finish/` (`decision.md`, the red run, the git man page
excerpts).

## Why

Twice a coordinator's replay merged a kept branch into the session branch and resolved its conflict in the merge
commit (SEL-045R round three, 2026-11-24; SEL-099 ADDENDUM 01's replay, 2026-12-02, merge commit `9a2c5394`). Both
Stop gates passed. The merge round's plain `git rebase <main>` then dropped the merge commit, which git-rebase(1) says
it does by default ("By default, a rebase will simply drop merge commits from the todo list"), replayed the kept
branch's commits one by one, met the conflict again and blocked the task `rebase_conflict` after the session had
spent its tokens. Writing the rule down (SEL-045R ADDENDUM 02) did not stop the second instance. The choice between
refusing at the finish and having the round keep the resolution is argued in `decision.md`: the round keeping it
would resolve a conflict inside the round, which decision 3 refuses, and `--rebase-merges` loses a hand resolution
unless `rerere` recorded it.

## Ruling

- **AD-037-R31. A dispatched session's worktree branch that carries a merge commit past its fork from the dispatch branch is refused at the session's own finish: the Stop gate blocks it and `seldon dispatch part-complete` refuses to record the Part, each naming the merge commit's 8-character sha and the remedy (bring the work in as replayed or squashed commits).**
  The range is the merge round's own, `git merge-base HEAD <dispatch branch>`..HEAD (`worktree.branch_merge_commits`),
  so a merge commit in main's history at or before the fork is never counted. In the Stop gate the refusal is a
  failure like a failing check, under the same ceiling and no-progress rules, judged whether or not a Part was
  declared, and recorded on `stop_gate` as `merge_commits` (`[]` when judged and none). Outside a dispatched branch
  worktree, or when git cannot read the range (said on stderr), it is not judged: the merge round still meets the
  conflict, so nothing is merged on faith. The merge round is unchanged; a linear branch passes exactly as before.

# SEL-143: filing a9104ae4 is answered: a session branch that carries a merge commit is refused at its own finish, before the merge round's rebase drops the resolution

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-277 (the coordinator's check-in), answering filing `a9104ae4`, which had waited 48.2 h with no answering task.
**Answers:** seldon:2026-12-02_filing_from_factory_a_branch_carrying_a_merge_commit_passes_its_stop_gate_and_the_merge_rounds_rebase_drops_the_resolution
**Filing answered:** `a9104ae4`, `cc_tasks/2026-12-02_filing_from_factory_a_branch_carrying_a_merge_commit_passes_its_stop_gate_and_the_merge_rounds_rebase_drops_the_resolution.md`. Not in seldon's code at main `acc9570a` on 2026-12-04 (read by OODA-277): `seldon/core/worktree.py:325` `rebase` runs a plain `git rebase -q <onto>`, which linearises a branch and drops a merge commit's resolution; nothing in `seldon/core/stations.py` `stop_gate` (line 1712) or `seldon dispatch part-complete` reads `git log --merges <launch base>..HEAD`.
**Governing:** AD-034 (the merge round: rebase, re-gate, merge on green); AD-037 (the Stop gate); AD-036-R16 and R17 (an answer files its own return); AD-038-R48 (a registered header is not edited in place); SEL-045R ADDENDUM 02 (the rule this puts in code).
**Prior art:** git-rebase(1), "--rebase-merges" and "INCOMPATIBLE OPTIONS": without it a rebase linearises and drops merges; with it a merge is recreated by merging again, so a hand resolution survives only if `git rerere` recorded it (git-rerere(1)). The "fail fast" principle at a component's own boundary (Shore, "Fail Fast", IEEE Software 21(5), 2004). The session verifies both against the installed git's man pages and records the verdict in the decision file.
**Failure class:** kind:merge_blocked:rebase_conflict | seen before: 8 (seldon:STD-001R, squiddy:SQ-021, seldon:SEL-045R, factory:FAC-60, factory:FAC-76, factory:FAC-89, factory:FAC-140, seldon:SEL-099) | cause: a session branch carrying a merge commit past its launch base passes its Stop gate, and the merge round's plain `git rebase` replays its commits one by one and meets the conflict the merge resolved (record: seldon/core/worktree.py:325; the filing's two instances, SEL-045R round three and SEL-099 ADDENDUM 01's replay, `logs/seldon_dispatch.log` line 904) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: one Part of the SEL-126 build class (actual median 226k, 80th percentile 351k) plus a decision paragraph with a prior-art read and the full seldon suite run once.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/stations.py, seldon/core/worktree.py, seldon/commands/dispatch_worktree.py, tests/test_merge_commit_refused_at_finish.py, docs/evidence/merge_commit_at_finish/

Read first: the filing in full; SEL-045R ADDENDUM 02 (the rule as first written); `rebase` in
`seldon/core/worktree.py`; `stop_gate` in `seldon/core/stations.py` and where the launch record keeps the launch base;
the merge round in `seldon/commands/dispatch_worktree.py`. Glob and read every sibling `*SEL-143*ADDENDUM*.md`.

## Part A: refuse at the finish, or keep the resolution, and say which in a rule

1. Decide in `docs/evidence/merge_commit_at_finish/decision.md` which of the filing's two asks seldon takes: (a) the
   Stop gate and `seldon dispatch part-complete` refuse a session branch with a merge commit past its launch base,
   naming the commit and saying the work must come in as replayed or squashed commits; or (b) the merge round keeps
   such a resolution (for example by squashing the branch's net diff onto main before the rebase). Cite the prior art
   above with what was verified. The expected answer is (a): it tells the session while it can still act, keeps the
   round's "a conflict is never resolved here" rule (`rebase`'s decision 3), and changes no merge already working.
   Write the chosen rule as the next rule number of the AD that owns the Stop gate.
2. Test first (`tests/test_merge_commit_refused_at_finish.py`) and see it fail. For (a): a worktree branch whose
   commits past its launch base include a merge commit fails the Stop gate and `part-complete` with a message naming
   the merge commit's short sha and the replay-or-squash remedy; a linear branch passes exactly as before; a merge
   commit at or before the launch base (main's own history) is not counted. Reproduce the filing's case: a kept branch
   merged into the session branch with a resolved conflict in a file main also changed is refused at the finish, not
   blocked `rebase_conflict` after the round. For (b): the same reproduction merges with the resolution kept, and a
   linear branch rebases exactly as before.
3. Build it, then run the full seldon suite once.

Acceptance:
- `check: test -f docs/evidence/merge_commit_at_finish/decision.md` passes.
- `check: /opt/anaconda3/bin/python -m pytest tests/test_merge_commit_refused_at_finish.py -q -p no:cacheprovider` passes.

## For factory

The RESULT has a `## For factory` section with a body (an answering session cannot stop without it, SEL-124): which
of (a) or (b) seldon chose and its rule number; the exact message a refused finish prints; and the one line a
coordinator's replay addendum should now say instead of "merge the kept branch" (for example "cherry-pick or
squash the kept branch's commits; a merge commit is refused at the finish"). If nothing, its first line is
`**Nothing to build:** <reason>`.

## What NOT to do

- Do not resolve a conflict inside the merge round (`rebase`'s decision 3 stands unless Part A's decision says
  otherwise with its reason).
- Do not edit any registered task's header in place (its merge blocks `spec_modified`, AD-038-R48).
- Do not write any factory file; factory's side is the return.
- Nothing is asked of the operator; write no `for_operator` item.

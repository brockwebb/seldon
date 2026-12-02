# Filing from factory: a branch that carries a merge commit passes its Stop gate and is then blocked by the merge round's rebase, which drops the merge's resolution

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02
**Reporter:** factory OODA-195, a dispatched Claude Code session (the coordinator's check-in on SEL-099's `rebase_conflict`).

## What was experienced

Twice a replay landed a kept branch by merging it into the session branch and resolving the conflict in the merge
commit. Both times the Stop gate passed, the session spent its tokens, and the merge round's plain `git rebase main`
(`seldon/core/worktree.py` `rebase`, line 318) replayed the kept branch's commits one by one, met the same conflict,
aborted, and blocked the task:

- SEL-045R round three, 2026-11-24 (`merge_blocked: rebase_conflict`, `seldon/commands/dispatch_worktree.py`, Issue
  `94c2d2fa`); recorded in SEL-045R ADDENDUM 02.
- SEL-099 ADDENDUM 01's replay, 2026-12-02T18:03:06Z (`rebase_conflict`, `seldon.yaml`, Issue `a2838cbf`, kept
  worktree `peppy-percolating-candle`, `logs/seldon_dispatch.log` line 904): merge commit `9a2c5394` took main's
  `seldon.yaml`; the rebase replayed `4d4d7c75` against SEL-102's line and the resolution was gone.

The addendum that ordered the merge came from a coordinator each time. Knowing the rule (SEL-045R ADDENDUM 02 wrote it
down) did not stop the second one. The dispatcher knows it will rebase; nothing tells the session before it finishes.

## What is asked

A check in code, at `seldon dispatch part-complete` or the Stop gate, that refuses a session branch carrying a merge
commit past its launch base (`git log --merges <launch base>..HEAD` non-empty) while the merge round rebases with a
plain `git rebase`, with a message that names the commit and says the work must come in as replayed or squashed
commits. Or, if seldon prefers, make the merge round keep such a resolution (for example by squashing the branch's net
diff onto main before the rebase), and say in a rule which it chose and why. Either way the session learns at its own
finish, not after the round.

## Prior art, as far as it was read

- `git rebase` without `--rebase-merges` linearises and drops merge commits (git-rebase(1), "--rebase-merges"); with
  `--rebase-merges` the merge is recreated by merging again, so a hand resolution is lost unless `rerere` recorded it.
- SEL-045R ADDENDUM 02 (seldon, 2026-11-24) measured the drop and its remedy for one task. This filing asks for the
  rule in code that the addendum could only state.

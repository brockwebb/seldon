# AD-034 ADDENDUM 64: a redriven merge block goes on from its kept branch

**Date:** 2026-12-27. **Status:** Accepted. Decided in the task that builds it, SEL-344
(`cc_tasks/2026-12-27_SEL-344_filing_99f90f8b_is_answered_a_redriven_merge_block_goes_on_from_its_ke.md`), from factory's filing
`99f90f8b`. The operator may override it afterwards.
**Amends:** AD-034-R23 (Amendment 64.1); AD-038-R2 (Amendment 64.2). No new ruling.
**Reads, does not amend:** AD-034-R26 (nothing merges without a gate that passed on the tip it merges); AD-034-R42 as amended by
ADDENDUM 63 (which reds code re-gates by itself); AD-034-R10 (the same step for a Stop gate that did not pass); AD-038-R60 (which
addenda a session was not given).
**Code:** `seldon/core/redrive.py` (`kept_route`, `awaiting_merge`); `seldon/core/interruption.py` (`resume_plan`, `not_resumed`);
`seldon/commands/dispatch_worktree.py` (`merge_redriven`).
**Tests:** `tests/test_a_redriven_merge_block_goes_on_from_its_kept_branch.py`.
**Evidence:** `docs/evidence/redrive_goes_on_from_the_kept_branch/` (`prediction.md`, `replay.md`).

## 1. What was wrong

A task whose merge is blocked has finished: its commits and its RESULT are on a kept branch. A redrive started a new session in a new
tree off main all the same, because only an `interrupted` finish got a resume plan. 24 of 24 such relaunches from 2026-12-12 to
2026-12-27 did so, with the finished tree still on disk each time. They spent 1.91M tokens.

## 2. Prior art

### Internal

- `resume_plan` (ADDENDUM 10, SEL-040) reopens a kept worktree by naming it to the CLI. *Followed*, for one more outcome.
- `regate_main_red` (ADDENDUM 38, SEL-163) hands a kept branch to the merge round with no session, from `blocked`. *Followed*, for a
  person's redrive.
- `addenda_not_given` (AD-038 ADDENDUM 32, SEL-287) says which addenda a session never had. *Followed*, as the test of "something to do".
- saved receipt: 64457fb18175a0db

### External

- The CLI's documentation, cited in ADDENDUM 10: "If a worktree with the name you pass to `--worktree` already exists, Claude Code
  opens it instead of creating a new one." *Followed.*
- Amazon SQS dead-letter redrive, cited in AD-038: the message goes back with its identity intact. *Departed from in one case:* here the
  work of the message is done and only its delivery was refused, so what is retried is the delivery.
- The filing names CI's "re-run failed jobs" on the same commit. No held copy was read: requires verification.
- saved receipt: 332316c101553a54

  By the lines the search printed, no row is about landing finished work after a refused merge.

## 3. The rulings, as amended

<a id="AD-034-R23-SEL-344"></a>Amendment 64.1, of AD-034-R23: A relaunch also reopens the kept worktree when the task's newest finish is `merge_blocked` and a redrive answered it. The session is told why the merge was blocked, which files failed or conflicted, and which addenda the tree lacks. A launch the usage limit refused, or that ended before its first model turn, is passed over. The finished session's tokens are not carried toward the task's cap. When the kept worktree is gone or is not on its branch, or the redrive asked for a fresh start, the launch starts in a new tree and its record says why (`not_resumed`).

<a id="AD-038-R2-SEL-344"></a>Amendment 64.2, of AD-038-R2: A redrive of a task whose merge was blocked starts no session when there is nothing new to do and a new gate can answer the block. There is nothing new to do when main holds no addendum of the task that its last session was not given. A new gate can answer a red classed `main`, `unshared`, `flake` or `unclassed`; a tip with no gate, once the project declares one; and a round that ended because main or the primary moved or the gate lacked a tool. The task then stays `blocked`, the redrive is recorded with `route: merge`, and the next pass rebases the kept branch, gates it and merges it on green. After a red it merges only on a gate that round ran. One redrive is one round: a red again blocks as before and waits for a person. The pass reads the route again before it merges, so an addendum filed meanwhile sends the task to a session. Every other block goes back on the queue. A person may name the route: `--regate` for a cause fixed elsewhere, refused while an unread addendum stands, or `--fresh` for a new tree.

## 4. What follows from it

- **The rule is read from the record, and a flag overrides it.** The filing asked for one or the other. Two of the 24 reds were classed the
  branch's and had a cause outside it, which only a person knew.
- **It stays `blocked` until the pass takes it.** An `accepted` task can be launched by any pass, or beside a running session, before the merge
  step reaches it. R42's re-gate works from `blocked` for the same reason.
- **A reason nobody has listed goes to a session.** The list of blocks a new gate can answer is closed; `pass_unrecorded` is left out, since its
  red carries no class.
- **Code goes before the person.** In a pass the re-gate of AD-034-R42 runs first, so a block both would take is gated once.
- **Parts.** The resumed session is on the branch where its Parts were recorded, so they count at the merge. It is asked to record them again
  so that their checks run in its own launch.
- **The sweep** keeps the tree. A `blocked` task's tree is never swept, and a redriven task's goes only when its branch holds nothing main lacks.
- **An addendum is what starts a session.** All 24 had one, and four asked for nothing but the landing. This rule saves those sessions only
  once such addenda are no longer written.

## 5. What to watch

`docs/evidence/redrive_goes_on_from_the_kept_branch/tools/count.py`, by hand: relaunches of a merge block that start in a new tree while the
kept one is on disk. Before: 24 of 24. Expected after the release: 0, `--fresh` aside.

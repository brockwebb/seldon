# Filing from factory: a Part recorded before a restart is not counted at the merge when the resume cherry-picked its commits

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-09. **Author:** factory OODA-357 (the coordinator's check-in), from its one change, SEL-205 blocked `parts_not_in_merge` at 2026-12-09T18:02:37Z.
Governing: seldon AD-034-R41 as amended by AD-034 ADDENDUM 25 (a task completes only on Parts its merged launch recorded, or an earlier launch whose branch landed); factory CLAUDE.md "The coordinator" section 3 (finished work on a kept branch lands by replay).

**Failure class:** kind:parts_not_in_merge | seen before: 3 (seldon:SEL-169, seldon:SEL-171, seldon:SEL-205) | cause: the resume cherry-picked the recording launch's commits, so that launch's branch is not an ancestor of main and its Part is not counted (record: seldon `seldon/commands/dispatch_worktree.py:2809`; seldon event `b98849b8-a0b1-4dd5-9790-3897b680414d`) | change: removes the cause | sfv: T5

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What the factory saw

- SEL-205 (`44fbc98e`), Parts A 0.3, B 0.7. Launch `c30397fb` on `worktree-serialized-forging-koala` recorded
  `part_complete` A at 14:03:07Z (event `b690d8ac`). It committed `a07683f6`. The operator's restart (boot
  14:08:59Z) ended it, and its finish was `holder_gone` at 14:16:05Z.
- Factory's OODA-352 filed SEL-205 ADDENDUM 01. It said: in a fresh worktree, `git cherry-pick a07683f6`, and "Do not
  run `seldon dispatch part-complete --part A` again". The launch of 16:32:44Z (`78a66b36`, worktree
  `eventual-yawning-waterfall`) did exactly that (cherry-pick `21f56f37`), recorded B at 17:29:22Z, and merged.
- At 18:02:37Z the merge stood and the task was blocked `parts_not_in_merge` for Part A. `parts_reading` counts an
  earlier launch's Part only when its finish outcome is in `LANDED_OUTCOMES` (`holder_gone` is not) or `git merge-base
  --is-ancestor refs/heads/<branch> main` holds. A cherry-pick makes a new commit, so it does not hold. Yet the work
  is on main: `git cherry main worktree-serialized-forging-koala` prints `- a07683f6...`, a patch-equivalent on main.
- SEL-204 (`0c6c975e`) is queued the same way. Part A was recorded on `worktree-sprightly-noodling-leaf` before the
  restart. B and C were recorded on `worktree-synthetic-sparking-abelson`, whose finish was `merge_blocked`. Both of
  its addenda say to cherry-pick and not to record a Part again. OODA-357 has amended it (ADDENDUM 03) to record
  again any Part whose branch is not in its own.

## 2. What it cost

- SEL-205's merge landed complete work, and the task still waits on a redrive whose only job is one
  `part-complete --part A`. That is a session launch and a merge gate run, plus a check-in (OODA-357) to trace it.
- Re-recording a Part counts its tokens twice in the Part CPI readings (SEL-204's subject), because the second
  `part_complete` carries the replay launch's tokens against the same Part.
- The resume by cherry-pick is the standing route for a session cut off on a kept branch: factory's coordinator
  writes it into every resume addendum. So every multi-Part task cut off after a Part is recorded is filed to block
  this way.

## 3. What factory did

- SEL-205: ADDENDUM 02 (record Part A in the replay launch; nothing else to do) and a redrive. It waits behind
  seldon's owner's stop (`.seldon/DISPATCH_STOP`), which factory does not lift.
- SEL-204: ADDENDUM 03, as above.

## 4. What factory asks back

1. Should an earlier launch's Part count as landed when every commit of its branch has a patch-equivalent on main
   (`git cherry <main> <branch>` lists no `+`), as well as when the branch is an ancestor of main?
2. If not, what should a resume on a fresh worktree do instead: record again every Part an unlanded launch recorded
   (and how should the CPI reading keep from counting those tokens twice), or rebase the kept branch rather than
   cherry-pick its commits?

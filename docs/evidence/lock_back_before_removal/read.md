# What reads a merged tree that is still on disk (SEL-313, step 1)

Read on 2026-12-25 at main 56dcac9f. No published source was held or read for this task: factory's Library answered 0 works
for "critical section" and "lock contention" (`docs/evidence/diag014/library_finds.txt`). The rule rests on the code below, on
AD-037-R29's standing case and on the tests.

## The order before

A supervisor took the pass lease, fast-forwarded, completed the task, wrote `dispatch_finished`, notified, removed the tree
(`sweep`), removed the scratch folder (`sweep_scratch`), committed and pushed, and then gave the pass lease back. After that it
gave back the worktree's lease and asked launchd for the next pass (SEL-296).

## The order now

The same, with a claim on the two removals where the removals stood. Then: pass lease back, worktree lease back, next pass asked
for, tree removed, folder removed, claim given back.

## Each reader

| Reader | What it does with a merged tree still on disk |
|---|---|
| The next launch's tree (`_start_claimed`, the CLI's `--worktree`) | The CLI makes a new name for each launch. The merged branch was already kept, so a name in use was already possible to it. No conflict. |
| The sessions in flight (`_claims_in_flight`, `_classify`) | Reads `in_progress` tasks, not trees. The task is `completed` or `blocked` by then. Not counted. |
| The lane's slots (`unclaimed_lane_leases`), the disk reserve (`live_launches`), `status`, `go`, a release's pruning | Read the worktree's lease. It is given back before the removals, so all of them read what they read before. Holding it through the removals would have kept a check-in's slot taken. |
| A second launch of the same task (`parts_not_in_merge` redriven) | Takes the worktree lease of the same file name. Free, for the same reason. |
| The pass's `sweep` | Would have removed the tree itself, under the pass lease: the same wait moved to the pass. It now leaves a claimed tree. A tree with no live claim it removes, as before. |
| The pass's `sweep_scratch` | The same, by the same claim. The tree goes first, so it can find the folder without its tree. |
| `sweep_stale_kept` | Reads only trees with no landed finish. Never this one. |
| The disk check (c12) | Measures free space with the merged tree still there, so one more tree is counted for the minutes the removal takes. A refusal is recorded and the next pass reads it again. AD-037-R29's trees have always been counted so. |
| The dirty-tree check (c7) | `.claude/worktrees/` is ignored. The two removal records are appended after the finish's commit, so a store in the tree was left modified and `status` showed nothing eligible (`tests/test_premise_wait_releases_parallel_slot.py` failed on it). The finish now commits them when nobody holds the pass lease, without taking it (`commit_journal_append`). When a pass holds it, that pass or the next commits them (AD-038-R1). A line that lands between a pass's commit and its check costs that pass its launches and clears at the next one, as with any line a running session appends. Factory's and seldon's stores are not in the tree. |

## The claim

One file for each launch beside the leases, `<session id>.removing`, held by `flock`. It is taken while the pass lease is held and
passes read it while they hold the pass lease, so no pass can look between the release and the claim. The kernel drops it when
the finish dies, and the next pass then removes the tree, the folder and the file. No reader needs a setting, so there is none.

## Two finishes that do not change

- **A pass that finishes a session itself**, serial or exclusive, and a merge a pass makes itself, remove as before. The lease
  they would give back is the pass's own, held until the pass ends.
- **A merge that changed the code the finish runs** (AD-037-R29) removes nothing. The next pass does, under its own lease. This is
  seldon's own case for each task that changes `seldon/`.

## A limit that was there before

A finish killed in the middle of `git worktree remove` leaves a tree with tracked files missing. The sweep reads those as
modified and keeps the tree. That was so when the removal ran under the lease, and this task does not change it.

# SEL-233 step 1: what each "landed on main" reader reads (at `492d4842`, before the change)

## The engineering source

`git help cherry` (installed git): "Determine whether there are commits in `<head>..<upstream>` that are equivalent to
those in the range `<limit>..<head>`. The equivalence test is based on the diff, after removing whitespace and line
numbers. git-cherry therefore detects when commits have been "copied" by means of git-cherry-pick(1), git-am(1) or
git-rebase(1)." Each commit is printed prefixed `-` when it has an equivalent in upstream, `+` when it does not.

## The two readers

- `seldon/core/completion_gate.py:99-113` `branch_on_main(primary, main, branch)`: `rev-parse --verify --quiet
  refs/heads/<branch>` (a branch that no longer resolves is not on main: `(False, [], why)`), then
  `git cherry <main> <branch>`; on main when no output line starts `+ `. A branch that is an ancestor of main has no
  commit in `main..branch`, so cherry prints nothing and it is on main too. A failing `git cherry` is not on main.
  Called by `completion_gate` R41 (`completion_gate.py:238`), the guard on every move into `completed`.
- `seldon/commands/dispatch_worktree.py:3132-3135` `parts_reading.contained(branch)`: the same `rev-parse` refusal,
  then `git merge-base --is-ancestor refs/heads/<branch> <main>` only. A cherry-picked commit is a new commit, so a
  branch whose every commit was cherry-picked onto main is never an ancestor and `contained` says False.
- `seldon/core/stations.py:1711` `parts_in_merge(..., contained, branch)`: an earlier launch's `part_complete` counts
  when that launch's finish outcome is in `LANDED_OUTCOMES` or `contained(<the record's branch>)`.

## Callers of `contained` / `parts_in_merge`

- `contained` is a closure local to `parts_reading`; its one caller is `parts_in_merge` (`dispatch_worktree.py:3137`).
- `parts_reading`'s one caller is the merge finish (`dispatch_worktree.py:3045`, only when the task is `in_progress`).
  Its reading decides `_finish_merged_parts_missing` (block `parts_not_in_merge`) versus completion.
- `parts_in_merge`'s other callers are tests (`tests/test_sel111_completion_reads_the_merged_launch.py:212-223`), which
  pass their own `contained` lambdas; they do not depend on how the real one reads git.
- Nothing else relies on `contained`'s ancestry-only reading. The other `merge-base --is-ancestor` sites read a
  different question and are not changed: the after-merge sweep (`dispatch_worktree.py:3886`) writes
  `branch_in_main` into its removal record but keeps the branch either way (no deletion turns on it);
  `dispatch_worktree.py:3829` (a head on a branch's tip), `prune.on_branch`, `gate_reach`, `gate_plan`, `event_ref`
  and `completion_gate.py:133` (a commit on a branch) each ask whether a commit is in a history, not whether a branch's
  work landed.

## SEL-205's record, read live in this repository

- `git cherry main worktree-serialized-forging-koala` → `- a07683f6e46fda8de5c59e92e708a5df4ae25bf2` (the one commit's
  patch is on main, as `21f56f37`).
- `git merge-base --is-ancestor worktree-serialized-forging-koala main` → exit 1 (not an ancestor).

So today `contained` says False and `branch_on_main` says True for the same branch: two definitions of "on main",
against SEL-135's (REVIEW-012 F-01) one.

## Prediction (written before the change)

With `contained` reading ancestry, then `completion_gate.branch_on_main`:

1. SEL-205's shape (Part A recorded by a `holder_gone` launch on `worktree-serialized-forging-koala`, Part B by the
   merging launch) gives `missing: []`, A in `earlier`, B in `in_launch`.
2. A branch with one commit whose patch is not on main still gives the Part `missing`.
3. A branch that no longer resolves still gives the Part `missing` (fail closed).
4. An ancestor branch still counts.

The new test (`tests/test_a_part_on_a_cherry_picked_branch_counts_as_landed.py`) seeds 1 to 4 in a temporary git
repository; 1 is expected red before the change and 2 to 4 green before and after.

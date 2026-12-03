# SEL-112: the sweep removes a finished task's worktree and keeps its branch, whatever main's history

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** SEL-105 (seldon's rulings on seven waiting filings), ruling on filing `dd54e2e6`.
**Answers:** seldon:2026-11-30_filing_from_factory_finished_worktrees_hold_37_gb_while_the_disk_floor_stops_work
**Filing answered:** `dd54e2e6`, `cc_tasks/2026-11-30_filing_from_factory_finished_worktrees_hold_37_gb_while_the_disk_floor_stops_work.md`.
**Governing:** FRICTION-002 Part B steps 3 and 4 (`sweep`); DISP-002 Part B step 2 and AD-034 ADDENDUM 02 (`sweep_stale_kept`). The ruling, from SEL-105 (`docs/evidence/sel105/rulings.md`), answering the filing's two questions. **When and by whom:** the dispatcher of the repository the worktree is in, in the pass with no session in flight that already runs `sweep`, once the task is `completed`, `superseded` or `withdrawn`. **What test says the work is safe to drop:** the worktree directory and the branch are two things. Removing the directory with `git worktree remove` loses no commit while the branch ref is kept, so the directory needs only that no tracked file is modified (and names every untracked and ignored file it discards, as both sweeps already record). Ancestry (`merge-base --is-ancestor`, `rev-list main..branch`) is the test for deleting the branch (`git branch -d` applies it), and stays the only test that deletes one. Today both sweeps put the branch test in front of the directory, so a rebase-and-merge or a land-by-R-task, which leaves the tip off main's history, keeps the directory forever: 56 of factory's 58 measured trees.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.45M tokens. Basis: the build reference class (377 tasks, 2026-12-03) has actual median 226k and 80th percentile 351k. Also measured with `stations.session_tokens` on seldon's dispatch logs: SEL-086 (the serial launch's disk reservation) 0.15M, sel_083 0.23M, SEL-101 0.52M; one function's test changed in `dispatch_worktree.py` and its tests, planted in temporary git repositories.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, tests/test_sel112_sweep_keeps_the_branch.py, docs/decisions/

## Why

factory FAC-122R measured 58 finished worktrees holding about 37 GB across six repositories while the kit's disk floor
stopped work (FAC-112 at 21.97 GB free). None had a `worktree_removed` event. Only 2 had a branch tip that is an
ancestor of main: `sweep` (merged tasks) refuses a tree whose branch is not contained in main, and `sweep_stale_kept`
refuses one with any commit beyond main, so a task whose work landed by rebase, by patch or by an R task keeps its
directory indefinitely. A hazbrief-mcp tree is 2.8 GB.

## Part A: the directory's test, apart from the branch's

1. Write the test first (`tests/test_sel112_sweep_keeps_the_branch.py`) and see it fail. Plant temporary repositories
   with worktrees for: a merged task whose branch was rebased so its tip is not an ancestor of main; a `completed`
   task whose work landed by another task (kept branch, commits not on main); a `superseded` task with commits beyond
   main; each with ignored files inside. Assert each directory is removed, its branch still resolves to the same tip,
   and its `worktree_removed` record names `branch_kept: true` and the ignored and untracked files discarded. Plant
   the cases that must stay: a modified tracked file; an `in_progress` or `blocked` task; a redriven task
   (`proposed`, `accepted`) with an untracked file; a worktree no dispatcher record names (an operator's); a tree a
   live lease or process names. Plant the ancestor case and assert its branch is still deleted with `git branch -d`
   as today.
2. Change `sweep` and `sweep_stale_kept` so that, for a task in a terminal state (`TERMINAL_KEPT_STATES`) or recorded
   `merged`, the directory is removed when no tracked file is modified, whatever the branch's ancestry; the branch is
   deleted only when `git branch -d` accepts it, and kept otherwise, with `branch_kept` saying which. A redriven task
   keeps today's rules. Do not delete a branch with `-D`.
3. Record the rule as an amendment anchored at AD-034 ADDENDUM 02 (DISP-002 Part B) in the decision register, naming
   `git worktree remove` and `git branch -d` (git documentation) as the prior art for the split.
4. Give both sweeps a `dry_run` argument that reports what it would remove and removes nothing, test it, and run it
   from a script against seldon's primary checkout: record in the RESULT how many of seldon's own trees the new rule
   would remove and how many GB they hold. Do not run `seldon dispatch once` for this: its pass calls the sweep.
   Remove nothing by hand: the dispatcher's next pass applies the rule.

Acceptance:
- `check: pytest tests/test_sel112_sweep_keeps_the_branch.py -q` passes.
- `check: grep -q branch_kept seldon/commands/dispatch_worktree.py` passes.

## What NOT to do

- Remove no worktree and delete no branch by hand, in seldon or any consumer.
- Never delete a branch git's `-d` refuses; a kept branch is the record of work that may not be on main.
- Do not touch a worktree no dispatcher record names.
- Write no `for_operator` item.

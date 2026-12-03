# AD-034 ADDENDUM 26: a finished task's worktree is removed whatever its branch's ancestry, and only `git branch -d` deletes the branch

**Date:** 2026-12-03. **Status:** Accepted. Decided by SEL-112
(`cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md`
and its ADDENDUM 01), from SEL-105's ruling on factory filing `dd54e2e6` (`docs/evidence/sel105/rulings.md`, filing 3).
**Amends:** AD-034 ADDENDUM 02 section 2 (DISP-002 Part B step 2, the stale kept sweep), in place, as ADDENDUM 02
amended ADDENDUM 01; FRICTION-002 Part B step 4 (`sweep`, the merged sweep). ADDENDUM 02's rule carries no register
label (its own **Amends:** line says why), so the amendment is registered as a new rule, AD-034-R54, anchored here.
**Reads, does not amend:** AD-037-R29 (`sweep_after_merge` defers the sweep after a merge that moves seldon's own
code), AD-037-R30 (a pass records `merged` for a dead supervisor's green work), AD-034-R9 (a dead supervisor's tree
and lease are kept).
**Code:** `seldon/commands/dispatch_worktree.py` (`sweep`, `sweep_stale_kept`, `_tree_reading`, `_why_it_stays`,
`_live_trees`).
**Tests:** `tests/test_sel112_sweep_keeps_the_branch.py`; `tests/test_disp002_allow.py` (the commit-beyond-main case,
whose expectation this reverses for the directory and keeps for the branch).

## 1. Why

factory FAC-122R measured 58 finished worktrees holding about 37 GB across six repositories while the kit's disk floor
stopped work (FAC-112 at 21.97 GB free). None had a `worktree_removed` event, and 56 of the 58 had a branch tip that is
not an ancestor of main. `sweep` refused a merged task's tree unless main contained its branch, and `sweep_stale_kept`
refused an ended task's tree with any commit beyond main. A task merged by rebase, or whose work landed by a patch or
by an R task, therefore kept its directory forever. Both sweeps put the branch's test in front of the directory's.

## 2. Prior art

- **`git worktree remove`** (git-worktree(1)): removes a worktree's directory and its administrative files. The
  branch the worktree had checked out is a ref in the shared repository and is not touched, so no commit reachable
  from it is lost. git itself refuses an unclean worktree without `--force` ("Only clean worktrees (no untracked files
  and no modification in tracked files) can be removed"). The sweep uses `--force` for the dispatcher's links and
  build debris, so it applies the tracked-file half of git's test itself and names every untracked and ignored file
  it discards.
- **`git branch -d`** (git-branch(1)): deletes a branch only when it is fully merged into its upstream or into HEAD,
  and refuses otherwise; `-D` deletes regardless. This is git's own guard for "this branch carries nothing", and it
  stays the only test that deletes a branch here.
- **GitHub's "automatically delete head branches"** and `git worktree prune`, which ADDENDUM 02 already cited, prune a
  head branch only after its pull request merged. The prune is keyed to the recorded merge, not to ancestry.

The split adopts git's own decomposition: a worktree directory and a branch are two objects with two tests.

## 3. Ruling

<a id="AD-034-R54"></a>
- **AD-034-R54. A finished task's worktree directory is removed by the sweep whatever its branch's ancestry: when the dispatcher recorded the task `merged`, or the task is `completed`, `superseded` or `withdrawn`, its directory goes once no tracked file in it is modified, its HEAD is on its branch and no live lease or recorded process group names it, and the record names every untracked and ignored file discarded; the branch is deleted only by `git branch -d`, never `-D`, and is kept when git refuses (`branch_kept`), while the merged sweep deletes no branch; a redriven task (`proposed`, `accepted`) keeps ADDENDUM 02's rule, that a commit beyond main or an untracked file keeps its tree.**

Its parts, as built:

1. **The merged sweep (`sweep`).** A `dispatch_finished` with outcome `merged` (from the finish, or from a pass for a
   dead supervisor, `finished_by: "pass"`, AD-037-R30) makes its tree a candidate. The `worktree_removed` record keeps
   `branch_kept: true` (FRICTION-002 Part B step 3: the merged sweep deletes no branch), and adds `branch_in_main`,
   which only reports ancestry, and `discarded_untracked`.
2. **The stale kept sweep (`sweep_stale_kept`).** For an ended task a commit beyond main no longer keeps the tree; it
   keeps the branch, because `git branch -d` refuses it. The record adds `commits_beyond_main`.
3. **What keeps any tree.** A modified tracked file; a HEAD the recorded branch does not contain (a detached commit or
   another branch checked out, whose commits only the tree's HEAD holds); a recorded branch that does not resolve; a
   per-worktree lease whose holder is alive (`worktree_holder_alive`) or whose recorded `pgid` or `session_pgid` still
   answers `killpg(pgid, 0)`; a task `in_progress` or `blocked`; no dispatcher record naming the tree. A lease the
   sweeping process itself holds is not "live" for this test: the sweep after a merge runs in the supervisor holding
   the merged task's lease, after its session ended (`test_dispatch_parallel`'s two-task merge caught the tree kept).
4. **`dry_run`.** Both sweeps take `dry_run`: each returns the records it would write, marked `dry_run`, and removes,
   deletes and records nothing. For the stale sweep, `branch_kept` is then read as ancestry of main.

## 4. What it does not do

- It changes no caller. The pass-start sweeps and `sweep_after_merge` (AD-037-R29) call the same functions; a merge
  that moves seldon's own code still defers its sweep to the next pass.
- It removes no release clone (`SELDON_RELEASES_HOME`): those are `git clone --shared` directories, not worktrees, and
  no dispatcher record names them. Release retention is SEL-114's follow-up 2.
- It deletes no branch with `-D`. A kept branch is the record of work that may not be on main; a later task may
  decide how branches whose work landed by patch are retired.

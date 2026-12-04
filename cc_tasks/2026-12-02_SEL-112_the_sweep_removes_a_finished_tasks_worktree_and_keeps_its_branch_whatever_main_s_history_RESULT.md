# RESULT: SEL-112, the sweep removes a finished task's worktree and keeps its branch, whatever main's history

**Task:** SEL-112 (`d0cedd1b`). **Answers:** seldon:2026-11-30_filing_from_factory_finished_worktrees_hold_37_gb_while_the_disk_floor_stops_work (filing `dd54e2e6`).
**Branch:** `worktree-vast-doodling-summit`, based on main at `c6086516`. **Commits:** `a301c4f6` (Part A), `cf0018d4` (the
own-lease fix after the first full suite), and this RESULT.
**Addenda:** ADDENDUM 01 (the sweep after a merge goes through `sweep_after_merge`; a pass records `merged` for a dead
supervisor's task). All three amendments are done:
1. `sweep` and `sweep_stale_kept` themselves changed. `sweep_after_merge` is neither changed nor routed around.
2. The R30 case is planted (`test_a_pass_landed_merge_r30_is_swept_like_any_merged_record`).
3. The disk figure counts worktrees only (`git worktree list`). Release clones are excluded.

**This task's own merge will not run the sweep.** It changes `seldon/`, so its pass prints
`sweep: not run: this merge changed what this pass runs (...); the sweep is the next pass's (AD-037-R29)`. That line is
not a failure. The next pass starts on the merged code, and its pass-start `sweep` and `sweep_stale_kept` apply the new
rule (step 4: "the dispatcher's next pass applies the rule").

Recall used: none

- The recall hits were FRICTION-002, DISP-002, SEL-086, SEL-101, SEL-004, squiddy R-254 and AD-034-R16/R23. The two
  rules this task amends came to me from the task file's **Governing:** line and from the code
  (`sweep`, `sweep_stale_kept`, AD-034 ADDENDUM 02), not from the hits. No hit changed the approach.

Spend: 157,567 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 4,608 s), against the 0.45M estimate.

## What changed

### Part A: the directory's test, apart from the branch's (AD-034-R54, AD-034 ADDENDUM 26)

`seldon/commands/dispatch_worktree.py`:
- **`_tree_reading` / `_why_it_stays`.** These decide whether a tree may go. They read:
  - modified tracked files;
  - untracked files, using `WT.dirty_paths`, so a session's own links to ignored data, and the dispatcher's linked
    paths, stay clean;
  - whether the tree's HEAD is on its recorded branch.

  A tree stays when a tracked file is modified, when its branch does not resolve, or when its HEAD is not on its
  branch. The last check is new. `git worktree remove` loses no commit only while a ref keeps every commit HEAD
  holds, so a detached commit in the tree keeps the tree.
- **`_live_trees`.** A tree stays when a per-worktree lease names it and either:
  - the lease's holder is alive (`D.worktree_holder_alive`, the same test the reap uses), or
  - its recorded `pgid` or `session_pgid` still answers `os.killpg(pgid, 0)`.

  A lease whose `pid` is the sweeping process is ignored (see "Full suite, round 1").
- **`sweep` (merged).** Ancestry no longer keeps the tree. The record:
  - keeps `branch_kept: true`, because the merged sweep never deletes a branch (FRICTION-002 Part B step 3);
  - adds `branch_in_main`, which only reports ancestry;
  - adds `discarded_untracked`.

  Untracked files no longer keep a merged tree. They are named in the record and discarded.
- **`sweep_stale_kept`.** For an ended task (`TERMINAL_KEPT_STATES`), a commit beyond main no longer keeps the tree.
  - The branch goes through `git branch -d`, which refuses a branch main does not contain, so the branch is kept and
    `branch_kept`/`branch_delete_error` say so. `-D` is never used.
  - The record adds `commits_beyond_main`.
  - A redriven task (`proposed`, `accepted`) keeps today's rule: a commit beyond main or an untracked file keeps its
    tree.
- **`dry_run`.** Both sweeps take `dry_run=False`. With it set they:
  - return the records they would write, each marked `dry_run: true`;
  - print `sweep: would remove ...`;
  - remove, delete and record nothing.

  For the stale sweep, `branch_kept` is then read as ancestry of main.

**Decision.** AD-034 ADDENDUM 26
(`docs/design/AD-034_ADDENDUM_26_a_finished_tasks_worktree_is_removed_whatever_its_branchs_ancestry_and_only_git_branch_d_deletes_the_branch.md`)
holds rule AD-034-R54. It is registered as an accept record:
`docs/decisions/register/pending/00001_eab4156dd8cffa8a_seldon-ad-034-r54_accept.yaml`, decided by `cc:d0cedd1b`.
`seldon decision check` reports `register: clean`.

ADDENDUM 02's sweep rule was never given a register label; its own **Amends:** line explains why. So "an amendment
anchored at AD-034 ADDENDUM 02" is recorded as follows:
- the new rule R54;
- a note that amends ADDENDUM 02 section 2 in place, the same way ADDENDUM 02 amended ADDENDUM 01.

The prior art is named in the note:
- `git worktree remove` (git-worktree(1));
- `git branch -d` against `-D` (git-branch(1));
- GitHub's head-branch auto-delete, keyed to the recorded merge.

The note lives in `docs/design/`, where every AD-034 addendum lives. That is outside the task's **Touches:** list,
which names `docs/decisions/`.

**Tests.** `tests/test_sel112_sweep_keeps_the_branch.py` has 19 tests. Each plants worktrees in a temporary repository,
appends the dispatcher's records, and patches `S._state_of` with a table of states.

The trees that go, with the branch kept at the same tip:
- a merged task whose branch main does not contain, with an untracked and an ignored file;
- an R30 `finished_by: "pass"` merge;
- `completed`, `superseded` and `withdrawn` kept trees with a commit beyond main (`-d` refuses, so the branch stays).

The cases where `-d` deletes the branch:
- an ended task whose branch main contains;
- a redriven task's empty tree.

The trees that stay:
- a modified tracked file (both sweeps);
- `in_progress` and `blocked` tasks;
- a redriven `proposed`/`accepted` task with an untracked file, or with a commit beyond main;
- an operator's unrecorded tree;
- a HEAD that has left its branch;
- a live lease (another process's PID);
- a live recorded session process group. It is swept once the group is gone.

Leases that do not hold a tree:
- a dead lease;
- the caller's own lease.

Dry run: both sweeps report and change nothing.

Red first: before the change, 8 of the then-18 tests failed. The ancestry cases kept their trees, and `dry_run` was
unknown.

**Changed tests.**
- `tests/test_disp002_allow.py::test_a_kept_branch_with_a_commit_beyond_main_is_never_removed` encoded the old rule.
  It is now `..._is_never_deleted`: the superseded task's tree goes and its branch stays at its tip.
- `tests/fixtures/dispatch_serial_transcript.txt` was re-recorded with `SELDON_RECORD_SERIAL_TRANSCRIPT=1`. The only
  changed line is the `worktree_removed` payload, which gains `branch_in_main` and `discarded_untracked`.

### Full suite, round 1: the merging supervisor's own lease

The first full run (`-n 6`, 28.5 min) ended 4953 passed and 1 failed:
`tests/test_dispatch_parallel.py::test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge` found a merged
task's tree still on disk.

The cause: `_finish_merged` → `sweep_after_merge` → `sweep` runs inside the supervisor that holds the merged task's
lease. That lease (`pid` = the supervisor) read as a live holder.

The fix: a lease whose `pid` is the sweeping process is left out. That holder is the caller, finishing the task after
its session ended; `session_pgid` is dropped before the finish. I wrote the regression test
(`test_the_callers_own_lease_does_not_hold_its_tree`) and saw it fail before the fix. The live-lease test now uses a
child process's PID.

### Step 4: dry run against seldon's primary checkout

The script is `scripts/sel112_sweep_dry_run.py`, run with the branch's code via `PYTHONPATH` against
`$SELDON_PRIMARY_CHECKOUT` and the live graph. Its evidence is `docs/evidence/sel112/dry_run_seldon.json`. It removed
nothing, and I did not run `seldon dispatch once`.

| reading | value |
|---|---|
| trees the new rule would remove | **18**, all from `sweep_stale_kept` (14 `completed`, 4 `superseded`) |
| GB they hold (`du -sk`) | **1.42 GB** |
| branches kept (commits beyond main; `-d` would refuse) | 18 of 18 |
| trees from `sweep` (merged) | 0 (every merged tree on disk was already removed) |
| worktrees `git worktree list` names (excluding the primary) | 23, 1.81 GB |

Five trees stay:
- `2026-10-19_DISP-001_worktree_name_capped` (superseded, with four modified tracked files);
- `fancy-plotting-kernighan`, `sq096-pass-ledger-fork` and `zesty-booping-garden` (no terminal dispatcher record, or
  an open task);
- this session's own tree.

Release clones under `SELDON_RELEASES_HOME` are not counted.

## Acceptance

- `check: pytest tests/test_sel112_sweep_keeps_the_branch.py -q`: 19 passed.
- `check: grep -q branch_kept seldon/commands/dispatch_worktree.py`: passes.
- Full suite on the final branch (`python -m dotenv -f .env run -- python -m pytest tests/ -q -n 6`, branch code on
  `PYTHONPATH`): **4955 passed, 8 skipped, 0 failed** in 1801 s.
- `pyflakes` is clean on the changed files.

## Not done, by the task's rules

- I removed no worktree and deleted no branch by hand. The dispatcher's next pass applies R54 to seldon's 18 trees.
- No branch is deleted with `-D`. The 18 branches above stay as the record of work that may not be on main. How
  branches whose work landed by patch are retired is left to a later task.
- I wrote no `for_operator` item.

## Follow-ups

- **factory and the other consumers.** Their 56 trees go at their own dispatcher's next pass, once they run a release
  that includes this merge. A consumer that pins a release must repin first (SEL-114).
- **Branch retirement.** `git cherry main <branch>` (patch-id equivalence) would tell a rebased branch's commits from
  unlanded ones. It was not used here because SEL-105 measured it at over 120 s across 21 trees, and the task permits
  only `-d`.

## For factory

**Title:** read SEL-112's answer to filing dd54e2e6: a finished task's worktree is swept whatever its branch's ancestry
**Spend:** est. 0.1M tokens. Basis: one zero-token script factory already has (`scripts/disk_where.py`) and one RESULT; no model calls of its own.
**Parts:** A 1.00.

The filing asked when a kept or finished worktree is removed, by whom, and what test says its work is safe to drop
when a rebase leaves its branch tip off main's history. SEL-112 answered it in seldon's dispatcher (AD-034-R54): for
a task that is `completed`, `superseded` or `withdrawn`, or recorded `merged`, the repository's own dispatcher removes
the worktree directory at the start of a pass when no tracked file in it is modified, whatever the branch's ancestry.
The branch is deleted only when `git branch -d` accepts it and is otherwise kept (`branch_kept: true` on the
`worktree_removed` record). Untracked and ignored files it discards are named on that record. A redriven task
(`proposed`, `accepted`), an `in_progress` or `blocked` task, a tree a live lease or process names, and a tree no
dispatcher record names all stay. The rule runs in every consumer through the seldon release its console script runs
(`seldon release status`, `current`), so factory changes no file or setting for it and has no repin step.

Steps:

0. Check that the rule is in the release factory runs: `python -m seldon release status` names `current`, and
   `grep -q branch_in_main ~/.seldon/releases/current/seldon/commands/dispatch_worktree.py` passes. If it does not,
   stop and say so in the RESULT: the rule has not reached factory yet.
1. Re-run `scripts/disk_where.py` (zero tokens) and put its table beside FAC-122R's (`docs/evidence/fac122/where.md`)
   in this task's evidence: worktrees and GB per repository then and now.
2. For each worktree still on disk under any portfolio repository's `.claude/worktrees/`, give the reason it stays
   from the record: its task's state, a live lease or process, a modified tracked file, or no dispatcher record (an
   operator's tree). Count the `worktree_removed` events with `branch_kept: true` written since SEL-112 merged.
3. Remove no worktree and delete no branch by hand. A tree that stays for a reason the rule above does not name is a
   finding for seldon: file it with `seldon cc file`, not a fix here.

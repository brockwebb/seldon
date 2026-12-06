# RESULT: SEL-153. The dispatcher's record commits now wait for a held index, as a filing's commit has since SEL-149

**Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-05_SEL-153_…_since_sel149.md`. There were no addenda.
**Recall used:** seldon:AD-038-R1. It names the dispatcher's record commits (`commit_paths`) as the writer that needed
to change. AD-038-R20 and the SEL-146/SEL-092 hits were read but did not change the approach.

## Part A: what was built

**The test came first and was red** (`tests/test_sel153_the_dispatchers_record_commits_wait_for_a_held_index.py`,
run on the base `895e8dc4`: 4 failed, 1 passed). It plants the second writer the way SEL-149 does (it imports SEL-149's
`_Planted` and wraps `dispatch.git`): `<git dir>/index.lock` is written as soon as the record's `git add` returns, so
git itself refuses the next write. On the base code:

- **Reproduction** (lock held for 0.6 s): `git_commit_failed`, `index.lock': File exists`, and the tree was left
  `M  seldon_events.jsonl`, which means **staged**. The `git reset` after the refused commit met the lock as well.
  That is the state SEL-149 found on the filer's side.
- **Deletion** (`rm --cached` with the lock held when the call starts): `git_add_failed` at once.
- **Bound**: one commit try, with no wait.
- **Malformed bound**: not read at all.
- **Not the lock** (a pre-commit hook refuses): passed on the base code, as it should. The fix must not change it.

**The fix** (`seldon/core/dispatch.py`, `commit_paths`). Four git writes now go through
`filing.git_index_waiting`: the add (`stage`'s `git add -- <paths>`), the `rm --cached`, the commit, and the
unstage after a refused commit. The bound is the project's `filings.index_lock_wait_s`, read through
`filing.settings`, so it is one bound for both writers of an index, with the same default (30 s) and the same refusal
of a malformed value. A new 4-line `_project_config(project_dir)` reads `seldon.yaml`, or returns `{}` when there is
none. `filing` is imported inside the function because `filing` already imports `dispatch` at its top. No caller
changed. Every call site of `dispatch.commit_paths` (eleven in `seldon/`, plus `reconcile`'s default committer) gets
the wait.

**Open, not built (outside this task's Touches):** `commands/dispatch_worktree.py` `commit_paths_on_main` commits
gate evidence on the primary checkout with plain `WT.git` add and commit, so it does not wait for a held index. If it
meets a filer's lock, it fails the same way the record commit did. It reports `git_failed` on stderr, and the next
pass names the file as c7 dirt. `project_new.commit_paths` is a third committer, but it runs only when a project is
created. Routing `commit_paths_on_main` through `filing.git_index_waiting` would be the same change as this one.

**One step goes past the letter of step 2: the unstage.** Step 2 names `stage`, `rm --cached` and `commit`. The
`git reset` after a refused commit also writes the index. If it is not routed through the wait, a commit that gives up
on the lock leaves the paths **staged**, which is the exact state SEL-149 removed on the filer's side (its unstage
waits, `cc._commit_registered_file`). The planted test reproduced it here on the base code. Routing the reset is the
same one-call change, so it was made, and the bound test pins it: the store ends ` M` (modified), never `M ` (staged).

**What was not done** (per the task): record commits do not take the filing lock, and no refusal or gate was added.

## Checks

- `python -m pytest tests/test_sel153_the_dispatchers_record_commits_wait_for_a_held_index.py -q -p no:cacheprovider`:
  5 passed (red on the base: 4 failed, 1 passed).
- The 48 test files that touch `commit_paths`, its callers, reconcile or SEL-149: 1047 passed, 1 failed. The one
  failure was `test_a_project_with_no_dispatch_block_is_left_alone`, which fails whenever the worktree has
  uncommitted changes (a known trap). After the commit it passed (17/17 in its file).
- Full suite at `306407d5` (`python -m dotenv -f .env run -- python -m pytest tests/ -q -n 8`): 5467 passed, 8 skipped, 0 failed, in 29 min 55 s.

## Spend

82,014 tokens at Part A's boundary (part_complete d1ad3ae7, wall 2,464 s) against an estimate of 0.4M: about 21 percent of the estimate, below the build reference median (215k).

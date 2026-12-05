# SEL-153: the dispatcher's record commits wait for a held index, as a filing's commit does since SEL-149

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-05. **Authored by:** SEL-149's session, under SEL-149 Part B ("if the dispatcher's own commits are the unlocked writer, name the smallest change that makes the two writers take turns ... otherwise file it").
**Governing:** AD-038-R1 (the dispatcher commits its own record) and AD-038-R20 (the filing lock covers the pass's reading of the tree, not its launch). Prior art: SEL-149 (`cc_tasks/2026-12-05_SEL-149_a_filing_whose_commit_did_not_happen_leaves_no_registered_uncommitted_file_and_the_cause_of_factorys_dirty_tree_of_2026_12_05_is_confirmed_first.md`, its `docs/evidence/sel149/cause.md`), which built `filing.git_index_waiting` for the filer's side; git's `lockfile.c` timeout backoff, which it follows.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.4M tokens. Basis: the build reference class (median actual 215k, 80th percentile 341k); one function in one module and its planted-case test, reusing SEL-149's helper and its planted second writer.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/dispatch.py, tests/test_sel153_the_dispatchers_record_commits_wait_for_a_held_index.py
**Failure class:** kind:refused:dirty_tree | seen before: 1 (seldon:SEL-149) | cause: the dispatcher's record commit (`core/dispatch.py` `commit_paths`) fails at once on an `index.lock` another git writer holds (factory `logs/seldon_dispatch.log` line 9775, `git_add_failed`), so its lines stay in the tracked store until the next pass | change: removes the cause

## Why

SEL-149 found that two git writers share a project's index: a filer (`seldon cc file`, `seldon cc register`) and the
dispatcher, whose launch and finish record commits run after the pass has released the filing lock
(`commands/dispatch.py`, `_release_filing` before `_launch*`). SEL-149 made the filer's add, commit and unstage wait
for a held index (`filing.git_index_waiting`, bounded by `filings.index_lock_wait_s`). The dispatcher's side does
not wait. On factory a record commit failed `git_add_failed` on `index.lock` (dispatch log line 9775). Its lines then
stay in the tracked store, and the reconciler commits them on a later pass. A project whose store is still tracked in
its tree (factory, until its AD-040 cut-over) can be refused for a pass in between.

## Part A

1. Write the test first, in the file named in Touches, and see it red. It plants a second writer that holds
   `<git dir>/index.lock` when `commit_paths`'s stage returns (SEL-149's `_Planted`). Then `commit_paths` commits
   once the lock is gone, within `filings.index_lock_wait_s`, and returns at once on a failure that is not the lock.
2. Route `commit_paths`'s `stage`, `rm --cached` and `commit` through `filing.git_index_waiting` with that bound.
   Change nothing else.

Acceptance:
- `check: python -m pytest tests/test_sel153_the_dispatchers_record_commits_wait_for_a_held_index.py -q -p no:cacheprovider` passes.

## What not to do

- Do not make record commits take the filing lock. A filing holds it for about 65 s (SEL-149 `lock_hold.txt`), and
  every launch would wait behind it.
- Do not add a refusal or a gate.

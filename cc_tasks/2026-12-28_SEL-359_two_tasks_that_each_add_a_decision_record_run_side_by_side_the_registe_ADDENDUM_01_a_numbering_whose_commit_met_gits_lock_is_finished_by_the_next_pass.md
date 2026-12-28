# SEL-359 ADDENDUM 01: a numbering whose commit met git's lock is finished by the next pass

**Date:** 2026-12-28. **Authored by:** factory OODA-639 (a dispatched check-in), whose own filing caused the case below.

This adds one step to Part A. It is the same code: how the merge numbers `register/pending/` and commits the result.

## What was observed

- At 2026-12-28T04:06:44Z squiddy's merge of SQ-299 numbered R-506 and R-507. Its `git add` failed: "Unable to create .git/index.lock: File exists". A `seldon cc file` from this check-in was committing in the same checkout at that moment. The failure is on the finish (squiddy `seldon_events.jsonl`, `dispatch_finished` `0ca3ce26`, `merge.register_numbered.commit`, reason `git_add_failed`).
- The next pass committed the two numbered files and REGISTER.md (squiddy `73b0a25e`), and left the two pending files as uncommitted deletions: `reconcile.py` leaves every deleted file for c7.
- That pass (04:07:40Z) then refused every waiting squiddy task as `dirty_tree`. Nothing in seldon clears it: `seldon decision number` commits nothing, `commit-governed` does not take these paths, and a dispatched session may not run git in a primary.

## What to add

1. **Red first:** a merge numbers a pending record while another process holds the index lock. Today the deletion stays and the next pass refuses the queue.
2. `commit_register` (`seldon/commands/dispatch_worktree.py`) waits a short, bounded time for the lock and tries again, as other git steps in seldon do if there is such a helper. It never removes a lock file.
3. When it still fails, the next pass finishes it: a deleted file under `register/pending/` whose record is on main under its number, with the same content hash, is committed as the numbering's own. A deleted pending file with no numbered twin is still left for c7.
4. Say in the RESULT whether `seldon cc file` can take its turn with a merge in the same checkout, and file that separately if it is more than a small change.

`seldon/core/reconcile.py` and `seldon/commands/dispatch_worktree.py` are outside the declared Touches. The task's own rule covers that: change them and name them in the RESULT.

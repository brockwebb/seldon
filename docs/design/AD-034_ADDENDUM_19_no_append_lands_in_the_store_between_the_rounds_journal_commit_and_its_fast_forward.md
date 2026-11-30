# AD-034 ADDENDUM 19: no append lands in the event store between the merge round's journal commit and its fast-forward

**Date:** 2026-11-30. **Status:** Accepted. Ruled and implemented by SEL-078
(`cc_tasks/2026-11-30_SEL-078_the_parallel_union_merge_test_stops_failing_under_load_so_finished_work_is_not_kept_off_main_by_it.md`,
task `dec54b2d`). The task's rule is that a fix needing a decision none holds gets an addendum with its prior art and a
register record.
**Amends:** AD-034's merge round (decision 3), the step under the lease that AD-034-R19 (ADDENDUM 09) defined: commit
every journal, then fast-forward. **New:** AD-034-R43.
**Code:** `seldon/core/events.py` (`store_lock`, `append_text`, `append_events`); `seldon/core/kept_events.py`
(`append_raw`); `seldon/commands/dispatch_worktree.py` (`_merge`).
**Tests:** `tests/test_sel078_store_lock.py` (its merge test is red on main `518e4aa`:
`docs/evidence/sel078/red_merge_window_on_main_518e4aa.txt`).

## 1. Evidence

1. **One test, red on main for weeks.** `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`
   was recorded failing on main by SEL-047, SEL-049, SEL-060, SEL-065 and SEL-068, and it blocked SEL-074's merge
   `regate_red` on 2026-11-30. Each time task `a` ended `merge_blocked`, `main_kept_moving`, after three attempts.
2. **Measured here on main `518e4aa`, under load.** 11 of 16 runs failed (4 at a time beside 6 CPU burners, load
   32 to 49; `docs/evidence/sel078/main_under_load.txt`).
3. **What each attempt met.** A copy of main that prints each round's outcome failed 6 of 8 runs under the same load
   (`docs/evidence/sel078/instrumented_attempts.txt`). Every failing run reads the same way: attempts 1 and 2 were
   refused the fast-forward (`ff_refused`), git saying "Your local changes to the following files would be overwritten
   by merge: seldon_events.jsonl"; attempt 3 found b merged (`main_kept_moving`, `cc_tasks/b_RESULT.md`). The last
   reason is the only one the record keeps, so the block named the wrong cause.
4. **Where the modification came from.** In the round, under the pass lease, `_record_journals` committed the store,
   and before `git merge --ff-only` ran, task b's supervisor appended to the same file without the lease (its
   `dispatch_worktree_named`, its merge gate's `gate_run`). Task a's branch appended to the store too, so git would not
   overwrite the modified file. Main's reflog in a failing run shows those lines committed by a's next round
   (`record: dispatch_worktree_named 0cf62e13`, `record: gate_run 0cf62e13`). The lease does not keep them out: it is
   taken by merges and passes, not by every writer of the store.
5. **A real dispatcher meets it.** Parallel worktree tasks, a station, and sessions writing to the primary's store
   (FRICTION-001) all append without the lease. The window is short, but the load that stretches it is the gate's own
   (`-n 6`), and each lost round costs a re-gate.

## 2. Prior art

This task's Network line is `none`. The external items are cited from memory and were not fetched.

### External

- **Mutual exclusion over a critical section** (E. W. Dijkstra, "Solution of a problem in concurrent programming
  control", CACM 8(9), 1965). The commit and the fast-forward are one critical section on the store. Every writer
  must exclude itself from it, not only the writers that take the lease.
- **POSIX advisory file locking** (`flock(2)` in BSD and Linux, and `fcntl(2)` record locks in IEEE Std 1003.1). An
  exclusive lock that every cooperating writer takes is held by the descriptor. The kernel drops it when the holder
  dies, so a crashed round cannot strand it.
- **Re-checking the lock after a file is replaced.** A path's file can be unlinked and created again while a waiter
  blocks on it, and git's checkout does exactly that. The standard answer is to compare `fstat` of the locked
  descriptor with `stat` of the path once the lock is granted, and to retry on the new file when the two differ.
  Adopted as is, so no line goes to an unlinked inode.

### Internal

- AD-034-R8 (`docs/decisions/register/00212_seldon-ad-034-r8_accept.yaml`): a shared file is appended under its own
  flock (`worktree.locked`, from ai-readiness-kg's spend guard DD-022), and the pass commits it under that flock.
  This applies the same discipline to the event store.
- AD-034-R19 (ADDENDUM 09, HB-155): every journal is committed before the fast-forward. That ruling covers what is
  dirty at the moment of the commit. This one covers what lands after it.
- **ADDENDUM 11, evidence 3** (HB-189): the round refused its own fast-forward over the store, by its own append.
  That was a different writer, the same window.
- internal receipt: query "flock" | repo seldon@518e4aa20fde944eeb24fcb4c87d5ea71f0aba6e | hits docs/decisions/register/00212_seldon-ad-034-r8_accept.yaml:10, docs/decisions/register/00213_seldon-ad-034-r9_accept.yaml:17, docs/decisions/register/00303_seldon-ad-035-r13_accept.yaml:30
- internal receipt: query "ff_refused" | repo seldon@518e4aa20fde944eeb24fcb4c87d5ea71f0aba6e | hits docs/design/AD-034_ADDENDUM_09_every_journal_is_committed_before_the_fast_forward_and_a_block_names_the_files_git_named.md:16, docs/design/AD-034_ADDENDUM_11_a_stopped_session_is_never_merged_and_the_round_cannot_refuse_itself.md:35

### Departed from

- **Retrying the fast-forward until git accepts it.** This is not adopted. A retry loop narrows the window but does
  not close it, and the task forbids retried-until-green.
- **Locking every journal class.** This is not adopted. The prior-art verdict ledger is written through squiddy's
  single write path, which seldon does not own, so a lock there would be one-sided. Those journals keep AD-034-R19 as
  it was. The event store is the journal every concurrent process writes, and the one measured.

## 3. Rulings

- **AD-034-R43. Every append to the event store takes an exclusive lock on the store file, and the merge round holds that lock from its journal commit through its fast-forward, so no line lands in between.**
  The lock is `events.store_lock`, a `flock` on the store itself, re-taken on the new file if the path was replaced
  while the writer waited. `append_events` and the kept-events reconcile's `append_raw` take it. It is re-entrant in
  the holding process, so the round's own appends do not wait on it. The round releases it right after the
  fast-forward, and before any block it records, because the finish that follows commits, notifies and pushes, and a
  process those steps start must be able to append.

## 4. What this does not change

The round's attempts, its housekeeping test and its blocks are unchanged. A merge that really moved main is still
`main_kept_moving`. An append made while the round holds the lock waits for the fast-forward (a commit, a rebase and
a register check), then lands, and the next record commits it. AD-034-R42 (ADDENDUM 16) is unaffected. It answers a
re-gate that is red because main's own suite is red. This addendum removes one red that had kept main's suite from
passing on its own.

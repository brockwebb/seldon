# AD-034 ADDENDUM 57: a finish gives the lock back before it removes its tree

**Date:** 2026-12-25. **Status:** Accepted. Decided in the task that builds it, SEL-313
(`cc_tasks/2026-12-25_SEL-313_a_finish_gives_the_dispatch_lock_back_before_it_removes_the_merged_tre.md`). The operator may
override it afterwards.
**Adds:** AD-034-R76.
**Amends:** FRICTION-002 Part B step 4 (ADDENDUM 01) and AD-034-R68 (ADDENDUM 48), in when a supervisor's finish removes the
merged tree and the launch's scratch folder. What may be removed is unchanged.
**Reads, does not amend:** AD-034-R5 and R6 (the merge under the pass lease); AD-034-R54 (what keeps a tree); AD-037-R29 (a
merge of the running code leaves the sweep to the next pass); AD-038-R1 (a pass commits lines written without the lease).
**Code:** `seldon/commands/dispatch_worktree.py` (`sweep_after_merge`, `remove_after_release`, `sweep`, `sweep_scratch`,
`dispatch_supervise`); `seldon/core/dispatch.py` (`claim_removal`, `removal_claimed`, `release_removal`,
`forget_dead_removals`).
**Tests:** `tests/test_a_finish_gives_the_lock_back_before_it_removes_the_merged_tree.py`.
**Evidence:** `docs/evidence/lock_back_before_removal/` (`read.md`, `red.txt`, `trial.md`); `docs/evidence/diag014/`.

## 1. Why

A finish removed the merged tree and the launch's scratch folder while it held the one lock every launch needs. On 2026-12-25
factory's finishes held it for a median of 147 s, and the removals were most of that. The slot was free from the finish's record
on, and no pass could fill it (seldon DIAG-014).

## 2. Prior art

### External

- **A short critical section**: a lock is held over the shared state it guards and no longer. *Followed.* From memory, not from
  a held text; requires verification. Factory's Library answered 0 works for it (`docs/evidence/diag014/library_finds.txt`).
- saved receipt: 26156eae4034f28f

  By the lines the search printed, no row is about how long to hold a lock.

### Internal

- AD-037-R29: after a merge of the running code the tree already outlives the finish's hold, and the next pass removes it.
  *Followed:* a tree on disk stops no launch. *Departed from* in who removes it: a pass would do so under the same lock.
- SEL-276 (ADDENDUM 46): a pass's own merges moved out from under the filing lock, for the same reason. *Followed.*
- SEL-296: a finish asks for the next pass. *Followed:* it now asks before the removals, or the wait would remain.
- saved receipt: 44338c645bec6ca9

## 3. Ruling

- <a id="AD-034-R76"></a>**AD-034-R76. A supervisor's finish gives the pass lease back before it removes the merged tree and the launch's scratch folder.** Under the lease it completes, records, notifies, commits and pushes as before, and it claims the two removals: a file for the launch beside the worktree leases, held by `flock`. Then it gives back the pass lease and the worktree's lease, asks for the next pass, and removes the two by the sweeps' own tests, its own launch's only. A pass that meets a claimed tree or folder leaves it. When the finish dies, the kernel drops the claim, and the next pass removes what is left. A pass that merges, and the finish of a session the pass itself held, remove under their own lease as before. A merge that changed the code the finish runs still leaves both to the next pass (AD-037-R29).

## 4. What follows from it

- **Why a claim of its own.** The worktree's lease could have said the same, but it also holds a check-in's slot, a disk
  reserve and the name a second launch of the task needs. Held for minutes more, it would have kept those.
- **The removal records are written without the lease.** Where the event store is in the tree they would leave it modified,
  and nothing would be eligible. The finish commits them when nobody holds the lease and does not take it, so it turns no
  pass away. Otherwise the pass that holds it, or the next one, does (AD-038-R1). The next push carries them.
- **Seldon gains least.** Most of its merges change `seldon/`, so the next pass removes those trees, under its own lease.
- **Nothing is limited or configured.** What made the removals slow is the machine's load, which is not this ruling's.

## 5. What to watch

`merge_lock` holds in factory's `.seldon/lock_journal.jsonl`, median and 80th percentile for each day
(`docs/evidence/diag014/tools/lease_holds.py`, `segments.py`). Predicted for a day loaded like 2026-12-25: 33 s and 58 s, against
147 s and 257 s.

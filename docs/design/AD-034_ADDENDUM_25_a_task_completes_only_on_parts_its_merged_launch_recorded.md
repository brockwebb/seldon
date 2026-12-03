# AD-034 ADDENDUM 25: a task completes only on Parts its merged launch recorded

**Date:** 2026-12-03. **Status:** Accepted. Decided by SEL-111
(`cc_tasks/2026-12-02_SEL-111_a_task_completes_only_on_parts_its_merged_launch_recorded_and_a_return_closes_its_filings_at_the_merge.md`
and its ADDENDUM 01), from SEL-105's ruling on factory filing `3cbec494` (`docs/evidence/sel105/rulings.md`).
**Amends:** AD-034-R41 (the dispatcher's own completion after a merge). **Reads, does not amend:** AD-037-R6 (c)
(station (c)'s `part_complete`), AD-037-R30 (the pass lands a dead supervisor's green branch), FRICTION-002 (the
Stop gate).
**Code:** `seldon/core/stations.py` (`parts_in_merge`, `LANDED_OUTCOMES`), `seldon/commands/dispatch_worktree.py`
(`PARTS_NOT_IN_MERGE`, `parts_reading`, `_finish_merged`, `_finish_merged_parts_missing`).
**Tests:** `tests/test_sel111_completion_reads_the_merged_launch.py`.

## 1. Why

hazbrief-mcp HB-246 ran three rounds. Round one recorded `part_complete` on a branch that was kept and never merged.
Round three reset to main as told and committed only a RESULT saying "This tree holds none of the Parts' work"; it
recorded no `part_complete`, so its Stop gate had no Part's checks to run and passed, the merge landed one file, and
`_finish_merged` walked the task to `completed`. hazbrief-mcp's main holds none of the work.

## 2. Prior art

Two-phase commit (Gray and Reuter, *Transaction Processing: Concepts and Techniques*, 1993, ch. 7): a participant's
vote is not the commit. A `part_complete` recorded on a branch is a vote that the Part is done; the merge is the
commit. A completion claims that the Parts' work is on main, so it may count only the votes the commit carried.

## 3. Ruling

AD-034-R41 is amended (record `seldon:AD-034-R41`, an amend event). <a id="AD-034-R41-SEL-111"></a>Amendment 25.1:
the dispatcher's own completion after a merge also requires that every Part the task's `**Parts:**` header declares
has a `part_complete` either in the merging launch (from its `dispatch_launched` up to the task's next one) or in an
earlier launch whose branch landed (its `dispatch_finished` outcome is `merged`, `return_unfiled` or
`parts_not_in_merge`, or `git merge-base --is-ancestor` finds the branch the record names in main). When one is
missing, the merge stands and the task is blocked with the reason `parts_not_in_merge` naming the missing Parts; its
return is neither filed nor closed (AD-036 ADDENDUM 24). The merging launch is the one whose `child_session_id` is the
finish's; for a finish the pass made for a dead supervisor (`finished_by: pass`, AD-037-R30) that is the dead launch,
never the pass, which launched nothing. A task with no `**Parts:**` header, or one that does not parse, is not read.

## 4. What it does not do

- It does not refuse a merge: the merge keeps, and only the completion waits.
- It does not reopen HB-246 or hazbrief's filings (factory FAC-95 files landing that branch to hazbrief-mcp).
- A redrive is the fix: the next launch records the missing Parts, and the blocked round's Parts count because its
  finish says it landed.

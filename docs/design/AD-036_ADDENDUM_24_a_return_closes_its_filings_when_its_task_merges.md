# AD-036 ADDENDUM 24: a return closes its filings when its task merges

**Date:** 2026-12-03. **Status:** Accepted. Decided by SEL-111
(`cc_tasks/2026-12-02_SEL-111_a_task_completes_only_on_parts_its_merged_launch_recorded_and_a_return_closes_its_filings_at_the_merge.md`
Part B and its ADDENDUM 01 item 3), from SEL-105's ruling on factory filing `3cbec494`
(`docs/evidence/sel105/rulings.md`).
**Amends:** AD-036-R17 (a filing closes when its return is filed). **Reads, does not amend:** AD-036-R16 (the return
itself is written and registered in the consumer as before), AD-036-R35 (a return filed before its answer finishes
waits on it), AD-034-R41 as amended by AD-034 ADDENDUM 25.
**Code:** `seldon/core/returns.py` (`FILINGS_CLOSE_AT_MERGE`, `work_on_main`, `_close_or_defer`, `close_at_merge`),
`seldon/commands/dispatch_worktree.py` (`_file_return_at_merge`).
**Tests:** `tests/test_sel111_return_closes_at_merge.py`.

## 1. Why

hazbrief-mcp HB-246 round one ran `seldon cc return` from its worktree. `returns._close_each` walked three factory
filings to `completed` at once, while the work sat on a branch that was kept and never merged. One task, three
filings and a return all closed; hazbrief-mcp's main holds none of the work.

## 2. Prior art

Two-phase commit (Gray and Reuter, *Transaction Processing: Concepts and Techniques*, 1993, ch. 7): the return is a
participant's vote, the merge is the commit. AD-036-R35 already applied the same reading on the consumer's side (a
return filed before its answering task finishes waits on that task); this applies it to the producer's own graph.

## 3. Ruling

AD-036-R17 is amended (record `seldon:AD-036-R17`, an amend event). <a id="AD-036-R17-SEL-111"></a>Amendment 24.1:
a filing in the producer's graph closes when its return is filed **and** the answering task's work is on main. The
work is on main when the return is written from the producer's main branch (an in-place task, or the dispatcher's
own finish after the fast-forward), when the answering task is `completed` or `verified`, or when it is
`in_progress` and its last `dispatch_finished` says `merged`. Otherwise `seldon cc return` writes and registers the
return as before, records the filings on the answering task (`answers_external`), closes none, and says
`filings_close_at_merge`. At the task's merge, the dispatcher's finish (`_file_return_at_merge`, `filed_by_session`,
the same path for the pass's AD-037-R30 landing) closes them, recording `closed_by_return` and `closed_by_task`
(SEL-082). The closing is idempotent: a filing already closed is reported, not walked twice. A closing that fails at
the merge does not undo the filed return: it is recorded on the finish (`close_error`) and said, and `seldon cc
return <task>` run on main closes them.

# SEL-111: a task completes only on Parts the merged launch recorded, and a return closes its filings at the merge

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** SEL-105 (seldon's rulings on seven waiting filings), ruling on filing `3cbec494`.
**Answers:** seldon:2026-11-29_filing_from_factory_a_task_completes_and_its_filings_close_while_its_work_is_only_on_a_kept_branch
**Filing answered:** `3cbec494`, `cc_tasks/2026-11-29_filing_from_factory_a_task_completes_and_its_filings_close_while_its_work_is_only_on_a_kept_branch.md`.
**Governing:** AD-034-R41 (the dispatcher's completion passes the guard on the merge it made, `completion={"by": "merge"}`); AD-036-R16 and R17 (a return closes the filings it answers); AD-037-R6 (c) (station (c) reads `part_complete`); FRICTION-002 (the Stop gate). The ruling, from SEL-105 (`docs/evidence/sel105/rulings.md`): **yes to both of the filing's questions.** A completion is a claim that the Parts' work is on main, so the launch whose branch merged must have recorded the Parts; a filing is answered when its answer is on main, so a return filed from an unmerged branch leaves its filings open until that branch merges. Prior art: two-phase commit's rule that a participant's vote is not the commit (Gray and Reuter, *Transaction Processing*, 1993, ch. 7): the return and the `part_complete` are votes, the merge is the commit.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.6M tokens. Basis: the build reference class (377 tasks, 2026-12-03) has actual median 226k and 80th percentile 351k; this has two Parts, so above the 80th percentile. Also measured with `stations.session_tokens` on seldon's dispatch logs: sel_083 (dispatcher completion and holds) 0.23M, SEL-077 0.32M, SEL-084 0.36M over two sessions; two Parts in two modules (the merge finish and the return writer), each with a planted-case test against the event store and graph.
**Parts:** A 0.55, B 0.45.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/core/stations.py, seldon/core/returns.py, tests/test_sel111_completion_reads_the_merged_launch.py, tests/test_sel111_return_closes_at_merge.py, docs/decisions/

## Why

hazbrief-mcp HB-246 ran three rounds. Round three reset to main as told and committed only a RESULT saying "This tree
holds none of the Parts' work"; it recorded no `part_complete`. The Stop gate ran no check (no Part was declared
complete in that launch, so `stop_gate` had nothing to run and passed), the merge landed one file, and
`_finish_merged` walked the task to `completed`. Round one's `seldon cc return` had already closed three factory
filings through `returns._close_each` while its work sat on a kept branch. One task, three filings and a return all
closed; hazbrief-mcp's main holds none of the work.

## Part A: completion needs this launch's Parts

1. Write the test first (`tests/test_sel111_completion_reads_the_merged_launch.py`) and see it fail. Plant: a task
   with `**Parts:** A 1`, an earlier launch that recorded `part_complete --part A` on a branch that did not merge, and
   a later launch that merges with no `part_complete`. Assert the later merge does not walk the task to `completed`.
   Also plant the ordinary case (the merging launch recorded A, its checks passed) and assert it completes as before,
   and a task with no `**Parts:**` header and assert nothing changes for it.
2. In `_finish_merged` (or where it decides to complete), read the `part_complete` events since the merging launch's
   `dispatch_launched` (`stations.task_records(events, task_id, since)`, as `stop_gate` reads them). When the task
   declares Parts and some declared Part has none in this launch and none in any earlier launch whose branch is
   contained in main, do not complete it: leave it `blocked` with the reason `parts_not_in_merge`, naming the
   missing Parts, and keep the merge (the RESULT on main is a true record of what the round did). A Part recorded by
   an earlier launch counts only when that launch's branch tip is contained in main or its `dispatch_finished`
   outcome is `merged`.
3. Record the rule as an amendment anchored at AD-034-R41 in the decision register.

Acceptance:
- `check: pytest tests/test_sel111_completion_reads_the_merged_launch.py -q` passes.
- `check: grep -q parts_not_in_merge seldon/commands/dispatch_worktree.py` passes.

## Part B: a return closes its filings when its task merges

1. Write the test first (`tests/test_sel111_return_closes_at_merge.py`) and see it fail. Plant: an answering task
   `in_progress` in a worktree runs `write_return`; assert its filings are still open. Then its merge runs
   `file_return_at_merge` on the `filed_by_session` path; assert the filings are now `completed` with
   `closed_by_return` and `closed_by_task` set (SEL-082). Plant a return written when the answering task is already
   `completed` and assert it closes at once, as today.
2. In `returns.write_return`, when the answering task's state is not one that says its work is on main
   (`completed`, or `in_progress` with a `dispatch_finished` outcome `merged`), write and register the return as
   today but do not call `_close_each`; say so in its output (`filings_close_at_merge`). In
   `_file_return_at_merge`'s `filed_by_session` path, close the answered filings with `_close_each` (it is
   idempotent: a filing already closed is reported, not walked twice).
3. Record the rule as an amendment anchored at AD-036-R17 in the decision register.

Acceptance:
- `check: pytest tests/test_sel111_return_closes_at_merge.py -q` passes.
- `check: grep -q filings_close_at_merge seldon/core/returns.py` passes.

## What NOT to do

- Do not reopen HB-246 or hazbrief's filings; landing that kept branch is filed to hazbrief-mcp by factory FAC-95.
- Do not refuse a merge for missing Parts: the merge keeps; only the completion waits.
- Do not change the spend ceiling here; that is the zero-Spend filing, ruled separately in SEL-105.
- Write no `for_operator` item.

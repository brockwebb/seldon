# RESULT: SEL-111, a task completes only on Parts its merged launch recorded, and a return closes its filings at the merge

**Task:** SEL-111 (`835dbacc`). **Answers:** seldon:2026-11-29_filing_from_factory_a_task_completes_and_its_filings_close_while_its_work_is_only_on_a_kept_branch (filing `3cbec494`).
**Branch:** `worktree-mutable-wiggling-umbrella`, based on main at `4ee5d428`. **Commits:** `e9aca449` (Parts A and B,
both addenda and both register amendments), and this RESULT.
**Addenda:** ADDENDUM 01 (the pass's R30 landing of a dead supervisor's task goes through the same finish). Its three
amendments are done: the merging launch is read by the finish's `child_session_id`; the R30 landing with Part B
unrecorded is in the Part A test, and its control (every Part recorded, completes) is SEL-114's
`test_a_finished_task_whose_supervisor_died_is_landed_by_the_next_pass`, which runs through this finish; the Part B
test covers the R30 path once.

**Stop gate, round 1:** the Part A check ran past its computed limit (about 111 s; the file took 92 to 124 s). Each
real dispatcher pass costs about 10 s, so three controls were moved off real sessions:
- The ordinary and no-header controls became `parts_reading` readings on a real repository. The finish takes its new
  branch only when `missing` is non-empty.
- The R30 every-Part control is SEL-114's test, cited above.

The file now runs in 62.5 s. The HB-246, earlier-merged and R30-unrecorded scenarios still run real sessions.

Recall used: seldon:AD-034-R41, seldon:AD-036-R17, seldon:2026-12-01_SEL-082_ad034_addendum_19_gets_its_prior_art_verdict_from_held_work_so_sel081_which_it_governs_can_launch_RESULT

- AD-034-R41 is the rule Part A amends. Its completion `{"by": "merge"}` is unchanged; the Parts reading runs before it.
- AD-036-R17 is the rule Part B amends.
- SEL-082's `answers_external` and `closed_by_return`/`closed_by_task` shaped Part B. A deferred return records its
  filings on the task's `answers_external`, so the merge can close a filing added by `--answers`, which the task file
  does not name.
- AD-036-R16, AD-037-R6, FRICTION-002, SEL-077 and SEL-084 were read and did not change the approach.

Spend: 229,377 tokens at the Part B boundary (`seldon dispatch part-complete --part B`, wall 2,964 s), against the 0.6M estimate.

## What changed

### Part A: completion needs this launch's Parts (AD-034 ADDENDUM 25, amending AD-034-R41)

- `seldon/core/stations.py`: `parts_in_merge(events, task_id, child_session_id, parts, contained, branch)`. It is pure
  and returns `{declared, in_launch, earlier, missing, launch_child_session_id}`.
  - **The merging launch** is the `dispatch_launched` with the finish's `child_session_id`. Its window runs to the
    task's next launch. For a pass landing (`finished_by: pass`) this is the dead launch, never the pass (ADDENDUM 01
    item 1). If the launch's `dispatch_worktree_named` names a branch other than the finish's, the launch is not
    identified.
  - **An earlier launch's Part counts** only if that launch's finish outcome is in `LANDED_OUTCOMES` (`merged`,
    `return_unfiled`, `parts_not_in_merge`), or if `contained(branch)` finds the record's branch in main.
  - **If no merging launch is identified,** no Part counts as recorded by it (fail closed).
- `seldon/commands/dispatch_worktree.py`:
  - `parts_reading` reads the header (`parse_parts`). A task with no header, or a header that does not parse, gives
    `None`, and nothing changes for it.
  - `contained` is `git merge-base --is-ancestor refs/heads/<branch> <main>` on a branch that still exists.
  - `_finish_merged` runs the reading first, when the task is `in_progress`. If any Part is missing,
    `_finish_merged_parts_missing` keeps the merge, sets `dispatch_merge: merged`, and blocks the task with
    `dispatcher: parts_not_in_merge (merged): Part(s) <names> ...`. It writes a `dispatch_finished` with outcome
    `parts_not_in_merge` and the reading as `parts`, then notifies, sweeps and records. The return is neither written
    nor closed.
  - A merged finish now also carries `parts`.
  - The fix for a blocked task is a redrive. The blocked round's Parts then count, because its finish outcome says it
    landed (tested).

### Part B: a return closes its filings when its task merges (AD-036 ADDENDUM 24, amending AD-036-R17)

- `seldon/core/returns.py`:
  - `work_on_main` says whether the task's work is on main. It is true if the return is written from the producer's
    main branch, if the task is `completed`/`verified`, or if it is `in_progress` and its last `dispatch_finished` is
    `merged`.
  - On the `written` and `existing` paths, `write_return` now calls `_close_or_defer`. When the work is not on main,
    the function closes nothing. It records the filings on `answers_external`, says
    `filings_close_at_merge: filing(s) ... stay open until task ... merges`, and returns `filings_close_at_merge: True`.
  - `close_at_merge` resolves the header plus `answers_external` and finds the committed return. It then calls
    `_close_each`, which is idempotent.
- `seldon/commands/dispatch_worktree.py`: the `filed_by_session` path of `_file_return_at_merge` now calls
  `close_at_merge`.
  - If the closing fails, the return stays filed. The failure is recorded on the finish (`close_error`) and printed
    with the fix.
  - Where the dispatcher writes the return itself (the finish, in the primary on main), the filings close at once, as
    before.

**One reading beyond the task's words, decided and recorded here.** The task says "completed, or in_progress with a
merged finish" is work on main. I also count a return written on the producer's main branch. Without that, a hand
`seldon cc return` in the primary checkout for an in-place task would never close its filings: `cc complete` does not
close them, and only the dispatcher's finish calls `close_at_merge`. A commit on main is on main. A worktree
session's branch is never the main branch, so HB-246's shape still waits. The existing return tests (SEL-013R, 023,
074, 082) run on `main` and pass unchanged.

**Decision register:** pending records
`docs/decisions/register/pending/00001_5943dad19d4b8ef6_seldon-ad-034-r41_amend.yaml` and
`00002_ff4f9a6c07cb3577_seldon-ad-036-r17_amend.yaml` (amend, clause and text). The merge numbers them. Their receipts
are AD-034 ADDENDUM 25 line 28 and AD-036 ADDENDUM 24 line 28.

## Red, then green

- Both test files were written first and failed on missing names. They were then run against HEAD's code (an archive
  of `4ee5d428` with only the two constant names added), where 7 failed for the behaviour itself:
  - The HB-246 shape finished `merged` (`assert 'merged' == 'parts_not_in_merge'`).
  - The R30 landing with B unrecorded finished `merged`.
  - A worktree `write_return` closed its filing at once (`filing_closed: True`).
  - The other failures were the reading's unit test and the tests that depend on these.
- With the fix, all pass (6 and 6 now; 7 and 6 before the round-1 change above).

## For factory

**Title:** read SEL-111's two rulings and check FAC-95's own filings against them

**Nothing to build:** both of the filing's asks are answered yes and built in seldon. No factory file or setting
changes, and HB-246's kept branch stays with FAC-95, as the filing said.

1. **Completion and merged Parts.** Yes (AD-034 ADDENDUM 25). A task completes at its merge only if every declared
   Part has a `part_complete` in the launch whose branch merged, or in an earlier launch whose branch landed.
   Otherwise the merge stands, and the task is blocked `parts_not_in_merge`, naming the missing Parts. A redrive
   clears it. The same rule covers the pass's landing of a dead supervisor's task: it reads the dead launch, not
   the pass.
2. **Returns and kept branches.** Yes (AD-036 ADDENDUM 24). `seldon cc return` from an unmerged worktree still writes
   and registers the return. It closes no filing, and says `filings_close_at_merge`. The dispatcher's finish closes
   the filings when the task merges, recording `closed_by_return` and `closed_by_task`.

## Checks

- `pytest tests/test_sel111_completion_reads_the_merged_launch.py -q`: 6 passed, 62.5 s.
- `grep -q parts_not_in_merge seldon/commands/dispatch_worktree.py`: passes.
- `pytest tests/test_sel111_return_closes_at_merge.py -q`: 6 passed.
- `grep -q filings_close_at_merge seldon/core/returns.py`: passes.
- Full suite (`python -m pytest tests/ -q -p no:cacheprovider -n 6`, this worktree on `PYTHONPATH`, at `e9aca449`):
  4,937 passed, 8 skipped, 0 failed, in 1,726 s; `EXIT=0`.

## Not done, and follow-ups

- As the task says: HB-246 and hazbrief's filings are not reopened (factory FAC-95 owns landing that branch), the
  spend ceiling is unchanged, and no `for_operator` item was written.
- `D.held_remedy` has no branch of its own for `parts_not_in_merge`. Its default ("clear the cause, then `seldon
  dispatch redrive <id>`") is the right remedy, so none was added.
- `seldon cc complete` still does not close filings. A task completed by hand whose return was deferred closes them
  when `seldon cc return <task>` is re-run (the task is then `completed`). The dispatcher path, which every
  worktree task takes, closes them at the merge.

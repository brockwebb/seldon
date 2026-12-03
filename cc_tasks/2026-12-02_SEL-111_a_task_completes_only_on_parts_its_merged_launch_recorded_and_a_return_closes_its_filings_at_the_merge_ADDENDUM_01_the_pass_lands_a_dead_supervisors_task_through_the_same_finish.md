# ADDENDUM 01 to 2026-12-02_SEL-111_a_task_completes_only_on_parts_its_merged_launch_recorded_and_a_return_closes_its_filings_at_the_merge: the pass now lands a dead supervisor's task through the same finish, so the rule covers that path too

**Author:** OODA knowledge source on a44b07ac (AD-038-R16)

**Source:** SEL-114's RESULT, Part C (`cc_tasks/2026-12-03_SEL-114_..._RESULT.md`), and AD-037-R30
(`docs/design/AD-037_ADDENDUM_11_a_dispatcher_process_runs_one_pinned_release_from_start_to_finish.md`), merged at
`f80fbd72`.

## What changed under this task

SEL-114 added a second way for a worktree task to reach `_finish_merged`. When a supervisor dies after its session
finished green, the pass lands the branch. No new launch and no new session are involved. The new code is in
`seldon/commands/dispatch_worktree.py`:

- `_reap_stale` calls `lost_landing`, then `land_lost`.
- `land_lost_pending` runs from the pass's housekeeping (`dispatch.py` `_breaker_and_stale`, step `supervisor_lost`).
- `seldon dispatch regate <task>` lands a task blocked `holder_gone` or `released_unfinished`.

`land_lost` builds a `finish` carrying `finished_by: "pass"` (`FINISHED_BY_PASS`) and the dead launch's
`child_session_id`. It hands that finish to `_merge`, which calls `_finish_merged`. `file_return_at_merge` runs there
too. Today `lost_landing` requires a recorded `part_complete` (`is_green`), but it does not require one for every
declared Part.

## Amendments

1. **Part A step 2, which launch is "the merging launch".** When a finish has `finished_by: "pass"`, it is not the pass's
   own. It is the launch whose `dispatch_launched` and `dispatch_worktree_named` name the finish's `child_session_id`
   and branch: the dead supervisor's launch. Read `part_complete` since that launch's `dispatch_launched`. Do not read
   from the pass that landed it, because that pass launched nothing.
2. **Part A step 1, add one planted case** in `tests/test_sel111_completion_reads_the_merged_launch.py`. Plant a task
   with `**Parts:** A 0.5, B 0.5` whose dead-supervisor launch recorded only `part_complete --part A`, then land it
   through `land_lost` (or `regate`). Assert that it ends `blocked` with `parts_not_in_merge` naming B, and that the
   merge is kept. SEL-114's `tests/test_sel114_supervisor_lost.py` builds this state for real and shows how. Also plant
   the ordinary R30 landing with every Part recorded, and assert that it still completes.
3. **Part B, the same path.** A return that the dead launch's session wrote while its task was `in_progress` and
   unmerged is closed at the R30 merge by `file_return_at_merge`'s `filed_by_session` path. No separate change is
   needed, but the Part B test should cover it once, through `land_lost`.

Nothing else in the task changes. The Touches line already names `seldon/commands/dispatch_worktree.py`.

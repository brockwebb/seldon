# RESULT: SEL-340, a seldon merge that owes a return is read as merged, and a rollback is not an arrival

**Date:** 2026-12-27. **Outcome:** done, Part A.

A task that names a seldon task in its `Needs seldon` line now launches on a release that holds that task's merge, also when the
merge still owes a return or a Part. A hold's line no longer says that `current` has held a change after someone moved `current`
by hand to a release that lacks it.

Recall used: seldon:2026-12-27_SEL-333_a_release_that_holds_a_changes_code_is_read_as_holding_it_RESULT, seldon:2026-12-27_SEL-334_a_task_held_for_a_seldon_release_is_waiting_not_stuck_RESULT, seldon:2026-12-04_SEL-135_a_landed_merges_worktree_is_swept_and_a_failure_after_the_session_does_not_lose_its_finish_RESULT

**Failure class:** kind:stuck:release_lacks_change | seen before: 5 (squiddy:SQ-285, factory:FAC-678, squiddy:SQ-288, seldon:SEL-333, seldon:SEL-334) | cause: which finishes are merges was read from a second list that lacked two of the three landed outcomes, and a rollback was taken for an arrival without asking what the release holds (record: docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/findings.yaml F-01, F-03) | change: removes the cause | sfv: unclassed

## What changed

- **F-01** (`merge_event_of` in `seldon/commands/dispatch.py`): it asks `stations.finish_landed`, and the private list is deleted.
  Of two landed finishes the newest still decides.
- **F-03** (`_arrived` in `seldon/commands/release.py`): only a promotion made by seldon's own pass counts as the arrival of an
  earlier merge without the containment test. Any move made by hand is asked `REL.holds`.
- **A promotion by hand makes no promise either.** `seldon release promote <sha>` takes any commit, so it is treated as a rollback
  is. Both are recorded with `by: command`, which is how they are told apart.
- **The header's two forms,** a task and its commit, give the same answer in both by-hand cases tested.

**Seldon's own store, before and after:** it holds eight landed finishes that are not `merged` (five `return_unfiled`, three
`parts_not_in_merge`). Seven were read as no merge; now none is. The eighth, SEL-205, landed again later, and its newer merge is
used, as before.

## Two consequences to know

- **`parts_not_in_merge` counts as a merge.** The question is what the code holds, not whether the task is complete. A task that
  needs the missing Part can therefore launch before that Part lands. Its author names the commit instead, or waits on the task
  with `After`.
- **After a rollback by hand to a release that lacks the change, a repository with no link of its own now waits** for seldon's next
  release, quietly. Before, the task form of the header counted that hold toward the stuck alarm and the commit form did not. The
  task asked for one answer; this is the commit form's.

## Other private copies of the landed outcomes

None with the same fault is left in `seldon/`. Three places name some of the outcomes for their own reason, and I left them:

| Where | What it reads | Why it stays |
|---|---|---|
| `completion_gate.MERGED_FINISH_OUTCOMES` | `merged`, `return_unfiled` | derived from the one definition; what lands is not what completes |
| `returns.work_on_main` | one outcome for each task state | a merge that lacks a Part must not close filings |
| `optimistic.reading`, `qc.parallel_baseline` | `merged` and `merge_blocked` | rates over a declared population |

The last row's rates leave out the eight finishes above (363 are `merged`). Counting them would change a recorded baseline, so
that is a separate decision.

## Tests

- `tests/test_sel340_every_landed_finish_is_a_merge.py`: 15 tests. 8 failed before the change; the other 7 hold what must not change.
- `tests/test_a_task_held_for_a_release_is_waiting.py` is green and unedited.
- 288 tests in 17 files pass: these two, and the files that read the releases, the stuck streak or the landed outcomes.
- The whole suite was not run; the merge gate selects for this change.

## Records

F-01 and F-03 are `fixed` in REVIEW-024's record and their Issues are updated. `red_tests_queued.py` keeps F-02, F-04 and F-05 for
SEL-341.

**When it takes effect:** once a repository's own pass runs a release that holds SEL-340; for a pinned one, after its next trial.

**The number to watch:** tasks held by `release_lacks_change` whose needed seldon task has a landed finish that the session's
release holds. Expected zero, read from each repository's pass log and event store.

**File outside Touches:** `docs/evidence/release_named_by_its_package_commit/replay.py` imported the deleted list and now asks
`finish_landed`. All eight finishes are older than its window, so its rows are the same. I did not run it again.

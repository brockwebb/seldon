# ADDENDUM 01 to 2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history: the sweep after a merge is deferred when the merge moves seldon's own code, and a pass now records `merged` for a dead supervisor's task

**Author:** OODA knowledge source on a44b07ac (AD-038-R16)

**Source:** SEL-114's RESULT, Parts B and C, and AD-037-R29 and R30
(`docs/design/AD-037_ADDENDUM_11_a_dispatcher_process_runs_one_pinned_release_from_start_to_finish.md`), merged at
`04174438` and `f80fbd72`.

## What changed under this task

1. **The sweep after a merge goes through a wrapper.** `_finish_merged` and `_finish_merged_unreturned` no longer call
   `sweep` directly. They call `sweep_after_merge` (`dispatch_worktree.py`). That function skips the sweep and prints
   `sweep: not run: ... the sweep is the next pass's (AD-037-R29)` when two things hold: the project is the checkout
   the running code comes from (seldon's own), and the merge changed `seldon/`, `pyproject.toml` or `seldon.yaml`
   (`own_code_moved`). The pass-start calls are unchanged: `sweep` in the serial pass and in `pass_parallel`, and
   `sweep_stale_kept` in `_breaker_and_stale`.
2. **A pass can now record a merge.** An R30 landing (`land_lost`) writes a `dispatch_finished` with outcome `merged`
   and `finished_by: "pass"` for a task whose supervisor died.

## Amendments

1. **Part A step 2.** Change `sweep` and `sweep_stale_kept` themselves, as the task says. Do not route around
   `sweep_after_merge`, and do not change it. R29 deferral is correct for seldon's own merges: this task's own merge
   changes `seldon/`, so its pass will print the R29 line and the next pass's sweep applies the new rule. That is
   consistent with step 4's "the dispatcher's next pass applies the rule". The RESULT should say so, so that a reader
   of the merge log does not take the skipped sweep for a failure.
2. **Part A step 1, add one planted case.** Plant a task whose `dispatch_finished` is `merged` with
   `finished_by: "pass"` (an R30 landing) and whose branch tip is not an ancestor of main. Assert that its directory is
   removed and its branch kept, the same as for any `merged` record. A task blocked `holder_gone` or
   `released_unfinished`, which R30 may still land, is a `blocked` task and stays, which the existing case covers.
3. **Step 4's dry run, measured disk.** Releases live under `SELDON_RELEASES_HOME` (`seldon/release.py` `home()`),
   about 79 MB each. They are `git clone --shared` directories, not worktrees, so `git worktree list` does not name
   them and the sweep never touches them. Do not count them in the GB figure. Release retention is SEL-114 follow-up 2,
   not this task.

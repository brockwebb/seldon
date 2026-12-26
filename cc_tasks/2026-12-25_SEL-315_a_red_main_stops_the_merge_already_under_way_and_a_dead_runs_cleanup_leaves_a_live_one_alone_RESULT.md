# RESULT: SEL-315, a red main stops the merge already under way, and a dead run's cleanup leaves a live one alone

**Done: Part A.** A merge now looks at main again just before it lands. If main's whole run went red while the merge was being tested, the merge is tested again with the files main failed.
The cleanup after a dead run no longer ends a run started by hand.

**It is not running yet.** It starts with the first seldon release that holds this change.

**The first fault has really happened, once.** SEL-313's gate started at 06:41Z on 2026-12-26. Main went red at 06:48Z. SEL-313 merged at 06:51Z on that gate. It is the only case in
2,094 merges on record (`closure_replay.txt`). The second fault has never happened: no run of main has died on record.

**Date:** 2026-12-26. **Task:** `cc_tasks/2026-12-25_SEL-315_a_red_main_stops_the_merge_already_under_way_and_a_dead_runs_cleanup_leaves_a_live_one_alone.md`. No addendum.
**Failure class:** none | seen before: first | cause: SEL-294 let main's run go on beside merges and runs by hand, and two places still assumed it was alone (record: docs/reviews/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed/findings.yaml F-04 and F-05) | change: removes the cause | sfv: unclassed
Recall used: seldon:2026-12-21_SEL-271_filing_62d97b3a_is_answered_a_task_made_terminal_before_its_fast_forward_does_not_merge_RESULT, seldon:AD-034-R39, seldon:AD-034-R72, seldon:LESSON-004

## What a merge does now (F-04)

- **It reads main's red at each attempt,** with main's head, and once more under the pass lease right after SEL-271's reading of the task's own state.
- **A new red its gate never answered to:** the locks are given back and the next attempt runs a new gate that includes the files main failed.
- **A gate the red would not have changed still counts:** a full one, or one that selects nothing because every path is declared `tests: none`. AD-034-R39 already lets both through, so no attempt is spent.
- **Main turned green meanwhile:** the merge lands, with no new attempt.
- **Last attempt:** the task is blocked with `main_red_before_fast_forward`. The record and the Issue name the red run. The branch is kept, and a person or a redrive takes it up, as with `main_kept_moving`.
- **`red_shared` reads the closure afresh.** A gate that fails as main is found red on the same file is now classed as main's red, not as `unshared`.

`gate_plan.closure_admits` is unchanged. The new `evidence_stands` in `dispatch_worktree.py` judges the round's own gate as the record it left, then asks `closure_admits`.

## What the cleanup does now (F-05)

- A child that died waiting for the machine's slot started nothing, so nothing is signalled.
- Otherwise the scratch checkout's lock is held from the look to the signal. If another run holds it, nothing is signalled and the pass says so.

## Tests

- **Red first:** the 10 behaviour tests failed on the old code (`red_before_fix_sel315.txt`), each for its own fault. The 10 cases of `evidence_stands` failed because it did not exist.
- **Acceptance file:** 20 passed.
- **25 neighbouring files** (main's run, merge rounds, closures, gate records, locks, returns to a kept branch): 413 passed. `test_a_killed_run_is_recorded_once_its_gate_is_stopped_and_it_runs_again` is unedited and green.
- **The whole suite was not run.** The merge gate selects its own.
- **The first stop gate was red** (10:16Z, 2 failed, 63 passed): one test each in `test_sel098_optimistic_launch.py` and `test_sel098_kept_hold.py`. Each passed its fixed wait of 90 s or 120 s at a
  load above 110 on 10 cores. By then every task in them had ended as it should, each merged on attempt 1. Those test projects declare no gate slices, so the new reading of main's red returns
  at once there. Both tests pass alone on this branch (190 s and 294 s in all, load 118). Main's own run failed the same two tests at 06:48Z without this change, and passed at 09:50Z. SEL-321 owns
  these waits and is working on them now, so I did not edit them.
- **Review record:** F-04 and F-05 are `fixed`, their Issues updated, `red_tests_queued.py` removed. `review_findings.py check` passes.

## The number to read afterwards

`docs/reviews/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed/closure_replay.py` lists every merge that landed without answering to the red main in force. Predicted: no new line from the release on. One new line refutes this fix,
unless it is the small window below.

## Still open

- **A window of a moment remains** where the event store is outside the tree (`common_dir`, as in seldon). There the merge does not lock the store (AD-040-R1), so a red recorded between the last
  look and the fast-forward, normally a matter of seconds at most, is missed. Main's next run is then due at once, as after any merge under a red main.
- **A dead run's gate can outlive the cleanup** if a run by hand has taken the checkout. It is left alone and only printed in the pass's log.
- **No published source was read.** The two the task cites were already cited by this code, and the task has no network.

**Files outside Touches:** none. `seldon/commands/dispatch_gate.py` needed no change.

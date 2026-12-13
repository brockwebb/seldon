# RESULT: SEL-245, seam 14 built: the seven branch-only sites ask `D.current_branch`, every discarded `git status` is gone (9 a launching pass, 22.8 ms a site), about 137 gate test-seconds estimated (107 net), no outcome changed; the plan has no ready item left

**First line in full:** item 14 is not refuted and is built as written. Part A re-measured the base and predicted
**137 gate test-seconds (81 to 259)**, above the 50 s bound. Part B made the seven sites ask the branch alone through
`D.current_branch`, which is `tree_state`'s own first git call (`_branch_read`, used by both). Results:
- every discarded status call is removed: 357 to 221 status calls in `test_dispatch_launch.py`, 1,443 to 876 in the
  share sample, and 9 to 0 discarded in a stub launching pass;
- 22.8 ms saved a site, timed interleaved (43.6 to 20.9 ms);
- no test's outcome differs (0 of 377).

The suite figure is **estimated at 137 gate test-seconds, about 107 net** of the seam's own test. The merge gate's
JUnit is the measurement. With W15 landed, every row of the plan is filed and landed or refuted. **The plan ends
with this row.**

**Date:** 2026-12-13. **Task:** `cc_tasks/2026-12-13_SEL-245_seam_14_the_seven_branch_only_tree_state_sites_ask_the_branch_alone.md`
(task f37eb715, no addenda). **Governing:** AD-041 R1, R2, R7, R8; plan
`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` item 14 (W15).
**Evidence:** `docs/evidence/seam14_branch_only_reads/`:
- `prediction.md`: Part A, committed before any code change;
- `before_after.md`: Part B, with the runs, the outcomes and the estimate;
- the tools: `count_plugin.py`, `run_alone.sh`, `run_share.sh`, `run_set.sh`, `predict.py`, `compare.py` and
  `measure.py`;
- the data: `base/`, `branch/`, `red.txt`, `breaks.txt` and `measure.json`.

## Part A: measured first

- **The seven sites were confirmed by reading.** All sit at the filing's line numbers:
  - `commit_journal_append` (`core/dispatch.py:2385`);
  - `_reconcile`, `_record_own_lines`, `_record_journals` and `_push` (`commands/dispatch.py:709, 888, 953, 978`);
  - `_commit_shared` and `_merge` (`commands/dispatch_worktree.py:993, 2645`).

  Each compares only `["branch"]`. `tree_state`'s `branch` is `rev-parse --abbrev-ref HEAD`'s stdout, stripped,
  whatever the exit code, so the branch alone is the same answer in every state. No test patches `tree_state`.
- **The base, re-measured under the after-runs' load** (load 7 to 18), with `count_plugin.py` timing every in-process
  `git status --porcelain`:
  - `test_dispatch_launch.py` alone, three runs: 148.09, 139.73 and 136.71 s wall. Each run made 357 status calls,
    **136 of them discarded, taking 3.83, 3.60 and 3.56 s**. SEL-242 had 3.21 s.
  - The eleven-file share sample (`-n 6`): 567 discarded calls, **28.89 s of 1,341 test-s (2.15 %)**. This is 10 %
    above SEL-242's estimate of 26.24 s.
  - One stub launching pass: 9 discarded, as the plan said.
- **Prediction:** 2.15 % of the 6,344 gate s a change to the pass reaches. That gives **137 gate s (81 to 259)**,
  with SEL-242's per-file extremes rescaled. Net of the new test's ~30 gate s, about 107. Not refuted.
  - The prediction also says the launch file's wall seconds could not show a 3.6 s saving: its base spread is 11 s.

## Part B: built

- **Test first.** The test is `tests/test_seam14_branch_only_sites_read_the_branch_alone.py`, three tests on the
  scaffold:
  1. The branch alone equals `tree_state`'s on a branch, a dirty tree, a detached HEAD and outside a repository, in
     one git call.
  2. Six sites called on the wrong branch keep their outcome and run no status.
  3. One stub launching pass to its merge asks no status for any of the seven. This is the only way to reach
     `_merge`.

  Red on the base (`red.txt`): all three failed, and test 3 named the nine discarded reads. Four hand-made breaks
  each fail it (`breaks.txt`).
- **The change:**
  - `seldon/core/dispatch.py` gains `_branch_read` and `current_branch`;
  - `tree_state` calls `_branch_read`, and its return value is unchanged;
  - the seven sites compare `current_branch` with `cfg["branch"]`;
  - no `dirty` reader changed.
- **Seeds (step 3):** `sel163/seeds.md` has none in a changed function. S04 is in `core/dispatch.py` but in
  `read_stuck_state`, so it was not re-run. The hand-made breaks stand in, as in SEL-243.
- **The runs.** Ten files ran alone on the base (the three production files checked out at `a245684d`) and on the
  branch. These were the eight that call a site or `tree_state` directly, `test_dispatch_launch.py` three times, and
  the share sample. **0 of 377 outcomes differ.**

| | before | after |
|---|---|---|
| status calls, `test_dispatch_launch.py` alone | 357 (136 discarded, 3.60 s) | 221 (0) |
| status calls, share sample (11 files, `-n 6`) | 1,443 (567 discarded, 28.89 s) | 876 (0) |
| discarded status, a stub launching pass | 9 | 0 |
| a site's branch read, interleaved median of 200 | 43.63 ms | 20.85 ms |
| `test_dispatch_launch.py` alone, wall, median of three | 138.01 test-s | 147.56 test-s (load: git 7 % slower in these runs, 26 of 33 tests up together) |
| the ten files alone, total | 384.10 test-s | 407.59 (+14.54 new test) |

The wall seconds did not resolve the saving in either direction. The launch file came out 9.6 s slower while git
itself ran slower. The share sample came out 86.9 s faster, three times what it lost. So the saving is taken from
the calls removed and timed, and from the interleaved timing. `before_after.md` sets this out.

## Predicted against found

| | predicted | found |
|---|---|---|
| status calls, launch file | 357 to 221 | 357 to 221, every run |
| discarded in a launching pass | 9 to 0 | 9 to 0 |
| seconds removed, launch file alone | 3.6 s (3.56 to 3.83) | 3.60 s of status removed; wall not resolving |
| a site | about 26 ms | 22.8 ms |
| outcomes differing | 0 | 0 of 377 |
| suite, gate test-seconds | 137 (81 to 259), 107 net | estimated 137 (81 to 259), 107 net; the gate JUnit measures it |

**The plan:**
- item 14's Landed note, the W15 row's line and the total are written;
- factory's `plans.py check` parses all 15 items;
- every row is filed (W1 to W15), and no item is left ready. The plan ends with this row.

**Not run:** the whole suite. The reach table was not re-recorded. No test file outside Touches needed a change.

**Commits:**
1. `f4e4c59e`: the W15 `Filed as` cell, committed alone.
2. `a245684d`: Part A's evidence; then `seldon dispatch part-complete --part A`.
3. `2001114d`: the change, the test and `red.txt`.
4. `1b23afe2`: Part B's evidence, item 14's Landed note, the W15 row and the plan's total; then
   `seldon dispatch part-complete --part B`.
5. This RESULT.

Recall used: seldon:2026-12-13_SEL-243_seam_13_the_commit_gate_s_ensure_installed_is_answered_by_a_stand_in_i_RESULT, seldon:2026-12-13_SEL-242_the_parts_sel_183_did_not_measure_are_measured_and_the_plan_gains_their_items_or_ends_RESULT, seldon:AD-041-R8

Prior art used:
- SEL-242's figures and method: `candidates.py` (share times reach), `measure_plugin.py`'s `tree_state` split,
  `reach_shares.txt` (6,344 gate s) and the share sample's eleven files.
- SEL-243's `run_alone.sh` and `compare.py`, with its base-and-branch form and its hand-made breaks in place of seeds.
- SEL-192's test form: `subprocess.run` wrapped to count git questions.
- The ports-and-adapters split AD-041 R1 names (Cockburn 2005). Nothing new was designed: the second slice is a
  narrower question asked of the real adapter, and no stand-in was needed.

## Found, for a later task

- **A measuring trap in this session.** A break harness that reverted each break with `git checkout -- <file>` also
  reverted the uncommitted change itself. The first breaks run is invalid and was discarded. It was redone after the
  change was committed (`2001114d`). Commit before seeding breaks that are reverted by checkout.
- `seldon.core.adopt.current_branch` (`symbolic-ref`, `None` off a branch) and the new `seldon.core.dispatch.current_branch`
  (`HEAD` when detached, `tree_state`'s answer) share a name but answer different questions. The new one's docstring says
  which (adopt.py is outside Touches and unchanged). A later rename may be worth it if a caller confuses them.

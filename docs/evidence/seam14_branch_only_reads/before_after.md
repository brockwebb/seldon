# SEL-245 Part B: seam 14 built; before and after

**Date:** 2026-12-13. **Base:** `a245684d` (the task's base `b0257ec2` plus the W15 cell and Part A's evidence). **Change:**
`2001114d`. **Verdict: built, not refuted.** The seven branch-only sites ask `D.current_branch` and run no `git status`.
136 status calls a run of `test_dispatch_launch.py` and 567 in the share sample are gone. No test's outcome differs
(0 of 377). The suite saving is **estimated at 137 gate test-seconds (81 to 259), about 107 net** of the seam's own
test. The merge gate's JUnit is the measurement.

## What changed

- `seldon/core/dispatch.py`: `_branch_read` (`git rev-parse --abbrev-ref HEAD`, the call `tree_state` already made
  first) and `current_branch` (its stdout, stripped: `tree_state`'s `branch` in every state, a failed read included).
  `tree_state` calls `_branch_read`; its return value is unchanged.
- The seven sites compare `D.current_branch(project_dir)` with `cfg["branch"]`, where they compared
  `D.tree_state(project_dir)["branch"]`:
  - `commit_journal_append` (`seldon/core/dispatch.py`);
  - `_reconcile`, `_record_own_lines`, `_record_journals`, `_push` (`seldon/commands/dispatch.py`);
  - `_commit_shared`, `_merge` (`seldon/commands/dispatch_worktree.py`).
- No other caller of `tree_state` changed; each reads `dirty` or passes the dict on. No event, criterion, refusal, exit
  code, read or merge outcome changes (AD-041-R8): the comparison's operands are equal strings before and after.

## The test, red first

`tests/test_seam14_branch_only_sites_read_the_branch_alone.py`, three tests on the scaffold:
1. `current_branch` equals `tree_state(...)["branch"]` on `main`, on a dirty tree, on another branch, on a detached
   HEAD and outside a repository, and makes one git call.
2. Six sites called directly with the primary on another branch keep their `wrong_branch` outcome and run no status.
3. One stub launching pass to its merge: no status is asked by a `tree_state` that one of the seven called (`_merge`
   is reached only here).

- `red.txt`: on the base, all three fail. Test 3 names the nine discarded reads of one pass: `_record_own_lines` x3,
  `_push` x2, `_reconcile`, `_record_journals`, `_commit_shared`, `_merge`.
- `breaks.txt`: four hand-made breaks applied to `2001114d` one at a time. Each fails the test: `current_branch`
  unstripped; `_push`, `_merge` and `commit_journal_append` each put back on `tree_state`.
- **Seeds (step 3):** `docs/evidence/sel163/seeds.md` holds no seed in a changed function. S04 is in
  `seldon/core/dispatch.py` but in `read_stuck_state`, which this seam does not touch; it was not re-run. The
  hand-made breaks stand in, as in SEL-243.

## The runs

Each file alone, serial, with JUnit and `count_plugin.py`, on the base (`base/`, the three production files checked
out at `a245684d`) and on the branch (`branch/`). `test_dispatch_launch.py` three times a side, and SEL-242's
eleven-file share sample at six workers once a side. Load average 7.2 to 18.5 (`runs.txt`, `share.txt` per side).
`compare.py` prints this table:

| file | runs base/branch | tests | base test-s (median) | branch test-s | change s | status calls base -> branch | discarded base -> branch | discarded s base -> branch | outcomes differing |
|---|---|---|---|---|---|---|---|---|---|
| share (11 files, -n 6) | 1/1 | 154 | 1341.05 | 1254.14 | -86.91 | 1443 -> 876 | 567 -> 0 | 28.89 -> 0.00 | 0 |
| test_dispatch_c7_reasons | 1/1 | 8 | 1.29 | 1.27 | -0.02 | 6 -> 6 | 0 -> 0 | 0.00 -> 0.00 | 0 |
| test_dispatch_launch | 3/3 | 33 | 138.01 | 147.56 | +9.55 | 357 -> 221 | 136 -> 0 | 3.60 -> 0.00 | 0 |
| test_dispatch_own_record | 1/1 | 14 | 117.61 | 117.69 | +0.08 | 139 -> 88 | 51 -> 0 | 1.46 -> 0.00 | 0 |
| test_registration_no_c7_warning_for_sealed_store | 1/1 | 3 | 6.02 | 7.09 | +1.08 | 2 -> 2 | 0 -> 0 | 0.00 -> 0.00 | 0 |
| test_seam14_branch_only_sites_read_the_branch_alone (new) | 0/1 | 3 | - | 14.54 | +14.54 | - -> 24 | - -> 0 | - | new: passed |
| test_sel022_standing_pre_lease_refusals | 1/1 | 6 | 15.08 | 19.14 | +4.07 | 21 -> 5 | 16 -> 0 | 0.39 -> 0.00 | 0 |
| test_sel023_filing_kind_hand_dispatch_file_and_push | 1/1 | 40 | 35.76 | 37.02 | +1.27 | 49 -> 33 | 16 -> 0 | 0.49 -> 0.00 | 0 |
| test_sel042_stopped_session_never_merges | 1/1 | 11 | 41.01 | 51.21 | +10.20 | 92 -> 57 | 35 -> 0 | 0.99 -> 0.00 | 0 |
| test_sel073_part_b | 1/1 | 21 | 10.98 | 9.99 | -0.99 | 19 -> 17 | 2 -> 0 | 0.06 -> 0.00 | 0 |
| test_sel096_event_ref | 1/1 | 21 | 18.36 | 16.60 | -1.75 | 2 -> 2 | 0 -> 0 | 0.00 -> 0.00 | 0 |
| **files alone, all** | | | 384.10 | 407.59 | +23.49 | | | | |

Outcomes compared: 377; differing: **0**.

**What the seconds show, and what they do not.** In every file, the status calls fall by exactly the discarded count,
and the discarded count goes to 0. The wall seconds per file do not resolve a saving this size:
- `test_dispatch_launch.py`'s own spread on the base is 11 s (135.1 to 146.3), three times its 3.6 s saving.
- Its branch runs came out 9.6 s slower. In them git itself was slower: 28.3 to 29.2 ms a status call against 26.4
  to 28.8 on the base. 26 of 33 tests moved up together, the most by 1.7 s. That is load, not one slow path.
- The share sample moved the other way, 86.9 s faster, three times the 28.89 s it lost. That is load too.

So the saving is taken from what was removed and timed, not from the wall:
- **Interleaved timing** (`measure.py`, `measure.json`): 200 alternating rounds on the scaffold, so load moves both
  alike. `tree_state(p)["branch"]` 43.63 ms median, `current_branch(p)` 20.85 ms. **22.8 ms saved a site (52 %).**
- **The removed calls, timed where they ran:** 136 calls and 3.60 s in `test_dispatch_launch.py` alone; 567 calls and
  28.89 s (2.15 % of 1,341 test-s) in the share sample.

## Predicted against found

| | predicted (Part A) | found |
|---|---|---|
| status calls, `test_dispatch_launch.py` alone | 357 -> 221 | 357 -> 221 (every run) |
| status calls, a stub launching pass | 26 -> 17 | 9 discarded -> 0 (`red.txt`, test 3 green) |
| seconds removed, `test_dispatch_launch.py` alone | 3.6 s (3.56 to 3.83) | 3.60 s of discarded status, all removed; file wall not resolving (spread 11 s) |
| seconds a site | about 26 ms | 22.8 ms interleaved (43.6 -> 20.9) |
| outcomes differing | 0 | 0 of 377 |
| suite, gate test-seconds | 137 (81 to 259); 107 net | **estimated 137 (81 to 259), about 107 net**; the merge gate's JUnit measures it |

## Not done, and for a later task

- The whole suite was not run, and the reach table was not re-recorded.
- No test file outside this task's Touches needed a change; none is listed for a later task.
- The seam's own test costs 14.5 s alone (about 30 gate s), most of it test 3's launching pass with Neo4j. It is the
  only way to reach `_merge`'s site. If the gate JUnit shows the net under the bound, test 3 can be the first cut.

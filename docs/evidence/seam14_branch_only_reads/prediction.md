# SEL-245 Part A: seam 14 measured first, written before any code change

**Base:** `f4e4c59e` (the task's base `b0257ec2` plus the W15 `Filed as` cell). **Verdict: not refuted.** The
predicted saving is **137 gate test-seconds (81 to 259)**, above the plan's 50 s bound. Part B is built.

## Step 2: the seven sites, confirmed by reading

Each reads `tree_state(...)["branch"]`, compares it with `cfg["branch"]`, and uses nothing else from the dict. None
reads `dirty`, `dirty_paths`, `dirty_count` or `read_error`.

| file:line (base) | function | on a different branch |
|---|---|---|
| `seldon/core/dispatch.py:2385` | `commit_journal_append` | returns `{committed: False, reason: wrong_branch}` |
| `seldon/commands/dispatch.py:709` | `_reconcile` | returns `{commits: [], unreconciled: [], skipped: wrong_branch}` |
| `seldon/commands/dispatch.py:888` | `_record_own_lines` | returns `{committed: False, reason: wrong_branch}` |
| `seldon/commands/dispatch.py:953` | `_record_journals` | returns the event-store record only (`not rest or ...`) |
| `seldon/commands/dispatch.py:978` | `_push` | returns `{pushed: False, reason: wrong_branch}` |
| `seldon/commands/dispatch_worktree.py:993` | `_commit_shared` | returns `None` |
| `seldon/commands/dispatch_worktree.py:2645` | `_merge` | records `primary_wrong_branch` and retries the round |

`tree_state`'s `branch` is `git rev-parse --abbrev-ref HEAD`'s stdout, stripped, whatever its exit code: a failed
status or a failed rev-parse still returns that same stdout as `branch` (with `read_error`). So the branch alone is the
same answer in every state, including a failed read. The other `tree_state` callers (`dispatch.py:2318`,
`commands/dispatch.py:574, 2518, 2525, 2670`, `dispatch_worktree.py:317, 321, 527`, `dispatch_lane.py:98`) read
`dirty` or pass the whole dict on, and keep it. No test patches `tree_state` (grep for `setattr`/`patch`/string
names: none), so moving the seven sites off it changes no test's stand-in.

## Step 3: the base, re-measured under the after-runs' load

`count_plugin.py` wraps `subprocess.run` and `D.tree_state` at plugin import and counts every in-process
`git ... status --porcelain`, and those asked inside a `tree_state` called by one of the seven. Child processes
(hooks, supervisors) are not seen, as in SEL-242. Load average 7.2 to 10.1 (alone runs), 8.5 to 18.5 (share run);
`base/runs.txt`, `base/share.txt`.

- **`test_dispatch_launch.py` alone, serial, three runs:** 148.09, 139.73, 136.71 s wall (146.32, 138.01, 135.12
  JUnit test-seconds; median 138.01). Every run: 357 `git status` calls, **136 of them discarded**, taking **3.83,
  3.60 and 3.56 s** (median 3.60 s, 26.4 ms a call). SEL-242 had 136 calls and 3.21 s; SEL-243 did not move them.
- **One stub launching pass** (the new test's third case, on the base): 26 status calls, 9 discarded:
  `_record_own_lines` x3, `_push` x2, `_reconcile`, `_record_journals`, `_commit_shared`, `_merge`. That is the plan's
  "about nine fewer", and about 0.25 s of every launching pass in production.
- **The share sample** (SEL-242's eleven whole-pass files, `-n 6`): 567 discarded calls, **28.89 s of 1,341.05
  test-seconds, 2.15 %**. All status calls: 1,443 (74.27 s). SEL-242 estimated this part at 26.24 s from
  `tree_state`'s time; the direct timing is 10 % above it.

**Which files run these sites:** every whole-pass file. All eleven in the share sample run them (SEL-242's
`tree_state_split.jsonl`: 19 to 136 branch-only calls a file), and the gate files a change to `_dispatch_once`
reaches: 76 files, 6,344 gate s (SEL-242 `reach_shares.txt`). Files that call a site directly:
`test_sel073_part_b.py`, `test_sel096_event_ref.py` (`_record_own_lines`), `test_sel023_filing_kind_hand_dispatch_file_and_push.py`
(`_push`), `test_sel042_stopped_session_never_merges.py` (`_merge`), `test_registration_no_c7_warning_for_sealed_store.py`,
`test_sel022_standing_pre_lease_refusals.py` (`commit_journal_append`), and through `_reconcile` the reconcile files.

## Step 4: the prediction

`predict.py` (reproducible from `base/`):

- **Suite: 137 gate test-seconds (81 to 259).** 2.15 % times the 6,344 gate s the pass reaches. The bounds are
  SEL-242's per-file extremes (1.38 % to 4.42 % of call time) rescaled by this run's measured-to-estimated factor
  (x0.924, which also moves the denominator from call time to JUnit time). Plan hypothesis: 88 to 280, median 147.
- **`test_dispatch_launch.py` alone: 3.6 s fewer** (3.56 to 3.83), 136 fewer status calls (357 to 221). The file's
  own run-to-run spread on the base is 11 s (135.1 to 146.3), three times the saving, so its seconds cannot show it;
  the status count and the discarded seconds are the measure.
- **A stub launching pass: 9 fewer status calls** (26 to 17), about 0.24 s.
- **Nothing is added:** the branch read is `tree_state`'s own first call, which the sites already make. No new test
  cost beyond the seam's own test (about 15 s alone with its Neo4j pass; about 30 gate s at SEL-242's 2.05
  gate-to-alone ratio), so the net prediction is about 107 gate s (51 to 229).
- **Outcomes:** none differs.

**Refuted if** the predicted saving is under 50 gate test-seconds. 137 (81 to 259) is above it: **not refuted**. The
net of the new test is above it too.

# RESULT: SEL-154, SEL-149's bounded-lock test is reproduced alone on main and on SEL-145's branch, and its timing race is removed

**Step 3 held: the failure follows the timing, not the branch.** The test failed on main's base and on SEL-145's
branch, both alone and under load. A trace confirmed the supposed cause: the unstage's last try fell past its
deadline while the 0.8 s timer, due at the same moment, was late. The test now releases its planted lock on an
event instead of a timer. **What changed since SEL-145's red is this task's merge.** If SEL-145 is still `blocked`
once this task completes, the next check-in redrives it and names this task as the change. SEL-145 has been red
once; a second red parks it (F-027 item 2).

**Date:** 2026-12-05 (the task is dated 2026-12-06). **Task:** `cc_tasks/2026-12-06_SEL-154_sel_149_s_bounded_lock_test_is_reproduced_alone_on_main_and_on_sel_145.md`. There were no addenda.
**Recall used:** seldon:2026-12-04_SEL-147_the_merge_gate_imports_the_branchs_own_seldon_in_every_subprocess_RESULT
(how to run the full gate: `python -m seldon gate run --full` from the worktree with no `PYTHONPATH`, then the RESULT
with its numbers). The other hits were read as context. They did not change the approach.
**Spend:** 119,935 tokens at `part_complete` Part A (est. 0.4M), wall 5,335 s.

## Step 1: read

`docs/evidence/sel149_bounded_lock_race/observed.md` covers SEL-145's task, its RESULT on its kept branch
(`a88a4cd5`), its five-file diff against main (none of the files is read by the test), gate-log lines 82 to 112, and
the code under test. The red's assertions show the commit gave up past its bound as designed. The unstage then also
gave up with the lock still held, which left the file `A`.

## Step 2: reproduced alone and under load, on both trees

Both trees were exported with `git archive` to `/tmp/sel154/` and removed afterwards. The harness, the checkpointed
run records and the commands are in `docs/evidence/sel149_bounded_lock_race/` (`runs.md`, `repro.py`,
`step2.jsonl`).

| Tree | alone (50) | load: 4 concurrent + 8 burners (52) | whole file `-n 4` + 8 burners (10) |
|---|---|---|---|
| main `10ab735d` | **8 failed** | **3 failed** | 0 |
| SEL-145 `a88a4cd5` | **15 failed** | **5 failed** | 0 |

The "alone" runs happened while the machine's load average was about 24, from other sessions' suites. When they were
repeated at a load average of 7, they gave 0 of 100. The rate follows machine load, not the tree.

The trace (`trace_plugin.py`) shows the mechanism. Every `sleep` in `git_index_waiting` and the test's `Timer` overshoot
by 50 to 130 ms. In the failing run, the unstage's third try returned at 0.882 s, past its 0.877 s deadline, and the
lock, due to be removed at 0.829 s, was still present.

## Step 3: the change (test file only)

`_Planted` gains `until_failed="rm"`. The lock stays held from the `add` through every commit try, and it is removed
the moment the first `git rm` (the unstage) returns refused by it. The commit therefore always gives up, and the
unstage always meets the lock once and then finds the index free on its next try. The claim and its assertions are
unchanged: `sha is None`, the failure names `index.lock` and `0.4`, and the file is `??`, never `A`. Three assertions
are added: the commit tried at least twice, an `rm` released the lock, and the unstage tried at least twice. The Neo4j
sibling, `test_a_filing_whose_commit_cannot_happen_leaves_nothing_registered_and_nothing_on_disk`, had the same
timer-against-two-waits shape (0.8 s against 0.5 + 0.5 s) and uses the event too. The `hold_s` reproduction tests keep
their timer, which has 29 s or more of margin against a 30 s wait.

The timing left is that the unstage's first refused git call must return within its 0.4 s wait. In the traces each git
call took 25 to 60 ms, even with 14 burners running.

`seldon/core/filing.py`, `seldon/commands/cc.py` and `filings.index_lock_wait_s` are not changed.

| Tree | Condition | Runs | Failed |
|---|---|---|---|
| this branch | load (step 2's) | 200 | **0** |
| this branch | alone | 50 | 0 |
| this branch | whole file, `-n 4`, 8 burners | 10 | 0 |

At step 2's load rate (8 of 104), about 15 failures would be expected in 200 runs.

**Red proof** (`redproof.py`, HEAD's tree plus this test, with only the copy edited):

| Code | Result |
|---|---|
| as on main | 5 of 5 pass |
| unstage does not wait | 5 of 5 fail |
| pre-SEL-149 (neither the commit nor the unstage waits) | 5 of 5 fail |

## Step 5: full suite as the gate runs it

`python -m seldon gate run --full --task 1cbd3b5f`, from this worktree at `ae8933f2`, with no `PYTHONPATH`:
**gate full pass in 2,136.3 s, 5,440 passed, 8 skipped**, EXIT 0. `gate_run` record `e07efdda`. Log
`logs/dispatch/2026-12-06_SEL-154_sel_149_s_bounded_lock_test_is_reproduced_alone_on_main_and_on_sel_145.gate.log`.

Acceptance:
- `test -f docs/evidence/sel149_bounded_lock_race/runs.md` passes.
- `python -m pytest tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py -q` passes: 8 passed.

## Not done, by the task's instruction

- SEL-145 was not redriven from this session.
- No assertion was loosened.
- The code under test, its wait and its default were not touched.

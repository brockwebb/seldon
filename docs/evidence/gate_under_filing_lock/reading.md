# SEL-276 step 1: what can run a gate while a pass holds the filing lock

Written by Claude Code (SEL-276), 2026-12-22. Lines are at the task's base, `942f7151`. `W` is
`seldon/commands/dispatch_worktree.py`, `S` is `seldon/commands/dispatch.py`.

## Where the lock is held

`_filing_guard` (S 1045) takes it before `_pass`. `_release_filing` drops it once the queue is evaluated: S 2610 in the
serial pass, W 344 in the parallel pass. Only the pass, a filing and a return take this lock. So the question is what
runs between the guard and those two lines.

## The paths

| Path | Called under the lock at | When it runs a gate or checks there |
|---|---|---|
| `remerge_breaker_green` (W 4314) | `_breaker_and_stale`, S 835 | Its merge round gates when main changed a file the branch changed (W 2725), or when no evidence counts for the tip (W 2806): a full tier its Stop gate deferred, evidence a red main does not admit, evidence the completion cannot record. |
| `regate` (W 4446) | `_breaker_and_stale` | **Always runs the task's own `check:` lines** in the kept tree (W 4495), each under its own limit. Its round then gates only when those checks are not enough: a deferred full tier or a red main. It has just rebased, so the overlap gate does not arise. |
| `land_lost_pending` (W 1042) | `_breaker_and_stale` | As the breaker's re-merge. Only for a finish that an earlier pass left waiting on a gate record. |
| `land_lost` from `_end_dead_holder` (W 779) | `_reap_stale` (W 305, S 2549) and `reap_dead_inplace` (S 2553, 2565) | As the breaker's re-merge. **The task did not name this path.** A pass that finds a dead supervisor's green work merges it at once, first thing under the lock. |

`run_record=False` stopped only the project's declared record command. It did not stop `dispatch.gate_command` or the
scoped plan's tests, and it did not stop the task's checks.

## What else runs there, and runs no gate

`sweep`, `sweep_stale_kept`, `_auto_redrive` (one bounded network probe), `_reconcile`, `_commit_shared`, `_ooda_fire`,
`_cadence`, `evaluate_queue` and `pass_alarms`. Every call that starts a gate or a check in `seldon/` was listed
(`GP.run`, `GR.run`, `run_station_check`, `run_task_checks`, `record_pass`): the callers are the merge round, the
regate, the record step, the scheduled run, the Stop gate and `seldon gate run`. Only the first two were under the lock.
Premise review, the controls and the launches come after the release.

## How often

`count.py`, read only, over the nine registered repositories' event stores; its output is `count.txt`. The filing lock
keeps no journal, so "under the lock" is read from the code each pass ran, not from a record.

| Path | Merges or blocks | With a gate | Time |
|---|---|---|---|
| `regate`, by a pass | 12 | 1 (factory `3603175b`) | gate 183 s; its checks are below |
| `remerge_breaker_green` | 3 | 0 | |
| `land_lost` | 1 | 1 (factory `ead0292f`, 2026-12-14) | gate 543 s |
| `land_lost_pending` | 0 | 0 | |
| `regate_main_red`, moved by SEL-273 | 14 | 13 | 26 s to 1158 s |

**The regate's checks were the largest hold still in the code.** Passes ran 72 regate attempts. squiddy's 10 took
7,211 s in all, the longest 1,804 s: thirty minutes under the lock, longer than the hold the filing reports. The other
repositories' longest was 130 s.

## What each path relied on the lock for

- **The queue's order.** Merges came before the evaluation, so a merged task's successor could launch in the same pass.
  Now it launches in the next one (300 s in seldon), as it has for R42's re-gate since SEL-273.
- **The automatic redrive's order.** It ran after the regate. Now it would run first and could send a kept branch back
  to a new session although its checks pass. So it leaves alone a task whose kept branch this pass will regate.
- **The reconcile's commit.** It committed the lines these merges wrote. Now they are committed when the merges end.
- **A dead claim.** Its landing took the task out of `in_progress` before the serial pass read the claim in flight. Now
  the pass reads the claims the reap left, and a claim waiting to be landed is not one of them.
- **A main that no filing moves.** A filing can now land while the gate runs. The merge round already handles that for
  every supervisor's merge, which never held this lock: it rebases and tries again, and an unrelated file asks for no
  second gate. `tests/test_sel024_gate_record.py` shows it with a real filing during the gate.
- **A clean tree and the store.** The round commits the journals and holds the store's lock at its fast-forward itself.

## Hypothesis (fixing-a-fault), written before the change

- **Predicted.** On all four paths, serial and parallel, the gate and the checks find the lock free. Green branches
  merge and red ones block with the same reason as before.
- **Refuted if** any reading during a gate or a check says the lock is held, or an outcome changes.
- **Actual.** As predicted: `red.txt` (19 failed, 4 passed on the base) and `green.txt`. In a project whose gate record
  is made at merge, the branch now merges in the pass that finds it, where it took two.
- **What to watch.** `filing_lock_timeout` refusals whose holder is `the pass reads the tree`: 2 on 2026-12-22, none
  expected once the release carrying this runs. They are printed to the filer and are in no store.

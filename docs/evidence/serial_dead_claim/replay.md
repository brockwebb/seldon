# SEL-211: the replay over the record (step 5) and the number that shows the change worked (step 6)

Base: seldon main at `81840894`. Read-only over the nine repositories' stores, session logs and pass logs on
2026-12-09, by `tools/replay.py` (its output, unedited: `replay_output.md`). Run it again with:

    PYTHONPATH=<this checkout> python docs/evidence/serial_dead_claim/tools/replay.py

## The six supervisors that died under a task

DIAG-004's six (`docs/evidence/diag004/relaunch/dead_holders.txt`): seldon 2, factory 3, squiddy 1.

| repository | pass form | task | launch | session log's last line | first pass after | what happened | the changed pass at that first pass |
|---|---|---|---|---|---|---|---|
| seldon | parallel | 0c6c975e SEL-204 | worktree supervisor | 2026-12-09 14:07:55Z | 14:15:56Z | blocked `holder_gone` by the pass, 14:16:04Z | unchanged: the parallel pass never reaches the serial branch |
| seldon | parallel | 44fbc98e SEL-205 | worktree supervisor | 2026-12-09 14:08:02Z | 14:15:56Z | blocked `holder_gone` by the pass, 14:16:05Z | unchanged, as above |
| squiddy | serial, no lane | 4456f5dc SQ-206 | **in place** | 2026-12-09 14:06:19Z | 14:15:56Z | 55 passes refused `dirty_tree`; a hand blocked it at 18:54:06Z | **blocked `holder_gone` at the 14:15:56Z pass**, its two store lines committed by that pass's reconcile, its candidates evaluated on a clean tree |
| factory | serial, lane | f13ebbe7 OODA-133 | worktree supervisor | 2026-12-01 01:42:13Z | 08:11:37Z | `released_unfinished` by the pass, 08:11:42Z | unchanged: a lane task's own lease names it, so `_reap_stale` judges it, as before |
| factory | serial, lane | c1e499fc OODA-200 | worktree supervisor | 2026-12-02 22:08:49Z | 22:10:58Z | `released_unfinished` by the pass, 22:16:44Z | unchanged, as above |
| factory | serial, lane | 3798dddf FAC-189 | worktree supervisor | 2026-12-02 22:23:07Z | 22:29:00Z | `released_unfinished` by the pass, 22:29:08Z | unchanged, as above |

Predicted beside actual: the task predicted SQ-206 blocked at the 14:15:56Z pass and the five in seldon and factory
unchanged. That is what the replay gives. One correction to the prediction's reason: factory's pass *is* serial (one
lane, with a coordination lane), not parallel; its three were unchanged because each was a lane task under its own
worktree supervisor, which `_reap_stale` already judged, not because factory's pass never reaches the serial branch.
SEL-211 does apply its in-place reap in factory's lane branch too (an in-place build whose holder died there stalled
the same way; no such death is on factory's record).

For SQ-206 the replay ran the changed code's own predicate, `inplace_holder_gone`, on the recorded claim
(`dispatcher:HexagonMBP.local:73184`) under a lease body this process holds: True (same host, as the redrive's own
claim at 18:59:49Z, `dispatcher:HexagonMBP.local:43060`, shows the host name survived the restart; not this process).
R30's landing would not have applied: the session's log has no `EXIT=` line (its holder died before the CLI exited),
so `lost_landing` names it missing and the task is blocked, with its worktree `.claude/worktrees/delegated-weaving-bee`
and branch `worktree-delegated-weaving-bee` kept, which is what the hand did by `cc block` 4 h 38 min later.

## Step 6: the number that shows it worked

**Reading:** for every `dispatch_finished` with outcome `holder_gone` or `released_unfinished`, and every hand block
naming a lost supervisor, in a serial project's store: the seconds from the last `timestamp` in the launch's segment of
its session log to the event that ended the claim. Written by `tools/replay.py` (column "step 6"). No new event, alarm
or setting.

| | squiddy SQ-206 (serial, no lane, in place) |
|---|---|
| baseline (actual, 2026-12-09) | 17,267 s, last line 14:06:19Z to the hand's block 18:54:06Z; passes refusing `dirty_tree`: 55 over 16,666 s (14:15:56Z to 18:53:42Z, DIAG-004's count) |
| predicted after (replay) | about 577 s: last line 14:06:19Z to the first pass after it, 14:15:56Z, plus the pass's seconds; passes refusing `dirty_tree` behind the dead claim: 0 |

The task predicted "at most one poll interval (300 s)". In passes it holds (1 pass, from 55). In seconds measured from
the session log's last line it does not hold for a machine restart: no pass can run while the machine is down, and the
first fire after the boot (14:08:59Z) came at 14:15:56Z, 417 s later. seldon's parallel pass, which already reaped,
read 483 s and 489 s for the same restart. So the bound the change can keep is: the claim ends in the first pass that
runs after the death, and from that pass's fire the wait is that pass's own seconds. Read against that, the 577 s
prediction sits beside seldon's 483 s and 489 s for the same night, and the difference is SQ-206's earlier last line.

The difference from the ideal should shrink and never reach zero: a pass can only end a dead claim when it fires.

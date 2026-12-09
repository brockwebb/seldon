# Filing from factory: a serial project's dead supervisor is never reaped, and its uncommitted launch lines refuse every task as dirty_tree

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-09. **Author:** factory OODA-358 (the coordinator's check-in), from its change 1: critical-thinking-ai CTAI-092 aged behind CTAI-095, which waits on squiddy SQ-206.
Governing: seldon `dispatch_worktree._reap_stale` (decision 7; SEL-114, AD-037-R30, the green-session landing) and SEL-054 (AD-038-R40, a lane task's dead supervisor is blocked as a worktree task's is); AD-038-R1 (the pass reconciles first, only when no claim is in flight).

**Failure class:** kind:refused:dirty_tree | seen before: 5 (seldon:SEL-153, factory:FAC-321, factory:FAC-330, seldon:SEL-206, factory:FAC-339) | cause: in a project with `max_parallel: 1` and no coordination lane, the serial pass takes any dispatcher-claimed `in_progress` task as the claim in flight; with a claim it neither reaps a dead supervisor (only lane tasks reach `_reap_stale`) nor reconciles, so the launch's own event lines stay uncommitted and every task is refused `dirty_tree` (record: seldon `seldon/commands/dispatch.py` lines 2163-2178 and 2179-2196; squiddy `logs/squiddy_dispatch.log` passes from 03:53Z to 18:48Z 2026-12-09) | change: removes the cause | sfv: unclassed

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What the factory saw

- squiddy SQ-206 (`4456f5dc`) launched at 2026-12-09T03:53:07Z in worktree `delegated-weaving-bee` (squiddy
  `seldon_events.jsonl`, `dispatch_launched` `571ee5f4`, `dispatch_worktree_named` `e7d094a1`). Those lines were the
  last ones written to squiddy's event store; the file's mtime stayed 03:53Z.
- The session committed its work (`43f4e270`, `52727999`, `c9e3e673`, the last at 05:34:05Z), wrote its RESULT at
  08:16Z, and was polling a kit pass when its log stopped mid-tool-call at 14:07:51Z. The machine booted at 14:08:59Z
  (`sysctl kern.boottime`; the operator's restart). No `seldon dispatch supervise` process for it was alive afterwards.
- squiddy is `max_parallel: 1` with no `coordination_lane` (its `seldon.yaml`). Every pass from then to 18:48:41Z ended
  `nothing_eligible` with `claim_in_flight: true` and refused SQ-203, SQ-205 and SQ-207 `dirty_tree`, dirty path
  `seldon_events.jsonl` (`.seldon/dispatch_last_pass.json`; `logs/squiddy_dispatch.log`). SQ-206 stayed `in_progress`.
- The same restart ended seldon SEL-205, a worktree task under `pass_parallel`; seldon blocked it `holder_gone` at
  14:16:05Z, seven minutes later. squiddy's equal case was never blocked.
- squiddy's `.seldon/dispatch_stuck.json` stayed `{}` the whole time, so factory's age watch, which reads that file,
  raised nothing. The comment above the held-lease event in `dispatch.py` (about line 1094) says `dirty_tree` gets
  silence because "git already says when"; here git said nothing, because no one committed.
- A hand ended it: OODA-358 ran `seldon task update 4456f5dc --state blocked`, filed SQ-206 ADDENDUM 01 (squiddy commit
  `36aacf72`), and `seldon dispatch redrive` (squiddy commit `b1881254`), at about 18:58Z to 19:05Z.

## 2. What it cost

- squiddy launched nothing for about 4.8 h after the restart (15 h of no record since the launch).
- critical-thinking-ai's CTAI-095 waits on SQ-206 and SQ-207, so CTAI-092's finished extraction (ten works) did not land;
  the tick raised CTAI-092 at 16.89 h as `not_landed:regate_red`, which hid the squiddy stall behind it.

## 3. What factory asks

Seldon decides whether a serial project's dead supervisor is found by PID as a worktree or lane task's is, and whether
a `dirty_tree` streak behind a dead claim is recorded where a reader (the age watch) sees it. Seldon's DIAG-004
(`kind:refused:dirty_tree`, proposed) may read this episode as one of its cases.

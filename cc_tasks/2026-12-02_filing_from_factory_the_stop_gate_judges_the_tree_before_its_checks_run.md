# Filing from factory: the Stop gate judges the tree before its checks run, so a check that writes a tracked file passes the gate and blocks the merge

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02
**Reporter:** factory OODA-177 (diagnosed) and OODA-178 (filed), a dispatched Claude Code session (the coordinator's check-in).

## What was experienced

squiddy REVIEW-006-F1 (`28f6ff9e`) ended at 2026-12-02T07:22Z with its Stop gate passed and was then refused by the
merge round: `MERGE BLOCKED 28f6ff9e (uncommitted_changes): kit/ledger/passes.jsonl` (squiddy
`logs/squiddy_dispatch.log` line 12428; worktree `.claude/worktrees/rosy-dancing-platypus` kept). The session's tree
was clean when it ended. The dirt was written by the Stop gate itself: one of the task's Part A checks is
`python -m squiddy.kitpass record-pass --checkout .`, which runs the suite and appends a line to the tracked ledger.

## Where it comes from (read, not guessed)

`seldon/commands/dispatch_stations.py` line 543 passes `dirt=_session_dirt(...)` into the Stop gate's judge
(`seldon/core/stations.py`, the function documented "SEL-052: `dirt` is what the merge round would refuse as
`uncommitted_changes`"). The argument is evaluated before the judge runs the Part checks, so the tree is read before
any check has run, and whatever a check writes is first seen by the merge round, after the session has exited and
can no longer commit or remove it. That is the failure SEL-052 set out to remove (the 2026-11-28 filing from factory,
"three merge blocks the coordinator lands by hand each week", item 1).

## What would fix it

Judge the tree after the Part checks have run (or judge it both before and after and name the check that dirtied it).
A check that leaves a tracked file changed is then a Stop-gate failure that names the check and the path, while the
session is alive. The consumer side is being fixed too: factory FAC-182 has the REVIEW template forbid a writing check,
and squiddy REVIEW-006-F1R replaces this one with the read-only `kitpass status`. A gate that sees the tree only as it
was before its own checks will keep missing the next writer, whatever template wrote the check.

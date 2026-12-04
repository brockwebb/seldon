# Filing from factory: a dispatched session can signal processes it did not start, and one `pkill -f` turned another task's merge gate red

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-04
**Reporter:** factory OODA-253 (the coordinator's check-in), on FAC-249 (`cef9cd83`) finishing at 2026-12-04T05:22:32Z.
**Exclusive:** no
**Touches:** docs/evidence/guard_signals/
**Failure class:** kind:merge_blocked:regate_red | seen before: 29 instances in 24 tasks (hazbrief-mcp:HB-217, seldon:SEL-041, seldon:SEL-045, factory:FAC-73, ...) | cause: another dispatched session's machine-wide `pkill -f` sent SIGTERM to the gate's inner pytest (record: factory:docs/evidence/fac249/reproduce.md) | change: removes the cause

## What was experienced

- At 2026-12-04T04:09:11.689Z factory's FAC-247 session (worktree `prancy-munching-eich`) ran
  `pkill -f "pytest -q -p no:cacheprovider"` to stop a suite it had started by mistake.
- `pkill -f` matches every process of the user on the machine, and its default signal is SIGTERM. The inner pytest
  of factory's `tests/test_fac127.py`, running inside OODA-249's merge gate at that moment, matched and ended with
  -15. OODA-249 (`6d3d5f47`) was blocked `regate_red`.
- FAC-249 reproduced it: main's base 20 of 20 green, OODA-249's branch 21 of 21 green, and read-only `pgrep -f` with
  the same pattern matches the inner argv (factory `docs/evidence/fac249/reproduce.md`, `pattern_match.json`,
  `runs.jsonl`). A sweep of every Claude transcript found no other sender in the window.
- `dispatch.guard` (seldon `controls`) takes only `deny_paths`. A dispatched session runs with permissions bypassed
  on a machine shared by every dispatcher, gate and suite of one user, and nothing refuses a signal sent by name or
  pattern.

## What factory asks

The session guard refuses a Bash call that signals processes the session did not start: `pkill`, `killall`, and
`kill` or `xargs kill` fed by `pgrep` or `ps`. Its refusal says to stop a run by the pid or process group the session
itself started. Seldon's ruling to make on the form (a deny list in `dispatch.guard`, or the guard's own rule), and
whether `kill <pid>` of a pid the session did not start is in scope.

A test kills nothing real: it feeds the guard the command strings above and asserts refusal, and asserts that
`kill <own pid>` and `kill -- -<own pgid>` still pass.

## Also observed (no ask yet)

FAC-249's own stop gate was stopped `limit_hang` ("no progress at 56.503 s") on `tests/test_fac127.py`, whose one
inner pytest prints nothing while it runs; under host load1 80 on 10 cores it took 61.58 s and passed. Recorded here
so a repeat is counted; factory has not asked for a change to the hang limit.

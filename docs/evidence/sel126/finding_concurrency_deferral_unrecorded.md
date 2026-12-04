# SEL-126 finding: a task deferred on concurrency, pass after pass, is in no record a tool reads

**Found by:** SEL-126, answering question 2 of filing 99960d24 (factory). It is filed here, not built: the task's
"What NOT to do" says not to build this fix.
**Code read at:** this branch's base, `1e52522c`.

## Where a concurrency deferral goes today

`plan_launches` (`seldon/core/dispatch.py:700-805`) returns `deferred: {task_id: {reason, with, overlap}}`, with the
reasons `exclusive_waits`, `exclusive`, `overlap`, `max_parallel`, a lane's slots and the writes edge. Then:

| Surface | Sees the deferral? | Where |
|---|---|---|
| Pass log (`logs/seldon_dispatch.log`) | **yes**: one `<id8> waits (<reason>) on ...` line per pass | `seldon/commands/dispatch_worktree.py:370-379` |
| `seldon dispatch status` (live, not a record) | **yes**, in a parallel project: the row reads `ineligible on c6` and c6 carries `deferred` | `_apply_plan`, `dispatch_worktree.py:465-471`; status computes it through `_survey`, `seldon/commands/dispatch.py:345-352`, and prints it at `:954-961` |
| Last-pass record (`dispatch_last_pass.json`) | **no** | `_record_last_pass`, `seldon/commands/dispatch.py:2335-2355`, lists rows whose `first_refusal_reason` is set, and `first_refusal_reason` (`seldon/core/dispatch.py:3290-3328`) has no c6 branch |
| Stuck streak (`dispatch_stuck.json`, the `dispatch_stuck` alarm) | **no** | `_stuck_refusals`, `seldon/commands/dispatch.py:2609-2619`, uses the same `first_refusal_reason` |
| Portfolio brief (`seldon go --portfolio --brief`) | **no** | `seldon/core/portfolio.py:272-286` reads only the last-pass `refused` count and lines, and the notified stuck streaks |
| Ready mark in `seldon task list` | **no** | `seldon/commands/task.py:303`: `ready = state open and no unsatisfied waits_on`. It reads the precedes view only, never the dispatcher's plan |

So a recorded surface has it only in the log. A tool sees it only while it runs `seldon dispatch status` at that
moment. That matches what factory saw: `refused: []`, an empty stuck file, a clean brief, and the ready mark on FAC-158
and on every task behind it.

## Why a deferral is not a refusal, and why that is still the gap

DN-006 decision 7 keeps standing conditions out of the event log, and the comment at `dispatch_worktree.py:370-372`
says a wait "is not a refusal and writes no event". That ruling stands. The gap is narrower. A deferral that repeats
for N passes on the same `with` is a queue that has stopped, which is the fact `dispatch_stuck` exists to raise
(`_stuck` docstring: "a record of a queue that has stopped, which is the opposite fact" to decision 7's silence). The
stuck streak cannot see it, because it counts only `first_refusal_reason`.

## The fix it would take (not built here)

1. `_record_last_pass` writes a `deferred` list beside `refused`: `{task_id, reason, with, source_file}` from each row's
   `criteria.c6.deferred`. It is a file overwritten each pass, so decision 7 is untouched.
2. `_stuck_refusals` counts a c6 deferral as the criterion `deferred_<reason>`, so the existing streak arithmetic
   (`advance_stuck`, one event per streak) raises one `dispatch_stuck` after the configured number of passes. Its
   threshold goes in `stuck_after_passes_by_criterion`, not in code. An exclusive wait behind a long build is normal
   for some passes, so a value above the default 3 is likely; measure it from factory's log before setting it.
3. `portfolio.read_repository` carries the last pass's `deferred` count into the brief's line, as it does `refused`.
4. Leave `seldon task list`'s ready mark alone. It is the precedes view by design (AD-029), shared with the briefing.
   Instead, the list can append the last pass's deferral reason to a ready row that the last pass deferred, read from
   the last-pass file.

Tests: a two-slot pass with one exclusive candidate behind a running task writes the candidate under `deferred` in
the last-pass file; N such passes raise one `dispatch_stuck` with criterion `deferred_exclusive_waits`; the brief's
line counts it.

**Prior art:** a stalled queue entry is a starvation or liveness condition. The standard remedy is aging or a
watchdog on the waiting item, as in the dispatcher's own stuck streak (ADDENDUM_01 decision 6b). This extends that
existing watchdog to a criterion it cannot see; it does not add a new mechanism.

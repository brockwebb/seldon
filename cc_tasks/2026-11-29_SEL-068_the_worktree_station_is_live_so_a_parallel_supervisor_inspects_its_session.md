# SEL-068: the worktree station is live, so a parallel supervisor inspects its session as the serial pass does

**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-11-29. **Filed by:** SEL-065 (`f7334e26`), answering factory `5cf5bdaf` item 1 ("name the work that
makes the worktree station live, and carry it as a task").
**After:** 2026-11-29_SEL-065_seven_open_filings_about_the_dispatchers_launches_merges_and_stations_are_answered
**Governing:** AD-037 (R6, R9: the stations, and parallel dispatch held until they are live for the sessions a
parallel pass launches).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary for the agent. Zero model calls in code.
**Spend:** est. 0.45M agent tokens. Basis: one call-site change, one flag and one end-to-end test through the
parallel supervisor. SEL-065's reference class: build tasks have a median of 245k actual and an 80th percentile of 416k.
**Parts:** A 1.00.
**Network:** none
**Exclusive:** yes (seldon's dispatcher code is shared by every project's dispatcher)

## What is known (read in SEL-065, 2026-11-29)

- `seldon/core/stations.py` `stations_live()` returns `"worktree": False` as a literal. Its comment says the worktree
  supervisor's session "writes to the worktree's event store, which the primary's inspector does not read". That
  reason no longer holds. AD-038-R4 sends `part-complete`, `boundary` and `first-article` to the primary checkout's
  store from a linked worktree, and SEL-065 (AD-037-R25) does the same for `stop` and `huddle`.
- What is still missing is the inspection. The serial pass's worktree launch (`seldon/commands/dispatch.py`, the
  `_run(...)` call after `ST.holder_inspector`) passes `inspector=`, `inspect_every_s=` and `on_reap=`. The parallel
  supervisor (`seldon/commands/dispatch_worktree.py` `_supervise`) passes none of them. So no milestone, first article,
  spend ceiling or reap is evaluated for a session that a parallel pass launched.
- `seldon dispatch status` names the station not live (SEL-065): `parallel : held by the station(s) not live: worktree`.

## Part A: the supervisor inspects its session and the flag is read from the code path

1. Write a red test first: a parallel-pass launch (`max_parallel: 2` with a scratch opt-in record, as
   `tests/test_dispatch_parallel_held.py` builds one) whose stub session appends a `part_complete` to the primary's
   store. The supervisor must write the station's `milestone` for it before the session ends. Then give `_supervise`'s
   `S._run` the same `inspector`, `inspect_every_s` and `on_reap` the serial worktree launch passes.
2. Replace the literal with a reading of the code path, as stations (a) to (d) are read. For example, `_supervise`
   holds the inspector the serial launch uses. Drive it in `tests/test_dispatch_parallel_held.py`, so `stations_live()`
   reads `all: true` only while the supervisor inspects.
3. Do not write an opt-in record for any project. AD-037-R9's demand condition is the opt-in record's to measure. Once
   this merges, `seldon dispatch status` says that an opt-in written now takes effect.

Acceptance:
- `check: python -m dotenv -f .env run -- python -m pytest tests/test_dispatch_parallel_held.py -q`
- `check: python -c "from seldon.core.stations import stations_live; assert stations_live()['worktree'] is True"`

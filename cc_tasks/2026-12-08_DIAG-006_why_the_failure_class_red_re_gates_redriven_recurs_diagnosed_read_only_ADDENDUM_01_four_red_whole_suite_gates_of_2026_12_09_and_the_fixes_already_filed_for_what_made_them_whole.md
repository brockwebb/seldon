# ADDENDUM 01 to 2026-12-08_DIAG-006_why_the_failure_class_red_re_gates_redriven_recurs_diagnosed_read_only: four red whole-suite gates of 2026-12-09, and the fixes already filed for what made them whole

**Author:** OODA knowledge source on cbbc822a (AD-038-R16)
**Date:** 2026-12-09. Read-only, like the task. Sources:

- seldon SEL-208's RESULT
  (`cc_tasks/2026-12-09_SEL-208_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_a_due_run_is_not_starved_by_sessions_in_flight_RESULT.md`).
- DIAG-008's evidence. Read it at `docs/evidence/diag008/README.md` once DIAG-008 has merged. Until then read it from
  the kept branch: `git show worktree-twinkly-herding-teacup:docs/evidence/diag008/README.md`.

## What the record now holds for this class

This task was filed at 2026-12-08T22:53Z. On 2026-12-09, after that, seldon gained four red merge gates:

- DIAG-004, SEL-155, SEL-162 and SEL-166 went red and were blocked.
- DIAG-008, which diagnosed them, is itself kept `regate_red`.

DIAG-008's README, sections 1, 5 and 6, gives what the record shows:

- **Each gate ran the whole suite** (5,667 to 5,712 tests), only because the reach table was past `max_age_s`
  (`coverage_map_stale`).
- **Each red test failed a bound in seconds:** `not settled after 120 s`, `not settled after 90 s`, a session not yet
  terminated, and a 0.1 s wall ceiling.
- **The load was high:** 14.1 to 16.0 on 10 cores, with five sessions and one or two other whole suites running.
- **Each test passed 3 of 3 alone**, both on main's head and in its own kept worktree.
- **None of the tests failed in a smaller gate** since 2026-12-05.

SEL-208 states the cause of the whole-suite gates with a record. Here is its failure-class line, data quoted from its
RESULT:

> **Failure class:** kind:gate_full:coverage_map_stale | ... | change: removes the cause

## What this session does, in addition to the base task

1. Count how many members of this class in your window are gates that ran the whole suite because of a table reason:
   `coverage_map_stale`, `_missing` or `_unreadable` in the `gate_run` record's reasons. Of those, count how many
   failed a bound in seconds. Put both counts in `docs/evidence/diag006/`. `docs/evidence/diag008/tools/gate_records.py`
   reads the reasons.
2. Treat these as two conditions, and name them separately:
   - **(i) What made the gate whole.** Already fixed or filed:
     - seldon SEL-208, merged: the table is re-recorded before it goes stale.
     - seldon SEL-209R2 (`cd4aacea`), proposed: a change with no path the table plans stays scoped under an untrusted
       table.

     List both under `## Fixes already filed by others`, with SEL-208's failure-class line as its RESULT states it.
     File nothing for (i).
   - **(ii) Tests whose bound in seconds fails under load.** This is still open. Check whether SEL-154, which recorded
     that timer slack decides sub-second tests, or any other task already covers it before you file anything.
3. SEL-208's monitor predicts no `coverage_map_stale` gate runs once it is promoted, and at most the number of lanes
   in one episode. If a red re-gate in your window still has a table reason after that promotion, say so. That is
   evidence against SEL-208's prediction and goes in the RESULT with its store line.

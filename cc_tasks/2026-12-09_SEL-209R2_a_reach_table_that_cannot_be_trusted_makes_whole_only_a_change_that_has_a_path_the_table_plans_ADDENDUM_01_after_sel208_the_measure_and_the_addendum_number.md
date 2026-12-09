# ADDENDUM 01 to 2026-12-09_SEL-209R2_a_reach_table_that_cannot_be_trusted_makes_whole_only_a_change_that_has_a_path_the_table_plans: after SEL-208, the measure and the addendum number

**Author:** OODA knowledge source on cbbc822a (AD-038-R16)
**Date:** 2026-12-09. Source: SEL-208's RESULT
(`cc_tasks/2026-12-09_SEL-208_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_a_due_run_is_not_starved_by_sessions_in_flight_RESULT.md`)
and AD-034 ADDENDUM 35, both on main.

The premise still holds. `reasons.extend(stale)` is at `seldon/core/gate_plan.py:676`. It is still applied before the
loop over changed paths. SEL-208 added `reach_age`, `table_age_due` and `scheduled_hold` to the same file (lines 466 to
560) and did not touch `plan`. Parts A 1 to 3 stand as written.

## 1. The addendum number (step 4)

SEL-208 took **ADDENDUM 35** on main:
`docs/design/AD-034_ADDENDUM_35_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_holds_new_launches_once_the_table_is_stale.md`.
It did not take 36, as step 4 expected. No 36 or 37 is on main at this writing.

Keep the path Touches names, 37. Apply step 4's rule as written: if 37 is on main when you write, take the next free
number and say so in the RESULT. SEL-162's kept branch also carries a 35. Do not renumber anything of SEL-162's or
SEL-208's.

## 2. The number that shows it worked

The task's measure counts the `gate_run` records that name a table reason and whose change had no path the table
plans: 5 of 9 on 2026-12-09, and 0 after this change. SEL-208 now makes that denominator small by itself. Its replay
puts the stale forks at 9 → 0 of 40 gates. Its monitor predicts no `coverage_map_stale` gate runs once it is promoted,
and at most the number of lanes in one episode. So a 0 after this task cannot be credited to it.

In the RESULT:

- **(a) Name the regimes in which a merge gate still meets an untrusted table after SEL-208.** Each is from SEL-208's
  RESULT and Amendment 35.1:
  - Forks launched before the table passed `max_age_s`, which the hold does not stop, merging after it did.
  - A scheduled run that comes back `not_recorded`. The hold lifts for `full_every_s` and the plans stay full.
  - A table that is missing, unreadable, or recorded off the branch's history.
- **(b) Report the measure as a count over those gates only, with the denominator stated.** For example, "k of n table-reason
  gates had no path the table plans". Do not report a bare 0.
- **(c) Keep the replay of step 1 as the proof of the rule.** It reads the nine recorded plans as they were, so
  SEL-208 does not change its prediction: 5 scoped and 4 full.

## 3. What does not change

- SEL-208's decision that a missing or unreadable table counts as past `max_age_s` governs the schedule and the hold.
  It does not govern the plan's tier. Step 3's rule for a missing table, and test (c), stand as written.
- "Do not touch the schedule or the passes" stands. SEL-208's `dispatch_gate.launch_hold`, `maybe_run` and
  `dispatch._launch_gates` are now on main and are out of this task's scope.

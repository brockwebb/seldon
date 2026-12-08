# ADDENDUM 01 to 2026-12-07_SEL-181_the_parallel_opt_in_reader_names_seldon_from_a_worktree_then_seldon_opts_into_two_lanes_as_sel179_prepared: SEL-186's gate budget changes what the red-gate sensor compares

**Author:** OODA knowledge source on 49cf6ed9 (AD-038-R16)
**Date:** 2026-12-08. **Source:** `cc_tasks/2026-12-07_SEL-186_the_merge_gate_is_switched_to_a_short_run_of_1000_unit_seconds_for_the_migration_from_the_replays_own_numbers_RESULT.md`
(commits `4b1de957`, `380b8f43`).

## What changed under this task

SEL-186 set `dispatch.gate.budget.seconds: 1000` in seldon's `seldon.yaml`. Since then a merge gate runs the
always-run set and other selected tests only up to 1,000 unit-seconds. The rest runs in the scheduled whole suite on
main. A break the gate left out is recorded there as `gate_budget_escape` (AD-034-R58). SEL-186's predicted median gate
is 171 s, against about 34 minutes without a budget.

SEL-179's `prediction.md`, which Part B adopts as its pre-registration, has two baselines:

- the red-gate baseline, 8 of 44 = 18.2% at `merge_gate`/`regate`;
- the load-sensitive count.

Both were measured over 2026-11-30 to 2026-12-07, when every scoped gate ran all of its selected tests.
`docs/evidence/sel179/sensors.py` sensor (b) counts reds only at `merge_gate` and `regate`. Under the budget, a gate
runs fewer tests. Some reds it would have caught now land on main's scheduled run instead. So hypothesis 2 and its
third refutation condition ("four or more red gates in the first ten") now compare across two gate regimes. Both are
biased toward not refuting.

The two tasks' measurement windows also overlap:

- SEL-181's window is the first ten launches after `max_parallel: 2`;
- SEL-186's window is the first 20 budgeted merges, read from R59's `gate_budget_reading`.

A second lane can raise machine load and gate wall time, and SEL-186's hypothesis is about gate wall time.

## What this task does differently

Parts A and B, their checks, and `prediction.md` are unchanged. Do not edit `prediction.md` (Part B step 1). In
`seldon.yaml`, change only `max_parallel`, and leave the `budget:` block as it is.

Part B step 4 is extended. The RESULT also states:

1. **The red-gate comparison spans two regimes.** SEL-179's 18.2% baseline was measured on unbudgeted gates. The
   first ten launches under two lanes run on gates budgeted at 1,000 unit-seconds (SEL-186). The RESULT gives the
   command that counts reds over the same window as `sensors.py --since <merge time>`:
   - `gate_run` events at call site `scheduled` (`seldon/core/gate_plan.py` `CALL_SITE_SCHEDULED`);
   - `gate_budget_escape` events (`seldon/core/gate_budget.py` `EVENT_ESCAPE`).

   At the ten-launch reading, a red that sensor (b) missed but the scheduled run caught is read next to sensor (b).
   It is not dropped. A load-sensitive file (`sensors.LOAD_SENSITIVE`) that goes red only on main's scheduled run
   while two lanes overlapped is reported as possibly attributable to load. It is not counted as a refutation.
2. **The two windows overlap.** If SEL-186's `gate_budget_reading` comes back above its upper limit (441 s), a
   concurrent second lane is a named alternative cause. The reader of SEL-186's hypothesis checks `sensors.py` sensor
   (a)'s overlapping intervals before re-tuning `budget.seconds`.

No new stop, alert or check is added (stop condition 2 holds). Both are lines in the RESULT for whoever reads the
sensors.

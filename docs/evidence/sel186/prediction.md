# SEL-186: the prediction for a merge-gate budget of 1,000 unit-seconds, written before the change

**Date:** 2026-12-08. **Task:** `cc_tasks/2026-12-07_SEL-186_the_merge_gate_is_switched_to_a_short_run_of_1000_unit_seconds_for_the_migration_from_the_replays_own_numbers.md`.
**Governing:** AD-034 ADDENDUM 34 (R56 to R59), section 5's form of hypothesis; AD-034-R38 (the scheduled whole suite
on main). **Committed before** `seldon.yaml` sets the budget (task step 2).

## 1. How the numbers were made

- Command, run in this worktree on 2026-12-08 (no model call, no test run, tokens 0, a few seconds):

  ```
  python docs/evidence/sel174/tools/budget_replay.py . docs/evidence/sel174/data docs/evidence/sel186/budget_replay_rerun.json
  ```

- This is SEL-174R's replay, unchanged. It reads SEL-174R's data (`docs/evidence/sel174/data/`):
  - the week's 77 scoped code merges;
  - the recorded gate runs;
  - SEL-169's 22 seeded faults.
- The code it plans with (`seldon/core/gate_budget.py`, `seldon/core/gate_plan.py`) has no diff against the promoted
  release `02c69836`. The re-run reproduces SEL-174R's 1,000 row exactly: 21 of 22 seeds caught, and a predicted wall
  of mean 212.9 s, median 170.6 s and worst 1,829.7 s.
- Wall time is predicted as planned unit-seconds times 0.17087. That is the record's median wall seconds per
  unit-second over passing scoped gates (`gate_budget._wall_per_test_second`).

## 2. The centre and natural limits at 1,000

Wheeler's individuals chart (`stations.xmr_limits`) over the 77 predicted gate walls, as SEL-174R took its limits for
9,098:

| | value |
|---|---|
| centre (mean) | 212.9 s |
| mean moving range | 85.9 s |
| lower natural limit | -15.6 s, floored at 0 |
| upper natural limit | 441.4 s |
| median | 170.6 s |
| worst | 1,829.7 s (merge 269c8ce6: its always-run set alone was 10,708 unit-seconds, Elbaum's priority 1) |
| merges where the budget binds | 73 of 77 |
| always-run set, median | 94 unit-seconds |

The `hypothesis` block in `seldon.yaml` therefore reads: `after_merges: 20`, `gate_s_centre: 213`, `gate_s_lnpl: 0`,
`gate_s_unpl: 441`.

## 3. A cross-check against recorded gates of this size

The coefficient 0.17087 is a median. SEL-174R's open item 1 says a small scoped run pays a start-up cost that a large
run spreads over more files. The record's passing scoped gates that planned 1,390 to 1,551 unit-seconds, slightly above
this budget, are these (`docs/evidence/sel174/data/gate_records.json`, the reach table's unit seconds):

- 37 runs;
- actual wall 163 to 543 s;
- median 232 s;
- wall per unit-second 0.117 to 0.388.

The 5 gates near 120 unit-seconds took 30 to 74 s. So the actual centre of the first 20 budgeted merges may sit above the
replay's 213 s. It is still expected well under 600 s. If it lands above 441 s while the median stays under 600 s, the
cause to read first is the wall estimate, not the budget. The budget would then be confirmed and the coefficient
re-measured.

## 4. Hypothesis

At `seconds: 1000`, Wf 12 h and We 48 h, over the first 20 budgeted merges (R59's `gate_budget_reading.comparison`):

- **H1, gate time.**
  - The median actual gate wall is near 171 s and under 600 s (`dispatch.gate.warn_seconds`).
  - The centre of the 20 lies inside 0 to 441 s.
  - No gate exceeds 1,830 s, unless that gate's always-run set alone exceeds the allowance (as 269c8ce6's did).
- **H2, faults before merge.** At least 21 of SEL-169's 22 seeds are caught before merge in the replay; the measured
  value is 21 (S17 is missed, as SEL-174R recorded). 418 of the seeds' 536 failing files are found only after merge, by
  the scheduled run on main. That count is reported, not bounded.

## 5. What refutes it

- A median actual gate wall above 600 s over the first 20 budgeted merges.
- The scheduled run on main going red on more than half its runs in its first 7 days because of files a budgeted gate
  left out. The test is R58's `gate_budget_escape` records against the run's failures.

The remedy for either is to move the value within R56's range (0 to 18,682) by a one-line task. Per the replay, 2,000
catches 22 of 22 at a predicted median of 341 s. Nothing here adds a stop, alert or check-in.

## 6. How long a break outside a change's own tests can go unseen

- The scheduled whole suite on main runs once `full_every_s` (86,400 s) has passed since the newest full gate.
  `full_overdue_s` runs it before a launch after two days.
- A break that the budgeted gate left out can therefore wait up to about 24 hours. In that time it merges, and later
  changes land on top of it.
- R39 closes the merges that can change a test once the scheduled run is red. R58 names the change whose gate left the
  failing file out.
- No interval is changed here (SEL-182R ADDENDUM 01 section 3).

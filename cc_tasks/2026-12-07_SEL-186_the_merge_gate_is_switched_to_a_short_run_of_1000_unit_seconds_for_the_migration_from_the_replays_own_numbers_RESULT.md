# RESULT: SEL-186, the merge gate is switched to a short run of 1,000 unit-seconds for the migration

- **What a gate runs now.** Before merge, a scoped gate runs the always-run set: the change's own tests, files that failed
  in the last 12 hours, files that have not run in 48 hours, and new files. It then runs other selected tests up to
  1,000 unit-seconds. Everything else runs in the nightly whole suite on main.
- **Predicted gate time.** About 3 minutes at the median (171 s), against about 34 minutes without a budget.
- **How a break outside a change's own tests is found.** By the scheduled whole suite on main, within about a day.
  A red run closes the merges that can change a test (R39). It also records which change's gate left the failing file
  out (R58, `gate_budget_escape`).

**Date:** 2026-12-08. **Task:** `cc_tasks/2026-12-07_SEL-186_the_merge_gate_is_switched_to_a_short_run_of_1000_unit_seconds_for_the_migration_from_the_replays_own_numbers.md`
(no addenda). **Commits:** `4b1de957` (prediction, before the change), `380b8f43` (the switch-on).
**Evidence:** `docs/evidence/sel186/`.

Recall used: seldon:2026-12-06_SEL-174R_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest_as_the_field_does_RESULT, seldon:2026-12-07_SEL-182R_before_merge_the_gate_runs_only_what_elbaum_2014_runs_there_and_the_scheduled_run_on_main_runs_everything

- SEL-174R's RESULT supplied two things:
  - the exact `budget` block (its "Switching it on" section);
  - the list of the gate's test files (its Checks section).
- SEL-182R supplied two things, from its kept branch and its ADDENDUM 01:
  - the corrected promotion check;
  - the `gate_budget_reading` command.

## This task's own gate

- **The merge gate.** This change alters `dispatch.gate`, so the merge gate is a full run (`gate_config_changed`).
  The record's whole-suite runs take 17 to 60 minutes, and the last measured one took 45.6 minutes.
- **What this session ran.** It did not run the whole suite, as the task instructed. It ran these:
  - **The gate's test files**, the step 5 set: 141 passed in 134.9 s (`docs/evidence/sel186/gate_tests.txt`):
    - `test_sel174_*`;
    - `test_sel041_gate_plan`, `test_sel041_gate_call_sites`;
    - `test_sel055_scheduled_gate`;
    - `test_sel094_gate_records`;
    - `test_sel171_*`, `test_sel175_*`.
  - **Tests that read seldon's own `seldon.yaml`**: 10 files, 296 passed in 110.7 s
    (`docs/evidence/sel186/seldon_yaml_reader_tests.txt`).
  - **The real loader.** `seldon.core.dispatch.load_dispatch_config` loads this `seldon.yaml`, and `gate.budget` comes
    back as configured.

## Steps

1. **The promoted release reads the key.** The last promotion line in the primary's `logs/seldon_dispatch.log` is
   `release: promoted ab64177f… -> 02c698361fdf…`.
   - `git show 02c69836:seldon/core/gate_plan.py` reads `budget` (lines 104-105, 221, 675-678).
   - `seldon/core/gate_budget.py` exists there.
   - `git diff 02c69836 HEAD -- seldon/core/gate_budget.py seldon/core/gate_plan.py` is empty.
   - So stop condition 1 does not apply.
2. **The prediction** is `docs/evidence/sel186/prediction.md`, committed in `4b1de957` before the change.
   - SEL-174R's `budget_replay.py` was re-run unchanged (`docs/evidence/sel186/budget_replay_rerun.json`). It reproduces
     the 1,000 row exactly:
     - 21 of 22 seeds are caught before merge (S17 is missed);
     - predicted gate wall: mean 212.9 s, median 170.6 s, worst 1,829.7 s.
   - The XmR limits over the week's 77 merges run from 0 to 441.4 s (the lower limit, -15.6 s, is floored at 0), with
     the centre at 212.9 s.
   - A cross-check against the record: 37 passing scoped gates of 1,390 to 1,551 unit-seconds took 163 to 543 s
     (median 232 s). So the actual centre may sit above 213 s and still under 600 s. Section 3 of the prediction says
     what to read first if it does.
3. **`seldon.yaml`.** Under `dispatch.gate:`, after `warn_seconds: 600`, SEL-174R's block was added with these values:
   - `seconds: 1000`;
   - `hypothesis`: `after_merges 20`, `gate_s_centre 213`, `gate_s_lnpl 0`, `gate_s_unpl 441`.

   A comment names SEL-186, the replay table, AD-041's migration, and the re-read from R59. Nothing else changed.
4. **The test.** `test_seldons_own_configuration_does_not_set_the_budget` became
   `test_seldons_own_configuration_sets_a_budget_inside_r56s_range`. It checks three things:
   - the block is present;
   - the block loads through `gate_budget.load_config`;
   - `0 < seconds <= 18,682`.

   The lower bound is strict because the loader refuses 0. The test that 0 is refused is unchanged, and no other test
   was touched.
5. **Checks:** see "This task's own gate" above.

## Reading the result after 20 budgeted merges

In a shell in `~/GitHub/seldon` (tested on 2026-12-08: it prints `None` until the first budgeted scheduled run):

```
python -c "import json; from pathlib import Path; from seldon.core.events import read_events; ev=[e for e in read_events(Path('.')) if e.get('event_type')=='gate_budget_reading']; print(json.dumps(ev[-1]['payload'], indent=1) if ev else None)"
```

- `comparison.actual` should have its centre inside 0 to 441 s.
- The median gate should be under 600 s.
- The hypothesis is refuted if either of these holds:
  - the median is above 600 s over the 20;
  - the scheduled run on main is red on more than half its runs in the first 7 days from left-out files (the
    `gate_budget_escape` records).
- The remedy for either is a one-line task. Per the replay, 2,000 catches 22 of 22 at a predicted median of 341 s.

## Open items

1. **`*.log` is gitignored**, so the test outputs are kept as `.txt` files.
2. **Unseen-break window.** No interval was changed. SEL-182R's ADDENDUM 01 section 3 report holds as written: a break
   can go unseen for up to about 25 hours, and about half that on average.

## Spend

The replay made no model calls (tokens 0) and took a few seconds. The session used 93,962 tokens in 549 s, against an
estimate of 0.2M (`part_complete` 49cf6ed9, Part A).

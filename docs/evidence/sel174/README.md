# SEL-174R evidence: the merge gate's budget, its long run, and the experiment

**Task:** `cc_tasks/2026-12-06_SEL-174R_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest_as_the_field_does.md`
(ADDENDA 01 to 03). **Decision:** `docs/design/AD-034_ADDENDUM_34_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest.md`.
No tool here makes a model call or runs a test: tokens 0.

| file | what it is |
|---|---|
| `budget_replay.md` | the long run, the range and the point, the experiment, the hypothesis against the result (Part A step 2) |
| `red_before_wiring.txt` | Part B step 1: the new tests, 13 red before the plan step and the scheduled run were wired in (7 config and sensor tests of the module itself passed) |
| `data/gate_records.json` | every `gate_run` record in the primary's store, reduced: time, call site, tier, outcome, seconds, tests, failed files |
| `data/junit_seconds.json.gz` | test-seconds per test file in each of the 76 per-test JUnit files in `logs/dispatch/` |
| `data/merges.json.gz` | every fast-forward main's reflog holds (152), planned by the built planner against `state/reach_table.json.gz`, with the table's unit seconds |
| `data/merges.checkpoint.jsonl` | the merge loop's per-merge checkpoint (keyed by merge, base, table commit, planner digest) |
| `data/seed_plans.json` | SEL-169's 25 seeds planned against the current table, selected files kept; S16's failing set per ADDENDUM 03 |
| `data/budget_replay.json` | the experiment: each seed and each week merge through `gate_budget.apply`, at each budget |
| `tools/long_run.py` | makes the first four data files |
| `tools/seed_plans.py` | makes `seed_plans.json` (SEL-171's `seed_check.py` method, lists kept) |
| `tools/budget_replay.py` | makes `budget_replay.json` |

## How each was made (in order)

1. `python docs/evidence/sel174/tools/long_run.py <worktree> <primary checkout> /tmp/sel174/clone docs/evidence/sel174/data`
   (about 4 minutes; re-running resumes from the checkpoint; a changed planner or table re-plans).
2. `python docs/evidence/sel174/tools/seed_plans.py <worktree> /tmp/sel174/seeds docs/evidence/sel174/data/seed_plans.json`
3. `python docs/evidence/sel174/tools/budget_replay.py <worktree> docs/evidence/sel174/data docs/evidence/sel174/data/budget_replay.json`
   (seconds).

The hypothesis in ADDENDUM 34 section 5 was committed (70c39465) before step 3 ran.

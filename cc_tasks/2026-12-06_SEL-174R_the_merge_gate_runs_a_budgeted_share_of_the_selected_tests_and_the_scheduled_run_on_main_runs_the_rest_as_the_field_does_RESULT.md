# RESULT: SEL-174R, the merge gate runs a budgeted share of the selected tests and the scheduled run on main runs the rest

**Done: Parts A and B are built and committed on this branch, with the budget off.** ADDENDUM 02 holds the switch-on
for its own change; the exact lines are under "Switching it on" below.

- **The method is Elbaum 2014's, read in the held copy.** Before merge, a selected test file always runs when it:
  - failed within a window Wf;
  - has not run within a window We;
  - is new.

  The other selected files fill a budget. Everything runs after merge, in R38's scheduled whole suite.
- **The budget's range comes from the long run.** Over 102 scoped code changes, the selected unit-seconds have
  centre 9,098. Their Shewhart limits span the whole suite, from 0 to 18,682. The starting point is the centre.
- **The hypothesis was committed before the experiment ran, and it stands.** At 9,098:
  - SEL-169's seeds: 22 of 22 caught before merge (S16 as ADDENDUM 03 sets it);
  - the week's merges: the mean predicted gate time is 18.9 min, against 26.8 min unbudgeted (0.70);
  - 150 of the seeds' 536 failing files would be found only after merge.
- **Sensors only.** One escape record per test file that fails on main after a budgeted gate left it out. One reading
  per scheduled run: the range, the drift, predicted against actual, and the hypothesis. Nothing stops on either.

**Date:** 2026-12-07. **Task:** `cc_tasks/2026-12-06_SEL-174R_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest_as_the_field_does.md`
(`6a2cb38c`) and its ADDENDA 01 (range from long-run statistics, hypothesis, monitoring), 02 (land with the
parameter off) and 03 (S16 re-judged). **Decision:** `docs/design/AD-034_ADDENDUM_34_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest.md`
(AD-034-R56 to R59; register records pending in `docs/decisions/register/pending/`). **Evidence:**
`docs/evidence/sel174/README.md`, `docs/evidence/sel174/budget_replay.md`.

Recall used: seldon:2026-12-06_SEL-171_the_merge_gate_selects_tests_for_a_code_change_from_the_recorded_reach_table_as_sel169s_note_sets_out_RESULT, seldon:AD-034-R38, seldon:2026-12-06_SEL-169_a_code_change_runs_the_tests_that_reach_the_code_it_changed_and_not_the_whole_suite_RESULT, seldon:2026-11-27_SEL-055_the_gate_runs_what_a_change_can_break_and_no_queue_waits_an_hour_for_a_one_line_change_RESULT

- SEL-171's RESULT gave three things this task reused:
  - the replay's counterfactual (one current table, staleness off);
  - the seed-check method;
  - the trap that a Part check naming a directory cannot pass. This task's Part A check names the AD-034 note, and it
    passes.
- AD-034-R38 is where what the budget leaves out runs.
- SEL-169's RESULT gave the seeds and the judged failing files.
- SEL-055's RESULT showed that R31's "last failed" leaves out scheduled runs, so inert branches do not close. R57
  reads the scheduled run's failures only among the files a plan already selected, so a plan that selects nothing
  stays inert.

## Part A: read, replay, and the decision on record

1. **What the sources do** (ADDENDUM 34 section 2; every source a held copy, read at the PDF page):
   - **Elbaum 2014, before merge** (p. 5, Algorithm 1). It takes suites that:
     - "have been observed to fail within window Wf";
     - "have not been executed within window We";
     - "are new".

     The windows are read on both sides of the merge. It does not use distance from the change or coverage.
   - **Elbaum 2014, after merge** (p. 6). The same three signals give priority 1, and no order is set within a
     priority. A time budget before merge is not Elbaum's. It cites Marijan's and Walcott's time-limited
     prioritisation (p. 3), and neither is held: *requires verification*.
   - **Memon 2017** ranks by distance in the dependency graph (p. 2). seldon's record cannot feed distance. Memon
     rejects "rerun tests that failed recently" because of flakes (p. 2).
   - **What a red after-merge run gets:**
     - a notification (Memon p. 1);
     - the engineers' decision whether to go on (Elbaum p. 5);
     - finding the change that caused it, then rolling it back (Ananthanarayanan 2019 p. 2).
   - **What they measure:**
     - share of suites selected, execution time, and failures detected against running everything;
     - time to a failure (Elbaum p. 7).
2. **The long run and the experiment table**: `docs/evidence/sel174/budget_replay.md`. It holds:
   - 126 gate records, 76 per-test JUnit files, and 152 merges, each planned by the built planner;
   - the distribution of selected unit-seconds, with its centre, its limits and its two humps;
   - the 7-day window (no drift);
   - for each of seven budgets: the seeds caught before and after merge, and the week's median and worst gate time.
3. **AD-034 ADDENDUM 34.** The budget is the parameter `dispatch.gate.budget`.
   - It starts at 9,098 unit-seconds, within the range 0 to 18,682, for the reason in section 3: the centre line caps
     the changes above the process average and leaves the lower hump alone.
   - Always run, whatever the budget:
     - R31's files: changed tests, last gate's failures, files the table does not hold;
     - R39's closure files;
     - every selected file that is new;
     - Elbaum's priority 1, under R57.
   - The hypothesis (section 5) was committed in 70c39465. The experiment then ran, and its result is section 7.
4. **A red scheduled run.**
   - What R39 does today: it rings once, opens an Issue, and closes merges that can change a test.
   - The sources **support** the notification and the reason: a red main collects changes, which makes the culprit
     hard to find.
   - The closure **is not in them**. Its Chromium source was cited from memory: *requires verification*.
   - They **contradict nothing**.
   - So no amendment is proposed. R58's escape records are the sources' step "identify the patch" taken from the
     record. Whether a rollback replaces the closure is the operator's question.
   - No stop, hold, alert or check-in was added.
- Check: `python -m seldon prior-art verify docs/design/AD-034_worktree_per_task_dispatch.md`: PASS, 162 checks pass, 0 fail (verdict event `6c0c779a`, committed in 61c6c769).

## Part B: built, off, and what escapes is recorded

1. **Tests first** (`tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py`, 20 tests).
   - Before the plan step and the scheduled run were wired in, 13 failed (`docs/evidence/sel174/red_before_wiring.txt`).
     The 7 that passed test the module's own functions.
   - Each of Part B step 1's three behaviours is a named test.
   - The other tests pin:
     - Wf, including a scheduled run's failure;
     - We, including the fail-safe empty record;
     - changed tests and the order;
     - the configuration, and that a budget needs the table;
     - that seldon's `seldon.yaml` sets no budget (ADDENDUM 02);
     - the escape records, the monitor rows and the reading.
2. **Built.** `seldon/core/gate_budget.py`, called from `gate_plan.plan` after SEL-171's selection, for a scoped plan
   only.
   - With `budget: none` (the default) a plan has no `budget` key and is what SEL-171 made it.
   - The `gate_run` record carries the `budget` block, which names every file left out.
   - The predicted gate seconds are planned unit-seconds times the record's median wall seconds per unit-second over
     passing scoped gates.
3. **The sensor.** `dispatch_gate.budget_records` runs after each scheduled run's own record.
   - It writes one `gate_budget_escape` per test file the run failed that a landed change's budgeted gate left out
     since the last green run. Each names the test, the change (task, branch, gate record) and the budget in force.
   - Where a budget is set, it also writes one `gate_budget_reading`: the range, the drift, the predicted-against-actual
     chart, and the hypothesis compared once 20 budgeted merges exist.
   - A sensor error is printed and kept; it never loses the gate's record.
   - Nothing reads either event to stop anything.
4. **Numbers.**
   - **Gate minutes for the week's 77 scoped code merges** (predicted at 0.171 wall seconds per unit-second):

     | | mean (min) | median (min) | worst (min) |
     |---|---|---|---|
     | before (no budget) | 26.8 | 34.1 | 50.3 |
     | after (9,098 unit-seconds) | 18.9 | 25.9 | 30.5 |

     The 8 full plans that week are unchanged.
   - **Seeds:** 22 of 22 caught before merge at 9,098; 150 of 536 failing files are found only after merge.
   - **Lower budgets:**
     - at 1,000, S17 is missed;
     - at 2,000 and above, all 22 are caught.
- Check: `python -m pytest tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py -q -p no:cacheprovider`: 20 passed.

## Switching it on (ADDENDUM 02: its own change, after the promotion)

**When:** after `logs/seldon_dispatch.log` shows the dispatcher promoted a release whose commit contains this branch's
merge. Earlier, the running release refuses `budget` as an unknown key of `dispatch.gate`, and every pass dies in
`load_dispatch_config`. That is the outage ADDENDUM 02 records.

In a Claude Code session in the seldon repository, as one small task, or by hand in the primary checkout:

1. In `seldon.yaml`, under `dispatch.gate:`, after `warn_seconds: 600`, add:

   ```yaml
       # SEL-174R (AD-034 ADDENDUM 34, R56 to R59): the merge gate runs the always-run set and the rest of the selected
       # tests up to `seconds` (reach-table unit seconds); the scheduled run on main runs the rest. Range 0 to 18,682
       # (the long run's natural limits, floored and capped by the suite); 9,098 is the long run's centre line
       # (docs/evidence/sel174/budget_replay.md). Wf 12 h and We 48 h are Elbaum 2014's (p. 6), We = full_overdue_s.
       budget:
         seconds: 9098
         failure_window_s: 43200
         execution_window_s: 172800
         recent_window_s: 604800
         min_points: 10
         hypothesis:
           after_merges: 20
           gate_s_centre: 1147
           gate_s_lnpl: 0
           gate_s_unpl: 2627
   ```

2. That change alters `dispatch.gate`, so its own gate is full (`gate_config_changed`), as it should be.
3. The check that the fix did what it claimed comes after 20 budgeted merges, from the next scheduled run's
   `gate_budget_reading`. Its `comparison.actual` (centre and limits of those merges' actual gate seconds) should sit
   inside 0 to 2,627 s with a centre near 1,147 s. Its `monitor` chart shows the predicted-against-actual difference
   and its limits.

## Open items found on the way

1. **The wall-time estimate is coarse.** Across the record's 48 passing scoped gates, wall seconds per unit-second run
   from 0.117 to 0.684. A scoped run pays start-up that a full run spreads over more files. R59's monitor measures this
   once the budget is on. The hypothesis's limits are wide for that reason.
2. **The windows are Elbaum's values, not seldon's.** Wf = 12 h is Elbaum's median. We = 48 h is Elbaum's largest
   value and equals R38's `full_overdue_s`. R59 reads only the budget's range. Tuning Wf and We from seldon's record is
   not built ("the parameters can be dynamically tuned", Elbaum p. 9).
3. **`test_dispatch_parallel` is the flake that Wf promotes most.** It has 13 recorded failures. Under R57 it runs in
   every plan that selects it for 12 hours after each one. That is a cost, never a missed fault. Elbaum's flakiness
   index (p. 10) would cut it, but no held source tested that index.
4. **Writes outside `Touches`.** This branch also changes:
   - `seldon/commands/dispatch_gate.py` (the scheduled run calls the sensors);
   - `docs/decisions/register/pending/` (the four ruling records);
   - `state/prior_art_queries.jsonl` (written by `prior-art verify`).

## Checks

- `python -m pytest tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py -q -p no:cacheprovider`: 20 passed.
- The gate's other test files (`test_sel171_*`, `test_sel041_gate_plan`, `test_sel041_gate_call_sites`,
  `test_sel055_scheduled_gate`, `test_sel094_gate_records`, `test_sel175_*`): 121 passed.
- `python -m seldon prior-art verify docs/design/AD-034_worktree_per_task_dispatch.md`: PASS, 162 checks pass, 0 fail (verdict event `6c0c779a`, committed in 61c6c769).
- Whole suite at `-n 6` with the primary's `.env`: 5,579 passed, 8 skipped in 2,733.8 s (45.6 min), exit 0.

## Spend

The tools made no model calls (tokens 0). The session's own tokens are as the dispatcher records them.

## For factory

- **What changed for you:** nothing. `dispatch.gate.budget` is `none` unless set, and a budget needs a reach table
  (R56), which factory does not name.
- **Steps to switch it on:**
  1. Switch on the reach table first, by SEL-171's RESULT's steps for factory (record, seed check, `coverage_map`).
  2. Read your own long run with `docs/evidence/sel174/tools/long_run.py` on your checkout. It needs your planner
     configuration and table, and it is checkpointed. Take the centre of your scoped code changes' selected
     unit-seconds and its limits.
  3. Replay your seeds through `gate_budget.apply` as `budget_replay.py` does. Write the hypothesis before you run it.
  4. Add `dispatch.gate.budget` with your values, after the release that holds R56 is promoted.
- **Facts to know:** your gate is about 11 s whole (ADDENDUM 13). A budget saves nothing there.

## For squiddy

- **What changed for you:** nothing. squiddy declares no slices and names no reach table, and its evidence is the kit
  pass record (AD-034-R16 to R18). R56 needs a table, and the loader refuses a budget without one.
- **Steps to switch it on:** first, SEL-171's steps for squiddy (declare slices and a `test_command`, record a table,
  pass a seed check). Then factory's steps 2 to 4.
- **A budgeted gate never writes your ledger.** The kit pass record stays first in the evidence order.

## For hazbrief-mcp

- **What changed for you:** nothing until you name a reach table and set a budget.
- **Steps to switch it on:** first, SEL-171's steps for hazbrief (your seed check under `--dist loadfile` and both
  pytest steps). Then factory's steps 2 to 4.
- **Facts to know:** your gate runs `-m 'not slow and not load_sensitive'` first. A budget trims only the test files
  the plan lists. Markers and slice commands always run (R56).

# SEL-152: seldon rules on ten filings that have waited 31 to 49 hours: each gets its fix task or a recorded decline

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-05. **Authored by:** factory OODA-303 (the coordinator), on two `filing_unanswered` episodes the factory's age watch raised (`7e62621f` at 48.4 h, `4a5a4b5f` at 48.3 h) and the eight next-oldest filings no task names, which reach the same age within a day.
**Governing:** AD-036 (a filing is a report, never a candidate: R6; a return closes answered filings: R17); factory F-054 item 1 (something missing is work); factory F-030 item 4 (seldon's changes are what a project in use reports: every filing below is from factory or squiddy, both in use). Prior art: SEL-105 (`cc_tasks/2026-12-02_SEL-105_seldon_rules_on_seven_waiting_filings_each_gets_its_fix_task_or_a_recorded_decline.md`), whose form this task repeats; each filing names the code it read.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.3M tokens. Basis: SEL-105 was estimated at 0.9M for seven filings of the same kind (read each against the code it names, rule, write at most one task file each, change no code); ten filings scale that to about 1.3M.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/filing_rulings_2026_12_05/
**Failure class:** seldon:filing | seen before: 3 (seldon:SEL-131, seldon:SEL-137, seldon:SEL-144) | cause: seldon receives filings faster than tasks answer them; on 2026-12-05 21 open filings were named by no task, the oldest 48.4 h (record: factory OODA-303 RESULT, change 1) | change: catches its effects | sfv: none (a backlog of reports, not a state reading)

## Why

On 2026-12-05 seldon held 30 open filings, and 21 of them were named by no task in `cc_tasks/`. The factory's age
watch raised the two oldest at 48.4 and 48.3 hours; the factory answers a filing within 48.23 hours at its 80th
percentile (112 self-cleared episodes). A filing nothing answers is a defect found and owned by nobody (factory's
anti-patterns page, AP-12). Each filing below ends with a question that is seldon's to rule on. This task makes the
rulings. It fixes nothing itself.

| Filing | id8 | Task file | From |
|---|---|---|---|
| 1 | `7e62621f` | `cc_tasks/2026-12-03_filing_from_factory_a_registered_tasks_exclusive_and_touches_can_be_changed_only_by_editing_its_spec.md` (and its ADDENDUM 01) | factory |
| 2 | `4a5a4b5f` | `cc_tasks/2026-12-03_filing_from_factory_registration_recall_prints_a_failure_class_arm_above_its_hits.md` | factory |
| 3 | `46a80497` | `cc_tasks/2026-12-03_filing_from_squiddy_registration_should_refuse_a_task_whose_check_runs.md` | squiddy |
| 4 | `dc4c5ad8` | `cc_tasks/2026-12-03_filing_from_factory_the_breaker_reading_matches_its_own_text_inside_a_tool_result_so_a_session_the_network_cut_off_is_recorded_classifier_breaker_and_not_resumed.md` | factory |
| 5 | `6414b62a` | `cc_tasks/2026-12-03_filing_from_factory_registration_warns_of_a_c7_refusal_when_the_event_store_is_outside_the_tree_which_is_the_designed_state_since_sel096.md` | factory |
| 6 | `cdeb2ec7` | `cc_tasks/2026-12-03_filing_from_factory_the_session_fixture_that_deletes_its_own_pytest_basetemp_unlocks_another_sessions.md` | factory |
| 7 | `c5d8f1b8` | `cc_tasks/2026-12-04_filing_from_factory_superseding_an_answering_task_by_its_replay_drops_the_filings_return.md` | factory |
| 8 | `61723744` | `cc_tasks/2026-12-04_filing_from_factory_a_stop_gate_whose_part_had_no_check_that_ran_says_pass_and_nothing_announces_it_and_a_leading_bang_still_registers.md` | factory |
| 9 | `56845f7b` | `cc_tasks/2026-12-04_filing_from_factory_an_addendum_merges_with_no_passing_verdict_for_its_family_and_the_next_task_that_cites_it_is_held.md` | factory |
| 10 | `c9b931e4` | `cc_tasks/2026-12-04_filing_from_factory_a_repository_can_be_adopted_for_dispatch_with_no_merge_gate_and_nothing_says_so_and_its_first_finish_with_no_evidential_check_is_blocked_ungated.md` | factory |

The eleven younger filings no task names (`ec971277`, `daedf226`, `99f90f8b`, `e05db53f`, `3b939985`, `454661b4`,
`36081464`, `cb542863`, `cca0dbbd`, `cf8ad351`, `39b75131`) are not in this task; the age watch raises each when it ages.

## Part A: a ruling on each filing

For each filing, in the order above:

1. Read the filing in full, with its addenda, and read the code it names on main as it is now. Search `cc_tasks/`,
   the decision register and `git log` for work since the filing that already answers it, in whole or in part (for
   example SEL-146, a check that needs a shell is refused in every project, for filing 3 and filing 8's leading bang;
   SEL-131, SEL-137 and SEL-144 for anything on filing and registration; SEL-150 for filing 5's event store; SEL-145
   and SEL-147 for filing 10's gate).
2. Rule, and record the ruling with its reason in `docs/evidence/filing_rulings_2026_12_05/rulings.md` (one section
   per filing, its id8 in the heading):
   - **fixed already**: name the commit or task that fixed it and close the filing with `seldon task close`, its
     reason naming that commit or task;
   - **fix**: write and register the fix task in seldon's own form (`seldon task number SEL`, Parts with an
     `Acceptance:` list of `check:` lines, Spend sized from actuals, `**Exclusive:** no` with a `**Touches:**` naming
     its files), whose file names the filing's id8 and its task file's stem, so the filing is answered by it. A fix
     for a ruling question states the choice made and why;
   - **decline**: close the filing with `seldon task close`, its reason stating why, and say in the ruling what
     would reopen it.
   One fix task may answer more than one filing when the change is one change (filings 8 and 3 both bear on what a
   `check:` line may run; filings 7 and 9 both on what a replay or an addendum carries), and then names each id8.
3. A fix task registered here is at most 1.8M tokens of Spend. Register at most four. A filing that needs a fix past
   that bound is ruled **fix, not yet filed**, with the reason, and stays open for the next check-in.

Acceptance:
- `check: test -f docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.
- `check: grep -q 7e62621f docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.
- `check: grep -q 4a5a4b5f docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.
- `check: grep -q 46a80497 docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.
- `check: grep -q dc4c5ad8 docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.
- `check: grep -q 6414b62a docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.
- `check: grep -q cdeb2ec7 docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.
- `check: grep -q c5d8f1b8 docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.
- `check: grep -q 61723744 docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.
- `check: grep -q 56845f7b docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.
- `check: grep -q c9b931e4 docs/evidence/filing_rulings_2026_12_05/rulings.md` passes.

## What NOT to do

- Change no code in this task. A fix is its own task.
- Delete nothing and signal no process (filing 6 is about another session's files): a removal is a fix task with its
  own guard.
- Do not answer a filing by naming it in a task that does not do its work; the age watch reads a task that names a
  filing as its answer, so a name without the work would hide the filing.
- Nothing is asked of the operator from this task; write no `for_operator` item.

RESULT's first lines: one line per filing, its id8, the ruling, and the task id or commit it points to.

# SEL-065: seven open filings about the dispatcher's launches, merges and stations are answered

**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-11-29. **Authored by:** the factory coordinator (factory FAC-85, `factory/cc_tasks/2026-11-29_FAC-85_the_weeks_allowance_is_used_in_full_by_tuesday_noon_on_work_worth_having_filed_across_the_repositories.md`; F-044, DN-003), as SQ-155 did for squiddy: open filings with a known fix, answered in one task. These are reports from projects in use (factory F-030 item 4).
**What is known before this starts (nothing re-measured by the coordinator).** Read each filing in full first:
- factory `294f6326`: `cc_tasks/2026-11-28_filing_from_factory_a_return_filed_before_its_answer_merges_launches_at_once_and_a_stopped_session_was_completed.md`
- factory `009d7ff2`: `cc_tasks/2026-11-28_filing_from_factory_a_premise_false_only_until_its_date_holds_its_task_forever.md` (SEL-061, 2098b773, is the live case: refused `premise_false` on every pass since 2026-11-28 01:57Z for a date premise of 2026-12-05, and the session start prints it CRITICAL)
- factory `29aca810`: `cc_tasks/2026-11-28_filing_from_factory_three_merge_blocks_the_coordinator_lands_by_hand_each_week.md`
- factory `12dc162d`: `cc_tasks/2026-11-28_filing_from_factory_a_path_no_dispatched_branch_may_write_in_any_lane.md`
- factory `b251a249`: `cc_tasks/2026-11-28_filing_from_factory_a_part_heading_with_no_separator_is_not_found_and_the_stop_gate_passes_it_with_zero_checks.md`
- factory `bd6d853d`: `cc_tasks/2026-11-29_filing_from_factory_the_stations_positive_number_check_passes_nan_and_inf.md`
- factory `5cf5bdaf`: `cc_tasks/2026-11-29_filing_from_factory_no_project_can_opt_into_parallel_dispatch_because.md` (items 2 and 3 here; item 1 is a task file or a recorded reason, not a build in this task)
**Governing:** AD-037 (R6, R9: stations and parallel dispatch), AD-038 (the dispatcher, its premises and returns), AD-036-R16/R17 (filings and returns). A fix that needs a decision none holds gets an addendum with prior art and a register record, and is not built here.
**Prior art:** from memory and UNVERIFIED unless confirmed and cited: a job scheduler's deferred (time-gated) state is distinct from a failed precondition (cron's and Airflow's `TimeDeltaSensor`/`execution_date` gating; a sensor waits, it does not fail). IEEE 754: NaN compares false with everything, so a range check must test finiteness.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary for the agent. Zero model calls in code.
**Spend:** est. 1.0M agent tokens. Basis: SQ-155 answered six filings for 0.20M actual against 1.0M estimated; SQ-148 six for 0.51M. Seven here, two of them small. Reference class (`scripts/estimate.py`, 2026-11-29): build: 255 tasks, median 245k actual, 80th percentile 416k, template 550k.
**Parts:** A 0.5, B 0.5.
**Network:** none
**Exclusive:** yes (seldon's dispatcher code is shared by every project's dispatcher)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: the date-premise filing is on main | check: test -f cc_tasks/2026-11-28_filing_from_factory_a_premise_false_only_until_its_date_holds_its_task_forever.md
- premise: the parallel-dispatch filing is on main | check: test -f cc_tasks/2026-11-29_filing_from_factory_no_project_can_opt_into_parallel_dispatch_because.md

Glob and read every sibling `*seven_open_filings_about_the_dispatchers*ADDENDUM*.md`. Consumer repositories are read by path and never written. If the session passes 0.8M with items left, finish the item in hand and list the rest first in the RESULT.

## Part A: launches and premises

For `009d7ff2`, `294f6326`, `b251a249` and `bd6d853d`: write a red test that reproduces each one, then the fix. For `009d7ff2`, a premise whose check is false only because its date has not come is shown as waiting until that date, not refused and not CRITICAL; SEL-061 is the test case. For `5cf5bdaf` items 2 and 3: `seldon dispatch status` says when parallel dispatch is held by a station that is not live, naming the station; for item 1, write the task file that makes the worktree station live (registered, not run here) or record in the RESULT why it is not to be done.

Acceptance:
- `check: sh -c "ls cc_tasks/*seven_open_filings_about_the_dispatchers*_RESULT.md"` passes.

## Part B: merges and protected paths, and the returns

For `29aca810` and `12dc162d`: a red test, then the fix, or, where the filing asks for a ruling, an addendum with its prior art and the ruling it needs, and no code. Run the gate. Write the RESULT with `## For the consumer` naming each filing and what answered it. Then run `seldon cc return` for each filing answered (factory's in one return).

Acceptance:
- `check: sh -c "grep -q '^## For the consumer' cc_tasks/*seven_open_filings_about_the_dispatchers*_RESULT.md"` passes.

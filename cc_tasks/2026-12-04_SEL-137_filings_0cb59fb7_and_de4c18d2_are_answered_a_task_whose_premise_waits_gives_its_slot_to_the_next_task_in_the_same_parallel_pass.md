# SEL-137: filings 0cb59fb7 and de4c18d2 are answered: a task whose premise waits gives its slot to the next task in the same parallel pass, and the last-pass record says what the pass did

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-264 (the coordinator's check-in), answering filing `0cb59fb7`, which had waited 48.3 h with no answering task, and factory DIAG-004's filing `de4c18d2`, which read the same stall's cause in seldon's code.
**Answers:** seldon:2026-12-02_filing_from_factory_one_task_whose_premise_is_false_until_a_date_stood, seldon:2026-12-02_filing_from_factory_the_parallel_pass_reviews_premises_only_for_what_its_plan_chose_and_a_pass_outcome_is_recorded_nowhere
**Filings answered:** `0cb59fb7` (`cc_tasks/2026-12-02_filing_from_factory_one_task_whose_premise_is_false_until_a_date_stood.md`, three questions) and `de4c18d2` (`cc_tasks/2026-12-02_filing_from_factory_the_parallel_pass_reviews_premises_only_for_what_its_plan_chose_and_a_pass_outcome_is_recorded_nowhere.md`, the cause and four asks). `8d5a7a97` (deferrals in a record) is its own filing and is not answered here.
**Governing:** AD-038-R46 (SEL-062: station (a)'s premise review over what the parallel pass would launch); AD-038-R47 (SEL-065: a launch premise that does not hold yet waits, no Issue, no streak); AD-036-R16 and R17 (an answer files its own return).
**Prior art:** AD-038-R47's own, cited in `_premise_wait`'s docstring: Airflow's sensor in `mode="reschedule"`, where a condition not yet true releases its worker slot to other work; the serial pass already does this (`seldon/commands/dispatch.py` `review_launches(..., want=1)` reviews the next row). Kubernetes' scheduler does the same with an unschedulable pod: it is set aside and the queue's next pod is scheduled in the same cycle. A pass's outcome as one structured record beside its log is the structured-logging practice (one event with a closed `outcome` field, not free-form lines).
**Failure class:** seldon:filing | seen before: 1 (seldon:SEL-131, a different defect the lookup groups under the same key) | cause: the parallel pass plans first and reviews premises only for the rows the plan chose, so a `premise_waiting` row, which writes no Issue, is chosen again on every pass and keeps its slot and every deferral behind it (record: seldon/commands/dispatch_worktree.py:341-362, the `nothing launched: every task this pass would launch has a false premise` return) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.6M tokens. Basis: one pass-logic change with its test and one record field, the SEL-126 and SEL-134 build class (actual median 226k, 80th percentile 351k), plus the full seldon suite.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/commands/dispatch.py, tests/test_premise_wait_releases_parallel_slot.py, docs/evidence/premise_wait_releases_parallel_slot/

Read first: both filings in full; `seldon/commands/dispatch_worktree.py` `pass_parallel` (from `plan = _plan(...)` to
the `nothing launched` return) and `_plan`, `_apply_plan`; `seldon/commands/dispatch.py` `review_launches`,
`_premise_wait` and `_record_last_pass`; `tests/test_sel065_seven_filings.py` and `tests/test_dispatch_parallel.py`.
Glob and read every sibling `*SEL-137*ADDENDUM*.md`.

## Part A: a waiting premise releases its slot

1. Write the test first (`tests/test_premise_wait_releases_parallel_slot.py`) and see it fail: under
   `max_parallel: 2` with no task running, a first-ordered task whose launch premise waits (`at: launch`, a date not
   yet reached) and a second task that the plan defers behind it (`waits (overlap)` on a path both declare): one pass
   launches the second task, writes no Issue for the first, and the first is still waiting and eligible on the next
   pass. A second case: a waiting-premise task and an unrelated task with no overlap; both are reviewed and the
   unrelated one launches (it does today; keep it so). A third: every eligible task's premise waits; nothing launches
   and the pass's outcome is recorded as `premise_waiting`.
2. Change `pass_parallel` so a row whose premise waits is taken out of the ready set and the plan is made again
   without it, in the same pass, until the plan's chosen rows pass review or nothing is left, as the serial pass
   reviews the next row. A `premise_false` row keeps today's handling (its Issue holds it). Do not change what
   `premise_waiting` writes (no Issue, no streak; AD-038-R47).
3. Answer filing `0cb59fb7`'s question 3 and `de4c18d2`'s item 4 with one field: `.seldon/dispatch_last_pass.json`
   carries `outcome` (one of a closed set: `launched`, `nothing_eligible`, `nothing_launched`, `premise_waiting`,
   `premise_false`, `stopped`, `disabled`, `lease_held`, `refused`) and `premise_waits` (the task ids whose premise
   waited this pass, as `dispatch status --json` computes them), written after the review, not before it. Keep every
   field the record already has. A test in the same file reads the record after the third case.
4. Run the full suite. Write a `## For factory` section in the RESULT that answers 0cb59fb7's three questions in
   words (1: whether a waiting premise holds the tasks after it, now no; 2: how to register work not due until a date,
   which is factory's practice of filing on or after the date, or a plan item's date wait, unless seldon now offers a
   better one; 3: the new `outcome` field) and says what factory does with what landed (its age watch may read
   `outcome` from the record instead of parsing log lines; name the field). File the returns with `seldon cc return`.

Acceptance:
- `check: python -m pytest tests/test_premise_wait_releases_parallel_slot.py -q` passes.

## What not to do

- Do not change the serial pass, `premise_false` handling, or what a `premise_waiting` refusal records.
- Do not answer `8d5a7a97` (deferrals in a record) here; it has its own filing.
- Do not edit factory's files.

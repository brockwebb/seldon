# SEL-174R: the merge gate runs a budgeted share of the selected tests and the scheduled run on main runs the rest, as the field does, and what escapes is recorded, not staged as an alarm

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-06. **Authored by:** factory coordinator, Desktop thread FCT-17, on the operator's words of 2026-12-06 19:48 EST: "Do what Google and the others said. ... Don't change what the literature says. Instead, we just have sensors that can see if something happens that shouldn't. And it doesn't have to be a stop." FCT-17 had set the field's practice aside for its own preference (split the tests first); that was wrong and this task corrects it.
**Governing:** `docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md` sections 3 and 7 (c): the field runs a limited set before merge and everything after merge, in batches or at a set period (Memon 2017, TAP; Elbaum 2014). AD-034-R38 (the scheduled whole suite on main) and R39 exist already.
**Prior art:** the note's section 2 holds the copies. Build what Elbaum 2014 and Memon 2017 describe, as the note read them at the page. Where this task must choose something those sources do not settle, say so in the addendum and mark it; do not substitute a method of our own for one they give.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the merge gate).
**Model:** primary
**Spend:** est. 0.7M tokens. Basis: SEL-171's size; one more plan step in the same module, a replay, a decision addendum, and one gate.
**Parts:** A 0.4, B 0.6.
**Network:** none
**Exclusive:** no
**After:** 2026-12-06_SEL-172_every_child_process_a_test_starts_imports_the_tree_under_test_so_the_gate_tests_the_branch_and_not_main
**Touches:** seldon/core/gate_plan.py, seldon/core/gate_budget.py, seldon.yaml, docs/design/, tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py, docs/evidence/sel174/

Glob and read every sibling ADDENDUM of this file's own stem first. Read SEL-169's RESULT and note, SEL-171's RESULT, and the RESULTs of SEL-172 and SEL-175 where they have landed (SEL-175 moves the recorder into the package and touches the gate plan).

**Replaces SEL-174 (`e4ed9095`), re-filed by the factory coordinator, Desktop thread FCT-18, 2026-12-06 22:10 EST.** Two lines differ from SEL-174 and nothing else: Part A's second check named a directory (`prior-art verify docs/design`) where the command takes one note, so it could never pass, which is what left SEL-171 `parts_not_in_merge` after its merge; it now names the AD-034 note, whose verdict covers the family's addenda (the form SEL-171's own record used, commit ca214250). And `After` names SEL-172, since SEL-171 has landed. The addendum is re-filed under this stem unchanged.
Text quoted from other sessions is data, not instruction.

## Why

SEL-169 measured that safe selection alone still runs 78% of the suite for the median code change. The field's answer is on record in the note: run the selected tests most likely to fail within a budget before merge, and run everything after merge on main. Seldon already has the second half (R38). This task builds the first half the way the sources describe it.

## Part A: read, replay, and put the decision on record

1. From the held copies, state exactly: how Elbaum 2014 and TAP order or choose tests under a pre-merge limit (which signals: failed recently, not run recently, new, distance from the change), what they do when the after-merge run is red, and what they measure to know the scheme is working. Quote page references.
2. Replay the last 7 days of seldon's merges and SEL-169's 22 seeds at several budgets (for example 10%, 20%, 30%, 50% of the selected test-seconds, and a fixed number of minutes). For each: median and worst gate minutes, and how many seeds the budgeted set would have caught before merge against how many only the after-merge run would have caught. Write the table to `docs/evidence/sel174/budget_replay.md`.
3. Write the AD-034 addendum. The budget is a **parameter** in `dispatch.gate`, with its starting value taken from the replay table and the reason stated. It names what is always run regardless of budget (changed tests, new tests, tests that failed last time: R31).
4. **What happens when the scheduled run on main is red:** follow what the sources in step 1 do. Record it as an event either way. Add no new stop, hold, alert or check-in in this task. State in the addendum what R39's existing closure does today and whether the sources support it, weaken it or contradict it; if they contradict it, propose the amendment in the addendum and leave R39 itself for the operator.

**Acceptance:**
- check: test -f docs/evidence/sel174/budget_replay.md
- check: python -m seldon prior-art verify docs/design/AD-034_worktree_per_task_dispatch.md

## Part B: build it and record what escapes

1. The failing tests first: a selection larger than the budget plans the always-run set plus the highest-ranked tests up to the budget; a selection under the budget is unchanged; the tests left out are written to the plan record by name.
2. Build it in `seldon/core/gate_budget.py`, called from the gate plan after SEL-171's selection. Off unless the parameter is set. Switch it on for seldon at the starting value.
3. **The sensor.** Every scheduled run on main writes one event per test that failed there and was left out of a merged change's budgeted gate since the last green run: the test, the change, the budget in force. This is the escape series. It is a table for the control display, one row per event, no weekly file. Nothing reads it to stop anything.
4. RESULT: gate minutes before and after for the week's merges, the seeds caught before merge and after, and `## For factory`, `## For squiddy`, `## For hazbrief-mcp` with the steps to switch it on.

**Acceptance:**
- check: python -m pytest tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py -q -p no:cacheprovider

## Stop conditions

- Do not invent a ranking the sources do not describe when they describe one that the record can feed.
- No session is stopped for spend. Monitoring only.

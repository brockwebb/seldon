# RESULT: SEL-337, a file that failed lately no longer takes a gate over its budget

**Date:** 2026-12-27. **Outcome:** done, Part A. No addendum.

**The rule taken is (c).** A test file that failed lately now comes first inside the budget, whether or not it has passed since. It no
longer runs whatever it costs. Files the change edits and files main is red on still do.

| Rule, over 434 gates in five repositories, 14 days | Planned test-seconds | Saved | Gates over budget | Reds the change caused that it would have let through |
|---|---:|---:|---:|---:|
| (a) as it was | 228,751 | 0 | 62 | 0 |
| (b) inside the budget once passed on main or a landed branch | 193,554 | 35,197 | 30 | 0 |
| **(c) inside the budget, passed or not** | **189,941** | **38,810** | **25** | **0** |

**Why (c):** the task fixed the choice before the replay was read, and (c) saves the most of the rules that let no caused red through.
Beside (a) it leaves out two red files, both `test_sel098_optimistic_launch.py` on 2026-12-26. A loaded machine caused both: SEL-314 timed that
test with and without its change and found no difference, and SEL-315's next gate passed with only its RESULT changed.

**What it costs:** a branch's own red may not be run again when it does not fit the budget. That would have happened twice in the 14
days, and neither red was the change's. Such a gate owes main a whole run.

Recall used: seldon:AD-034-R56, seldon:AD-034-R31, seldon:AD-034-R58, seldon:2026-12-26_SEL-329_a_new_test_file_is_charged_the_time_it_took_not_the_average_of_all_fil_RESULT, seldon:2026-12-24_SEL-293_no_merge_gate_falls_back_to_the_whole_suite_what_the_planner_cannot_judge_runs_a_bounded_set_RESULT, seldon:LESSON-003, seldon:LESSON-004

**Failure class:** none (no class holds the cost of a gate; seldon/core/gate_budget.py returned only a candidate group) | seen before: first | cause: a selected file that failed in any gate or scheduled run within `failure_window_s` was placed in `WHATEVER_IT_COSTS`, also when a later run passed it and when another task's branch failed it (record: docs/evidence/gate_passed_reds/replay.md) | change: removes the cause | sfv: none (a deterministic rule in code)

## What the replay says besides

- **397 reruns were made for an earlier red.** In 330 the file had passed since on main or on a landed branch. 30 failed again.
- **seldon has 37,321 of the 38,810 test-seconds saved.** squiddy has 1,178, factory 186, slosh-pipe 126, critical-thinking-ai 0.
- **It is session time.** Stop gates save 34,382. Merge gates save nothing in this record.
- **The 25 gates still over budget** are there only for files the change edited or for main's red.
- **The replay can be trusted for the recent gates:** under (a) it makes 69 of the 70 recorded plans since 2026-12-26T17:00Z. Earlier gates
  were planned by older rules, so there the three rules are compared with each other, not with what ran.
- **The shipped code makes the plan of (c) in all 434 gates.**

## A choice for the coordinator, not made here

Keeping a branch's own unanswered red outside the budget would cost 751 test-seconds more over the same 14 days and close the gap named
above. I priced it after reading the results, so by the task's own rule it was no candidate. I would take it if one caused red gets
through that way.

## The number to watch

`gate_budget_escape` events whose file had failed within the window before the gate that left it out. **Before: 0 of 69 records. Expected
after: 0.** One that is `attributed` to its change refutes the rule. An escape is written only from a red scheduled run, so a red found by a Stop
gate or a release trial does not show there. Gates over budget for a recent failure alone is the number that can move: 37 of 434
before, 0 expected.

## For critical-thinking-ai

**Nothing to build:** the rule is seldon's and takes effect with the release that holds it; your settings stay as they are.

- **What changed.** Another task's red can no longer take your gate over its 250, unless main's own run is red on the file. The files your last gate failed come first inside the
  budget, and what does not fit is owed to main's whole run. In the case you filed, CTAI-131's 3,618 test-seconds, the 15 files that
  came from CTAI-132's red would now stop at the budget.
- **`failure_window_s: 0` can stay.** Its reason is gone, since a longer window would now only change the order inside the budget. Raise it
  if you want recent failures of other tasks tried first.
- **What did not change.** A test file your change edits still runs whatever it costs. Your budgeted gates over 250 since 2026-12-25 are
  all of that kind: CTAI-157's edited 54 test files, and the other two edited one and four.
- **What you can do about a slow test file of your own.** Split it, so that an edit brings only the part it touches. Or move the slow
  cases into a file that is seldom edited. The planned number also overstates the wait: the gate that edited only
  `tests/test_review010f1.py` was planned at 463 test-seconds and took 8 s, and CTAI-157's was planned at 5,745 and took 214 s.

## Tests

- `tests/test_a_gate_does_not_pay_for_a_red_that_has_passed.py`: 9 tests, 4 of which failed before the change for the rule itself (`red.txt`
  also shows a fifth, whose expected value I had wrong). The other 5 hold limits that already stood.
- The task's acceptance files: 44 passed, with the new file (SEL-174's 20, SEL-329's 15, this task's 9).
- The 60 test files that name the planner, the budget, the reach code or the gate commands, those three among them: 1,110 passed.
- The whole suite was not run, as the task asks.

`test_the_always_run_set_runs_whatever_it_costs` in the SEL-174 file held the old rule with two recent failures. It now holds it with two
edited files. Its neighbour was renamed, since a recent failure is no longer always run; its assertions are unchanged.

## Record

- **Amended:** AD-034-R56, R57 and R31, by ADDENDUM 62. R57 and R31 stated the old rule too, so R56 alone would have left them in conflict.
- **Prior art:** Elbaum 2014 counts a recent failure whether or not the suite has passed since, and sets no limit on time. Memon 2017 dropped
  the signal, because it mostly reruns flaky tests. The rule keeps it as an order and not as an exemption. The two library searches
  found nothing more, and nothing was fetched.
- **Files outside Touches:** `seldon/commands/gate.py` (one printed line said "always run" of the last failures) and
  `state/prior_art_queries.jsonl`, which the search command writes.
- **Evidence:** `docs/evidence/gate_passed_reds/` (`replay.md`, `rows.jsonl`, `replay.py`, `red.txt`).

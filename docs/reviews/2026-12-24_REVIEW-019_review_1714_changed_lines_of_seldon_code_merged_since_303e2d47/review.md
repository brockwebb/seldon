# REVIEW-019: 1714 changed lines of seldon's code merged since 303e2d47

**Task:** `cc_tasks/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47.md`. **Date:** 2026-12-25.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report,
`reviewer.md`, verbatim; the red run of this task's own tests on the reviewed code, `red_before_fix.txt`; the tests that
showed the queued findings (since SEL-303 in
`tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py`), and their red run, `red_queued.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `303e2d47` (exclusive) to `5e118bed`, an ancestor of `main` (exit 0): SEL-282, SEL-284, SEL-285,
  SEL-287, SEL-288, SEL-289, SEL-292, SEL-293 and REVIEW-018's own fix.
- **Counted files:** 26 files, 1,714 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_k4/change.diff`, read by one fresh general-purpose
  subagent. Its prompt was the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the
  diff path, then `review_prompt_generic.md`. It used 314,228 tokens and 36 tool calls, and ran neither the suite nor
  subagents.
- The reviewer read this worktree at `f4c092ea`, later than the range's end.

## How each finding was checked

The report's 12 findings became 10 rows: L4-2 was merged into F-01, and L4-1 into F-02 and F-03.

- **F-01 (fixed here):** two tests failed on the reviewed code: a withdrawn task ended `blocked` in one and `completed` in
  the other. The reviewer named the first; the second was found here.
- **Half of L2-1 is rejected.** The report says a withdrawal that races the claim leaves the session running, because
  `transition_task` signals only from `in_progress`. The session's tool gate reads the event log itself at every call
  (`dispatch_stations._terminal_gate`), and so does the holder's inspection (`stations.terminal_stop_due`), so the session
  is stopped either way.
- **F-02 to F-06:** each was shown by a test, red here. SEL-303 fixed them and moved the tests to
  `tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py`.
- **F-02's reach today:** none. No repository on this machine whose test command is derived carries such an option.
- **F-07 to F-10:** read here at their live lines.

## Severity and class

- **F-01** is `operator_authority`, as REVIEW-018 F-01 was. REVIEW-018's RESULT named this gap as not covered.
- **F-04** is minor here and major in the report. The committed table has no refused row now, and a gate that leaves such
  a file out names it in `owed`, so main's whole run follows.
- **F-07** is minor here and major in the report: the behaviour is ruled (AD-036-R66 and R67) and a wrong name can be
  corrected in the graph.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | operator_authority | `seldon/commands/dispatch.py:4375` | A finish reads the task's state, writes its records, each of which waits for the event store's lock, and then moves the task to blocked or completed without comparing. An operator's withdrawal that landed in between was written over. The redrive and the regate pick work up from blocked, so withdrawn work could launch or merge again. Both moves are now a compare-and-set, as REVIEW-018 F-01 made the claim's. | fixed; test `tests/test_review019_a_finish_never_writes_over_a_withdrawal.py::test_a_task_withdrawn_while_its_failed_finish_is_written_stays_withdrawn` |
| F-02 | major | CONFIRMED | other | `seldon/core/gate_plan.py:130` | The test command derived for a project that declares none keeps pytest options that only mean something for the whole suite. A coverage floor then fails a bounded gate whose tests all pass, and a file the project excludes with --ignore is run when the planner names it, live or paid tests among them. | fixed; test `tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py::test_f02_an_option_that_only_means_something_for_the_whole_suite_is_not_carried_to_a_part_of_it` |
| F-03 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:2452` | When the merge gate's plan cannot be made, the bounded fallback is given neither the task's text nor main's red run, though both are at hand. A **Gate:** full header is dropped, and the files main failed need not run (AD-034-R32 and R39 as amended by ADDENDUM 51). | fixed; test `tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py::test_f03_a_plan_that_could_not_be_made_still_runs_what_main_failed` |
| F-04 | minor | CONFIRMED | other | `seldon/core/gate_plan.py:1360` | Test files whose reach row was refused now share the budget in a shuffled order, before the files the table selected. When many rows are refused they crowd out the tests known to reach the change, and the table's held_reach, which knows which refused files reach it, is not asked. ADDENDUM 50 set no limit on refused rows because each of them always ran; ADDENDUM 51 ended that. | fixed; test `tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py::test_f04_a_refused_file_known_to_reach_the_change_is_not_dropped_for_ones_that_do_not` |
| F-05 | minor | CONFIRMED | other | `seldon/core/gate_budget.py:122` | A project that declares only budget.seconds is refused until it copies four other values, though ADDENDUM 51 gives every key a default and lets a declared one win. | fixed; test `tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py::test_f05_a_budget_that_changes_one_value_keeps_the_defaults_of_the_rest` |
| F-06 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:1296` | seldon dispatch status tells a project whose gate is not planned that it declares no slices. Since ADDENDUM 51 the cause is a gate command the planner cannot choose from, which the loaded configuration holds in unbounded and the line does not print. Several comments in gate_plan.py and gate_reach.py still describe the old rule. | fixed; test `tests/test_sel303_a_bounded_gate_keeps_what_the_whole_one_held.py::test_f06_the_status_says_why_a_gate_is_not_planned` |
| F-07 | minor | CONFIRMED | other | `seldon/core/filing.py:207` | A filing's address is the first word of its Filed by line, so prose registers as a repository named 'the' or 'a', and a wrong name is refused a correction by --to or Return to. | wont_fix: recorded below the work bar (DN-016): the behaviour is ruled, not an oversight. AD-036-R66 item 2 does not look the name up, because none of 324 recorded names was wrong, and R67 item 2 lets nothing override a filing's own address. A wrong name can still be corrected in the graph (seldon artifact update <filing> -p filed_by=<repository>), which is what the answer reads. The report called it major. |
| F-08 | minor | CONFIRMED | other | `README.md:127` | The README says the dispatcher runs the project's gate and merges on green. It does not say that the default gate is a bounded choice of tests with the rest run later on main, or how a task asks for the whole suite. | wont_fix: recorded below the work bar (DN-016): documentation, which no test shows. AD-034 ADDENDUM 51 and gate_defaults.yaml state it. |
| F-09 | note | CONFIRMED | other | `seldon/core/artifacts.py:933` | The state comparison is opt-in for each caller of transition_task, so three reviews in a row have found one more caller without it. The known pattern checks at the write boundary for every writer. | wont_fix: recorded below the work bar (DN-016): structural. Every move the dispatcher makes of a task it launches now compares (F-01). The callers left are a person's or a session's own commands, the pruner, and the close of an answered filing; making it the default would refuse an operator's withdrawal that races a claim, which today lands and stops the session. |
| F-10 | note | CONFIRMED | other | `seldon.yaml:493` | coverage_map.max_age_s is validated and read by nothing since SEL-297. | wont_fix: recorded below the work bar (DN-016): deliberate and said beside the key: a release before SEL-297 refuses a map without it and can still be rolled back to (AD-034 ADDENDUM 54). |
<!-- findings-table:end -->

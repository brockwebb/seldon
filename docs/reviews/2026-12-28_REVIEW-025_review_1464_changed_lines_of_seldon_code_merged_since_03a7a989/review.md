# REVIEW-025: 1464 changed lines of seldon's code merged since 03a7a989

**Task:** `cc_tasks/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989.md` (no addenda). **Date:** 2026-12-28.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`,
verbatim; the tests that show F-03 to F-07, `red_tests_queued.py`; the red run of those and of the fixes' tests, `red.txt`;
the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `03a7a989` (exclusive) to `d74f8e5e`, an ancestor of `main` (exit 0): the code of SEL-336 to SEL-344.
- **Counted files:** 18 files, 1464 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_r10/change.diff`, read by one fresh general-purpose
  subagent. Its prompt was the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the
  diff path, then `review_prompt_generic.md`. It used 277,447 tokens and ran neither the suite nor subagents.
- **What it ran:** all 17 changed modules imported alone, and most of their changed functions on made-up cases, through
  `review_run.py`. It reviewed by reading what needs Neo4j, a live pass or a launch: the redrive's and the re-gate's write
  paths, the launch paths, the carried filings' write, and the MCP functions. The tests of F-01 and F-02 run the redrive's
  and the re-gate's paths whole.

## How each finding was checked

The report's 10 findings became 9 rows: L4-1 (the missing tests) went to F-01, F-03 and F-05. F-02 is this session's.

- **F-01** was reproduced on a scaffold project with a real gate: the branch reached main over the hold, both ways of setting it.
- **F-02** came from asking where else a pass lifts a block. Five more paths asked only for the state. Each has a red test
  beside a case that must still go through. The rule is not new: AD-038 ADDENDUM 27, section 3, says a hold set by
  `seldon task update --state blocked --reason` stays until a hand lifts it.
- **F-03 to F-07** are shown by 10 test cases in `red_tests_queued.py`, each red for its own fault.
- **F-06** was also tried with `echo` as the script: `/bin/bash` and `/bin/sh` ran it behind `-rcfile`, `-init-file` and `-norc`.
- **Severity:** F-06 was major in the report and is minor here, as REVIEW-024 F-05 was for the same guard: the denylist states
  that it is not complete. I did not look for the form in the recorded sessions. No other severity was changed.

## Class

F-01 and F-02 take the operator's authority, so they are fixed here. The rest are `other`. F-04 comes nearest to data loss: it needs
a git object that cannot be read, in a clone without the store's ref, and it would make a second store, not remove lines.

Seldon's store shows the need: on 2026-12-10 a coordinator held the merge-blocked task `285562a4` "on the operator's word" by
replacing its reason. Its block was `register_invalid`, which no pass lifted, so nothing was lost. In the stores
of seldon, factory and squiddy a pass has lifted a person's block four times, 2026-12-06 to 2026-12-08. Those are the declared
blocks AD-038-R55 was written for and SEL-235 fixed; none went through the six paths of F-01 and F-02.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | operator_authority | `seldon/core/redrive.py:235` | After a person redrove a merge-blocked task, a hold they then set was ignored: the next pass merged the kept branch onto main. It held for a replaced reason and for a task taken to accepted and blocked again. awaiting_merge read only redrives and finishes, and merge_redriven asked only whether the task was blocked. A hold now withdraws the redrive until the next one. | fixed; test `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py::test_a_hold_set_after_a_redrive_stops_the_merge_and_a_new_redrive_asks_for_it_again` |
| F-02 | major | CONFIRMED | operator_authority | `seldon/commands/dispatch_worktree.py:5289` | Five other paths by which a pass lifts a block without being asked had the same fault: the re-gate of a red that was main's (which SEL-339 in this range lets run without a green main), the regate of a Stop gate that did not pass, the re-merge after the classifier breaker, the landing of a dead supervisor's branch and the automatic redrive. Each merged or relaunched a task a person had blocked in their own words. All six paths now read one answer, redrive.held_by_hand. | fixed; test `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py::test_a_repair_of_mains_red_is_not_regated_over_a_hold_and_its_one_regate_is_not_spent` |
| F-03 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:5275` | The re-gate of a main's red reads git's error exit (128) as no. A failed read is recorded as refused, base_not_on_main, which is false, and that record spends the task's one automatic re-gate. | fixed; test `tests/test_sel355_a_reading_agrees_with_the_one_beside_it.py::test_a_git_read_that_failed_does_not_spend_the_tasks_one_regate` |
| F-04 | minor | CONFIRMED | other | `seldon/core/events.py:261` | cut_over_commit reads a cut-over commit that git cannot show as one that did not cut over. Where that commit is the only trace, a new empty store may be made, though _history_elsewhere says an unknown answer raises. | fixed; test `tests/test_sel356_two_readings_that_took_an_error_or_a_dash_for_an_answer.py::test_f04_a_cut_over_commit_git_cannot_show_is_not_read_as_no_cut_over` |
| F-05 | minor | CONFIRMED | other | `seldon/core/redrive.py:172` | The redrive and the relaunch disagree on which finish is current. After a launch_failed or usage_limit that followed a redriven merge block, the relaunch goes on in the kept tree, but a person's --fresh and --regate are refused as if no merge had been blocked. | fixed; test `tests/test_sel355_a_reading_agrees_with_the_one_beside_it.py::test_a_person_can_name_the_route_after_a_launch_that_did_no_work` |
| F-06 | minor | CONFIRMED | other | `seldon/core/controls.py:1396` | The signal guard looks for bash's long options with two dashes only. This machine's bash and sh also take -rcfile FILE and -init-file FILE, and a pkill behind either, after -c or on stdin, goes through. | fixed; test `tests/test_sel356_two_readings_that_took_an_error_or_a_dash_for_an_answer.py::test_f06_a_long_option_with_one_dash_is_read_as_the_shell_reads_it` |
| F-07 | minor | CONFIRMED | other | `seldon/core/dispatch.py:1519` | The stuck alarm now counts a task file's static-check failures (no_header, model_not_in_lock), and dispatch.stuck_after_passes_by_criterion refuses those names, so the alarm's threshold cannot be set under the name it prints. | fixed; test `tests/test_sel355_a_reading_agrees_with_the_one_beside_it.py::test_every_code_a_static_check_can_return_is_a_key_the_setting_takes` |
| F-08 | note | CONFIRMED | other | `seldon.yaml:424` | A comment says a selected must_run file always runs under the budget. It is taken inside the budget, and since SEL-337 after the recent failures, so it can be left out. | wont_fix: recorded below the work bar (DN-016): a comment, which no test reads. The code does what AD-034 ADDENDUM 62 rules, and a must_run file left out is named in always_left_out. |
| F-09 | note | CONFIRMED | other | `seldon.yaml:493` | coverage_map.max_age_s is validated and read by nothing since SEL-297. | duplicate: REVIEW-019 F-10 records the same claim at the same place (docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/findings.yaml). |
| F-10 | note | CONFIRMED | other | `seldon/core/controls.py:1384` | The signal guard is a reader of shell text that gains a rule per spelling. | duplicate: REVIEW-021 F-09 records the same claim about the same guard (docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml). |
<!-- findings-table:end -->

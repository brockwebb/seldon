# REVIEW-021: 1382 changed lines of seldon's code merged since 524382a4

**Task:** `cc_tasks/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4.md` (no addenda). **Date:** 2026-12-26.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report,
`reviewer.md`, verbatim; the red run of this task's tests on the reviewed code, `red_before_fix.txt`; the tests that show
F-04 to F-08, `red_tests_queued.py`, and their red run, `red_queued.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `524382a4` (exclusive) to `a3a0f802`, an ancestor of `main` (exit 0): the code of SEL-299, SEL-301 to
  SEL-304, SEL-307 and SEL-309, and REVIEW-020's own fix.
- **Counted files:** 16 files, 1,382 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_q4/change.diff`, read by one fresh general-purpose
  subagent. Its prompt was the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the
  diff path, then `review_prompt_generic.md`. It used 262,074 tokens and 28 tool calls. It ran neither the suite nor
  subagents.
- The reviewer read this worktree at `31927aab`, later than the range's end: SEL-310 and SEL-312 are in it.

## How each finding was checked

The report's 17 findings became 14 rows. L4-1 and L7-2 were merged into F-01, L4-2 into F-02, and L4-3 into F-04 and F-05.
F-08 is the last sentence of L2-1's fix, made a finding of its own because the table is not the ledger.

- **F-01 to F-03 (fixed here):** six test cases failed on the reviewed code and pass now.
- **F-04 to F-08 (queued):** 17 test cases in `red_tests_queued.py`, all red here.
- **The others** were read at their live lines.

## Class

- **F-01 and F-03** are `data_loss`, as REVIEW-020 F-02 was: the line is the pass record of a whole run.
- **F-02** is `operator_authority`: a task somebody had landed on main was withdrawn by the machine.
- **F-04 and F-05** are `other`: they are gaps in a guard against accidents, and no session has used one of these spellings
  to do harm that is on record.
- **F-08** is `other`: the next whole run makes the table again.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | data_loss | `seldon/commands/dispatch_gate.py:414` | REVIEW-020 F-02's fix did not cover a held index. The commit of the line main's whole run left was refused because another git writer held index.lock; the git checkout that puts the ledger back needs the same lock, failed, and was not checked. The next pass read the leftover as a ledger that had moved, which it took as final, and deleted the kept line. Any uncommitted line of somebody else's lost it on the first try. The earlier test put a stub in place of the commit, so no lock was ever held. | fixed; test `tests/test_review021_mains_record_is_kept_and_a_task_main_holds_is_left_open.py::test_a_line_refused_by_a_held_index_is_committed_by_the_next_pass` |
| F-02 | major | CONFIRMED | operator_authority | `seldon/commands/dispatch_worktree.py:4199` | When a kept branch's task is withdrawn, the tasks its session registered are withdrawn too, unless main holds their file. One that main did hold was withdrawn all the same when an addendum of it was missing on main or differed there, with a reason that said its file was not on main. AD-038 ADDENDUM 34 section 4 leaves such a task alone, because somebody took it up. | fixed; test `tests/test_review021_mains_record_is_kept_and_a_task_main_holds_is_left_open.py::test_a_task_main_holds_is_not_withdrawn_for_its_addendum` |
| F-03 | minor | CONFIRMED | data_loss | `seldon/commands/dispatch_main_run.py:169` | When the ledger on main had been rewritten, the line of a whole run was refused for good and its only copy deleted, and the event that says so did not hold the line. | fixed; test `tests/test_review021_mains_record_is_kept_and_a_task_main_holds_is_left_open.py::test_the_lines_of_a_ledger_that_moved_are_on_the_record` |
| F-04 | major | CONFIRMED | other | `seldon/core/controls.py:1263` | The signal guard puts the launch's folder in place of $TMPDIR also after the line has changed it with unset, read or printf -v. So `unset TMPDIR; pkill -f "$TMPDIR/"` goes through, and its pattern matches almost every process this user runs. | fixed; test `tests/test_sel317_the_signal_guard_reads_a_changed_scratch_variable.py::test_f04_a_scratch_variable_the_line_has_changed_is_not_the_sessions` |
| F-05 | minor | CONFIRMED | other | `seldon/core/controls.py:1284` | Ten spellings whose signal is written out on the line go through the guard, among them zsh's kill ${(f)"$(pgrep x)"}, noglob, a here-string to a shell, find -exec and the long options of sudo and timeout. ADDENDUM 33 states no such limit. | fixed; test `tests/test_sel317_the_signal_guard_reads_a_changed_scratch_variable.py::test_f05_a_signal_written_out_on_the_line_is_read` |
| F-06 | minor | CONFIRMED | other | `seldon/core/gate_plan.py:138` | A gate command with -m or -k is still derived for a bounded gate, though each can deselect every test of the chosen files. pytest then exits 5 and the gate is red with no test failing. That is the reason --deselect is not derived. No project on this machine has such a derived command today. | fixed; test `tests/test_sel318_a_failed_commit_leaves_the_primary_clean.py::test_f06_a_gate_whose_chosen_file_is_none_collected_is_not_red` |
| F-07 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:4248` | The task file brought from a kept branch is removed again when the commit is refused but not when it raises, and an untracked task file in the primary holds the whole queue. An exception on a later task also replaces the one record of what was brought and withdrawn before it. | fixed; test `tests/test_sel318_a_failed_commit_leaves_the_primary_clean.py::test_f07_a_commit_that_raises_leaves_no_task_file_in_the_primary` |
| F-08 | minor | CONFIRMED | other | `seldon/commands/dispatch_gate.py:313` | The reach table is put back with git checkout after a refused commit, which fails under the held index that refused it. The new table is left uncommitted in the primary and holds every launch until a later commit or a person clears it. | fixed; test `tests/test_sel318_a_failed_commit_leaves_the_primary_clean.py::test_f08_a_table_refused_by_a_held_index_leaves_the_primary_clean` |
| F-09 | note | CONFIRMED | other | `seldon/core/controls.py:1206` | The signal guard is a list of what to refuse, read from shell text, and such a list is never complete. The cause is that every session, gate and service runs as one user. The known pattern is separation by the operating system. | wont_fix: recorded below the work bar (DN-016): structural, and no test shows it. The reviewer called it major; ADDENDUM 33 already names the cause and states that the guard reads text only. REVIEW-018 F-14 records the same question for the network gate. It needs its own decision note; the Issue keeps it for that. |
| F-10 | note | CONFIRMED | other | `seldon/core/gate_plan.py:1518` | When the whole suite was asked for and planning also failed, the plan's record holds the request and no longer says that planning failed. | wont_fix: recorded below the work bar (DN-016): the whole suite runs in that case, so nothing is left untested and no wrong result follows. |
| F-11 | note | CONFIRMED | other | `README.md:61` | The README states reproducibility (same input slice, same output, deterministic) as a guarantee, though agents are model sessions and receive no graph slices yet. | duplicate: REVIEW-020 F-10 records the same claim at the same place (docs/reviews/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed/findings.yaml). |
| F-12 | minor | CONFIRMED | other | `README.md:132` | The README's Install goes from pip install to the whole suite, with no first project and no expected output. | duplicate: REVIEW-016 F-58 records the same claim at the same place (docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml). |
| F-13 | note | CONFIRMED | other | `README.md:132` | The Install section does not say that the standing dispatcher needs macOS. The page names launchd only under Current State. | wont_fix: recorded below the work bar (DN-016): documentation, which no test shows, and not in the reviewed diff. The page does name launchd where it describes the dispatcher. |
| F-14 | note | CONFIRMED | other | `seldon.yaml:493` | coverage_map.max_age_s is validated and read by nothing since SEL-297. | duplicate: REVIEW-019 F-10 records the same claim at the same place (docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/findings.yaml). |
<!-- findings-table:end -->

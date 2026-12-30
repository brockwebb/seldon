10 findings (2 major, 7 minor, 1 note; no blocker); 3 fixed, 3 queued (SEL-377), 4 declined (wont_fix).

# RESULT: REVIEW-029, 585 changed lines of seldon's code merged since a94027c4

**Task:** `cc_tasks/2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4.md` (no addenda). **Date:** 2026-12-30.
**Record:** `docs/reviews/2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4/`: `review.md` (the findings
table), `findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82_RESULT, seldon:LESSON-003

**The change under review was SEL-364: a session's end names the runs it leaves, and a stop reaches them. It works in the ordinary case. When a
helper reading failed, though, a session whose supervisor had died was left running and spending. That is fixed here.**

## Fixed here (each test was red on the merged code first)

All three tests are in `tests/test_an_orphaned_session_is_ended_whatever_cannot_be_read.py`.

- **F-01 (major, unbounded spend):** when the process table could not be read, or the saved list of the session's processes was damaged or could not
  be written, nothing was signalled and the task was ended all the same. Now the list is only a help, and with no process table the session
  itself is still stopped once it is shown to be the session. The finish says when its runs were not all found.
  Test: `test_an_orphan_is_ended_with_its_children_when_its_saved_list_is_no_use`, with four beside it.
- **F-02 (minor, data loss):** a dead supervisor's process group was stopped by its number alone, which after a restart may be another session's or
  the operator's. This is older than the span. The lease now records when the supervisor started, and a process that does not match is left alone.
  Test: `test_a_group_that_was_given_a_dead_supervisors_number_is_not_signalled`.
- **F-03 (minor, unbounded spend):** the lease named a new session only after two readings by `ps`. A supervisor that died in that moment left a
  session the next pass would not stop. The lease is now written first. Test: `test_the_session_is_recorded_before_the_process_table_is_read`.

## Follow-up task

**SEL-377** (`663b5794`), after this one, test-first, about `seldon dispatch stop-own`:

- **F-04 (major):** one child with a cleaned environment hides the whole run it belongs to. The command says "nothing was running", exits 0, and
  the run goes on.
- **F-05:** a child that outlives its parent is sent SIGTERM twice and listed twice.
- **F-06:** given the PID of one of the CLI's own helpers, it stops it, though its help says it never does.

The three cases of `red_tests_queued.py` show them on real processes; all three were red. The task passed `part_criteria` (`section_found: True`)
and `touches_lint.py`. No failure class holds the file.

## Declined (wont_fix, below the work bar)

- **F-07:** a pass now waits for an orphan to end while it holds the filing lock, up to 35 seconds for each one that ignores SIGTERM.
- **F-08:** the finish of an orphan does not name the processes that were signalled.
- **F-09:** helpers are told apart by an undocumented variable of the CLI. SEL-364 had written this down.
- **F-10:** six time limits are constants in the source.

## Coverage

- **Range:** `a94027c4..b888c1d3`, an ancestor of `main` (exit 0). 6 files and 585 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It imported the five changed modules alone and
  ran their changed functions. Its sandbox refuses `ps`, so it used a made-up process table; the tests written here use real processes.
- **Severity:** the reviewer called F-02 major. I made it minor, as REVIEW-003 F-05 was; `review.md` says why.

## Orphans (`review_findings.py orphans`)

6 of 10: F-01, F-02 and F-03 until this task completes; F-04, F-05 and F-06 until SEL-377 does. `review_findings.py check`: OK.

## Tests run

220 passed, 0 failed, in the 9 test files that reach the changed code: the new one; `test_a_sessions_own_runs_are_named_and_stopped.py`;
`test_dispatch_parallel.py`; those of REVIEW-016 and REVIEW-017 on a lost holder; `test_sel112_sweep_keeps_the_branch.py`;
`test_dispatch_serial_transcript.py`; `test_a_session_stops_only_what_it_started.py`; and `test_a_tasks_scratch_goes_when_its_task_ends.py`.
`test_review003_session_pgid.py` passed too, in an earlier run with two of these. The suite and the lint were not run.

## Departures

- **One order changed:** SEL-377 was filed before Part A's `issues` run, so that each Issue carries its final disposition. After that run I
  corrected three line numbers in `findings.yaml` and ran `issues` again: 13 writes, 0 failed.
- **Three fixes in one commit:** F-01 to F-03 share one function and one test file.

## Left outside the worktree

Nothing. `/tmp/seldon_span_r14`, which held the diff, the reviewer's work directory and this task's logs, was removed by exact path. No tree was
copied.

## Spend

364,575 tokens at `part_complete` for Part A, against the estimate of 450k for the whole task. The reviewer accounts for 187,501 of it. The final
figure is on Part B's own record.

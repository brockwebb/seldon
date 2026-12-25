14 findings (5 major, 7 minor, 2 note); 3 fixed, 2 queued (SEL-315), 9 declined (7 wont_fix, 2 duplicate).

# RESULT: REVIEW-020, 2342 changed lines of seldon's code merged since 5e118bed

**Task:** `cc_tasks/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed.md`, with ADDENDUM 01 (no suite run) and ADDENDUM 02 (squiddy only; nothing was filed there). **Date:** 2026-12-25.
**Record:** `docs/reviews/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed/`: `review.md` (the findings table),
`findings.yaml`, `reviewer.md` (the report, verbatim), `red_before_fix.txt`, `red_tests_queued.py`, `red_queued.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47_RESULT, seldon:2026-12-24_SEL-291_the_tool_gate_refuses_when_it_fails_and_an_unwatched_child_refuses_its_reach_row_RESULT

## What was wrong and is fixed

**F-01 (major, operator_authority): a withdrawn or stopped session could go on working.** Every tool call of a dispatched
session passes a check that refuses it once the operator has withdrawn the task or stopped it with `--hard`. The check wrote its
own record first. If that write failed, for example on a locked event store, the check crashed, and Claude Code lets a call
through when its check crashes. Now the call is refused whether or not the record is written, and it is also refused when the
event store cannot be read. SEL-291 fixed the same fault in two earlier checks and named these as left.

**F-02 (major, data_loss): a pass record that could not be committed was deleted.** When a project's pass record is its whole
suite run, main's run leaves one ledger line for the next dispatcher pass to commit. If that commit failed, the pass deleted
the only copy. Now the line is kept and tried again on each pass, and the operator is notified if it keeps failing. It
is also never committed twice.

**F-03 (major, data_loss): the same line was lost if the run was killed late.** The line reached the disk only after the
recording that follows the suite, which can take most of an hour. It is now on disk before that recording starts, as
AD-034-R72 requires.

Tests, all in `tests/test_review020_a_stop_stands_and_mains_record_is_not_lost.py`. Of its 10 cases, 9 failed on the reviewed
code and all 10 pass now; the tenth is a control for a file that cannot be read.

- F-01: `test_a_withdrawn_tasks_call_is_refused_when_the_halt_cannot_be_recorded`, `test_an_operators_hard_stop_is_delivered_when_the_halt_cannot_be_recorded`, `test_a_store_or_a_check_that_raises_refuses_the_call`
- F-02: `test_a_ledger_line_a_pass_could_not_commit_is_committed_by_the_next`, `test_a_line_committed_by_a_pass_that_then_died_is_not_committed_again`
- F-03: `test_a_child_killed_while_it_records_the_table_leaves_the_ledgers_line`

**What changes in use:** while a kept line cannot be committed, that project's next whole run on main does not start. **Not
covered:** a reach table whose commit raises an error can still leave the primary checkout with an uncommitted file. The next
whole run makes that table again, so it is not data loss and was left alone.

## Follow-up task (one, after this task, test-first)

**SEL-315** (`a7d99174`), both class `other`. Since SEL-294, main's whole run goes on beside merges, and two places still assume it
is alone:

- **F-04 (major):** a merge reads whether main is red once, before its own tests run. If main turns red during them, the merge
  still goes through. This was read in the code, not reproduced; SEL-315 writes its test first.
- **F-05 (major):** cleaning up after a dead run also kills a run started by hand with `seldon gate main`, and that is then recorded as
  a red main. The kill is shown by a failing test in `red_tests_queued.py`; the red record was read in the code.

The task passed `part_criteria` (`section_found: True`) and `touches_lint.py`. The failure-class lookups returned no class, so its
line says `none`.

## Declined

- **Seven are `wont_fix`**, below the work bar with no failing test: F-06 to F-12. The reasons are in the findings table.
- **Two are duplicates:** F-13 of REVIEW-016 F-58, and F-14 of REVIEW-019 F-10.

## Coverage

- **Range:** `5e118bed..524382a4`, an ancestor of `main` (exit 0). 23 files and 2,342 lines, re-counted.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It used 303,823 tokens,
  and ran neither the suite nor subagents.
- **Checking:** the report's 17 findings became 14 rows; every row was read at its live lines.

## Orphans (`review_findings.py orphans`)

5 of 14: F-01 to F-03 until this task completes, F-04 and F-05 until SEL-315 does. `review_findings.py check`: OK.

## Tests run

795 passed, 0 failed, in 32 minutes: this task's file and every test file that names the changed commands. The whole suite was
not run (ADDENDUM 01), and neither was `seldon verify`.

## Departures

- `issues` ran once, after the fixes were made and SEL-315 filed, so it already carried every final disposition and Part B's
  re-run was not needed (14 created, 0 failed).
- `part-complete --part A` was run after Part B's fixes for the same reason, so its token figure covers both.

## Left outside the worktree

Nothing. `/tmp/seldon_span_m7`, which held the diff and this task's scripts and logs, was removed by exact path. No tree was
copied.

## Spend

522,447 tokens at `part_complete` for Part A, against an estimate of 400k for the whole task: over the estimate. The
reviewer accounts for 303,823 of it. Part B's figure is on its own `part_complete` record.

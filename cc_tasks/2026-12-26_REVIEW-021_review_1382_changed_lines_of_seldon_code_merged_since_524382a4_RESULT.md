14 findings (3 major, 6 minor, 5 note); 3 fixed, 5 queued (SEL-317, SEL-318), 6 declined (3 wont_fix, 3 duplicate).

# RESULT: REVIEW-021, 1382 changed lines of seldon's code merged since 524382a4

**Task:** `cc_tasks/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4.md` (no addenda). **Date:** 2026-12-26.
**Record:** `docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/`: `review.md` (the findings table),
`findings.yaml`, `reviewer.md` (the report, verbatim), `red_before_fix.txt`, `red_tests_queued.py`, `red_queued.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed_RESULT, seldon:2026-12-25_SEL-303_a_bounded_gate_keeps_what_the_whole_one_held_when_its_command_its_plan_or_its_table_is_short_RESULT

## What was wrong and is fixed

**F-01 (major, data_loss): main's pass record could still be lost.** Where a project's pass record is its whole suite run, that
run leaves one ledger line for the next dispatcher pass to commit. REVIEW-020 F-02 made a pass keep the line when the commit
fails, but one case was missed. When another git process held the index, the commit was refused, and so was the
`git checkout` that puts the ledger back. The next pass took the leftover for a ledger that had moved, and deleted the kept
line. A ledger with somebody's uncommitted line lost it on the first pass. Now the ledger is put back by writing its old
bytes, and the line is kept until main's own ledger holds it or no longer starts with the text the run was given.

**F-02 (major, operator_authority): a task main already holds could be withdrawn.** When a kept branch's task is withdrawn, the
tasks its session registered are withdrawn too, unless main holds their file. One that main did hold was withdrawn anyway if
one of its addenda was missing on main or differed there. It is now left open, and a line on the output says so.

**F-03 (minor, data_loss):** when main's ledger has been rewritten, the line is refused for good. The event that records
the refusal now holds the line; before, no record did.

Tests, all in `tests/test_review021_mains_record_is_kept_and_a_task_main_holds_is_left_open.py`. All six cases failed on the
reviewed code and pass now:

- F-01: `test_a_line_refused_by_a_held_index_is_committed_by_the_next_pass`, `test_a_line_waits_for_somebody_elses_uncommitted_one`, `test_a_line_written_by_a_pass_that_died_before_its_commit_is_committed_once`
- F-02: `test_a_task_main_holds_is_not_withdrawn_for_its_addendum` (two cases)
- F-03: `test_the_lines_of_a_ledger_that_moved_are_on_the_record`

**What changes in use:** while the ledger holds somebody's uncommitted lines, that project's next whole run on main does not
start, and the operator is notified if that lasts.

## Follow-up tasks (two, both after this one, test-first)

- **SEL-317** (`e29ecd97`): the signal guard. **F-04 (major):** after `unset TMPDIR`, the guard still reads `$TMPDIR` as the session's
  own folder, so `pkill -f "$TMPDIR/"` goes through and matches almost every process this user runs. **F-05 (minor):** ten
  other spellings that go through.
- **SEL-318** (`bc594948`): **F-06 (minor):** a gate command with `-m` or `-k` can turn a gate red with no test failing; no project here
  has one that is affected today. **F-07 (minor):** a task file brought from a kept branch is left behind when its commit raises.
  **F-08 (minor):** the reach table is left uncommitted under a held index, as in F-01.

All five are shown by failing tests in `red_tests_queued.py` (17 cases, all red). Both tasks passed `part_criteria`
(`section_found: True`) and `touches_lint.py`. The failure-class lookups returned no class, so their lines say `none`.

## Declined

- **Three are `wont_fix`**, notes that no test shows: F-09, F-10 and F-13. The reviewer rated F-09 major: the signal guard is a list
  of what to refuse, and such a list is never complete. I recorded it as a note, because AD-038 ADDENDUM 33 already states the
  cause and it needs a design decision, not a fix.
- **Three are duplicates:** F-11 of REVIEW-020 F-10, F-12 of REVIEW-016 F-58, and F-14 of REVIEW-019 F-10.

## Coverage

- **Range:** `524382a4..a3a0f802`, an ancestor of `main` (exit 0). 16 files and 1,382 lines, re-counted.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It used 262,074 tokens
  and ran neither the suite nor subagents.
- **Checking:** the report's 17 findings became 14 rows; every row was read at its live lines.

## Orphans (`review_findings.py orphans`)

8 of 14: F-01 to F-03 until this task completes, F-04 to F-08 until SEL-317 and SEL-318 do. `review_findings.py check`: OK.

## Tests run

141 passed, 0 failed: this task's file (6) and ten test files that cover the changed functions (135), run as four groups at
once, the longest 26 minutes. One group of 37 passed and then exited 1: pytest could not delete its own temporary folder
(`Directory not empty`), a known fault of tests that start sessions (SEL-217) and not a test failure. Neither the whole suite
nor `seldon verify` was run.

## The Stop gate's first round

It stopped Part B's `review_findings.py check` at 4.1 s (`limit_hang`, computed limit 4.062 s) with no verdict. Run by hand
straight after, the same command passed three times out of three (`OK`, exit 0) in 5.2, 5.3 and 6.8 s, of which about 2 s was
processor time, at a load average near 190. The record was not changed, and neither was the limit.

## Departures

- `issues` ran after the fixes were made and both tasks filed, so it already carried every final disposition and Part B's
  re-run was not needed (14 created, 0 failed). A first call, made before SEL-318 was filed, was refused and wrote nothing.
- `part-complete --part A` was run after Part B's fixes for the same reason, so its token figure covers most of both.

## Left outside the worktree

Nothing. `/tmp/seldon_span_q4`, which held the diff and this task's scripts and logs, was removed by exact path. No tree was
copied.

## Spend

458,301 tokens at `part_complete` for Part A, against an estimate of 400k for the whole task: over the estimate. The
reviewer accounts for 262,074 of it. Part B's figure is on its own `part_complete` record.

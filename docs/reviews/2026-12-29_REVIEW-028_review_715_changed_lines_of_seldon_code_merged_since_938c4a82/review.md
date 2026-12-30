# REVIEW-028: 715 changed lines of seldon's code merged since 938c4a82

**Task:** `cc_tasks/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82.md` (no addenda). **Date:** 2026-12-29.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work bar), F-010 (a
finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`, verbatim; the tests that show
F-01 to F-05, `red_tests_queued.py`; their red run, `red.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `938c4a82` (exclusive) to `a94027c4`, an ancestor of `main` (exit 0): REVIEW-027's fixes, SEL-359, SEL-360, SEL-361,
  SEL-363 and SEL-369.
- **Counted files:** 17 files, 715 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_r13/change.diff`, read by one fresh general-purpose subagent. Its prompt was the
  scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md`. It
  used 269,254 tokens and ran neither the suite nor subagents.
- **What it ran:** the 16 changed `seldon.*` modules imported alone, and most of their changed functions on made-up cases, through
  `review_run.py`.
- **What it reviewed by reading:** what needs Neo4j or a live session: the redrive and completion writes, the merge round, the finish's own
  record, and `operator_catch_record`.

## How each finding was checked

The report's 11 findings became 9 rows. L4-1 is the missing tests of F-01, F-02 and F-03.

- **F-01 to F-05** are shown by the nine cases of `red_tests_queued.py`, all red on the merged code. F-03 ran on a real task in the test
  database. F-05 plants the removal between the listing and the read.
- **F-06** was measured again on this repository's own tests, which cost far less than the reviewer's made-up ones.
- **F-07 to F-09** were read at their lines.

**Severity changed:**

- **F-01, major to minor:** the list is a sensor. It refuses nothing, and the merge gate runs as before.
- **F-02, major to minor:** nothing is lost and a closed record binds nobody. No such pair of writes was looked for in the registers.
- **F-03, major to minor:** the finish's receipt still holds the refused model, the work is not merged, and no other model is used.
- **F-06, minor to note:** the longest real comparison on record took 8.5 seconds.

## Class

All are `other`. In none is anything lost, spent without bound, or taken from the operator, so nothing was fixed here.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | minor | CONFIRMED | other | `seldon/core/removed_tests.py:156` | One new test hides any number of removed ones. A removed test is dropped from the list when any added test is 0.7 alike or has the same name, and the added test is never used up: four removed tests and one similar new one give an empty list, which the record defines as none. A new test of the same name in another class, with an unrelated body, hides the old one too. | fixed; test `tests/test_sel372_a_finish_names_what_went.py::test_one_new_test_does_not_stand_for_several_removed_ones` |
| F-02 | minor | CONFIRMED | other | `seldon/core/decisions.py:1224` | Since AD-034-R80 two tasks that write the register run side by side, and one may amend a record the other closes. AD-033-R17's refusal at the write skips an amendment, amend asks nothing of the other checkouts, and the merged register verifies clean with an amendment of a deprecated record. One checkout refuses that. | fixed; test `tests/test_sel373_an_amendment_and_a_closing_between_checkouts.py::test_f02_one_branch_does_not_amend_the_record_another_closes` |
| F-03 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:4153` | A session whose model the vendor refused is blocked as stop_gate_unpassed, with no word of the model, when an earlier launch of the task recorded a Part. AD-035-R6 as amended says the block, the kept record and the notification name the model. The name is added only where the outcome is session_failed, and the gate reading counts Parts of any launch. | fixed; test `tests/test_sel372_a_finish_names_what_went.py::test_a_refused_model_is_named_when_an_earlier_launch_recorded_a_part` |
| F-04 | minor | CONFIRMED | other | `seldon/core/removed_tests.py:153` | A test that is renamed or moved to another file and skipped in the same branch is named neither as removed nor as skipped, because skips are compared only under an unchanged id. An annotated pytestmark is not read. The module's list of what it does not see has neither. | fixed; test `tests/test_sel372_a_finish_names_what_went.py::test_a_test_switched_off_as_it_moves_is_named_as_skipped_under_its_new_id` |
| F-05 | minor | CONFIRMED | other | `seldon/core/decisions.py:1250` | The search for the next id lists every open worktree's notes and register files and then reads each. When the dispatcher removes a worktree in between, seldon decision next, a lesson or a refusal ends in a FileNotFoundError. Nothing wrong is written. | fixed; test `tests/test_sel373_an_amendment_and_a_closing_between_checkouts.py::test_f05_a_worktree_removed_while_the_ids_are_read_does_not_end_the_reading` |
| F-06 | note | CONFIRMED | other | `seldon/core/removed_tests.py:108` | Every removed test is compared with every added one and the comparison has no limit. The finish makes it under the pass lease. | wont_fix: recorded below the work bar (DN-016): the reviewer's 18 ms a pair is for made-up bodies. On this repository's own tests 80 against 80 took 7.1 s, and the replay of 1,316 merges (docs/evidence/deleted_tests/replay.txt) took at most 8.5 s for one. No test shows a fault. |
| F-07 | note | CONFIRMED | other | `seldon/core/decisions.py:1195` | The lock on the ids is waited for with no limit and no message, and it now spans every checkout of the repository. | wont_fix: recorded below the work bar (DN-016): the lock is held for the look and the write of a few small files and ends with its process, so only a stopped process could hold it. The older register lock at line 727 waits the same way. No test was written. |
| F-08 | note | CONFIRMED | other | `seldon/core/decisions.py:432` | _checkouts returns for each tree whether it is the primary, and both callers drop it. | wont_fix: recorded below the work bar (DN-016): an unused value changes no result, so no test can show it. |
| F-09 | note | CONFIRMED | other | `seldon/config.py:326` | A shared_ontology.vocabularies written as one string is read as a list of its letters, and not refused. | wont_fix: recorded below the work bar (DN-016): it was so before this span, which moved the line into one function. The files so named do not exist, and the ten seldon.yaml files read here all write a list. No test was written. |
<!-- findings-table:end -->

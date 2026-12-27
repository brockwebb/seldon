# REVIEW-024: 653 changed lines of seldon's code merged since 63b6a147

**Task:** `cc_tasks/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147.md` (no addenda). **Date:** 2026-12-27.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`,
verbatim; the tests that show F-01 to F-05, `red_tests_queued.py`, and their red run, `red_queued.txt`; the Issues'
checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `63b6a147` (exclusive) to `03a7a989`, an ancestor of `main` (exit 0): the code of SEL-331 to SEL-335.
- **Counted files:** 13 files, 653 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_r9/change.diff`, read by one fresh general-purpose
  subagent. Its prompt was the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the
  diff path, then `review_prompt_generic.md`. It used 240,750 tokens and ran neither the suite nor subagents.
- **What it ran:** all 13 modules imported alone, and their changed functions on made-up cases, through `review_run.py`.
  What needs Neo4j or a live pass it reviewed by reading: `write_return` past the draft, `complete_returned`, `stop_gate`,
  `_stuck` and the real `_back`. The tests here run `_back`, and the Stop gate's reading of a section on Neo4j.
- The reviewer read this worktree at `473e37ba`, whose `seldon/` is the range's end.

## How each finding was checked

The report's 11 findings became 8 rows. L4-1 (the missing test) and L7-1 (the drifted copy) are F-01's; L4-2's three missing
rows went to F-02, F-04 and F-05.

- **F-01 to F-05 (queued):** 11 test cases in `red_tests_queued.py`, all red here, each for its own fault. Two more cases, the
  ordinary `merged` finish, pass and are F-01's control.
- **F-01** was also read against seldon's own store: of 458 finishes, five ended `return_unfiled` and three
  `parts_not_in_merge`, each with a merge commit. `merge_event_of` finds a merge for one of the eight (SEL-205, which merged
  again later). None ended `breaker_tripped_merged`.
- **The others** were read at their live lines. No severity was changed.

## Class

All eight are `other`. None loses data, spends without bound or takes the operator's authority, so nothing was fixed here. F-04
comes nearest to data loss: the store's later lines would be in no commit. The file on disk and `refs/seldon/events` keep the
lines, and only a person runs the command.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | other | `seldon/commands/dispatch.py:354` | Whether a needed seldon task has merged is read from a private outcome list (merged, breaker_tripped_merged), not from stations.LANDED_OUTCOMES. A merge that finished return_unfiled or parts_not_in_merge is read as no merge, so a task that names it under Needs seldon is held although its release has the change. While the seldon task is blocked the hold is now called a wait and does not ring; once it completes no merged finish is ever written, so the hold never ends. Seldon's store has eight such finishes and seven are still read as unmerged. breaker_tripped_merged is no finish outcome at all. | fixed; test `tests/test_sel340_every_landed_finish_is_a_merge.py::test_f01_a_release_that_holds_the_merge_launches_the_task_whatever_the_landed_outcome` |
| F-02 | minor | CONFIRMED | other | `seldon/core/returns.py:144` | A For-section that sets Kind filing passes the Stop gate whatever its other headers say, because the static checks stop at a filing. By reading, the consumer's registration then refuses it for its missing Filed by, the late refusal AD-036 ADDENDUM 35 was written to end; with Filed by set too, the return registers as a filing and is never launched. Kind is not among the headers the writer owns. | fixed; test `tests/test_sel341_three_places_a_reading_stops_short.py::test_f02_a_section_that_calls_its_return_a_filing_is_refused` |
| F-03 | minor | CONFIRMED | other | `seldon/commands/release.py:386` | Every promotion or by-hand rollback of current after a merge counts as the arrival of its change, without asking whether the release holds it. After a rollback to a release that lacks the change, the held task's line still says current has held it, and the wait it names is a trial that would not bring it. | fixed; test `tests/test_sel340_every_landed_finish_is_a_merge.py::test_f03_a_rollback_to_a_release_without_the_change_is_not_its_arrival` |
| F-04 | minor | CONFIRMED | other | `seldon/core/event_ref.py:535` | cut-over --back finds the cut-over's commit by searching whole messages for its subject and takes the newest match. A later commit that quotes the subject is taken for it, so a store that was tracked, and that an ignore rule also matches, comes back in no commit: the fault SEL-331 fixed. | fixed; test `tests/test_sel341_three_places_a_reading_stops_short.py::test_f04_a_later_commit_that_quotes_the_cut_over_does_not_change_what_back_does` |
| F-05 | minor | CONFIRMED | other | `seldon/core/controls.py:1378` | The one reading of a shell's options (SEL-332) takes every long option to have no value. The value of --rcfile, --init-file or --emulate is then read as the script file, and a signal in the script the shell reads from its input goes through. | fixed; test `tests/test_sel341_three_places_a_reading_stops_short.py::test_f05_a_script_on_stdin_behind_a_long_option_with_a_value_is_read` |
| F-06 | note | CONFIRMED | other | `README.md:154` | The README calls docs/design/seldon_architectural_decisions.md the full AD registry. That file stops at AD-028; the later decisions, among them all this change amends, are separate files in docs/design/. | wont_fix: recorded below the work bar (DN-016): a sentence in the README, which no test reads. It predates this change. |
| F-07 | note | CONFIRMED | other | `README.md:18` | The README's Install goes from pip install to the whole suite, with no first project and no expected output. | duplicate: REVIEW-021 F-12 records the same claim at the same place (docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml). |
| F-08 | note | CONFIRMED | other | `seldon/core/controls.py:1366` | The signal guard is a reader of shell text that gains a rule per spelling. | duplicate: REVIEW-021 F-09 records the same claim about the same guard (docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml). |
<!-- findings-table:end -->

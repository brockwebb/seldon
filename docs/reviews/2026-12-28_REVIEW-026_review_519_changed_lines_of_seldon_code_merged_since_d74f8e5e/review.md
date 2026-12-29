# REVIEW-026: 519 changed lines of seldon's code merged since d74f8e5e

**Task:** `cc_tasks/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e.md` (no addenda). **Date:** 2026-12-28.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work bar), F-010 (a
finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`, verbatim; the tests that show
F-04 and F-05, `red_tests_queued.py`; the red runs, `red.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `d74f8e5e` (exclusive) to `44dd12de`, an ancestor of `main` (exit 0): the code of REVIEW-025's fixes and of SEL-345
  to SEL-348.
- **Counted files:** 16 files, 519 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_r11/change.diff`, read by one fresh general-purpose subagent. Its prompt was
  the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md`. It
  used 258,592 tokens and ran neither the suite nor subagents.
- **What it ran:** all 15 changed modules imported alone, and most of their changed functions on made-up cases, through `review_run.py`.
- **What it reviewed by reading:** what needs Neo4j, a gate or a live pass: closing the `main_red` Issues, the three merged finishes, `judge_return`, `regate`,
  `regate_main_red`, `merge_redriven`; and `paper_glossary`.

## How each finding was checked

The report's 10 findings became 8 rows: L7-1 is the cause of L2-1, and L4-1 is the missing tests of F-01, F-02 and F-03.

- **F-01, F-02, F-03** were reproduced on real task states in the test database, with a stand-in for the merge round itself. Each test was
  red on the merged code.
- **F-01, the automatic redrive** is this session's addition. It reads the hold, then probes the network, then redrives; a hold set during the probe was
  lifted.
- **F-04 and F-05** are shown by the tests in `red_tests_queued.py`. The report also names a `seldon.yaml` that is a list. It is not queued:
  that is no project file at all.
- **F-06, F-07, F-08** were read at their lines. No test shows a fault in any of them.
- **Severity:** none was changed.

## Class

F-01, F-02 and F-03 take the operator's authority: two let a pass undo a person's hold, one refused a person's own command. The rest are `other`.

The cause of F-01 and F-03 is one: the hold was asked at each place that starts a move, and not at the write that makes it. State had the same
fault and got compare-and-set in REVIEW-018 (F-01 there). The hold now uses the same step (`redrive.unless_held`, asked by
`artifacts.commit_writes` under the store's lock).

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | operator_authority | `seldon/commands/dispatch_worktree.py:1067` | Two pass loops, the re-merge after the classifier breaker and the landing of a dead supervisor's branch, read the holds once, before merges that can each run a gate. A task a person held while the task before it was merging was merged to main over that hold. The automatic redrive had the same gap across its network probe. The hold was asked at each call site and not at the write that takes the task out of blocked, where only the state was compared. It is now asked there, under the store's lock. | fixed; test `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py::test_a_hold_set_while_the_pass_merges_the_task_before_it_stops_the_merge` |
| F-02 | minor | CONFIRMED | operator_authority | `seldon/commands/dispatch_worktree.py:1128` | A person could no longer land a dead supervisor's green branch that they held: seldon dispatch regate <id> refused it as no regate candidate and did not name the hold, though the command is documented to run over one. REVIEW-025's fix filtered held tasks for the explicit command too, and its test asserted that. | fixed; test `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py::test_a_person_lands_a_dead_supervisors_branch_over_the_hold_they_set` |
| F-03 | minor | CONFIRMED | operator_authority | `seldon/commands/dispatch_worktree.py:2369` | A hold set while a launch was failing was cleared by that launch's own finish, which put the task back on the queue. The line is older than this range; REVIEW-025's claim that every path asks for the hold is not. | fixed; test `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py::test_a_launch_that_failed_puts_no_held_task_back_on_the_queue` |
| F-04 | minor | CONFIRMED | other | `seldon/core/event_ref.py:554` | The cut-over refuses a dispatch block that does not load, but one that is a single value (dispatch: yes) still ends in a TypeError traceback from load_dispatch_config, in the real command and the dry run. Nothing is moved. | fixed; test `tests/test_sel360_two_settings_read_the_same_way_everywhere.py::test_f04_a_dispatch_block_that_is_no_mapping_is_refused_with_a_reason` |
| F-05 | minor | CONFIRMED | other | `seldon/config.py:331` | With shared_ontology.source set and no vocabularies, seldon ontology ingest reads the default vocabulary of that folder, while seldon verify says no shared_ontology is configured and skips the check. AD-017-R1 made the commands agree on the folder, not on the file. | fixed; test `tests/test_sel360_two_settings_read_the_same_way_everywhere.py::test_f05_verify_does_not_say_no_ontology_is_configured_when_one_is` |
| F-06 | note | CONFIRMED | other | `seldon/commands/paper.py:766` | No test asserts the new Source footer of seldon paper glossary, which AD-017 ADDENDUM 01 section 5 says puts no machine path in a paper. | wont_fix: recorded below the work bar (DN-016): the footer does what the addendum says, so a test of it passes and shows no fault. |
| F-07 | note | CONFIRMED | other | `README.md:118` | README says every event goes to a tracked seldon_events.jsonl. A repository with a dispatcher, this one too, keeps its store under git's common directory (AD-040). | wont_fix: recorded below the work bar (DN-016): a sentence in the README, which no test reads. |
| F-08 | note | CONFIRMED | other | `seldon/config.py:316` | get_shared_ontology_source is called by its own tests and by nothing else. | wont_fix: recorded below the work bar (DN-016): unused code changes no behaviour a test could show wrong. |
<!-- findings-table:end -->

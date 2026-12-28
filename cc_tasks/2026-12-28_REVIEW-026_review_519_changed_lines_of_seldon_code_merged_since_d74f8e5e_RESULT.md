8 findings (1 major, 4 minor, 3 note; no blocker); 3 fixed, 2 queued (SEL-360), 3 declined (wont_fix).

# RESULT: REVIEW-026, 519 changed lines of seldon's code merged since d74f8e5e

**Task:** `cc_tasks/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e.md` (no addenda). **Date:** 2026-12-28.
**Record:** `docs/reviews/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e/`: `review.md` (the findings
table), `findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989_RESULT

**REVIEW-025's fix left a gap: a pass could still merge a task over a hold set while it was merging the task before it. That is closed.**

## Fixed here: the operator's authority

- **F-01 (major):** two loops read a person's holds once, before merges that can each run a gate: the re-merge after the classifier
  breaker, and the landing of a dead supervisor's branch. A task held in that time was merged to `main` anyway. The automatic redrive had the
  same gap while it probes the network; I found that one beside the reviewer's two.
- **F-02 (minor):** `seldon dispatch regate <id>` refused a dead supervisor's green branch that the person had held, and did not name the hold.
  REVIEW-025's fix caused this. The command lands the branch again.
- **F-03 (minor):** a hold set while a launch was failing was cleared by that launch's own finish, and the task went back on the queue. It now stays
  blocked.

**The change:** the hold is now asked in the write that takes a task out of `blocked`, under the store's lock, as the state has been since
REVIEW-018 (`redrive.unless_held`, a `guard` on `artifacts.commit_writes`). The checks at the start of each path remain, and only save work. A
person's own command lifts the hold it was given over; a newer hold still stops it.

**Tests**, all in `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py`, red before the fix and green after:

| Finding | Test |
|---|---|
| F-01 | `test_a_hold_set_while_the_pass_merges_the_task_before_it_stops_the_merge` (both loops) |
| F-01 | `test_a_hold_set_while_the_network_is_probed_stops_the_automatic_redrive` |
| F-02 | `test_a_person_lands_a_dead_supervisors_branch_over_the_hold_they_set` |
| F-03 | `test_a_launch_that_failed_puts_no_held_task_back_on_the_queue` |

One older test there asserted F-02's fault; it now asks about the pass only. A stand-in in `tests/test_sel145_own_code_merged_routes.py`
gained the new `held` field.

## Follow-up task (one, after this one, test-first)

**SEL-360** (`19f97b5b`):

- **F-04:** the cut-over still ends in a traceback when `dispatch:` is a single value, such as `yes`. Nothing is moved.
- **F-05:** with an ontology source and no `vocabularies`, `seldon ontology ingest` reads the default vocabulary, but `seldon verify` says no ontology is
  configured and skips the check.

Six cases in `red_tests_queued.py` show the two. The task passed `part_criteria` (`section_found: True`) and `touches_lint.py`. No failure class
holds either fault.

## Declined, all `wont_fix` below the work bar

- **F-06:** no test covers the glossary's new `Source:` footer. The footer is right.
- **F-07:** the README says every event store is a tracked file. This repository's is not.
- **F-08:** `get_shared_ontology_source` is called only by tests.

## Coverage

- **Range:** `d74f8e5e..44dd12de`, an ancestor of `main` (exit 0). 16 files and 519 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It imported all 15 changed modules alone and
  ran most of their changed functions on made-up cases. It ran neither the suite nor subagents.
- **Read and not run by it:** what needs Neo4j, a gate or a live pass, and `paper_glossary`.
- **Checking:** every finding was read at its live lines, and F-01 to F-05 were shown by a red test. No severity was changed.

## Orphans (`review_findings.py orphans`)

5 of 8: F-01 to F-03 until this task completes, F-04 and F-05 until SEL-360 does. `review_findings.py check`: OK.

## Tests run

The hold test file (26 passed), 21 files that drive the changed paths (342 passed), and five more with the serial transcript and the
source-reader check (55 passed). None failed. The whole suite was not run.

## Departures

- The Issues were made once, after SEL-360 was filed, so they already carried every final disposition and Part B's re-run was not needed (8
  created, 0 failed).
- The stand-in for the merge round in F-01's and F-02's tests notes what it was handed. The merge itself is covered by the older tests, which ran.

## Left outside the worktree

Nothing. `/tmp/seldon_span_r11`, which held the diff, the reviewer's work directory and this task's scripts and logs, was removed by exact path. No
tree was copied.

## Spend

499,592 tokens at `part_complete` for Part A, over the estimate of 450k for the whole task. The reviewer accounts for 258,592 of it. Most of Part
B's work was done by then too. The final figure is on Part B's own `part_complete` record.

11 findings (6 minor, 5 note; no blocker, no major); 2 fixed, 3 queued (SEL-368), 6 declined (4 wont_fix, 2 duplicate).

# RESULT: REVIEW-027, 1010 changed lines of seldon's code merged since 44dd12de

**Task:** `cc_tasks/2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de.md` (no addenda). **Date:** 2026-12-29.
**Record:** `docs/reviews/2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de/`: `review.md` (the findings
table), `findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e_RESULT

**REVIEW-026's hold check left out two steps of the pass, so each could still undo a hold a person had just set. Both now ask for it.**

## Fixed here: the operator's authority

- **F-03 (minor):** a task blocked with "waits on ..." is lifted once the tasks it waits for are done. The pass reads their state from other
  projects' graphs first. A hold set during that reading was lifted.
- **F-04 (minor):** a merged task that is held for its return is completed once the return is filed. A hold set while the pass closed the filing was
  cleared, and the task completed.

**The change:** both writes now pass `redrive.unless_held`, which is asked under the store's lock. The first may lift only the reason it judged. If it is
refused, it says so and goes on to the next task. All three writes by which a pass takes a task out of `blocked` now have this check.

| Finding | Test, red before the fix and green after |
|---|---|
| F-03 | `tests/test_a_declared_hold_is_not_lifted_by_its_waits.py::test_a_hold_set_while_the_waits_are_read_stands_and_the_next_task_is_still_lifted` |
| F-04 | `tests/test_a_merged_task_completes_when_its_return_is_filed.py::test_a_hold_set_while_the_filing_is_closed_is_not_completed_over` |

## Follow-up task (one, after this one, test-first)

**SEL-368** (`782938d0`):

- **F-01:** a bad `cadence` entry on main ends a finished session's merge round in an error. AD-034-R79 says the gate then runs under the session's settings.
- **F-02:** a changed path that is not UTF-8 in one kept tree ends the re-gate of every blocked task.
- **F-05:** when the automatic redrive is refused for one task, the tasks after it wait for the next pass.

Four cases in `red_tests_queued.py` show the three. The task passed `part_criteria` (`section_found: True`) and `touches_lint.py`. No failure class
holds any of them.

## Declined

- **F-06 (duplicate):** a governed document that comes back leaves its rulings retired, so they bind no task. SEL-357 filed this as Issue `6b0b60c8`, which is open.
- **F-10 (duplicate):** `max_age_s` is read by nothing; REVIEW-019 F-10.
- **F-07, F-08, F-09, F-11 (wont_fix, below the work bar):** a blank note is echoed; one test matches source text; one list of codes is kept twice; the hold
  check is made by each caller and not by the transition itself.

## Coverage

- **Range:** `44dd12de..938c4a82`, an ancestor of `main` (exit 0). 22 files and 1010 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It imported 18 changed modules alone and ran most of
  their changed functions on made-up cases. It ran neither the suite nor subagents.
- **Read and not run by it:** what needs Neo4j, and `seldon.mcp_server`, which opens `.env` on import.
- **Checking:** every finding was read at its live lines. F-01 to F-05 were shown by a red test.
- **Severity:** the reviewer called F-01, F-02 and F-06 major. I made them minor; `review.md` gives the reasons.

## Orphans (`review_findings.py orphans`)

5 of 11: F-03 and F-04 until this task completes; F-01, F-02 and F-05 until SEL-368 does. `review_findings.py check`: OK.

## Tests run

224 passed, none failed: the three hold and return files, and eight more that drive the changed functions. The first run of the three together was cut off
by a five-minute limit with no failure, and was run again in parts. The whole suite was not run.

## Departures

- The Issues were made once, after SEL-368 was filed, so they already carried every final disposition and Part B's re-run was not needed (11
  created, 0 failed).

## Left outside the worktree

Nothing. `/tmp/seldon_span_r12`, which held the diff, the reviewer's work directory and this task's scripts and logs, was removed by exact path. No
tree was copied.

## Spend

509,384 tokens at `part_complete` for Part A, over the estimate of 450k for the whole task. The reviewer accounts for 293,963 of it. Most of Part
B's work was done by then too. The final figure is on Part B's own `part_complete` record.

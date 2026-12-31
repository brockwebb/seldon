5 findings (1 major, 4 minor; no blocker, no note); 0 fixed, 2 queued (SEL-389), 3 declined (wont_fix).

# RESULT: REVIEW-031, 971 changed lines of seldon's code merged since 0b969748

**Task:** `cc_tasks/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748.md` (no addenda). **Date:** 2026-12-30.
**Record:** `docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/`: `review.md` (the findings
table), `findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3_RESULT, seldon:LESSON-003

**Yesterday's new way to end a block for a Part left on purpose (SEL-386, AD-037-R39) does not run where it is needed. Seldon and four other repositories
run two lanes, and the pass for two lanes never calls it. There the block stays, and the task that was to end it can be refused because of it.**

## Fixed here

Nothing. No finding can lose data, spend without bound or take the operator's authority.

## Follow-up task

**SEL-389** (`b9233097`), after this one, test-first. `red_tests_queued.py` holds its tests: at two lanes both cases of F-01 fail and at one lane both pass, and
F-02's case fails.

- **F-01 (major):** the step that ends such a block is called by the one-lane pass only. A carrying task that comes after the blocked one is refused
  `predecessor_unfinished`, so each waits on the other. The cause is that the two passes list their steps by hand; SEL-155 found another step missing
  the same way. SEL-389 gives both one shared list.
- **F-02 (minor):** with one left Part carried by an open task and another owed, a task filed for the owed one ends the whole block, and the reason says it
  did both.

The task passed `part_criteria` (`section_found: True`) and `touches_lint.py`. No failure is on record for either fault, so its failure class is `none`.

## Declined (wont_fix)

- **F-03:** `seldon ontology` and `seldon init` offered a made-up Neo4j password. SEL-383 had already repaired both on `main`; its test file passes here (15 passed).
- **F-04:** one unreadable server row in a session's start record hides an undeclared plugin found beside it. The finish does say that the record could not be read,
  which is what the ruling asks, and SEL-379 found the field in all 602 real records it read.
- **F-05:** with two Parts owed, one task with a `**Lands:**` header ends the block whether it did one or both. That is what AD-037-R39 rules.

## Coverage

- **Range:** `0b969748..f0f92bf2`, an ancestor of `main` (exit 0). 18 files and 971 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It imported 16 changed modules alone and ran most of
  their changed functions.
- **Read and not run:** real signals to processes, the graph queries, `part-left`, the automatic redrive and `gate_plan.record_payload`.
- **Severity:** the reviewer called F-02 major. I made it minor: the other task stays on the queue and still runs. `review.md` says why.
- **Not in the report:** SEL-386 also turned `tests/test_moving.py` red on `main`. SEL-388, filed by factory's check-in, repairs it.

## Orphans (`review_findings.py orphans`)

2 of 5: F-01 and F-02, until SEL-389 completes. `review_findings.py check`: OK.

## Tests run

The five cases of `red_tests_queued.py` (3 failed, 2 passed, as described) and `tests/test_no_login_is_tried_without_a_password.py` (15 passed). Nothing was fixed, so no
other test was run by hand.

## The Stop gate is red on main's own failure

The Stop gate ran 508 tests: 507 passed and 1 failed, `tests/test_moving.py::test_tasks_leaves_future_out_unless_asked`, with `KeyError: 'carries'` at
`seldon/commands/dispatch.py:198`.

- **It is not this branch's.** The branch changes only `cc_tasks/` and `docs/reviews/`. SEL-386, on `main`, added the column, and the test's hand-written rows lack it.
- **SEL-388 (`ad837e9b`) holds the repair** and had not launched. It was not made here: this task may not change code outside its three classes, and SEL-388's
  premise fails once the test is repaired elsewhere, so it would not launch.
- **This session waited about ten minutes for it** and then ended, because it held a lane that SEL-388 could use.
- **What is left:** once SEL-388 is on `main`, `seldon dispatch regate be7c70c1`. The review itself is complete; SEL-389 waits on this merge.

## Departures

- **The follow-up was filed before Part A's `issues` run,** so that each Issue carries its final disposition.
- **SEL-389 was registered on this branch and not on `main`,** because `seldon cc file` writes where it is run. Its file reaches `main` with this merge.
- **F-03 is `wont_fix` and not `fixed`:** the findings checker allows `fixed` only for what a review repairs itself or queued.

## Left outside the worktree

Nothing. `/tmp/seldon_span_k31`, which held the diff, the reviewer's work directory and this task's logs, was removed by exact path. No tree was copied.

## Spend

375,470 tokens at `part_complete` for Part A, against the estimate of 450k for the whole task. The reviewer accounts for 242,259 of it. The final figure is on Part
B's own record.

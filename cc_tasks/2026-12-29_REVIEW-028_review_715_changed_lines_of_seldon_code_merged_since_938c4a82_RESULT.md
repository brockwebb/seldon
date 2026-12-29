9 findings (5 minor, 4 note; no blocker, no major); 0 fixed, 5 queued (SEL-373, SEL-374), 4 declined (wont_fix).

# RESULT: REVIEW-028, 715 changed lines of seldon's code merged since 938c4a82

**Task:** `cc_tasks/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82.md` (no addenda). **Date:** 2026-12-29.
**Record:** `docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/`: `review.md` (the findings
table), `findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de_RESULT

**No finding loses data, spends without bound or takes the operator's authority, so no code was changed here. Five findings are shown by red
tests and went to two follow-up tasks.**

## Follow-up tasks (two, each after this one, test-first)

**SEL-373** (`978c4398`), what a finish says:

- **F-01:** the list of tests a branch removed can be empty when several went. One similar new test stands for all of them.
- **F-03:** a session whose model the vendor refused is blocked as `stop_gate_unpassed`, with no word of the model, when an earlier launch of the
  task recorded a Part. AD-035 Amendment 05.1 says the block names the model.
- **F-04:** a test that is renamed or moved and skipped in the same branch is not named.

**SEL-374** (`4cf05bbf`), the decision register over several checkouts:

- **F-02:** one branch can amend a record that another closes, and the merged register verifies clean. One checkout refuses that. AD-034-R80 took
  away the wait that kept such tasks apart.
- **F-05:** looking for the next id ends in a traceback when a worktree is removed during the reading. Nothing wrong is written.

Nine cases in `red_tests_queued.py` show the five; all nine were red on the merged code. Both tasks passed `part_criteria`
(`section_found: True`) and `touches_lint.py`. No failure class holds any of them.

## Declined (wont_fix, below the work bar)

- **F-06:** the comparison of removed and added tests has no limit. The longest of 1,316 replayed merges took 8.5 seconds.
- **F-07:** the wait for the id lock has no limit. The lock ends with its process and is held for a few small files.
- **F-08:** one returned value is used by nobody.
- **F-09:** a `vocabularies` written as one string is read letter by letter. It was so before this span.

## Coverage

- **Range:** `938c4a82..a94027c4`, an ancestor of `main` (exit 0). 17 files and 715 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It imported the 16 changed `seldon.*` modules
  alone and ran most of their changed functions on made-up cases. It ran neither the suite nor subagents.
- **Read and not run by it:** what needs Neo4j or a live session: the redrive and completion writes, the merge round and the finish's record.
- **Severity:** the reviewer called F-01, F-02 and F-03 major. I made them minor, and F-06 a note; `review.md` gives the reasons.

## Orphans (`review_findings.py orphans`)

5 of 9: F-01, F-03 and F-04 until SEL-373 completes; F-02 and F-05 until SEL-374 does. `review_findings.py check`: OK.

## Tests run

Only `red_tests_queued.py`: 9 failed, as meant. Nothing was fixed, so no other test was run.

## Departures

- **Numbers:** the follow-ups were written as SEL-372 and SEL-373. Another session took 372 first, so `seldon cc file` gave each the next
  number. Their new test files still carry the old ones (`tests/test_sel372_...` in SEL-373, `tests/test_sel373_...` in SEL-374). Each task
  names its own file the same way throughout.
- **Filing:** the second filing ran past this session's five-minute limit. It had finished: the file is on `main` in commit `17494d1d`.
- **Issues:** they were made once, after both tasks were filed, so they carry every final disposition and Part B's re-run was not needed (9
  created, 0 failed).
- **Rebase:** this branch was moved onto `main` before its first commit, because the findings checker reads the follow-up files in the tree.

## Left outside the worktree

Nothing. `/tmp/seldon_span_r13`, which held the diff, the reviewer's work directory and this task's scripts and logs, was removed by exact path. No
tree was copied.

## Spend

448,822 tokens at `part_complete` for Part A, against the estimate of 450k for the whole task. The reviewer accounts for 269,254 of it. Most of
Part B's work was done by then too. The final figure is on Part B's own `part_complete` record.

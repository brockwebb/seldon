# REVIEW-027: 1010 changed lines of seldon's code merged since 44dd12de

**Task:** `cc_tasks/2026-12-29_REVIEW-027_review_1010_changed_lines_of_seldon_code_merged_since_44dd12de.md` (no addenda). **Date:** 2026-12-29.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work bar), F-010 (a
finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`, verbatim; the tests that show
F-01, F-02 and F-05, `red_tests_queued.py`; the red runs, `red.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `44dd12de` (exclusive) to `938c4a82`, an ancestor of `main` (exit 0): REVIEW-026's fixes, SEL-349, SEL-352 to SEL-358,
  and the daily model lock.
- **Counted files:** 22 files, 1010 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_r12/change.diff`, read by one fresh general-purpose subagent. Its prompt was
  the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md`. It
  used 293,963 tokens and ran neither the suite nor subagents.
- **What it ran:** 18 changed modules imported alone, and most of their changed functions on made-up cases, through `review_run.py`.
- **What it reviewed by reading:** what needs Neo4j (`governed.sync`, `task close`, `verify`), and `seldon.mcp_server`, whose import opens `.env`,
  which the sandbox forbids.

## How each finding was checked

The report's 12 findings became 11 rows. L4-1 and L4-2 are the missing tests of F-01, F-03 and F-05. L7-1 names one more path and a general cause:
F-04 and F-11.

- **F-03 and F-04** were reproduced on real task states in the test database: each test was red on the merged code and is green on the fix.
- **F-01, F-02 and F-05** are shown by the tests in `red_tests_queued.py`.
- **F-01:** the report also names `dispatch: 5`. That half is REVIEW-026 F-04, queued to SEL-360, and is left there.
- **F-02:** the report committed such a path. seldon's commit hook refuses that commit, so the test only stages it.
- **F-06 to F-11** were read at their lines.

**Severity changed, all from major to minor:**

- **F-01:** it needs a `cadence` on main that no pass can load either, and the branch and its RESULT are kept.
- **F-02:** it needs a path that is not UTF-8, which this machine's file system and the commit hook both refuse.
- **F-06:** the rule is deliberate, tested and printed by the sync, and its open question is on Issue `6b0b60c8`.

## Class

F-03 and F-04 take the operator's authority: a pass undid a person's hold. The rest are `other`. In F-01, F-02 and F-05 nothing is lost: the
branches are kept, and the next pass tries again.

## Findings

<!-- findings-table:begin -->
<!-- findings-table:end -->

11 findings (6 minor, 5 note; no blocker, no major); 0 fixed, 4 queued (SEL-326, SEL-327), 7 declined (6 wont_fix, 1 duplicate).

# RESULT: REVIEW-022, 1137 changed lines of seldon's code merged since a3a0f802

**Task:** `cc_tasks/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802.md` (no addenda). **Date:** 2026-12-26.
**Record:** `docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/`: `review.md` (the findings table),
`findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red_queued.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4_RESULT, seldon:2026-12-25_SEL-315_a_red_main_stops_the_merge_already_under_way_and_a_dead_runs_cleanup_leaves_a_live_one_alone_RESULT, seldon:2026-12-26_SEL-318_a_failed_commit_leaves_the_primary_clean_and_a_gate_that_deselects_a_file_is_not_red_RESULT, seldon:LESSON-004

**Nothing here can lose data, spend without bound or take the operator's authority.** So this review changed no code.

## Follow-up tasks (two, both after this one, test-first)

- **SEL-326** (`ceed3422`), three findings:
  - **F-01:** where a gate command carries `-m` or `-k`, a gate whose chosen test file is empty passes. SEL-318 meant only a file whose
    every test is deselected. No project here has such a derived command today.
  - **F-02:** a merge that gates its branch a second time still records the first gate as its evidence. If main went red in between,
    the same tip is gated twice.
  - **F-04:** when a kept branch's parent is discarded and main already holds the task file, the addenda left behind are named on an
    output line and in no record.
- **SEL-327** (`49b7c7b3`), one finding:
  - **F-03:** the signal guard lets three spellings of `pkill` through. One is behind the `perl` start line that the guard itself tells
    a session to use.

All four are shown by failing tests in `red_tests_queued.py` (7 cases, all red, each for its own fault). Both tasks passed
`part_criteria` (`section_found: True`) and `touches_lint.py`. The failure-class lookups returned no class, so their lines say `none`.

## Declined

- **F-05, `wont_fix`:** a task blocked because main went red before each of its merge attempts waits for a person, and is not gated again by
  code. SEL-315 states that, and AD-034-R42 covers another block only. Extending it is a decision, not a fix.
- **F-06, `wont_fix`, PLAUSIBLE:** a finish checks that nobody holds the pass lease and then commits, without holding it. I read this in the
  code and did not reproduce it. The merge round already recovers from it.
- **F-07, F-08, F-09 and F-11, `wont_fix`:** notes that no test shows.
- **F-10, duplicate** of REVIEW-021 F-09 (the guard is a list of spellings; the cause is one shared user).

## Coverage

- **Range:** `a3a0f802..8f791504`, an ancestor of `main` (exit 0). 14 files and 1,137 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It used 262,073 tokens and ran neither
  the suite nor subagents.
- **Checking:** the report's 13 findings became 11 rows. Every row was read at its live lines.
- **One severity changed:** the reviewer called F-01 major. I recorded it as minor, for the reason given above and because the whole suite
  would pass over an empty file too. It is worked all the same.

## Orphans (`review_findings.py orphans`)

4 of 11: F-01 to F-04, until SEL-326 and SEL-327 complete. `review_findings.py check`: OK.

## Tests run

The 7 queued cases, red as intended. No code was changed, so no other test was run.

## Departures

- `issues` ran once, after both tasks were filed, so it already carried every final disposition and Part B's re-run was not needed
  (11 created, 0 failed).

## Left outside the worktree

Nothing. `/tmp/seldon_span_r7`, which held the diff and this task's scripts and logs, was removed by exact path. No tree was copied.

## Spend

480,759 tokens at `part_complete` for Part A, against an estimate of 450k for the whole task: over the estimate. The reviewer accounts for
262,073 of it. Part B's figure is on its own `part_complete` record.

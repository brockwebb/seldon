# REVIEW-030: 622 changed lines of seldon's code merged since b888c1d3

**Task:** `cc_tasks/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3.md` (no addenda). **Date:** 2026-12-30.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work bar), F-010 (a
finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`, verbatim; the tests that show
F-03 to F-05, `red_tests_queued.py`; the red runs, `red.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `b888c1d3` (exclusive) to `0b969748`, an ancestor of `main` (exit 0): SEL-365 (a prompt version for one model),
  SEL-366 (a renamed graph keeps its receipts), SEL-367 (a session loads the plugins its project declares), and the fixes of REVIEW-029.
- **Counted files:** 9 files, 622 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_r15/change.diff`, read by one fresh general-purpose subagent. Its prompt was the
  scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md`. It
  used 218,765 tokens and ran neither the suite nor subagents.
- **What it ran:** the eight changed modules imported alone, and their changed functions on made-up cases, all through `review_run.py`.
- **What it could not run:** anything that needs `ps`, a real graph, squiddy's kit or a dispatcher. It read those parts. The tests written here use
  real processes.

## How each finding was checked

The report's 14 findings became 12 rows: L4-1 is in F-01, and L4-2 is in F-04. Line numbers are those of `0b969748`.

- **F-01 and F-02** were red on the merged code first and are fixed. F-01's tests use real processes.
- **F-03 to F-05** are shown by the five cases of `red_tests_queued.py`.
- **F-06 to F-12** were read at their lines. For F-06, the merge history of seldon and squiddy was read as well.

**Severity changed:** F-01, major to minor, as REVIEW-029 F-02 was: it needs a dead supervisor, its number given again, and a stranger's group whose
own leader has ended. L4-1, major, is the test that held F-01 as right, and goes with it.

**F-01 is not a duplicate of REVIEW-029 F-02.** That row was closed as fixed. Its `review.md` named this case under "What still holds" as an accepted
remainder; no Issue held it.

**What F-01's fix departs from:** the reviewer also asked for the boot time in the lease. The mark already tells a group from before a
restart from one after it, so it was left out.

## Class

- **F-01, `data_loss`:** the signal could end the operator's own job or another task's, as in REVIEW-029 F-02 and REVIEW-003 F-05.
- **F-02, `operator_authority`:** a launch undid a switch the operator had set.
- **The rest, `other`:** a record that says too little, or a remark.

## What still holds after the fixes

- On macOS a program of the system's own hides its environment. When only such programs (`/usr/bin/git`) are left in a dead supervisor's group, the
  group is named on stderr and left to end by itself.
- A supervisor started before this release has no mark. If it dies and its group has no leader, that group is named and left alone.

## Findings

<!-- findings-table:begin -->
<!-- findings-table:end -->

# REVIEW-031: 971 changed lines of seldon's code merged since 0b969748

**Task:** `cc_tasks/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748.md` (no addenda). **Date:** 2026-12-30.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work bar), F-010 (a
finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`, verbatim; the tests that show
F-01 and F-02, `red_tests_queued.py`; their runs, `red.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `0b969748` (exclusive) to `f0f92bf2`, an ancestor of `main` (exit 0): SEL-368, SEL-370, SEL-371, SEL-373, SEL-375, SEL-377,
  SEL-379, SEL-381, SEL-386 and the fixes of REVIEW-030.
- **Counted files:** 18 files, 971 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_k31/change.diff`, read by one fresh general-purpose subagent. Its prompt was the
  scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md`. It
  used 242,259 tokens and ran neither the suite nor subagents.
- **What it ran:** 16 changed modules imported alone, and most of their changed functions on made-up cases, through `review_run.py`.
- **What it only read:** real signalling to processes (`ps` is refused there), the graph queries, `part-left`, the automatic redrive and
  `gate_plan.record_payload`. It says it did not read the whole package.

## How each finding was checked

The report's six findings became five rows. Line numbers are those of `f0f92bf2`.

- **F-01** joins L1-1 (the missing step), L4-1 (the tests run one lane only) and L7-1 (two passes with hand-copied steps), which are one fault, its
  test gap and its cause. Two tests through `dispatch once` pass at one lane and fail at two.
- **F-02 and F-05** are the two cases of L2-1. F-02 is shown by a test. F-05 is what the ruling says.
- **F-03** was read at its line and at the commit that repaired it. Its two tests are SEL-383's.
- **F-04** was read at its lines.

**Severity changed:** L2-1, major to minor. The task that carries the other Part stays on the queue and still runs; what is wrong is an early end and a
false reason.

**The reviewer's test files.** `tests/test_moving.py` was red on `main` from the same change (SEL-386). The reviewer did not report it, and
SEL-388, filed by factory's check-in, repairs it. It is not a row here.

## Class

All five are `other`. F-01 stalls work and F-02 ends a block early. Neither loses a file or a record, spends, or undoes a decision of the operator. So
nothing was fixed here.

## Findings

<!-- findings-table:begin -->
<!-- findings-table:end -->

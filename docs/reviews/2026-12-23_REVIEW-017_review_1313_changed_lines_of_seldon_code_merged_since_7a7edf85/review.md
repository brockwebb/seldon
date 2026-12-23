# REVIEW-017: 1313 changed lines of seldon's code merged since 7a7edf85

**Task:** `cc_tasks/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85.md`. **Date:** 2026-12-23.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report,
`reviewer.md`, verbatim; the tests' red run on the base code, `red_before_fix.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `7a7edf85` (exclusive) to `f7ae1c87`, an ancestor of `main` (`git merge-base --is-ancestor`,
  exit 0): SEL-273, SEL-274, SEL-275, SEL-276, SEL-278 and REVIEW-016's own fixes.
- **Counted files:** 27 files, 1,313 added and deleted lines, counted again by script to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_dec_span2/change.diff`, read by one fresh general-purpose
  subagent. Its prompt was the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the
  diff path, then `review_prompt_generic.md`, verbatim. It used 347,797 tokens and 98 tool calls, and ran neither the suite nor
  subagents.
- The reviewer read this worktree at `5b2e97f8`, one merge (SEL-277) past the range's end. The locations in
  `findings.yaml` are lines there, so this task's fixes moved some of them.

## How each finding was checked

The report holds 18 findings. A script checks that each is a source of at least one of the 16 rows here. One report
finding (L2-1) held three separate faults, and two (L4-3, L7-3) restate others.

- **F-01 to F-05 (fixed here):** each has a test that failed on the base code.
- **F-06:** read here. The pass returns before the lease, so before its release step, and the reviewer reproduced the
  refusal with an effort value this code does not know. `tests/test_review016_the_operators_word_and_a_lost_holders_session.py`
  already shows one bad value anywhere in the registry refusing the pass.
- **F-07:** read here (one lookup of the direct parent, where `Table.readers` asks every ancestor); the reviewer
  reproduced it.
- **F-08:** run here. All three calls were admitted under an empty allowlist, and of two identical `curl` commands
  only Bash's was reported. The `ws` input is in the Monitor tool's own schema in this session's CLI.
- **F-09 to F-14:** read here, not run.
- **F-15, F-16:** every earlier `findings.yaml` was searched; both repeat REVIEW-016.
- **Severity:** the reviewer called F-03 minor. It is major here, as REVIEW-016 F-01 was: the machine launched past the
  operator's stop.
- **pyflakes:** the three unused imports the reviewer reported are deliberate re-exports, each marked `noqa: F401`; not a finding.

## Classes and the work bar

F-01 to F-03 are `operator_authority`, F-04 and F-05 `unbounded_spend`; none is `data_loss`. F-06 to F-08 are major and of
class `other`, as REVIEW-016 classed the network gate's F-19, and go to one follow-up, SEL-279. The other rows are minors
or notes with no failing test, or duplicates.

In F-06 the reviewer also asked that the release step run when `holds_dir` itself cannot be read. That part is
declined: whether he stopped the machine is then unknown, and AD-038-R57 as amended has nothing run.

## Findings

<!-- findings-table:begin -->
<!-- findings-table:end -->

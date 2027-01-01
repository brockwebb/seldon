12 findings (6 minor, 6 note; no blocker, no major); 0 fixed, 6 queued (SEL-396, SEL-397), 6 declined (4 wont_fix, 2 duplicate).

# RESULT: REVIEW-032, 666 changed lines of seldon's code merged since f0f92bf2

**Task:** `cc_tasks/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2.md` (no addenda). **Date:** 2026-12-31.
**Record:** `docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/`: `review.md` (the findings
table), `findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748_RESULT, seldon:LESSON-003

**The change does what its rulings say in the cases that were run. Three new readings pass over a record they cannot rely on as if nothing were wrong. F-01 and F-03
have not happened in the stores of five repositories; F-02 was not counted. A merge still needs a passing gate.**

## Fixed here

Nothing. No finding can lose data, spend without bound or take the operator's authority.

## Follow-up tasks

Both come after this one and are test-first. `red_tests_queued.py` holds their tests: 7 cases, all failing on this code.

**SEL-396** (`01a2125f`):

- **F-01 (minor):** a gate that passed on a tree with uncommitted files takes the branch's own red file off the list its gates must still run.
- **F-02 (minor):** a pending register record that cannot be read does not stop the closing of a record it amends. AD-033-R18 says it should.
- **F-03 (minor):** when the commit of main's red run is missing or not on main, main is read as red on nothing, and a blocked branch spends its only automatic re-gate.
- **F-04 (minor):** one refusal says the Stop gate deferred its gate when that gate had run and was red.
- **F-05 (note):** `seldon gate plan` does not say why it runs a file the branch was red on.

**SEL-397** (`935d89f1`):

- **F-06 (minor):** a project whose first `seldon init` could not reach the graph cannot be finished by init or by `seldon project new`. Until it is repaired, delete
  `seldon.yaml` and run init again. The fault is older than this change.

Both passed `part_criteria` (`section_found: True`) and `touches_lint.py`. No failure is on record for any of them, so their failure class is `none`.

## Declined

- **F-07 (wont_fix):** closing a record does not look for amendments in other repositories. The ruling is about one repository, and no record amends another's.
- **F-08, F-09, F-10 (wont_fix):** a finish that leaves out what answered a red, a line that says "0 check(s) pass", and two old docstrings. The right reading stands
  elsewhere in each case.
- **F-11, F-12 (duplicate):** REVIEW-007 F-11 and REVIEW-016 F-58.

## Coverage

- **Range:** `f0f92bf2..ec7196ee`, an ancestor of `main` (exit 0). 12 files and 666 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It imported the 11 changed modules alone and ran most of
  their changed functions.
- **Read, or run with stand-ins only:** the two dispatcher passes, `_finish_unmerged` and the real merge round, which need a graph.
- **Severity:** the reviewer called F-01 and F-06 major. I made both minor; `review.md` says why.

## Orphans (`review_findings.py orphans`)

6 of 12: F-01 to F-06, until SEL-396 and SEL-397 complete. `review_findings.py check`: OK.

## Tests run

The 7 cases of `red_tests_queued.py`, all red as intended. Nothing was fixed, so no other test was run by hand.

## Departures

- **The follow-ups were filed before Part A's `issues` run,** so that each Issue carries its final disposition.
- **They were registered on this branch and not on `main`,** because `seldon cc file` writes where it is run. Their files reach `main` with this merge.

## Left outside the worktree

Nothing. `/tmp/seldon_span_m32`, which held the diff, the reviewer's work directory and this task's scripts and logs, was removed by exact path. No tree was copied.

## Spend

458,858 tokens at `part_complete` for Part A, against the estimate of 450k for the whole task. The reviewer accounts for 278,119 of it. The final figure is on Part
B's own record.

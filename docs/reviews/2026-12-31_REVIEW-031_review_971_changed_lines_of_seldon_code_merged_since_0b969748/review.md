# REVIEW-031: 971 changed lines of seldon's code merged since 0b969748

**Task:** `cc_tasks/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748.md` (no addenda). **Date:** 2026-12-30.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work bar), F-010 (a
finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`, verbatim; the tests that show
F-01 and F-02, `tests/test_a_left_part_is_settled_at_every_number_of_lanes.py` (SEL-389 moved them there); their runs, `red.txt`; the Issues' checkpoint, `issues.jsonl`.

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

**A red test the reviewer did not report.** `tests/test_moving.py` was red on `main` from the same change (SEL-386). It is not in the report, and
SEL-388, filed by factory's check-in, repairs it. It is not a row here.

## Class

All five are `other`. F-01 stalls work and F-02 ends a block early. Neither loses a file or a record, spends, or undoes a decision of the operator. So
nothing was fixed here.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:347` | The step that ends a block for Parts left on purpose (AD-037-R39) is called by the serial pass only, so in a project at two lanes, seldon, factory and squiddy among them, such a block never ends. A carrying task that comes after the blocked one is refused `predecessor_unfinished`, so each waits on the other, which is the case the ruling was made for. The held notice says there is nothing to do. The steps before the queue is read are written out by hand in both passes, and SEL-155 found another one missing the same way; the ruling's tests run one lane only. | fixed; test `tests/test_a_left_part_is_settled_at_every_number_of_lanes.py::test_f01_a_pass_ends_the_block_once_the_carrying_task_has_completed` |
| F-02 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:3999` | When one left Part names an open task and another Part is owed, the block asks for a task with a `**Lands:**` header. When that task completes, it is counted for both Parts: the block ends while the named task is still open, and its lasting reason says that a task did a Part which nothing shows it did. | fixed; test `tests/test_a_left_part_is_settled_at_every_number_of_lanes.py::test_f02_a_task_filed_for_an_owed_part_does_not_end_a_part_another_open_task_carries` |
| F-03 | minor | CONFIRMED | other | `seldon/commands/ontology.py:117` | With no Neo4j password set, `seldon ontology` and `seldon init` (seldon/commands/init.py:275) still offered the word `password`, which SEL-371 had taken out of the shared driver; three wrong logins lock Neo4j for every process. SEL-383 repaired both after the reviewed commit and before this review ran. | wont_fix: nothing is left to fix: SEL-383 (commit a8b0c6b3, on main) gives both commands the shared driver, which refuses without a password. Shown by tests/test_no_login_is_tried_without_a_password.py::test_an_ontology_command_ends_with_the_variables_to_set and ::test_init_goes_on_and_its_warning_names_the_variables_to_set. |
| F-04 | minor | CONFIRMED | other | `seldon/core/session_loads.py:129` | When a session's start record has one server row without `source`, the finish records only that error, and an undeclared plugin already found in the readable plugin list is not named. | wont_fix: recorded below the work bar (DN-016): no test was added, because the behaviour is what AD-034-R82 asks: the finish records what loaded, or that it could not be read. The reviewer made the record up and saw no real one with such a row; SEL-379 read 602 real ones and every one has the field. |
| F-05 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:3999` | When two Parts are owed with no named task, one task with a `**Lands:**` header ends the block when it completes, whether it did one Part or both; the header names no Part. | wont_fix: recorded below the work bar (DN-016): no test was added, because the behaviour is what AD-037-R39 rules: a Part is also carried by a task given a `lands` edge, and the block's own words ask for a task that does the rest, which is all of it. A header that names Parts would be a new decision. |
<!-- findings-table:end -->

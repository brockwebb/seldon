# REVIEW-032: 666 changed lines of seldon's code merged since f0f92bf2

**Task:** `cc_tasks/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2.md` (no addenda). **Date:** 2026-12-31.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work bar), F-010 (a
finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`, verbatim; the tests that show
F-01 to F-06, moved into `tests/` as SEL-396 and SEL-397 fixed them, and their red run, `red.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `f0f92bf2` (exclusive) to `ec7196ee`, an ancestor of `main` (exit 0): SEL-374, SEL-383, SEL-384, SEL-389, SEL-390, SEL-391 and
  SEL-392.
- **Counted files:** 12 files, 666 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_m32/change.diff`, read by one fresh general-purpose subagent. Its prompt was the
  scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md`. It
  used 278,119 tokens and ran neither the suite nor subagents.
- **What it ran:** the 11 changed modules imported alone, and most of their changed functions on made-up cases, through `review_run.py`.
- **What it only read, or ran with stand-ins:** the two passes, `_finish_unmerged` and the real merge round, which need a graph.

## How each finding was checked

The report's 14 findings became 12 rows. L4-1 is the missing tests of F-01, F-02 and F-03, and L4-2 that of F-06; each is a source of its row. Every line was read
at `ec7196ee`. F-01 to F-06 each have a test that fails on this code.

**How often each has happened.** The event stores and registers of seldon, factory, squiddy, arnold and ai-readiness-kg were read:

| Finding | Cases on record |
|---|---|
| F-01 | 0 of 2,088 recorded gates: 3 passed on a dirty tree (all in arnold), none on a branch with a red of its own |
| F-03 | 0 of 18 red scheduled runs: each names a commit, and each commit is on main |
| F-07 | 0 records amend a record of another repository |

**Severity changed:**

- **F-01, major to minor.** It takes a session that passes with an uncommitted repair, discards it and ends. That has not happened, and main's daily whole run still
  reads the file.
- **F-06, major to minor.** Nothing is lost. Deleting `seldon.yaml` and running init again works, though no message says so.

## Class

All twelve are `other`. F-01 and F-03 let a gate run a file less or a re-gate come too early, but no branch merges without a passing gate. F-02 can leave an
amendment of a closed record, which both files still hold. None spends without bound or undoes a decision of the operator. So nothing was fixed here.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | minor | CONFIRMED | other | `seldon/core/gate_plan.py:539` | A passing gate on a tree with uncommitted files takes the branch's own red file off the list of files its gates must still run. A session can discard what made that gate pass, and its next clean gate then passes without the file. AD-034-R34 says a run on a dirty tree is not evidence. | fixed; test `tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py::test_f01_a_pass_on_a_dirty_tree_leaves_the_branchs_red_a_candidate` |
| F-02 | minor | CONFIRMED | other | `seldon/core/decisions.py:1248` | A pending register record of another checkout that cannot be read as YAML is skipped when a record is closed, so a record it amends can be closed. AD-033-R18 says a file that is listed and cannot be read refuses the write. | fixed; test `tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py::test_f02_a_pending_record_that_cannot_be_read_refuses_a_closing` |
| F-03 | minor | CONFIRMED | other | `seldon/core/gate_plan.py:979` | When main's last whole run was red and its record has no commit, or one that is not on main, the new reading passes over it and says main is red on nothing. A blocked branch then spends its only automatic re-gate. Before SEL-390 any such red held it back. | fixed; test `tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py::test_f03_a_standing_closure_that_cannot_be_placed_keeps_the_block_waiting` |
| F-04 | minor | CONFIRMED | other | `seldon/core/completion_gate.py:454` | A merge refused as evidence because the session's scoped gate was red (SEL-392) is refused with the words that the Stop gate had deferred its gate, which is not what happened. | fixed; test `tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py::test_f04_a_merge_over_a_red_scoped_gate_is_not_said_to_have_deferred_it` |
| F-05 | note | CONFIRMED | other | `seldon/commands/gate.py:98` | `seldon gate plan` says why it runs a changed test or the last failed one, and not why it runs a file the branch itself was red on. | fixed; test `tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py::test_f05_the_printed_plan_names_a_file_taken_for_the_branchs_own_red` |
| F-06 | minor | CONFIRMED | other | `seldon/commands/init.py:234` | When `seldon init` cannot reach the graph, for want of a password or because Neo4j is down, it writes seldon.yaml, warns, and ends with exit 0. Run again once the cause is gone, it aborts because seldon.yaml exists, and `seldon project new` reports the step as done. No command then makes the database, its indexes or the first tasks. The fault is older than this change, which rewrote the step and its message. | fixed; test `tests/test_a_first_init_with_no_graph_can_be_finished.py::test_f06_init_run_again_with_a_password_reaches_the_database_step` |
| F-07 | minor | CONFIRMED | other | `seldon/core/decisions.py:1251` | Closing a record looks for amendments in the checkouts of its own repository only, so a pending record of another repository that amends it does not hold the closing back. The other direction is refused. | wont_fix: recorded below the work bar (DN-016): no test was added, because AD-033-R18 rules on the checkouts of one repository, whose merges put one register in order. Two repositories have no such order. No record in the five registers read (seldon, factory, squiddy, arnold, ai-readiness-kg) amends one of another repository. |
| F-08 | note | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:5728` | The finish of a re-gate made because the red files have passed (SEL-390) holds `green: null` and not what answered them. | wont_fix: recorded below the work bar (DN-016): no test was added, because nothing is lost: the finish names the block it answers, and the `dispatch_main_red_regated` record of that block holds `answered` and the reason in words. |
| F-09 | note | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:5606` | A kept branch with no `check:` line, handed to the merge round after its scoped gate was red, is recorded `pass` with no checks and announced as `its 0 check(s) pass`. | wont_fix: recorded below the work bar (DN-016): no test was added, because no reader is misled into a merge: the merge round takes no evidence from it and runs its own gate, and the record's empty `checks` list says that none ran. |
| F-10 | note | CONFIRMED | other | `seldon/commands/dispatch_stations.py:737` | Two docstrings (the other at seldon/commands/dispatch.py:3385) still say a session is let go only after two rounds with the same output; SEL-392 added the round that changed nothing. | wont_fix: recorded below the work bar (DN-016): a docstring is not shown wrong by a test. `stations.stop_gate`, the session's own message and docs/conventions/dispatched_session_protocol.md hold the new rule. |
| F-11 | note | CONFIRMED | other | `seldon/core/dispatch.py:3131` | The remedy for a refused model is picked by matching the words of the block's reason. | duplicate: REVIEW-007 F-11 (docs/reviews/2026-12-01_REVIEW-007_review_546_changed_lines_of_seldon_code_merged_since_6b9cfda7/findings.yaml): the same claim on the same function, declined there with its reason. |
| F-12 | note | CONFIRMED | other | `README.md:1` | The README's Install ends at the test suite, with no first project of the reader's own. | duplicate: REVIEW-016 F-58 (docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml), and again in REVIEW-017, 018, 020 and 021. |
<!-- findings-table:end -->

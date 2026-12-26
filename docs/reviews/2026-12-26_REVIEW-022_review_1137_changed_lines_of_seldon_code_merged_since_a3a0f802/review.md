# REVIEW-022: 1137 changed lines of seldon's code merged since a3a0f802

**Task:** `cc_tasks/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802.md` (no addenda). **Date:** 2026-12-26.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`,
verbatim; the tests that show F-01 to F-04, `red_tests_queued.py`, and their red run, `red_queued.txt`; the Issues'
checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `a3a0f802` (exclusive) to `8f791504`, an ancestor of `main` (exit 0): the code of SEL-310, SEL-313 to
  SEL-319 and SEL-321, and REVIEW-021's own fix.
- **Counted files:** 14 files, 1,137 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_r7/change.diff`, read by one fresh general-purpose
  subagent. Its prompt was the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the
  diff path, then `review_prompt_generic.md`. It used 262,073 tokens and ran neither the suite nor subagents.
- The reviewer read this worktree at `f3d5f565`, whose `seldon/` is the range's end.

## How each finding was checked

The report's 13 findings became 11 rows (its summary says 14; it holds 13). L4-1 was merged into F-01 and L4-2 into F-02:
each asks for the test of the other's fault.

- **F-01 to F-04 (queued):** seven test cases in `red_tests_queued.py`, all red here, each for its own fault.
- **F-06** is PLAUSIBLE: read in the code, not reproduced.
- **The others** were read at their live lines.

**One severity was changed.** The reviewer called F-01 major. It is recorded as minor: no project here has a derived gate
command with `-m` or `-k`, and the whole suite would pass over an empty test file just the same. It is worked all the same,
because a failing test shows it.

## Class

All eleven are `other`. None loses data, spends without bound or takes the operator's authority, so nothing was fixed here.
F-08 comes nearest to data loss: the lines it can drop certify a tree that no longer exists, and git still holds them.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | minor | CONFIRMED | other | `seldon/core/gate_plan.py:1788` | Where a gate command carries -m or -k and its test command is derived from it, a gate whose chosen test file holds no test at all passes. SEL-318 reads pytest's exit 5 as every test deselected, and does not ask whether any was. Without -m the same file is red. The step's none_collected mark is read by nothing. No project on this machine has such a derived command today, and the whole suite would not notice the empty file either. | fixed; test `tests/test_sel326_the_newest_gate_is_the_merges_evidence.py::test_f01_a_chosen_file_that_holds_no_test_is_red_also_where_the_command_deselects` |
| F-02 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:2967` | A merge round keeps the evidence of its first attempt when a later attempt gates the rebased tip again. The merge record then names the gate of an older tree. Where main went red between the two, the old evidence is refused, and the tip that was just gated green is gated a second time. | fixed; test `tests/test_sel326_the_newest_gate_is_the_merges_evidence.py::test_f02_a_green_regate_is_the_rounds_evidence` |
| F-03 | minor | CONFIRMED | other | `seldon/core/controls.py:1392` | Three spellings of forms the signal guard reads go through it, and ADDENDUM 35 does not list them as gaps: bash -c -- 'pkill x', sudo -nu root pkill x, and a pkill behind the perl start line that the guard's own refusal tells a session to use. | fixed; test `tests/test_sel327_the_signal_guard_reads_its_own_start_line.py::test_f03_a_signal_written_out_on_the_line_is_read` |
| F-04 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:4358` | When a kept branch's parent is discarded and main holds the task file its session registered, the addenda that were not brought are named on an output line and in no record, though the function says its one record always says what was done. The line can also say main holds a file that git does not track. | fixed; test `tests/test_sel326_the_newest_gate_is_the_merges_evidence.py::test_f04_an_addendum_left_behind_with_a_discarded_parent_is_on_the_record` |
| F-05 | minor | CONFIRMED | other | `seldon/core/gate_plan.py:777` | A task blocked main_red_before_fast_forward is not gated again by code when main is green, while one whose gate failed on main's red is. | wont_fix: recorded below the work bar (DN-016): no ruling is broken, so no failing test was written. AD-034-R42 as amended by ADDENDUM 38 covers a regate_red block only, and SEL-315's RESULT says this block waits for a person or a redrive, as main_kept_moving does. It takes a new red in each of three attempts; SEL-315 found one merge in 2,094 that met even one. Extending R42 is a decision, not a fix. |
| F-06 | minor | PLAUSIBLE | other | `seldon/core/dispatch.py:2835` | A finish that has given the pass lease back checks that nobody holds it and then commits its removal records, so a pass that takes the lease in between can see main move under it. | wont_fix: recorded below the work bar (DN-016): read in the code, not reproduced, and no test was written. The check without the lock is the helper's stated design for every writer (deferred, never forced), older than this range. A merge round already bears it: it rebases over a store commit, or tries again after a refused fast-forward. It applies only where the store is in the tree. |
| F-07 | note | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:2684` | evidence_stands says a gate stands when it selected nothing; the code accepts only a plan whose every path was declared tests: none. | wont_fix: recorded below the work bar (DN-016): the wording of a docstring. What the code does is the stricter reading and is tested. |
| F-08 | note | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:2890` | The rebase that drops a branch's ledger lines ends before the event that keeps them is written, so a supervisor killed between the two leaves them in unreachable commits only. | wont_fix: recorded below the work bar (DN-016): no test was written: it takes a kill between two adjacent statements. The dropped lines certify a tree the rebase has replaced and are no evidence for any merge, and git keeps the old commits in the branch's reflog. |
| F-09 | note | CONFIRMED | other | `README.md:129` | The README's paragraph on parallel dispatch names neither dispatch.one_at_a_time nor the full tier a second lane needs. | wont_fix: recorded below the work bar (DN-016): documentation, which no test shows. seldon dispatch status prints the key and names the refusal, and seldon.yaml explains the key where it is set. |
| F-10 | note | CONFIRMED | other | `seldon/core/controls.py:1286` | The signal guard is a reader of shell text that gains a rule per spelling. The cause is that all sessions share one user. | duplicate: REVIEW-021 F-09 records the same claim about the same guard (docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml). |
| F-11 | note | CONFIRMED | other | `seldon/config.py:100` | The idle time after which a pooled Neo4j connection is tested is a constant in code (10 s), chosen from this machine's log, and no setting changes it. | wont_fix: recorded below the work bar (DN-016): no test shows a wrong result. The constant is named and its reason and source are written beside it; every consumer uses this one machine's Neo4j. |
<!-- findings-table:end -->

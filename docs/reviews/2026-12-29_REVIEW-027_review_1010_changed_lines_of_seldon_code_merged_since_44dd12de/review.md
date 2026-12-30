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
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:2462` | A cadence entry on main that does not load ends the merge round of a finished session in a CadenceConfigError, where AD-034-R79 says its gate runs under the session's settings. load_dispatch_config turns the other blocks' errors into DispatchConfigError and not cadence's; the sweep after the merge has the same gap. The test that says it covers every way main's file can fail has no such case. | fixed; test `tests/test_sel368_one_bad_item_stops_only_itself.py::test_f01_a_cadence_on_main_that_does_not_load_keeps_the_sessions_settings` |
| F-02 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:5309` | A changed path that is not UTF-8 in one kept tree ends the re-gate of every blocked task. The path is read as carried bytes since SEL-349 and written unchanged to the event store, which takes only UTF-8, outside the try that keeps one bad candidate to itself. The merge round records its changed paths the same way (line 2914). | fixed; test `tests/test_sel368_one_bad_item_stops_only_itself.py::test_f02_a_dirty_path_that_is_not_utf8_stops_only_its_own_candidate` |
| F-03 | minor | CONFIRMED | operator_authority | `seldon/core/redrive.py:340` | The step that lifts a declared block once its waits are met read the block's reason, then other projects' graphs, then lifted the block without asking for a hold. A hold a person set in that time was lifted. The guard of REVIEW-026 left this path out by name. | fixed; test `tests/test_a_declared_hold_is_not_lifted_by_its_waits.py::test_a_hold_set_while_the_waits_are_read_stands_and_the_next_task_is_still_lifted` |
| F-04 | minor | CONFIRMED | operator_authority | `seldon/commands/dispatch_worktree.py:4047` | The step that completes a merged task once its return is filed compared only the state at its write. A hold a person set while the consumer was read and the filing closed was cleared, and the task completed. | fixed; test `tests/test_a_merged_task_completes_when_its_return_is_filed.py::test_a_hold_set_while_the_filing_is_closed_is_not_completed_over` |
| F-05 | minor | CONFIRMED | other | `seldon/core/redrive.py:428` | When the automatic redrive is refused for one task, because a person has just held it, the tasks after it and the declared blocks wait for the next pass, and the message says no redrive was done. merge_redriven has the same unguarded call. | fixed; test `tests/test_sel368_one_bad_item_stops_only_itself.py::test_f05_one_task_held_during_its_probe_does_not_end_the_redrive_of_the_next` |
| F-06 | minor | CONFIRMED | other | `seldon/core/governed.py:881` | A governed document that comes back is restored, but its sections and rulings stay retired, so its rulings bind no task, and seldon verify does not say so. | duplicate: Issue 6b0b60c8 (open, low), filed by SEL-357, records the same claim at the same place and asks for the decision. The sync prints how many children stay retired, and a test of SEL-357 asserts it. That verify is silent is this review's addition. |
| F-07 | note | CONFIRMED | other | `seldon/mcp_server.py:558` | The MCP tool seldon_task_update prints a note of only spaces after a completion, though none is stored. | wont_fix: recorded below the work bar (DN-016): the line it prints is an empty note, and nothing given is lost; no test was written for it. |
| F-08 | note | CONFIRMED | other | `tests/test_a_session_is_given_its_default_shell_limit.py` | The test that every launcher lays the shell limit matches a line of source text, and does not show the value reaching a session. | wont_fix: recorded below the work bar (DN-016): the three launchers do make the call; a stronger test passes and shows no fault. |
| F-09 | note | CONFIRMED | other | `seldon/core/dispatch.py` | static_check_codes repeats by hand the 18 codes static_checks writes, and a test that reads the source keeps the two equal. | wont_fix: recorded below the work bar (DN-016): the two lists agree and a test holds them to it. |
| F-10 | note | CONFIRMED | other | `seldon.yaml:497` | coverage_map.max_age_s is validated and read by nothing since SEL-297. | duplicate: REVIEW-019 F-10 records the same claim at the same place (docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/findings.yaml). |
| F-11 | note | CONFIRMED | other | `seldon/core/redrive.py:264` | That a person's hold outranks the pass is asked by each caller that takes a task out of blocked, and not by the transition itself, so a new caller can leave it out. | wont_fix: recorded below the work bar (DN-016): with F-03 and F-04 fixed, all three writes by which a pass takes a task out of blocked pass the guard (_reopen, redrive, complete_returned), so no test shows a fault. |
<!-- findings-table:end -->

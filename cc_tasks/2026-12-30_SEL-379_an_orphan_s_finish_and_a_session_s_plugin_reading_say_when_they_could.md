# SEL-379: an orphan's finish and a session's plugin reading say when they could not be read

**Status:** proposed
**Author:** REVIEW-030 (a dispatched session that did not write the reviewed code), 2026-12-30, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3
**Found in:** seldon:docs/reviews/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3/review.md#F-03
**Failure class:** none (no class holds left_running_error or session_loads) | seen before: first | cause: a reading that failed or lacks its fields is returned as an empty one (record: docs/reviews/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3/findings.yaml F-03, F-04, F-05) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R81 (a look that failed says so; `docs/design/AD-034_ADDENDUM_68_a_sessions_end_names_the_runs_it_leaves_and_a_stop_reaches_them.md`) and AD-034-R82 (the finish records what loaded, or that it could not be read; `docs/design/AD-034_ADDENDUM_69_a_session_loads_the_plugins_its_project_declares.md`). No new decision.
**Prior art:** this repository's own form, a value of None with its reason beside it (`left_running_error`, SEL-364; `session_loads_error`, SEL-367). Followed; no departure.
**Spend:** est. 200k tokens. Basis: judgment: three small findings in three functions, with their red tests written.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/own_processes.py, seldon/core/session_loads.py, seldon/commands/dispatch_worktree.py, tests/test_a_reading_that_failed_is_not_an_empty_one.py, docs/reviews/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3/findings.yaml`, `red_tests_queued.py` beside it, and `reviewer.md`. Find each function by its name: line
numbers are those of 2026-12-30. Follow the fixing-a-fault skill.

## Part A: what could not be read is recorded as not read

Move the tests of `docs/reviews/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3/red_tests_queued.py` into `tests/test_a_reading_that_failed_is_not_an_empty_one.py`, run them red, then fix.

1. F-03 (`dispatch_worktree._terminate_orphaned_session`, `own_processes.Watch.stop`): when the process table is lost after the stop has sent
   its signals, the function returns False and the finish says no orphan was ended. What was signalled before the failure counts.
2. F-04 (`session_loads.compare`): a start record without `plugins` or `mcp_servers`, or a server row without `source`, reads as clean. Where
   the declaration needs a field and it is absent, raise, naming the field; `_loads_reading` already records that as `session_loads_error`.
   A field that is not needed for what was declared is not asked for. The records of CLI 2.1.358 carry all of them: check a real one in `logs/dispatch/`
   of the primary checkout, and give the test its shape without the operator's own names.
3. F-05 (`own_processes.Watch`, `_terminate_orphaned_session`): a list the supervisor could not write leaves the pass that ends the orphan
   with none, or an old one, taken as sound. The finish then carries `left_running_error`. A session that had an empty list because it started
   nothing is not such a case: keep the two apart, and add a test for it.
4. Run the tests the changes touch, with `tests/test_a_sessions_own_runs_are_named_and_stopped.py`,
   `tests/test_an_orphaned_session_is_ended_whatever_cannot_be_read.py` and `tests/test_a_session_loads_a_declared_list_of_plugins.py`. They start and
   stop real processes: stop only what they started.
5. Set the rows of F-03, F-04 and F-05 in `docs/reviews/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3/findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with
   `evidence:`), keep `task:`, remove `red_tests_queued.py`, and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_reading_that_failed_is_not_an_empty_one.py -q -p no:cacheprovider` passes.

**This task may not:** change a task's outcome because a reading failed, signal a process that is not shown to be the session's, or edit a file
in another repository.

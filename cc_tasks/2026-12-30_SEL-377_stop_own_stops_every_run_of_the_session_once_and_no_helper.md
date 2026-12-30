# SEL-377: stop-own stops every run of the session, once, and no helper

**Status:** proposed
**Author:** REVIEW-029 (a dispatched session that did not write the reviewed code), 2026-12-30, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4
**Found in:** seldon:docs/reviews/2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4/review.md#F-04
**Failure class:** none (no class holds seldon/core/own_processes.py) | seen before: first | cause: a helper is known by the mark its environment lacks, and a process is compared by its whole row, parent included (record: docs/reviews/2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4/findings.yaml F-04, F-05, F-06) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R81 (every process of a session is stopped when it asks; `docs/design/AD-034_ADDENDUM_68_a_sessions_end_names_the_runs_it_leaves_and_a_stop_reaches_them.md`, section 4 on the CLI's helpers). No new decision.
**Prior art:** a process is named by its pid with its start time (`Proc.key`, SEL-364, from Yeachan-Heo/oh-my-claudecode); ownership by descent in the process table (`list_descendants` of frankbria/ralph-claude-code, read by factory for filing 793d0976). No departure.
**Spend:** est. 200k tokens. Basis: judgment: three small findings in two functions, with their red tests written.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/own_processes.py, seldon/commands/dispatch.py, tests/test_stop_own_stops_every_run_once_and_no_helper.py, docs/reviews/2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4/findings.yaml`, `red_tests_queued.py` beside it, and `reviewer.md`. Find each function by its name: the
line numbers are those of 2026-12-30. Follow the fixing-a-fault skill.

## Part A: a run is told from a helper by where it came from, and a process is one process whoever its parent is

Move the tests of `docs/reviews/2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4/red_tests_queued.py` into `tests/test_stop_own_stops_every_run_once_and_no_helper.py`, run them red, then fix.

1. F-04 (`own_processes.Watch.runs`): a process whose environment is shown without `CLAUDE_PID` counts as a helper of the CLI, and its whole
   group is spared with it. So one child started with a cleaned environment hides the run it belongs to, and `stop-own` says "nothing was
   running" with exit 0. A process in the group of a marked one, or whose line of parents reaches a marked one before the CLI, is a run and
   not a helper. A run that went on after its parents ended must still be found (by its group, or by the saved list).
2. F-05 (`Watch.stop`, `dispatch.stop_own`): compare processes by `Proc.key`. A child whose parent has ended has another `ppid`, so it is
   signalled a second time in the middle of its cleanup and listed twice.
3. F-06 (`dispatch.stop_own`): a PID that is one of the CLI's helpers is refused by name, as the help says. The PID of a run in the caller's
   own shell call is not a helper: decide what it gets, and say it in the help.
4. When something of the session's was spared, say what, so that "nothing was running" is printed only when it is so.
5. Run the tests the changes touch, with `tests/test_a_sessions_own_runs_are_named_and_stopped.py` and
   `tests/test_an_orphaned_session_is_ended_whatever_cannot_be_read.py`. They start and stop real processes: stop only what they started.
6. Set the rows of F-04, F-05 and F-06 in `docs/reviews/2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4/findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix`
   with `evidence:`), keep `task:`, remove `red_tests_queued.py`, and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_stop_own_stops_every_run_once_and_no_helper.py -q -p no:cacheprovider` passes.

**This task may not:** signal a process of another session or an ancestor of the caller, record a command line or an environment, or edit a file
in another repository.

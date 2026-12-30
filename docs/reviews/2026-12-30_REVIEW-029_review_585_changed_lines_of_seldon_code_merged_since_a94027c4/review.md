# REVIEW-029: 585 changed lines of seldon's code merged since a94027c4

**Task:** `cc_tasks/2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4.md` (no addenda). **Date:** 2026-12-30.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work bar), F-010 (a
finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`, verbatim; the tests that show
F-04 to F-06, `red_tests_queued.py`; their red run, `red.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `a94027c4` (exclusive) to `b888c1d3`, an ancestor of `main` (exit 0): SEL-364 (a session's end names the runs it
  leaves, and a stop reaches them) and one refresh of the model lock.
- **Counted files:** 6 files, 585 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_r14/change.diff`, read by one fresh general-purpose subagent. Its prompt was the
  scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md`. It
  used 187,501 tokens and ran neither the suite nor subagents.
- **What it ran:** the five changed modules imported alone, one real child process through `_run`, and the other changed functions against a
  made-up process table, all through `review_run.py`.
- **What it could not run:** `ps` is refused in that sandbox, so the reviewer read no real process tree. The tests written here did.

## How each finding was checked

The report's 13 findings became 10 rows. L2-4 and L4-1 are in F-01, and L4-2 is in F-04. Line numbers are those of `b888c1d3`.

- **F-01 to F-03** were shown on real processes by `tests/test_an_orphaned_session_is_ended_whatever_cannot_be_read.py`: 12 cases red on the merged
  code, and 4 controls green.
- **F-04 to F-06** are shown by the three cases of `red_tests_queued.py`, also on real processes.
- **F-07 to F-10** were read at their lines.

**Severity changed:** F-02, major to minor. It was so before this span, it needs a dead supervisor and its number given again, and REVIEW-003
F-05, the same fault for the session's group, was minor.

**Part of a proposed fix not taken (F-01):** keeping the record of an in-place session until it is shown to be gone. Its task is blocked by then,
and a pass reads that record only for a task in progress.

## Class

- **F-01 and F-03, `unbounded_spend`:** a session with no supervisor has nothing that inspects it or bounds it, as in REVIEW-016 F-04.
- **F-02, `data_loss`:** the signal could end another session or the operator's own job, as in REVIEW-003 F-05.
- **The rest, `other`.** A run that `stop-own` misses is a local process of a session that is still inspected.

## What still holds after the fixes

- A group whose leader is gone is still signalled without a further check. While one member lives the kernel gives its number to nobody else, so
  only a restart followed by a stranger's group that lost its own leader could be mistaken for it.
- A lease written before this release names no start for its supervisor. If a process has that number, it is left alone.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | unbounded_spend | `seldon/commands/dispatch_worktree.py:1204` | A session whose supervisor died was left running and spending when one helper reading failed: the process table not read, or the saved list of its processes damaged, unreadable or not writable. Its task was ended all the same, so no later pass tried again. Before SEL-364 it was always signalled. A look whose list could not be saved also lost the names it had found, and no test covered the saved list. The session is now ended in each case, shown to be the session by its start time or by its environment, and the finish says when its runs were not all found. | fixed; test `tests/test_an_orphaned_session_is_ended_whatever_cannot_be_read.py::test_an_orphan_is_ended_with_its_children_when_its_saved_list_is_no_use` |
| F-02 | minor | CONFIRMED | data_loss | `seldon/commands/dispatch_worktree.py:1182` | A dead supervisor's process group was sent SIGTERM by its bare number. After a restart, or once the number was given again, that is another process group: a dispatched session, or the operator's shell job. It was so before this span, and AD-034-R81 now says it never happens. The lease records when the supervisor started, and a live leader that does not match is left alone. | fixed; test `tests/test_an_orphaned_session_is_ended_whatever_cannot_be_read.py::test_a_group_that_was_given_a_dead_supervisors_number_is_not_signalled` |
| F-03 | minor | CONFIRMED | unbounded_spend | `seldon/commands/dispatch.py:4444` | The whole process table was read between a session's start and the lease that names it, and the lease then waited for a second ps. A supervisor that died in that time left a session that the next pass names as a run left going and does not stop. The lease is now written first, with the pid alone. No case was seen. | fixed; test `tests/test_an_orphaned_session_is_ended_whatever_cannot_be_read.py::test_the_session_is_recorded_before_the_process_table_is_read` |
| F-04 | major | CONFIRMED | other | `seldon/core/own_processes.py:269` | stop-own takes any process whose environment is shown without CLAUDE_PID for a helper of the CLI and spares its whole group. One child started with a cleaned environment, as this repository's own tests start them, hides the run it belongs to: the command says nothing was running, exits 0, and the run goes on. | fixed; test `tests/test_stop_own_stops_every_run_once_and_no_helper.py::test_f04_a_run_with_a_child_of_cleaned_environment_is_stopped` |
| F-05 | minor | CONFIRMED | other | `seldon/core/own_processes.py:299` | A stop compares processes by their whole row, parent included. A child that outlives its parent gets parent 1, looks like a new process, is sent SIGTERM a second time in the middle of its cleanup and is listed twice. | fixed; test `tests/test_stop_own_stops_every_run_once_and_no_helper.py::test_f05_a_child_that_outlives_its_parent_is_signalled_once` |
| F-06 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:4517` | stop-own with the PID of one of the CLI's own helpers (an MCP server) stops it, and its help says it never does. | fixed; test `tests/test_stop_own_stops_every_run_once_and_no_helper.py::test_f06_stop_own_with_the_pid_of_a_helper_refuses` |
| F-07 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:871` | The pass ends an orphan while it holds the filing lock, and now waits for it: up to 30 s and then 5 s more for each dead holder, where before it sent one signal and went on. A filer waits at most 120 s for that lock. | wont_fix: recorded below the work bar (DN-016): a session that ends on SIGTERM costs a fraction of a second. A filer would have to meet four sessions that ignore SIGTERM in one pass, and its filing is then refused, not lost. No test was written. |
| F-08 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1196` | The finish of an orphan says whether a signal was delivered and not to which processes. AD-034-R81 is refuted by one signal to another session's process, and no record would show it. | wont_fix: recorded below the work bar (DN-016): the ruling asks for the runs left, not for those signalled, so no test can call it wrong. The names and pids are in Stopped.signalled for whoever adds them. |
| F-09 | minor | CONFIRMED | other | `seldon/core/own_processes.py:54` | A helper is told from a run by CLAUDE_PID, a variable the CLI does not document. If a later CLI drops it, stop-own would stop the helpers that have a group of their own. | wont_fix: recorded below the work bar (DN-016): known when it was built and written in SEL-364's RESULT under what it misses. It cannot be shown on the CLI in use. SEL-377 changes how helpers are told apart. |
| F-10 | note | CONFIRMED | other | `seldon/core/own_processes.py:38` | Six time limits of the process reader and of stop-own are constants in the source and not keys of the dispatch block. | wont_fix: recorded below the work bar (DN-016): each is a named constant with its reason beside it, and none has needed another value. A ps that passes its limit no longer leaves an orphan running (F-01). |
<!-- findings-table:end -->

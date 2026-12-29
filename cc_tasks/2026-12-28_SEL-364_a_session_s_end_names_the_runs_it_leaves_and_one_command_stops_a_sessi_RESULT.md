# RESULT: SEL-364, a session's end names the runs it leaves, and one stop reaches every one of them

**Date:** 2026-12-29. **Outcome:** done, Parts A and B. No addendum. Factory's FAC-644 had not reported.

1. **A session that ends by itself has its runs named, not stopped.** Its finish carries `left_running`, and the pass's log has one line.
   A session that resumes the task is told to read their output before it starts them again.
2. **A session the dispatcher stops leaves nothing.** In the tree test 0 of 4 children survive, where 2 did.
3. **`seldon dispatch stop-own [<pid>]`** stops a session's own runs, or one with all its children. The signal guard's refusal names it.
4. **No other process was ever signalled.** Processes of another session, and of none, were started beside it in the tests and lived on.

It acts in each repository once that repository's dispatcher runs a release that holds this.

Recall used: seldon:2026-12-25_SEL-302_a_dispatched_session_stops_only_what_it_started_so_one_pkill_no_longer_takes_down_the_machine_RESULT, seldon:LESSON-003

**Failure class:** run_outlives_session | seen before: 5 (squiddy:REVIEW-011, factory:OODA-381, squiddy:SQ-245, factory:OODA-568, factory:FAC-589) | cause: the dispatcher knew a session only by its process group, and every run a session starts has a group of its own | change: removes the cause

**Decision:** AD-034-R81, `docs/design/AD-034_ADDENDUM_68_a_sessions_end_names_the_runs_it_leaves_and_a_stop_reaches_them.md`.

## What the Claude CLI does on SIGTERM

The task asked for this first. I ran the real CLI (2.1.358) against a stand-in for the model on this machine, at no cost
(`docs/evidence/owned_stop/cli_sigterm.py`).

- It ends the whole tree of the Bash call it is running, `setsid` runs too.
- **A run started in an earlier call goes on.** That is how seldon tells sessions to start long runs, so the dispatcher has to find them.

## How a process is known to be the session's

- Its environment holds the session's id. The kernel gives the command line and the environment apart, so naming the id on a command
  line does not count.
- It is a child of such a process, or in its process group. This finds the hidden `/bin/sh` around a visible test run.
- It was seen as one before, with the same pid and start time. The dispatcher now looks every 10 seconds, because its own poll is every
  300, too slow to see a short shell. A look takes about 0.1 s.

## What it misses

- **A run made only of macOS's own programs** (`sh -c 'sleep 60'`), whose starting call ended between two looks. `stop-own` says so and
  gives the group stop that works.
- **`stop-own` with no pid leaves alone what the same shell call started,** or it would cut off its own `| tail`.
- It tells the CLI's own helpers from runs by `CLAUDE_PID`, a variable the CLI does not document. If a later CLI drops it, MCP servers
  are still spared by their group, and the CLI's git reader is not.

When FAC-644 reports on Archon's keeper, compare it with section 5 of the design note: a keeper would close the first gap.

## One fault fixed on the way

When a supervisor had died, the next pass signalled whatever process held the session's recorded pid. A stranger that had been given that
pid would have been stopped; the new test showed it on the old code. The lease now records the start time too.

## Evidence

| Check | Result |
|---|---|
| The new test file before the code (`docs/evidence/owned_stop/sel364_red.txt`) | 21 failed |
| The same file after, with two tests added | 23 passed |
| From inside this session, with one run started by the recommended line | the run was stopped; the CLI's helpers were not |
| The reader on this machine as it was (`live_sets.txt`): 699 processes, 5 sessions | no process given to two sessions, no service or supervisor given to any |
| Serial transcript, re-recorded | equal to the old one once `left_running` is removed (`transcript_check.py`) |
| 38 test files (the gate's own plan of 11, and the dispatcher, reap, finish, resume and signal guard files) | all pass; one test failed once, see below |

The whole suite was not run; the merge gate selects for this change. Two groups ended early, by `stop-own`, once their finished files had
passed; the rest of their files ran again in other groups.

**The one failure is the test's own.** `test_a_project_with_no_dispatch_block_is_left_alone` refuses the word "committed" in a command's output, and
seldon's version line says "uncommitted changes" while a file under `seldon/` is edited. It passed once my edit was committed. I left it.

**The number to watch:** finishes with a non-empty `left_running`, and of those, how many had their run read by the next session. About 1 in
430 finishes is expected. One signal to another session's process would refute the change.

**Files outside Touches:** `seldon/core/interruption.py` (the resumed session's text), `docs/conventions/dispatched_session_protocol.md`, the
design note with its record, and `tests/test_dispatch_serial_transcript.py` with its fixture.

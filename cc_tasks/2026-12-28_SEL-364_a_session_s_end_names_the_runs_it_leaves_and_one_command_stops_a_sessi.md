# SEL-364: a session's end names the runs it leaves, and one command stops a session's own runs with every child

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-28. **Authored by:** seldon SEL-362 Part C (a count, not a build), for factory's filing 793d0976.
**After:** 2026-12-28_SEL-362_filings_c04cc96e_e8cb6fd1_and_793d0976_are_answered_three_counts_from
**Governing:** AD-034 (what the dispatcher does with a session and its tree); SEL-302's rule: a session stops only what it started.
**Prior art:** read by factory 2026-12-25 (filing 793d0976). frankbria/ralph-claude-code `ralph_loop.sh`: `list_descendants` and `kill_tree` walk the process table, never signal an ancestor, stop the deepest first, list again, and report what outlived the last signal. coleam00/Archon `packages/paths/src/owned-tree.ts`: a small keeper stays in the group, so its id cannot be reused. Yeachan-Heo/oh-my-claudecode: records each process's start time and compares it before a signal. factory FAC-644 reads Archon's code in full; it had not reported on 2026-12-28. Read its RESULT first if it is there. Internal: SEL-302, SEL-317 (the signal guard), `docs/evidence/owned_stop/`.
**Failure class:** run_outlives_session | seen before: 5 (squiddy:REVIEW-011, factory:OODA-381, squiddy:SQ-245, factory:OODA-568, factory:FAC-589) | cause: the dispatcher knows a session only by its process group, and every run a session starts has a group of its own | change: removes the cause
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Spend:** est. 500k tokens. Basis: judgment: one reader of the process table, one command, three callers, and tests on real processes.
**Parts:** A 0.5, B 0.5
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/own_processes.py, seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py, seldon/core/controls.py, tests/test_a_sessions_own_runs_are_named_and_stopped.py, docs/evidence/owned_stop/

Glob and read every sibling ADDENDUM of this file first. Read `docs/evidence/owned_stop/README.md` whole. Follow the fixing-a-fault skill.

## What was observed

- 5 of 2,169 sessions since 2026-12-01 ended with a run of theirs still going, for 29 s to 40 min. It is a floor.
- All five runs did useful work. Two were whole-suite passes that nobody read, and the suite was run again (squiddy REVIEW-011, SQ-245R).
- Three of the five ended for a reason outside the session (usage limit twice, the disk stop once).
- `_reap_group` signals the session's group. A child in its own group, or started by the `setsid` start line that `controls.py` tells sessions to use, lives on. `docs/evidence/owned_stop/tree_test.py` shows it.

## Part A: the session's own processes, by name

1. **Red first.** The tree of `tree_test.py` as a test, and the five cases by their shape: a session that ends by itself, by a limit and by a stop, each with a run going in its own group.
2. One reader lists a session's processes. Two facts bound it, both tried on this Mac. The inherited `SELDON_SESSION_ID` finds the installed Python and not `/bin/sh`, `/bin/sleep` or `/usr/bin/perl`, whose environment macOS hides. And a child whose parent has ended has parent 1, so a walk down the table finds it only if it was seen while the parent lived. So the supervisor, which already polls, keeps the set it has seen (pid and start time), and the two are joined.
3. **A session that ends by itself: name, do not stop.** The finish records what still runs (`left_running`: pid, start time, command name only, never the full command line or the environment), and the pass's log has one line. Killing would have been wrong in all five cases. An empty list is written as empty; a look that failed says so.
4. A session that resumes the task is told the line, so that it reads the run's output before starting it again.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_sessions_own_runs_are_named_and_stopped.py -q -p no:cacheprovider -k named` passes.

## Part B: one stop that reaches every child

1. `seldon dispatch stop-own [<pid>]` stops the calling session's runs, or one of them with every child: deepest first, SIGTERM, a wait, SIGKILL, then it lists again and names what is left. It never signals an ancestor, itself, or a pid whose start time is not the one recorded. The signal guard's refusal (`controls.py`) names this command.
2. `_reap_group` and `_terminate_orphaned_session` use the same function, so that a session the dispatcher stops leaves nothing. Find out first what the Claude CLI does to its own Bash calls on SIGTERM: SEL-362 did not try it.
3. Tests start real processes of their own, stop them by recorded pid, and leave none.

**Expected, and what refutes it.** In the tree test, 0 of 4 children survive a stop, where 2 do today; a process of another session started beside it is untouched every time. If one other process is ever signalled, stop and report.

**The number to watch:** finishes with a non-empty `left_running`, and of those, how many had their run read by the next session.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_sessions_own_runs_are_named_and_stopped.py -q -p no:cacheprovider` passes.

## What not to do

- Do not stop a run because its session ended by itself.
- Do not signal by name or by a match on a command line.
- Do not record environments or full command lines: they hold secrets.

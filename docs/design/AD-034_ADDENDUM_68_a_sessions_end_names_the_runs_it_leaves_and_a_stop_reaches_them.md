# AD-034 ADDENDUM 68: a session's end names the runs it leaves, and a stop reaches them

**Date:** 2026-12-29. **Status:** Accepted. Decided in the task that builds it, SEL-364
(`cc_tasks/2026-12-28_SEL-364_a_session_s_end_names_the_runs_it_leaves_and_one_command_stops_a_sessi.md`), from factory's filing
`793d0976`. The operator may override it afterwards.
**Adds:** AD-034-R81.
**Reads, does not amend:** AD-038-R44 (a session stops only what it started); AD-037-R9 (the holder inspects and reaps); AD-034-R21 (a
resumed session is told what cut the last one off); AD-034-R68 (a launch's scratch folder).
**Code:** `seldon/core/own_processes.py`; `seldon/commands/dispatch.py` (`_run`, `_reap_group`, `stop-own`);
`seldon/commands/dispatch_worktree.py` (`_terminate_orphaned_session`); `seldon/core/interruption.py` (`resume_clause`).
**Tests:** `tests/test_a_sessions_own_runs_are_named_and_stopped.py`.
**Evidence:** `docs/evidence/owned_stop/README.md`.

## 1. What was wrong

The dispatcher knew a session by its process group. Every run a session starts has a group of its own, so a stop missed it, and a run that
outlived its session was named to nobody. 5 of 2,169 sessions since 2026-12-01 left one going. All five runs did useful work, and two
were whole-suite passes that nobody read and that were run again.

The Claude CLI covers part of this. On SIGTERM it ends the tree of the Bash call it is running, `setsid` runs included. A run started in an
earlier call goes on, and that is how seldon tells sessions to start one (`docs/evidence/owned_stop/cli_sigterm.txt`, CLI 2.1.358).

## 2. Prior art

### Internal

- SEL-302's rule, that a session stops only what it started (AD-038 ADDENDUM 33). *Followed*, and given a command that finds what it started.
- An in-place holder's session is known by its pid and its start time (REVIEW-016 F-04). *Followed*, for every process.
- saved receipt: fc35ac2e8dc0a488

### External

Read by factory for the filing, on 2026-12-25, and not read again here (`Network: none`): requires verification.

- frankbria/ralph-claude-code, `list_descendants` and `kill_tree`: walk the process table, never signal an ancestor, stop the deepest
  first, list again, say what outlived the last signal. *Followed.*
- Yeachan-Heo/oh-my-claudecode: a start time beside each pid, compared before a signal. *Followed.*
- coleam00/Archon, `owned-tree.ts`: a small keeper stays in the group so that its id cannot be given again. *Not followed*: it holds one
  command's group, and a session has many. Factory's FAC-644 reads it in full and had not reported on 2026-12-29.
- The graph search found nothing on stopping a process tree.
- saved receipt: 6afc54e7e537a6b3

## 3. The ruling

**AD-034-R81.** A dispatched session's processes are those whose environment holds its session id, their children and the members of their process groups, and those seen as such before under the same pid and start time; a process whose environment names another session is never one of them. When a session ends by itself, its finish names what still runs (`left_running`: pid, start time and program name, never a command line or an environment) and nothing is stopped; an empty list is written as empty and a look that failed says so; a session that resumes the task is told. When the dispatcher stops a session, or the session asks with `seldon dispatch stop-own`, every one of its processes is stopped, deepest first, SIGTERM then SIGKILL, and what is left is named. The caller, its ancestors, and a pid whose start time is not the one recorded are never signalled.

## 4. What follows from it

- **The process that waits on a session looks every 10 seconds** and keeps what it saw in `<log_dir>/own/<child session id>.json`, until the
  session ends. A pass that finds that process dead reads the file. One look takes about 0.08 s.
- **A lease records the session's start time beside its pid.** One written before this release is judged by the session id in the
  process's environment, and a process that shows neither is left alone. Before, whatever held the pid was signalled.
- **The CLI's own helpers** (MCP servers, its git reader) are the session's when the dispatcher stops it, and are left alone by `stop-own`.

## 5. What it misses

- macOS hides the environment of its own programs. A run made only of those (`sh -c 'sleep 60'`), whose starting call ended between two
  looks, is neither named nor stopped. One program that is not Apple's in the same group is enough to find it all.
- A process that a session starts under another session's id is not stopped with it, and is not named.
- `ps` gives start times to the second. A pid given again within that second would pass for the old one.

## 6. What to watch

Finishes with a non-empty `left_running`, and of those, how many had their run read by the next session (its RESULT says so, because the
resume text asks it to). Expected: about 1 in 430 finishes. **Refuted** by one signal to a process of another session.

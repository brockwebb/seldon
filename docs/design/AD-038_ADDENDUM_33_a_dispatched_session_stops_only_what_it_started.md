# AD-038 ADDENDUM 33: a dispatched session stops only what it started

**Date:** 2026-12-25. **Status:** Accepted. Decided in the task that builds it, SEL-302
(`cc_tasks/2026-12-25_SEL-302_a_dispatched_session_stops_only_what_it_started_so_one_pkill_no_longer_takes_down_the_machine.md`),
from factory's filing `ec971277`. The operator may override it afterwards.
**Amends:** AD-038-R44 (Amendment 33.1) and AD-038-R45 (Amendment 33.2). No new ruling.
**Code:** `seldon/core/controls.py` (`signal_refusal`, `_signal_reach`, `signal_controls`), `seldon/commands/dispatch_stations.py`.
**Tests:** `tests/test_a_session_stops_only_what_it_started.py`. **Evidence:** `docs/evidence/guard_signals/`.

## 1. Why

- On 2026-12-04 a session's `pkill -f "pytest -q -p no:cacheprovider"` ended a test inside another task's merge gate.
- On 2026-12-25 a session's `pkill -f "p no:cacheprovider.*" -u "$USER" -n` ended Neo4j, another session and two scheduled jobs. It was meant to
  be narrow. On macOS what follows the pattern is a pattern too, so it matched every command line that held `brock`.

Every session, gate and service on this machine runs as one user, so the system refuses none of this. In the logs 185 of 193 such calls were
not held to the session's own processes (`replay.md`).

## 2. Prior art

### External

- **pkill(1), read on this machine** (`man pkill`): the form is `[options] pattern ...`, any pattern may match, and only the caller and its ancestors
  are left out. `-P`, `-g` and `-F` restrict the match to a parent, a group or a pid file. *Followed:* those three are what the guard accepts.
- **Process groups** (setsid(2), kill(2)): a signal to a negative pid goes to that group. *Followed* as the way that works.
- **Fail-safe defaults and least privilege** (Saltzer and Schroeder 1975, already the ground of ADDENDA 24 and 31). *Followed:* a match not shown to
  be the session's own is refused.
- saved receipt: 1d54d7f2953ace5d

  The rows I read of that search are about access control in general. None is about signals.

### Internal

- Factory FAC-249 and its anti-pattern AP-25 found the mechanism on 2026-12-04. *Followed.*
- PL-018: the guard reads text, so what a script or an interpreter does is not seen. *Followed* as a stated limit.
- saved receipt: e677cdad476791da
- saved receipt: 3a78268bded7b275

## 3. The rulings, as amended

<a id="AD-038-R44-SEL-302"></a>Amendment 33.1, of AD-038-R44: The session guard also refuses a Bash or Monitor command that signals processes by name, pattern or search unless the command itself is held to the session's own processes. It does so with no `deny_paths` configured. Refused: `killall`; `kill` of -1; a `pkill`, or a `kill` fed by `pgrep` or `ps`, that is not so held. Held means `-P`, `-g` or `-F` before any pattern, or `-f` with exactly one pattern that holds the session's own `TMPDIR` or worktree path. A `kill` of a pid or a group goes through. The refusal prints a line that starts a run in its own group with its pid kept, and the line that stops it.

<a id="AD-038-R45-SEL-302"></a>Amendment 33.2, of AD-038-R45: The `signals` control tries that limit with the others before a launch. It plants the two calls on record, one nested in a shell, a `killall` and a searched `kill`, which must be refused, and a `kill` of a pid, a `kill` of a group, a `pkill -P` and a `pkill -f` on the session's own `TMPDIR`, which must go through.

## 4. What was decided, and why

- **The refusal carries the way that works.** Sessions stop their own runs this way as a habit, so a bare refusal would send them round the guard.
- **`set -m` is not the printed line.** It is the usual way to give a background job its own group, and this machine's zsh refuses it with no
  terminal. The printed line uses `perl`'s `setsid`, and was tried here on a `sleep` with a child.
- **A pattern that only looks specific is refused.** A relative path is the same in every worktree of its repository.
- **A `TMPDIR` that is not the launch's own folder counts for nothing.** Other sessions share it.
- **Rejected: a deny list in `dispatch.guard`.** The rule is the same in every repository, and one that forgot the key would have no guard.
- **Rejected: refusing `kill` of a pid the session did not start.** The gate cannot tell whose a pid is without asking the process table on every
  call, and a wrong pid ends one process, not all of them.

## 5. What this does not cover

- **A script file that holds a `pkill`**, or an interpreter's string that calls one. The gate reads the command line, not what it runs.
- **Pids taken from a file or an earlier call** that a search wrote. Also `lsof -t` on a port, `launchctl kill` and `docker kill`.
- **A session launched by hand**, which has no tool gate.
- **False refusals.** A call that checks each pid's folder with `lsof` before killing it is refused. The replay has three.

## 6. What it should do, and what would refute it

`docs/evidence/guard_signals/prediction.md`. The number to watch is processes ended by a session that did not start them: 0.

## 7. How it is undone

Revert the SEL-302 commits. No stored record needs changing.

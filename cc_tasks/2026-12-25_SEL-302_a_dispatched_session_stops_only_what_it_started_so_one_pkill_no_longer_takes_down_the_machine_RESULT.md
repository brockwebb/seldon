# RESULT: SEL-302, a dispatched session stops only what it started

**Done: Parts A and B.** A dispatched session's `pkill`, `killall`, or `kill` fed by a process search is now refused unless the command is
held to that session's own processes. The refusal prints a start line and a stop line that work. Both commands on record are refused.

**It protects nothing yet.** It starts in each repository when that repository's dispatcher runs a seldon release that holds commit `a3eb53c9`.

**Date:** 2026-12-25. **Task:** `cc_tasks/2026-12-25_SEL-302_a_dispatched_session_stops_only_what_it_started_so_one_pkill_no_longer_takes_down_the_machine.md`. No addendum.
**Failure class:** kind:refused:database_unavailable | seen before: 6 (aacps-ai-policy:, critical-thinking-ai:, icsp_notebook:, factory:, arnold:, squiddy:) | cause: a dispatched session's `pkill -f` with its options after the pattern sent SIGTERM to every process of the user whose command line held `brock`, Neo4j and Postgres among them (record: seldon:cc_tasks/2026-12-25_SEL-298_filing_ad943b1d_is_answered_a_session_that_ends_with_a_result_and_an_u_RESULT.md:55) | change: removes the cause | sfv: unclassed
**Recall used:** seldon:AD-038-R44, seldon:AD-034-R68, seldon:2026-12-25_SEL-298_filing_ad943b1d_is_answered_a_session_that_ends_with_a_result_and_an_u, seldon:2026-12-23_SEL-283_filings_22a2f64a_and_36081464_are_answered_a_tasks_scratch_has_an_owner_RESULT
**Decision:** AD-038-R44 and R45 as amended by `docs/design/AD-038_ADDENDUM_33_a_dispatched_session_stops_only_what_it_started.md`, register records pending.

## Part A: the calls already made

From 4,867 session logs, 2026-10-10 to 2026-12-25 (`docs/evidence/guard_signals/replay.md`):

| What the call reaches | Calls | Guard |
|---|---|---|
| Only what the session started | 8 | goes through |
| May reach others | 59 | refused |
| Cannot tell from the text | 126 | refused |

- **The proposed form stands**, with one addition: `kill -0` goes through, because it sends nothing.
- **"Cannot tell" is refused** because a script's relative path is the same in every worktree of its repository.
- Another 393 calls hold one of the words and send no such signal. All go through.
- Three of the refused calls were careful: they checked each process's folder first. They would have to `kill` the pid instead.

## Part B: the refusal and the way that works

- **Goes through:** `kill` of a pid or group; `pkill` with `-P`, `-g` or `-F` first; `pkill -f` with one pattern that holds the session's own `TMPDIR` or worktree path.
- **Refused:** `killall`, any other `pkill`, a `kill` fed by a `pgrep` or `ps` not held the same way, and `kill` of -1 (every process he has).
- **It reads** through `sh -c`, `nohup`, `env`, `timeout`, loops, pipes, substitutions and variables, with no `deny_paths` configured.
- **The printed line was tried**, on a `sleep` this task started that had a child `sleep`. Stopping the group ended the child too. The usual `set -m` does not
  work in this machine's zsh without a terminal, so the line uses `perl`'s `setsid`.
- **The launch line had room**, so it carries the rule in one sentence, and the protocol document says it at length.
- **The planted control** (`signals`, nine calls) held when tried through the real hook command.

`man pkill` on this machine confirms the form: options, then `pattern ...`.

## Tests

- The new file: 55 failures before the change (`red.txt`), 85 pass now.
- The 37 other test files that name the gate, the controls or the launch line all pass. One needed a change: a SEL-115 test's stand-in gate admits every Bash call,
  so it now fails the new control as well, and the test reads only its own rows.
- The serial transcript was re-recorded. It equals the one before it once this task's additions are removed (`transcript_check.py`).

**Files outside Touches:** `tests/test_sel115_network_gate.py`, `tests/test_dispatch_serial_transcript.py` and its fixture, and ADDENDUM 33 with its two records.

## Still open

- **A script file that holds a `pkill` is not read**, nor is a program that calls one itself. Nothing was built for it, as the task says.
- Pids a search wrote to a file, `lsof -t` on a port, `launchctl kill` and `docker kill` go through.
- A session launched by hand has no gate.

`docs/evidence/guard_signals/prediction.md` says what would refute the change. The number to watch is processes ended by a session that did not start them: 0.

## For factory

**Title:** AP-25 takes its second instance and its new state
**Edit needed:** the AP-25 entry in `scripts/anti_patterns.yaml`
**Touches:** scripts/anti_patterns.yaml

Your filing `ec971277` is answered by seldon commit `a3eb53c9` (AD-038 ADDENDUM 33). The session guard refuses `killall`, a `pkill`, and a `kill` fed by `pgrep` or
`ps`, unless the command is held to the session's own processes. A `kill` of a pid goes through whoever started it: the gate cannot tell from the text.

1. Add the second instance to AP-25, dated 2026-12-25: seldon SEL-298's `pkill -f "p no:cacheprovider.*" -u "$USER" -n`, which ended Neo4j, squiddy's SQ-265 session and two
   scheduled jobs. Source: the "Incident" section of `seldon:cc_tasks/2026-12-25_SEL-298_filing_ad943b1d_is_answered_a_session_that_ends_with_a_result_and_an_u_RESULT.md`.
2. Correct its `cause`, which says the guard refuses no such signal, and add that on macOS an option after the pattern is one more pattern.
3. Rewrite its `fix` to name SEL-302, and what it does not read: a script file that holds a `pkill`.
4. Set its `state`. The guard acts once the seldon release factory runs on holds `a3eb53c9`. Before that, `fix_in_progress` is still true. To see which it is, look for
   the `signals` rows in factory's newest `limits_tried` record.

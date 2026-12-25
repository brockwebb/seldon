# SEL-302: a dispatched session stops only what it started, so one pkill no longer takes down the machine

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-25. **Authored by:** Desktop thread FCT-40, from the event stores, the session logs and SEL-298's own RESULT.
**Answers:** seldon:ec971277
**Filing answered:** `ec971277`, `cc_tasks/2026-12-04_filing_from_factory_a_dispatched_session_can_signal_processes_it_did_not_start.md`, open since 2026-12-04.
**Governing:** AD-038-R44 (the session guard, on the PreToolUse gate) and its amendments; AD-034-R68 (each launch has its own `TMPDIR`).
**Prior art:** internal: receipts `e677cdad476791da` and `3a78268bded7b275`; factory FAC-249 (`docs/evidence/fac249/reproduce.md`) and AP-25 (`scripts/anti_patterns.yaml`) found the same mechanism on 2026-12-04. External: the pkill(1) manual gives the form as options first, then one or more patterns, and leaves out only the caller and its ancestors. Read as web copies of the FreeBSD and macOS pages, not on this machine: confirm with `man pkill` here.
**Failure class:** kind:refused:database_unavailable | seen before: 6 (aacps-ai-policy:, critical-thinking-ai:, icsp_notebook:, factory:, arnold:, squiddy:) | cause: a dispatched session's `pkill -f` with its options after the pattern sent SIGTERM to every process of the user whose command line held `brock`, Neo4j and Postgres among them (record: seldon:cc_tasks/2026-12-25_SEL-298_filing_ad943b1d_is_answered_a_session_that_ends_with_a_result_and_an_u_RESULT.md:55) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the session guard).
**Model:** primary
**Spend:** est. 0.4M tokens. A reading, not a stop. Basis: an assumption, about twice the build class's median actual of 178k that SEL-299 states, for the replay in Part A.
**Parts:** A 0.35, B 0.65.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/controls.py, seldon/commands/dispatch_stations.py, seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py, docs/conventions/dispatched_session_protocol.md, tests/test_a_session_stops_only_what_it_started.py, docs/evidence/guard_signals/
**Premises:**
- premise: the session guard does not read pkill yet | check: sh -c "! grep -q pkill seldon/core/controls.py"

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill. A file outside Touches that the work needs is named in the RESULT.

**Run no `pkill`, `killall` or `kill` against anything real in this task.** Every test feeds the guard a command as text. To see what a pattern would match, use `pgrep`, with its options before the pattern.

## Why, in plain words

At 05:12:39 EST on 2026-12-25 the SEL-298 session wanted to stop its own test run and ran `pkill -f "p no:cacheprovider.*" -u "$USER" -n`. On macOS, what follows the
pattern is read as more patterns. `brock` became one, and every path under his home holds it. The signal ended Neo4j, a squiddy session 64 minutes in, the book's extraction,
two scheduled jobs and his own apps, and it left Postgres half shut down for hours. The handoff of that morning called it a memory failure. It was not.

It is the second time on record. On 2026-12-04 a `pkill -f` in one session ended a test inside another task's merge gate, and the filing above asked for this change.

Sessions stop their own runs this way as a habit: 283 `pkill` or `killall` calls in 116 sessions since 2026-10-10, counted from the session logs on 2026-12-25 by a text match. So a refusal alone would
send them looking for another way round. The way that works has to be the easy one, and the refusal has to print it.

## Part A: what the refusal would have done to the calls already made

1. Take the `pkill` and `killall` calls, and the `kill` calls fed by `pgrep` or `ps`, from the session logs (`logs/dispatch/*.log` of every registered repository; read only).
2. Sort each into: reaches only what the session started; may reach others; cannot tell. Write the counts and the rule for each to `docs/evidence/guard_signals/replay.md`.
3. From that, settle the form in Part B. The starting proposal, to change if the replay says so:
   - **Goes through:** `kill` of a pid or group; `pkill` with `-P`, `-g` or `-F` before any pattern; `pkill -f` with exactly one pattern that holds this session's own `TMPDIR` or worktree path.
   - **Refused:** `killall`; any other `pkill`; `kill` fed by a `pgrep` or `ps` that is not held to the same limits.

Acceptance:
- `check: test -s docs/evidence/guard_signals/replay.md` passes.

## Part B: the easy way, and the refusal that names it

1. Tests first, with the red run kept in `docs/evidence/guard_signals/red.txt`. Include the two commands on record (2026-12-04 and 2026-12-25), the same command behind `sh -c`, `nohup` and `env`,
   and one of each kind that goes through.
2. Put it in the session guard (`seldon/core/controls.py`, beside `refusal`), on the parser it already has (`simple_commands`, `_program`). It holds with no `deny_paths` configured.
3. The refusal prints a line that works, with this session's own paths filled in: start the run with its pid kept in `$TMPDIR`, and stop that pid's group.
   Try that line once on a `sleep` this task starts itself, and say in the RESULT that it ended the child too.
4. The launch line, or the protocol document if the launch line has no room, says the same thing in one sentence.
5. Add the planted control the other guard rows have, so a pass proves the refusal before it launches.
6. Record what is still open: a script file that holds a `pkill` is not read by this guard. Say it in the RESULT; build nothing for it.
7. The RESULT carries a `## For factory` section: the commit, and that AP-25 in `scripts/anti_patterns.yaml` can take its second instance and its new state. The return is filed with `seldon cc return`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_session_stops_only_what_it_started.py -q -p no:cacheprovider` passes.
- `check: test -s docs/evidence/guard_signals/red.txt` passes.

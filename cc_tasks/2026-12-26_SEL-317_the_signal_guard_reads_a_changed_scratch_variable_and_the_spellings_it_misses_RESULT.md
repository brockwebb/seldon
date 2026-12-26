# RESULT: SEL-317, the signal guard reads a changed scratch variable and the spellings it missed

`unset TMPDIR; pkill -f "$TMPDIR/"` is refused now, and so are all ten spellings of F-05. Of 732 recorded calls one more is refused,
and that one could have reached another session's process.

**Task:** `cc_tasks/2026-12-26_SEL-317_the_signal_guard_reads_a_changed_scratch_variable_and_the_spellings_it_misses.md` (no addenda). **Date:** 2026-12-26.

Recall used: seldon:AD-038-R44, seldon:AD-038-R45, seldon:2026-12-03_SEL-120_the_session_guard_reads_home_appends_printf_v_and_read_as_moving_the_lines_home_RESULT

## What changed (`seldon/core/controls.py`)

- **F-04:** a `TMPDIR` or `HOME` changed by `unset`, `read`, `printf -v`, `mapfile`, `getopts`, `local` or `for` is no longer taken for the
  session's own. I found the same hole one step further: the change was forgotten inside `sh -c`, `eval` and `$(...)`, and `env -u TMPDIR sh -c` was
  not seen. Both are closed.
- **F-05:** all ten are read, `echo ... | bash` among them. None needed a second parser.
- **The control** plants the `unset` case before a launch. The serial transcript was re-recorded for that one row, and is otherwise equal.
- **The path guard** shares the list of wrappers, so it now also sees through `noglob` and the long options.

## The replay

| 732 recorded calls | Before | Now |
|---|---:|---:|
| Through | 534 | 533 |
| Refused | 198 | 199 |
| Held to the session's own processes, and refused | 0 | 0 |

The one that changed is squiddy's, of today: a `pgrep -f "pytest tests/..."` whose pids reach `kill` through `${(f)P}`. It checked each pid's command
line first, which the guard does not read. ADDENDUM 33 already states that kind of false refusal.

I also compared old and new on random lines (`docs/evidence/guard_signals/sel317.md`). About one in ten thousand was refused before and goes through now. In
those I read, the word `pkill` is an option's value or a file's name, as in `sudo --user killall root ...`, and no signal is sent. The task says to admit no
call refused now; no recorded call is.

## What it still misses

AD-038 ADDENDUM 35 section 4 lists it, each line tried. The main ones: text that reaches a shell through another program or a variable, a
program's name in a variable, wrappers not listed (`setsid`, `watch`), and a `TMPDIR` changed by a sourced file. It adds to ADDENDUM 33 section 5; no
ruling changed, so nothing was registered.

## Tests

- **Red first:** 54 of the first 74 cases failed on the old code (`docs/evidence/guard_signals/sel317_red.txt`).
- **The acceptance check's file:** 78 passed.
- **All 21 test files run** (the guard and its controls, the network gate, the transcript, and the files the gate plan names): 696 passed. The
  whole suite was not run here; that is the merge gate's.
- No test starts a `pkill`, `killall` or `kill`.

## Review record

F-04 and F-05 are `fixed` with their new tests, and their Issues are updated. `red_tests_queued.py` keeps F-06 to F-08 for SEL-318.

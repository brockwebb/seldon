# AD-038 ADDENDUM 35: the signal guard knows a changed scratch variable, and states what it still misses

**Date:** 2026-12-26. **Status:** Accepted. Decided in the task that builds it, SEL-317
(`cc_tasks/2026-12-26_SEL-317_the_signal_guard_reads_a_changed_scratch_variable_and_the_spellings_it_misses.md`), from REVIEW-021 F-04 and F-05.
The operator may override it afterwards.
**Adds to:** ADDENDUM 33 section 5. The rulings of ADDENDUM 33 stand as written; none is amended and none is new.
**Code:** `seldon/core/controls.py` (`_signal_reach`, `_changed_names`, `_env_split`, `_option_commands`, `_reads_its_script`).
**Tests:** `tests/test_sel317_the_signal_guard_reads_a_changed_scratch_variable.py`. **Evidence:** `docs/evidence/guard_signals/sel317.md`.

## 1. Why

- `unset TMPDIR; pkill -f "$TMPDIR/"` went through. The guard still put the launch's folder in place of `$TMPDIR`, while the shell would have
  searched for `/`, which is in almost every command line on the machine.
- Ten spellings with the signal written out on the line went through, and ADDENDUM 33 stated no such limit.

## 2. Prior art

- **Fail-safe defaults** (Saltzer and Schroeder 1975), as ADDENDUM 33 cites it. *Followed:* a variable the line has touched is not the session's.
- **The bash manual's builtins that set a variable**, as `_ASSIGNING_BUILTINS` already lists them (SEL-120). *Followed.*
- **env(1), sudo(8), xargs(1), time(1), nice(1)**, their synopses read on this machine, for which options take a value. GNU's long forms are from
  memory; requires verification.

## 3. What is read now

- **A changed `TMPDIR` or `HOME`:** by `unset`, `read`, `printf -v`, `mapfile`, `readarray`, `getopts`, `local` and `for`. The change is carried into
  a string the line then runs (`sh -c`, `eval`, a substitution), and so is one made for that string alone (`env -u TMPDIR sh -c`).
- **The ten spellings,** each where the reader already had a place for it: zsh's `${(f)...}`, `noglob`, `repeat N`, `function NAME`, a shell's
  here-string, `env -S`, `find -exec` and its like, long options that take a value, and `echo`, `printf` or a here-document piped into a shell.
- **The control** plants the `unset` case with the others before a launch.

## 4. What this still does not cover

ADDENDUM 33 section 5 stands. Each line here was tried and goes through:

- **Text that reaches a shell another way:** through a further program (`echo ... | sed ... | bash`), out of a block (`{ echo ...; } | bash`), from a
  variable, through `xargs sh -c {}`, or as `bash <(echo ...)`. Reading these means running the line.
- **A program whose name is in a variable** (`C=pkill; $C x`).
- **Wrappers that are not listed** (`setsid`, `watch`, `su -c`) and a long option written short (`timeout --sig`).
- **A search kept by `mapfile` or `printf -v`** and then given to `kill`. Through `read`, `for` and an assignment it is followed.
- **A `TMPDIR` changed out of sight or out of order:** by a sourced file, by zsh's `${TMPDIR::=/}`, or later on the line than a function or loop
  body that runs again after it.

The other way round, a change inside a subshell counts for the rest of the line, so `(unset TMPDIR); pkill -f "$TMPDIR/x"` is refused though it is safe.

A list of spellings is never complete. What would end it is running sessions as a separate user, which REVIEW-021 F-09 keeps as an open question.

## 5. How it is undone

Revert the SEL-317 commits. No stored record needs changing.

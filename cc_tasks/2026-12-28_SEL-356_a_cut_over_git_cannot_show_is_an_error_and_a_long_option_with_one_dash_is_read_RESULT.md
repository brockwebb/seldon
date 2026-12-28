# RESULT: SEL-356, a cut-over commit git cannot show is an error, and a shell's long option with one dash is read

**Both findings are fixed. No recorded call changes verdict in the signal guard (0 of 905).**

It holds from the first seldon release built from a commit that contains this merge.

**Date:** 2026-12-28. **Outcome:** done, Part A. The task has no addendum.

Recall used: seldon:2026-12-27_SEL-341_a_return_is_never_a_filing_back_finds_the_cut_overs_own_commit_and_a_long_options_value_is_skipped_RESULT, seldon:LESSON-003

## What changed

**F-04, `events.cut_over_commit`.** When git cannot read a commit that carries the cut-over's subject, or its parent, it now raises `EventStoreConfigError`. A commit
that is readable and holds no `seldon.yaml` still counts as one that did not cut over. An absent parent has two answers:

| The parent | Answer |
|---|---|
| There is none (a root commit) | The commit set the placement itself, so it is the cut-over |
| The commit names one that a shallow clone lacks | Unknown, so it raises and names `git fetch --unshallow` |

**F-06, `controls._past_long_names`.** The guard reads the 17 long names that `bash --help` lists, with one dash or two, before it reads any word as letters. This applies
to bash and `sh` only. After a short option bash itself reads such a word as letters, and so does the guard.

## Which verdicts changed

- **Recorded calls:** none of 905.
- **Newly refused:** a signal behind `-rcfile FILE` or `-init-file FILE`, after `-c` or on stdin.
- **Newly through:**
  - `bash -norc run.sh <<< '...'` and the same with `-posix`. The old guard read the `o` and `s` in those names as options. bash runs `run.sh`, and
    the text is only its input.
  - `bash --rcfile -c '...'`. bash takes `-c` as the file's name and looks for a script file, so the text never runs as a command.
- **Random lines:** in the run without the two `run.sh` lines, 108 of 457,887 that were refused go through. I read all 108, and bash runs the signal in none of them.

Evidence, with what each shell does: `docs/evidence/guard_signals/sel356.md`.

**A limit that remains:** `bash <<< '...' $x` with an empty `$x` goes through, because the guard counts `$x` as a script file. That is not new. `bash -norc <<< '...' $x` was refused by the
old misreading and now goes through too.

## Tests

- **Red first:** 16 of 34 failed on the old code (`docs/evidence/guard_signals/sel356_red.txt`). The other 18 hold what must not change.
- **The acceptance check's file:** 34 passed.
- **All 36 test files run:** 691 passed, none failed. They cover the guards, the event store, the cut-over and the files the gate plan names. The whole suite was not
  run; that is the merge gate's.
- No test runs a shell command that holds a signal.

## Found beside it, not fixed

A clone made with `--depth 1` after the cut-over shows neither the store's file nor the cut-over's commit. `_history_elsewhere` then answers no, and the first append makes a new, empty
store. I reproduced it with a small repository. It is an Issue in seldon's graph: "a shallow clone cut below the cut-over gets a new empty store". The same Issue names a smaller
case in `event_ref._back_ignored`.

## Review record

F-04 and F-06 are `fixed` with their new tests, and their Issues are updated. `red_tests_queued.py` was empty after that and is removed.
The only file outside Touches is `docs/evidence/guard_signals/sel356_red.txt`.

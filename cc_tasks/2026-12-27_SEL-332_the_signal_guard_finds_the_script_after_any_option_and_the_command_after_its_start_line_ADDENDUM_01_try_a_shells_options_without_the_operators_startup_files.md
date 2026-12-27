# ADDENDUM 01 to 2026-12-27_SEL-332_the_signal_guard_finds_the_script_after_any_option_and_the_command_after_its_start_line: try a shell's options without the operator's startup files

**Author:** OODA knowledge source on 43d8a2dd (AD-038-R16)
**Date:** 2026-12-27. Read from REVIEW-023's RESULT (Departures) and the live code at `3e6fcafa`. It changes no header, Part or acceptance check.

## 1. How to try a shell in Part A step 1

The task's Prior art line leaves the shells' option rules to be verified. REVIEW-023 did that with `zsh -c -x`, and the trace of
`~/.zshenv` printed the Neo4j password into its transcript: zsh reads that file on every start, and `-x` prints each line it runs.

- Give every shell you try an empty environment, and zsh its `-f`:
  `env -i PATH=/usr/bin:/bin HOME=/var/empty zsh -f -c -x 'echo ran'` (for `bash` and `sh`, the same without `-f`).
- Use `echo` as the script, never a signal. Do not use `-x`, `-v` or `set -x` in a shell that has read the operator's files.
- Copy no value from a trace or an environment into a test, the evidence or the RESULT.

## 2. What was tried that way on this machine

In `zsh`, `bash` and `sh`, each of these ran the `echo`: `-c -x 'echo ...'`, `-c -e -- 'echo ...'` and `-c -o pipefail 'echo ...'`. So the
three shell cases of F-02 are real in all three shells. Not tried here: `-O`, a value option at the end of a cluster, options that
start with `+`, and the start line followed by `--` (the reviewer ran that last one with `echo`, `reviewer.md` L3-1).

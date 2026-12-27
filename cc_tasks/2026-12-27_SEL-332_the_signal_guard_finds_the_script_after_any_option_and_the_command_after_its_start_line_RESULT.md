# RESULT: SEL-332, the signal guard finds the script after any option, and the command after its start line

The four spellings of F-02 are refused now. None of 797 recorded calls changes verdict.

**Task:** `cc_tasks/2026-12-27_SEL-332_the_signal_guard_finds_the_script_after_any_option_and_the_command_after_its_start_line.md`, with ADDENDUM 01.
**Date:** 2026-12-27.

Recall used: seldon:2026-12-26_SEL-327_the_signal_guard_reads_three_more_spellings_one_of_them_its_own_start_line_RESULT, seldon:2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504_RESULT, seldon:LESSON-004

## What changed (`seldon/core/controls.py`)

- **One reading of a shell's options.** `_first_operand` skips each option word, the value of `-o` or `-O`, and one `--` or `-`. After a `-c` the
  word it stops at is the script. `_reads_its_script` uses the same reading.
- **The shells differ, so the reading does.** I tried each with `echo` and an empty environment, as ADDENDUM 01 asks. In zsh `-O` takes no value,
  and zsh and ksh accept a joined `-opipefail`. bash takes a value for an `o` anywhere in a cluster.
- **The start line:** one `--` after it is passed, as perl drops it. The path guard and the network reader share this.

## The replay

| 797 recorded calls | Before | Now |
|---|---:|---:|
| Verdicts that differ | | 0 |
| Hold the start line, all read as before | 8 | 8 |

- On about 524,000 random lines, 13,232 are newly refused and 6 go through that were refused. I read all 6, and bash runs the signal in none of them.
- Evidence: `docs/evidence/guard_signals/sel332.md`.

## What it still misses

`+c` runs a script too, in all five shells I tried, and the guard does not read it. I left it because the task says to add no other spelling. ADDENDUM 35
says such a list is never complete; no ruling changed.

## Tests

- **Red first:** 15 of 31 failed on the old code (`docs/evidence/guard_signals/sel332_red.txt`).
- **The acceptance check's file:** 31 passed.
- **All 32 test files run** (the guard, the path guard, the network gate, the controls, the serial transcript and the files the gate plan names):
  884 passed, none failed. The whole suite was not run here; that is the merge gate's.
- No test starts a `pkill`, `killall` or `kill`.

## Review record

F-02 is `fixed` with its new test, and its Issue is updated. `red_tests_queued.py` was empty after that and is removed.

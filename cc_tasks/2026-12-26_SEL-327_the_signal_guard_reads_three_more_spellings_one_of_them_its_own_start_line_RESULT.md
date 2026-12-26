# RESULT: SEL-327, the signal guard reads three more spellings, one of them its own start line

A `pkill` behind any of the three spellings of F-03 is refused now. None of 785 recorded calls changes verdict.

**Task:** `cc_tasks/2026-12-26_SEL-327_the_signal_guard_reads_three_more_spellings_one_of_them_its_own_start_line.md` (no addenda). **Date:** 2026-12-26.

Recall used: seldon:AD-038-R44, seldon:2026-12-26_SEL-317_the_signal_guard_reads_a_changed_scratch_variable_and_the_spellings_it_misses_RESULT, seldon:LESSON-004

## What changed (`seldon/core/controls.py`)

- **`bash -c -- 'pkill x'`:** the script is the word after the `--`.
- **`sudo -nu root pkill x`:** a value option at the end of a cluster takes the next word. This holds for every wrapper whose value options the
  guard already lists, `xargs -0n 1 kill` among them.
- **The start line:** it is held once, in `START_LINE`. The refusal prints it, and the guard reads what follows it as a command. That includes one
  quoted command (`... 'pkill x'`), which perl's `exec` runs as a line (from memory of perl's manual; not run here).
- **The path guard and the network reader** share this reading of wrappers, so they see through the start line too.

## The replay

| 785 recorded calls | Before | Now |
|---|---:|---:|
| Through | 586 | 586 |
| Refused | 199 | 199 |

- No verdict changed. Seven of the calls hold the start line, and all seven still go through.
- On random lines 14 were refused before and go through now, leaving out those built from this task's own `sudo -nu pkill ls` test, where `pkill` is
  the user's name. I read all 14; in each the new reading of the option's value is the right one.
- Evidence: `docs/evidence/guard_signals/sel327.md`.

## What it still misses

No other spelling was added, as the task says. Two near ones I tried still go through: `bash -c -x 'pkill x'`, and the start line written with any
other text in it. AD-038 ADDENDA 33 and 35 state that such a list is never complete; no ruling changed.

## Tests

- **Red first:** 14 of 24 failed on the old code (`docs/evidence/guard_signals/sel327_red.txt`).
- **The acceptance check's file:** 24 passed.
- **All 21 test files run** (the guard, the path guard, the network gate, the controls, the serial transcript and the files the gate plan names): 744 passed.
  The whole suite was not run here; that is the merge gate's.
- No test starts a `pkill`, `killall` or `kill`.

## Review record

F-03 is `fixed` with its new test, and its Issue is updated. `red_tests_queued.py` was empty after that and is removed.

# RESULT: SEL-341, a return is never a filing, --back finds the cut-over's own commit, and a long option's value is skipped

The three findings are fixed. None of 812 recorded calls changes verdict in the signal guard.

**Task:** `cc_tasks/2026-12-27_SEL-341_a_return_is_never_a_filing_back_finds_the_cut_overs_own_commit_and_a_long_options_value_is_skipped.md`. It has no addendum.
**Date:** 2026-12-27.

Recall used: seldon:2026-12-27_SEL-331_a_held_tasks_reason_is_written_once_and_its_evidence_is_looked_up_and_a_store_comes_back_as_it_was_RESULT, seldon:2026-12-27_SEL-332_the_signal_guard_finds_the_script_after_any_option_and_the_command_after_its_start_line_RESULT

## What changed

- **F-02, a return cannot call itself a filing.** `Kind` is now a header the return's writer owns, so a section that sets it is refused, and
  the protocol says so.
  - Owned headers are now found the way registration finds them. `**Kind (note):** filing`, or a `Kind` later on another header's line, was
    invisible to the old check. This applies to `Status`, `Author`, `Returns` and `Answers` too.
  - None of the 240 returns already filed sets `Kind`. Over 767 recorded sections, no verdict changes.
- **F-04, `--back` reads the commit that cut over.** `events.cut_over_commit` takes the newest commit that has the phrase as its subject and
  set the placement to `common_dir`.
- **`_history_elsewhere` was misled too, so it changed.** In a project that began in the common directory, a commit that only quoted the phrase
  made the first append a refusal (`StoreMissing`). It now uses the same function, and a real cut-over still counts.
- **F-05, a long option's value is skipped.** bash and `sh`: `--rcfile`, `--init-file`. zsh: `--emulate`. No other spelling was added.

## The replay of the guard

| | Result |
|---|---|
| 812 recorded calls | 0 verdicts changed (2 of the calls name one of the three options) |
| 434,685 random lines, newly refused | 5,454 |
| 434,685 random lines, refused before and through now | 17 |

I read all 17. In each the shell stops with an error or runs a script file, never the text with the signal; I tried both shapes with `echo`.
Evidence, with what each shell does: `docs/evidence/guard_signals/sel341.md`.

## Tests

- **Red first:** 14 of 28 failed on the old code (`docs/evidence/guard_signals/sel341_red.txt`). The other 14 hold what must not change.
- **The acceptance check's file:** 28 passed.
- **All 42 test files run:** 957 passed, none failed. SEL-331's and SEL-323's tests are green and unedited. The whole suite was not run; the merge gate selects for
  this change.
- No test starts a `pkill`, `killall` or `kill`.

## Review record

F-02, F-04 and F-05 are `fixed` with their new tests, and their Issues are updated. `red_tests_queued.py` was empty after that and is removed.

**Files outside Touches:** `seldon/core/events.py` (step 2 allows it) and the guard's evidence in `docs/evidence/guard_signals/`.

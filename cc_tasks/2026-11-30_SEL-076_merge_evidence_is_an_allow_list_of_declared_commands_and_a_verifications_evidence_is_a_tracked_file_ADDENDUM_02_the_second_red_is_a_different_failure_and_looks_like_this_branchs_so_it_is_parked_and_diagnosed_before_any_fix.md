# SEL-076 ADDENDUM 02: the second merge red is a different failure and looks like this branch's own; it is parked, and diagnosed before any fix

**From:** factory coordinator, Desktop thread FCT-11, 2026-12-01 02:05 EST. Read from the gate log and the event store; nothing was run.

## What happened

- Round two (launched 06:12Z, after SEL-077, SEL-078 and SEL-079 had merged) finished `merge_blocked: regate_red` at 06:55Z. Gate: `2 failed, 4382 passed, 8 skipped in 2139.55s` (35.7 minutes against round one's 51.5; SEL-079's hook fix is on main).
- The two failures are not the parallel-dispatch test of round one. They are `tests/test_friction002_auto_mode.py::test_a_classifier_breaker_becomes_a_line_stop_with_the_classifiers_reason` (`IndexError: list index out of range`, line 76) and `::test_a_session_with_no_blocks_records_zero_and_is_not_stopped` (same error, line 102). The parallel-dispatch test passed.
- Neither failed in round one's gate (17:25Z) on this branch before the rebase, and SEL-079's own full gate on main passed at 06:05Z. So on what is recorded, the two fail only on this branch rebased onto today's main. That points at this branch's change meeting something that merged since (SEL-077's supervisor inspection record, SEL-078's store lock, or SEL-079's lazy command loading and its edits to callers that read `main.commands`), not at main and not at load. This is an inference from three gate results; it has not been reproduced.

## What follows

- F-027 item 2: red twice, so this task is parked on its kept branch and not driven a third time.
- The next step is a replay task (SEL-076R) whose first Part is diagnosis and changes nothing: run the two tests alone on main and alone on the rebased branch, with counts; if they fail only on the branch, read what the list at lines 76 and 102 is built from and which of the three merges changed its source; say in plain words which change on which side broke the assumption. Only then the fix, on the branch, with the two tests green alone and in the full gate. No skip, no expected-failure mark, no retry.
- If the two tests also fail on main alone, main is red and that is a different task: say so first and stop.

The factory's tick files a check-in for a dispatcher block. This addendum is for that check-in to read, so the R task it files carries the diagnosis-first Part above. The Desktop thread does not file SEL-076R itself, so there are not two.

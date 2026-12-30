# RESULT: SEL-380, the unused import was already deleted, so nothing was changed

**Date:** 2026-12-30. **Outcome:** done, Part A. No code was changed.

SEL-371 repaired it first. Its commit `52621929`, which is on main and is this branch's base, deletes `from seldon.commands import dispatch as C` from `_unrecorded_parts` and corrects the comment above it. That is the whole of step 2. SEL-371's Stop gate ran the red test and refused that session until the line was gone.

Recall used: none

**Failure class:** test:seldon:tests/test_sel081_store_lock_and_reconcile.py | seen before: 2 (seldon:SEL-270, seldon:) | cause: SEL-363 moved the two uses of `C` out of `_unrecorded_parts` and left the import behind (record: seldon commit 32fd6e9f) | change: none here; SEL-371's commit 52621929 removed the cause | sfv: none (an unused import)

## What was checked

| Check | Result |
|---|---|
| The acceptance command, unchanged | 33 passed in 51.39 s, exit 0 |
| pyflakes on `seldon/commands/dispatch_stations.py` | no message |
| The same import in `_says_it_is_done` and `_tests_unsaid` | still there, as the task asks |

The failure was not seen here, because the first run was already green (step 1). The test names no other message. The whole suite was not run.

**Still to come:** merges stay closed under AD-034-R39 until a gate run on main records the fix as passing. I did not read that record or start a run.

**AI use:** a Claude session did this work and wrote this file. No person has reviewed it.

# SEL-172 ADDENDUM 01: the fix is a stated hypothesis, tested before it merges and monitored after it lands

**Date:** 2026-12-06 20:25 EST. **Authored by:** factory coordinator, Desktop thread FCT-17, on the operator's words of 2026-12-06 20:19 EST: "we need to launch the task to find the root cause, to search the science, and create experiments as necessary to test hypothesis before proceeding with any sort of change, and then we monitor afterwards ... to make sure that the change actually landed and that the fix actually did anything."

This addendum adds to the task file; nothing in it is removed.

## Before the fix (first thing in the RESULT, written before any test file is changed)

- **Observed:** SEL-169's measurement (51 of 321 test files start a child that imports the primary checkout's seldon), with its record.
- **Cause:** establish it, do not assume it. SEL-169 says the children start without the tree under test on `PYTHONPATH`. Confirm that on three of the 51 files by reading how each starts its child, and say whether one cause covers all 51 or there are several. Seldon AD-037-R14 already says a station runs every check with its own tree first on `PYTHONPATH`; say why that did not cover these.
- **Hypothesis:** after the fix, 0 test files import seldon from outside the tree under test, and for a seed that breaks code only those files reach, the gate goes red where it was green before.
- **Experiment:** pick the seeds from SEL-169's 22 that these files reach. Run them before the fix (expected: some stay green wrongly) and after (expected: red). State beforehand what result would refute the hypothesis.

## After it lands

- The standing test in Part A step 3 is the sensor: it fails if any test file's child imports seldon from outside the tree.
- In the RESULT, state the one number that shows the fix did what it claimed (files importing from outside the tree: 51 before, 0 after) and where it is recorded so the scheduled run on main reports it each time. No stop, alert or check-in is added.

# SEL-188 ADDENDUM 01: a first pass was made in parallel; check it and build on it

**Date:** 2026-12-07 22:25 EST. **Authored by:** factory coordinator, Desktop thread FCT-19.

## Why

The operator, 2026-12-07 22:13 EST: read-only, mechanical work that touches no code is not done in serial; it is done in parallel with a sub-process. seldon's dispatcher runs one task at a time until SEL-181 lands, so the coordinator started the classing from its own thread with six read-only subagents, one per chunk of the 97 unclassed scaffold test files (1,456 tests, 7,300 test-seconds, 22,458 lines).

## What exists, and what it is worth

- `~/kg-archive/inbox/sel188_preclass_2026-12-07/chunk_1.txt` to `chunk_6.txt`: the file lists (file, seconds, tests, lines).
- `~/kg-archive/inbox/sel188_preclass_2026-12-07/class_chunk_1.md` to `class_chunk_6.md`: one table a test file, in SEL-183's classes, each headed UNVERIFIED. Some may be missing or partial if a subagent stopped; say which.
- They were made by reading only, by subagents that had SEL-183's two classification files as their definitions. Nothing checked them. They are not evidence until this task checks them.

## What this changes in Part A

1. Do not class from nothing. For each chunk file present, check it: draw a random 20% of its tests (at least 3 a test file) and class each yourself from the source, without looking at the first pass, then compare. Record agreement per chunk and per class in `docs/evidence/sel188/first_pass_check.md`, with every disagreement listed.
2. Where a chunk's agreement is 90% or better, adopt its rows, correct the disagreements you found, and mark the adopted rows as checked by sample. Where it is lower, class that chunk's files yourself.
3. Check every cited rule function and `file:line` in the adopted rows by code (the function exists at or near that line); fix or strike what does not.
4. Class any test file the first pass missed.
5. Use subagents inside this session for the checking and for any re-classing, in parallel, as the session's tools allow. Reading does not need to be serial.
6. `classification_all.md` says, per row, whether it was classed here or adopted from the first pass after the sample check.

Part B is unchanged.

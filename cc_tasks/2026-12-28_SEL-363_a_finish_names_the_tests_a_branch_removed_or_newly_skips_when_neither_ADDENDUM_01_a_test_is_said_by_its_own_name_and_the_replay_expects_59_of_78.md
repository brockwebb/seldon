# ADDENDUM 01 to 2026-12-28_SEL-363_a_finish_names_the_tests_a_branch_removed_or_newly_skips_when_neither: a test is said by its own name, and the replay expects 59 of 78

**Author:** OODA knowledge source on e618e7e9 (AD-038-R16)
**Date:** 2026-12-28
**Amends:** Part A step 3 (what counts as said), step 4 (what the session is told), and "Expected, and what refutes it".

## Why

As written, the task can only stop. Step 3 lets a test count as said when either text names its **file**. The expected result says that rule names 16 of the 78 merges, the silent ones among them. Replayed on `docs/evidence/deleted_tests/rows.csv`, the 16 is right, but it holds only 3 of the 7 silent merges. SEL-328, FAC-611, HB-133 and CTAI-043R4 are missed: a text names the test file for another reason (HB-133's RESULT lists its changed files) and does not say that a test is gone.

Rules tried on the same 78 merges (removed, or newly skipped and there before):

| A test counts as said when | Merges named | Of the 7, missed |
|---|---|---|
| its function or its file is in either text (as written) | 16 | 4 |
| its function is, or its file on one line with a word such as "removed" or "replaced" | 47 | 1 (CTAI-043R4) |
| its function is in either text | 60 | 0 |
| its function is, or its file is and the whole file is gone from the branch | **59** | **0** |

None of them names all 7 and stays at 25 or fewer.

## What changes

1. **Step 3.** A removed or newly skipped test is said when the task file, an addendum of it, or the RESULT holds its **function name**. The file's name is enough only when the branch deletes the whole file. Everything else goes in `tests_removed_unsaid`. The log's line gives the count and the first few names, not all: one merge (CTAI-157) has 241.
2. **Step 4.** The Stop gate's line asks for the function names, or the file's name when the whole file went. It still fails nothing. The finish reads the RESULT as it stands after that, so a session that answers leaves an empty list.
3. **Expected, and what refutes it** (replaces the paragraph's numbers). The replay of the 78 names 59 merges with 409 tests, all 7 silent merges among them with all 13 of their tests. If one of the 7 is missed, stop and report. If the number is not 59, find the merges that differ and say why in the RESULT before going on; the limit of 25 is withdrawn.

The 59 is what sessions wrote when nobody asked them. It is not a forecast of the field after this change, and most of those 59 did say it in other words. So a non-empty list means "not said by name", not "said nowhere"; write it so in the log's line and the field's description.

## What stays

The rest of the task: it names and never refuses, renamed and moved tests are not removals, the counter-cases of step 1, and the number to watch. Add two counter-cases to step 1: a RESULT that only lists the test file as changed (the test is named), and a whole test file deleted and named by its file (it is not).

# SEL-363: a finish names the tests a branch removed or newly skips, when neither the task file nor the RESULT does

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-28. **Authored by:** seldon SEL-362 Part A (a count, not a build), for factory's filing c04cc96e.
**After:** 2026-12-28_SEL-362_filings_c04cc96e_e8cb6fd1_and_793d0976_are_answered_three_counts_from
**Governing:** AD-034 (the merge gate and what it reads); the fixing-a-fault skill: a change adds a sensor by default, and a stop only where the record shows the need.
**Prior art:** wshobson/agents `tools/verified/judge.py` (read by factory 2026-12-25, `docs/evaluations/2026-12-25_twenty-nine-agent-team-repositories.md`): code, not a model, checks that no test was deleted, no skip mark added and no test-runner file edited. Internal: SEL-264 (what a deleted test file selects), SEL-287 (a finish names the addenda its session was not given). Departure from judge.py: it refuses, this names. Reason below.
**Failure class:** test_removed_unsaid | seen before: 7 merges (seldon:SEL-328, factory:FAC-60, factory:FAC-611, arnold:ARN-018, hazbrief-mcp:HB-133, critical-thinking-ai:CTAI-033R3, critical-thinking-ai:CTAI-043R4) | cause: nothing compares the test functions of a branch with those of its base, so a removal is said only if the session thinks of it | change: adds a sensor
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Spend:** est. 300k tokens. Basis: judgment: one reader, one finish field, one line in the merge record, and their tests.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/removed_tests.py, seldon/commands/dispatch_worktree.py, seldon/core/stations.py, tests/test_a_finish_names_the_tests_a_branch_removed.py, docs/evidence/deleted_tests/

Glob and read every sibling ADDENDUM of this file first. Read `docs/evidence/deleted_tests/README.md` whole, and `count.py` beside it, which already does the comparison.

**This is not urgent.** No check on living code was lost in any of the 7 merges. It makes the next one visible.

## What was observed

Of 2,501 merges since 2026-11-01, 72 removed a test function. In 65 the task file or the RESULT says so. In 7, with 13 tests, neither does. No skip mark was added in silence to a test that was there before. The gate said nothing in any of the 72.

## Why it names and does not refuse

The filing asks for a line that refuses a removed test the task file does not name. Only 5 of the 72 merges had a task file that names every test it lost. A task cannot know beforehand which test its change replaces; the RESULT is where it is said. A refusal would have held 67 merges to catch 7, and those 7 lost nothing.

## Part A: the comparison, and where it is said

1. **Red first.** One test for each of the 7 merges, cut down to a made-up pair of files with the same shape (a test replaced under a new name; a test gone with its subject). Do not copy arnold's text: that repository is private. Add the counter-cases: a renamed test, a moved test, a removal the RESULT names, a skip on a new test, a new `xfail` on an old test, a deleted `conftest.py`.
2. Compare the whole branch with its merge base, from parsed code and not from diff lines. Moved and renamed are not removed: start from `count.py`, which was checked against a second method on 2,501 merges.
3. A removed or newly skipped test that neither the task file nor the RESULT names, by function or by file, goes in a finish field `tests_removed_unsaid`, and in one line of the pass's log. An empty list is written as empty; a branch that could not be compared says why.
4. The Stop gate tells the session the same line while it can still add a sentence to its RESULT. It does not fail the gate.

**Expected, and what refutes it.** By name alone, 16 of the 78 merges that removed a test or newly skipped an old one would have been named (`rows.csv`): the silent ones and some whose RESULT says it in other words. Replay the 78 before switching anything on. If more than 25 are named, or one of the 7 is not, stop and report.

**The number to watch:** finishes with a non-empty `tests_removed_unsaid`, read after 30 days beside the count of merges that removed a test.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_finish_names_the_tests_a_branch_removed.py -q -p no:cacheprovider` passes.

## What not to do

- Do not hold or refuse a merge on this.
- Do not judge whether a removal was right.
- Do not look for weakened assertions: another question, and this record cannot answer it.

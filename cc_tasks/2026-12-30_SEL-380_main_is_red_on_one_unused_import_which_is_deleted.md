# SEL-380: main is red on one unused import, which is deleted

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-30. **Authored by:** factory OODA-673 (the coordinator's check-in; F-044, DN-003), change 3, from seldon's Issue `83aa2288` (main_red, gate run `ce04b0a7`).
**Governing:** AD-034-R39 (a red scheduled gate closes merges that can change a test until a fix passes).
**Prior art:** internal: SEL-270 ADDENDUM 01 (the same test, an import left unused by a refactor, repaired by deleting it). External: none sought; one unused line is deleted.
**Failure class:** test:seldon:tests/test_sel081_store_lock_and_reconcile.py | seen before: 2 (seldon:SEL-270, seldon:) | cause: SEL-363 moved the two uses of `C` in `_unrecorded_parts` into the new `_says_it_is_done` and left the function's `from seldon.commands import dispatch as C` behind (record: seldon commit 32fd6e9f, seldon/commands/dispatch_stations.py:649) | change: removes the cause | sfv: none (an unused import)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's own gate).
**Model:** primary
**Spend:** est. 150k tokens. A reading, not a stop. Basis: judgment: one line deleted, two test files run.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch_stations.py
**Premises:**
- premise: the module that holds the unused import is on main | check: test -f seldon/commands/dispatch_stations.py

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

The scheduled whole run on main `e24bf0f6` ended red at 2026-12-30T18:25:41Z. One test failed, `test_sel081_no_pyflakes_message_in_the_package`, on one message: `seldon/commands/dispatch_stations.py:649: 'seldon.commands.dispatch as C' imported but unused`. Merges that can change a test are closed until a fix passes.

OODA-673 ran pyflakes on that file at three commits: clean at `32fd6e9f^`, this one message at `32fd6e9f` (SEL-363), and the same one at `031bee9d`. With the line deleted from `031bee9d`'s text, the file is clean. The gate records charge fourteen changes with the escape; the one that made the fault is SEL-363. It is repaired forward, because rolling SEL-363 back would take out working code for one unused line.

## Part A: delete the line

1. Run the acceptance command below unchanged and see the one failure. If it is already green, change nothing and say what repaired it.
2. In `_unrecorded_parts`, delete `from seldon.commands import dispatch as C`. Correct the comment above it (`both modules import this one`), which then speaks of one module. The same import in `_says_it_is_done` and `_tests_unsaid` is used there and stays.
3. If the test names another message by then, repair that one too when it is as plain as this, and say so in the RESULT.
4. Run the acceptance command again.

Do not excuse the line with `# noqa`, and do not change the test. Do not run the whole suite.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel081_store_lock_and_reconcile.py tests/test_a_session_is_told_of_a_part_it_did_not_record.py -q -p no:cacheprovider` passes.

**AI use:** a Claude session wrote this task. No person has reviewed it.

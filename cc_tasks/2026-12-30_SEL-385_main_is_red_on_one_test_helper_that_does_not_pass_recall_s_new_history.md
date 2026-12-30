# SEL-385: main is red on one test helper that does not pass recall's new history argument, which it now passes

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-30. **Authored by:** factory OODA-676 (the coordinator's check-in; F-044, DN-003), change 2, from seldon's red run `1e98b836` on main and Issue `a04b65dc`, which SEL-374's session wrote.
**Governing:** AD-034-R39 (a red scheduled gate closes merges that can change a test until a fix passes); AD-031-R9 (what `history` is for).
**Prior art:** internal: SEL-370 (`2446e56c`, the change to `_touch_hits`), SEL-380 (the same kind of repair: forward, one line). External: none sought; one call gets the argument its function now requires.
**Failure class:** test:seldon:tests/test_sel063_part_a.py | seen before: first | cause: SEL-370 made `history` a required argument of `seldon.core.recall._touch_hits` and did not change the one test helper that calls it directly, `_dead_end_hits` (record: seldon commit 2446e56c, seldon/core/recall.py:827; tests/test_sel063_part_a.py:111) | change: removes the cause | sfv: none (a call that lacks a required argument)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's own gate).
**Model:** primary
**Spend:** est. 150k tokens. A reading, not a stop. Basis: SEL-380's estimate, the same size of work: one line changed, two test files run.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** tests/test_sel063_part_a.py
**Premises:**
- premise: recall's hit search takes the history argument on main | check: grep -q "history: frozenset" seldon/core/recall.py

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

The scheduled whole run on main `c79f938d` ended red at 2026-12-30T20:47:59Z. Two tests of one file failed, both with `TypeError: _touch_hits() missing 1 required positional argument: 'history'`. SEL-374's finished work is blocked on it, and its red is classed main's: the file fails alone on main `e047d892` too.

SEL-370 added the argument. The command itself passes it, so recall works; only the test's own call is behind. SEL-370's gate had selected this file and left it out for lack of room, so nothing showed it before main's whole run. The gate records charge twelve changes with the escape; the one that made the fault is SEL-370. It is repaired forward, because rolling SEL-370 back would take out working code for one test line.

OODA-676 tried the repair on an export of `e047d892`: the two tests failed before it and passed after it. A search of `seldon/` and `tests/` found no other caller of `_touch_hits` that lacks the argument.

## Part A: pass the argument

1. Run the acceptance command below unchanged and see the two failures. If it is already green, change nothing and say what repaired it.
2. In `_dead_end_hits`, pass `frozenset({"demo"})` as the last argument of `R._touch_hits`: the helper's repository is named `demo` and it lists no other, which is what `recall` itself would pass there.
3. Run the acceptance command again.
4. Resolve Issue `a04b65dc` with a note that names this task. It was written by a session, not by the scheduled run, so the closing of main's own red does not reach it. Leave Issue `83aa2288` to the dispatcher.

Do not give `history` a default in `seldon/core/recall.py`: a caller that forgets it would then silently read the wrong set. Do not change what the two tests assert. Do not redrive SEL-374: seldon gates it again when main is green. Do not run the whole suite.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel063_part_a.py tests/test_recall_searches_every_listed_repository.py -q -p no:cacheprovider` passes.

**AI use:** a Claude session wrote this task. No person has reviewed it.

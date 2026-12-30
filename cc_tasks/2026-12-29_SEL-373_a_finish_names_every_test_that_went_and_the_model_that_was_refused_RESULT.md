# RESULT: SEL-373, a finish names every test that went, and the model that was refused

1. **One added test now stands for at most one removed test** (F-01). A test that is moved or renamed and switched off in the same branch is named as skipped, under its new id (F-04).
2. **A refused model is named in the block, the kept record and the notification, whatever the outcome** (F-03).
3. **On the record, three more tests are named, and all three are right.** The seven silent merges are still named, with their 13 tests.

**Task:** `cc_tasks/2026-12-29_SEL-373_a_finish_names_every_test_that_went_and_the_model_that_was_refused.md`. There were no addenda.
Recall used: none

## The replay

| `docs/evidence/deleted_tests/replay.py` | Before | After |
|---|---|---|
| Merges named, of the 78 that lost or newly skipped a test | 59, with 411 tests | 59, with 412 |
| Other merges named, of 1,238 | 4, with 40 tests | 5, with 42 |
| Longest comparison | 6.0 s (8.5 in the kept record) | 9.3 s, with test runs beside it |

**The longest comparison did not grow.** Old and new code, run on the same large merges under the same load, took at most 10.4 s and 10.1 s. So F-06's reason for `wont_fix` still holds.

The three newly named tests, each read by hand:
- **hazbrief-mcp `55b23c79b1` (HB-252), two tests: right.** `test_check_without_the_graph_is_asked_for_and_says_so` and `test_check_against_the_committed_snapshots_passes` went with the switches they tested. New tests of other things had excused them.
- **hazbrief-mcp `96ec9c31c7` (HB-193), one test: right.** `test_the_two_parts_are_told_apart_without_colour` has a namesake in another file that checks the reverse of the old rule. The old file's own notes list it as retired and replaced.

**A same name alone is no longer enough.** Over 1,381 merges it had decided one case, the HB-193 one, and there it hid a real replacement. A test that moves and is rewritten in one branch would now be named; the record holds no such case.

## The refused model is not an outcome of its own

The outcome says what answers the block. `stop_gate_unpassed` is what lets a regate take up a kept branch with a RESULT, and the remedy text and factory's scripts read these names. A new outcome would change all of them to carry one fact. So the outcome's own words come first and the model follows: `stop_gate_unpassed: model_unavailable: the vendor refused <model> (404); no other model was used`. The kept record gives the gate's reason and then the model. Text under `session_failed` is unchanged.

**One thing left:** for such a block the ring's remedy (`held_remedy` in `seldon/core/dispatch.py`) still says to make the checks pass and regate, where the need is a usable model and a redrive. The file is outside this task's Touches, and I filed nothing for it.

## What was built

- `seldon/core/removed_tests.py`: `_pairs` matches equal bodies first, then the most alike down to 0.7; between equals, the same name wins. An annotated `pytestmark` and `__test__ = False` on a module or class are read. A `__test__` set on one function, or inherited, is on the list of what is not seen.
- `seldon/commands/dispatch_worktree.py`, `_finish_unmerged`: the naming. `seldon/core/finish_rule.py`: the reason above, in its docstring only.
- `tests/test_sel372_a_finish_names_what_went.py`: 14 tests. On the code before, 12 failed; the other 2 hold what must not change.
- The review's rows F-01, F-03 and F-04 are `fixed`, and their Issues are updated. `red_tests_queued.py` keeps the tests of F-02 and F-05 for SEL-374; they still fail, as they should.

## Tests run

450 tests in 24 files, all passed: the three files the task names, and every test file that names the finish rule, `stop_gate_unpassed` or this comparison. I did not run the whole suite; the merge gate selects its own.

## Where to look

- `docs/evidence/deleted_tests/README.md`, last section: the numbers and the three readings. `replay.csv` has one row per named merge; `red_one_for_one.txt` has the failures before the change.
- **The number to watch:** `tests_removed_unsaid` on each `dispatch_finished`.

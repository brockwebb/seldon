# RESULT: SEL-339, a kept branch that repairs main's red no longer waits for main to be green

**Date:** 2026-12-27. **Outcome:** done, Part A.

**A repair branch now gets its one re-gate at the next pass, while main is still red.** The records must show that its own gate ran every
file main is red on, and that each passed. It still merges only on a new gate that passes, and a second red is still a park.

**The rarer green: nothing changed.** A `flake` or `unshared` block still waits for a full pass on main. One such block has met the new
once-a-day green, and its main was red the whole time, so there is nothing to decide from yet.

Recall used: seldon:AD-034-R42, seldon:AD-034-R38, seldon:2026-12-24_SEL-292_filings_fb2498b3_and_f4264d8e_are_answered_a_search_reads_the_segment_RESULT, seldon:LESSON-003, seldon:LESSON-004

**Failure class:** kind:merge_blocked:regate_red | seen before: 98 (hazbrief-mcp:HB-217, seldon:SEL-041, hazbrief-mcp:HB-221, hazbrief-mcp:HB-223, seldon:SEL-045, seldon:SEL-043, seldon:SEL-051, factory:FAC-73, ...) | cause: `gate_plan.r42_due` re-gates a kept branch only after a passing full gate of a commit already on main, so a branch that holds the repair of main's red and is itself blocked by another file's flake waits for a pass that cannot come before it lands (record: seldon/core/gate_plan.py `r42_due` and `_green_reading`; events fd3edc04 and 76f458eb) | change: removes the cause | sfv: none (a deterministic rule in code)

## The replay

29 blocks classed `main`, `unshared` or `flake` since 2026-12-10, in seldon, factory, squiddy and critical-thinking-ai.

| | Blocks | Re-gated by code | Median wait | Redriven by hand first |
|---|---|---|---|---|
| Before bounded gates (to 12-24T22:30Z) | 28 | 21 | 1.3 h | 6 |
| Since | 1 | 1 | 5.6 h | 0 |

The new rule re-gates SEL-292's block and none of the other 28. The rule was built first and replayed after, so this checks the record;
it is not a forecast. Every block is in `docs/evidence/repair_waits_for_green/replay.md`.

## What was decided

1. **The records can show that a bounded gate ran a file.** The gate's runner writes one row per test, and the gate's event holds the digest
   of those rows. The list of failures cannot show it. A gate that is not a pytest call has no rows, and the block then waits as before.
2. **Two conditions are stricter than the task's hypothesis.** The branch must pass every file main is red on, because the re-gate
   runs them all. Its gate must also have begun after main's red was recorded, because the red of 12-24 came from squiddy's checkout and
   not from a commit.
3. **Two repairs do not spend two gates.** The second is judged after the first has landed. The test for this fails when that second look
   is taken out.
4. **After a repair lands, main's whole run is due at once.** Under a red scheduled run that was already so (Amendment 53.2). It was not when
   main's red was known only from a base run, as on 12-24, and the other blocked branches could have waited a day. It is now
   (Amendment 63.2). A bounded gate still does not end the closure.
5. **A re-gate that can never come is recorded once.** Two cases had no record: the kept worktree is gone, and main no longer holds the block's
   base. Each now gets a `dispatch_main_red_regated` record with `refused` and the reason. The other silent ends are not dead ends: a task no
   longer `blocked` is already in someone's hands, and a block with no base cannot be classed, since both are written together.
6. **What would settle the rarer green:** ten `flake` or `unshared` blocks made since 12-24T22:30Z while no scheduled red held, the number on
   record from before. For each, compare the first landing on a passing gate with the full pass, and whether the re-gate was green (7 of 10
   were before).
7. **The filing's second reading: finding it at main's next whole run is acceptable.** A squiddy merge turned seldon's main red twice in 14 days
   (SQ-247 and SQ-260). One was found by the whole run 15 hours later, the other by an unrelated gate in under an hour. Both were
   fixed by one small task, and no wrong work landed that I know of. Nothing was built for it.

## What still needs a person

- A branch whose gate ran before main's red was recorded.
- Two branches that each repair one of two red files.
- A repair in a project whose gate is not a pytest call.

Each waits as it did before, and none is recorded as refused, because a full pass on main, by whatever repair, would still free it.

## The number to watch

Hours from a `main`, `unshared` or `flake` block to its re-gate, and hand redrives of such blocks. The table above is the before;
`docs/evidence/repair_waits_for_green/tools/replay.py` prints it. Expected: a repair is re-gated at the next pass with no redrive, and the
rest do not change.

## For factory

**Nothing to build:** the tick already raises a block whose task carries a `dispatch_main_red_regated` record, and both new cases write one

- **Which blocks now reach a person.** A `main`, `unshared` or `flake` block whose kept worktree is gone, or whose base main no longer holds. The
  record has `refused` (`worktree_gone` or `base_not_on_main`) and `why`. No gate ran, and seldon will not re-gate that task by itself later.
  A red after a real re-gate has no `refused` and is a park, as before.
- **A repair's re-gate** has `green: null` and `repairs`, the files it repairs. Do not redrive such a block by hand; the next pass takes it.
- **When it applies:** in each repository, once the release that holds SEL-339 is `current` there.

## Tests

- `tests/test_a_branch_that_repairs_main_is_regated_without_a_green_main.py`: 22 tests, two of them through the dispatcher with a real pytest
  gate. The unit tests failed before the rule, and both dispatcher tests pass with it.
- 434 other tests in 21 files pass: the files that read a red main, R42, the scheduled run or the merge round's closure.
- The whole suite was not run, as the task asks.

**Amended rulings:** AD-034 ADDENDUM 63 (Amendment 63.1 of R42, 63.2 of R38), with both records in the register.
**Files outside Touches:** none, besides this RESULT.

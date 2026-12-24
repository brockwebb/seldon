# Filing from factory: the branch that repairs main's red waits for main to be green, so nothing can land until a person redrives it

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-24. **Author:** factory OODA-571 (the coordinator's check-in), found while reading REVIEW-018's (`3cab11f2`) `regate_red` block.

## What factory saw

1. squiddy SQ-260 landed at about 15:03Z on 2026-12-24. seldon imports squiddy from its working checkout, so seldon's main went red with no
   commit of its own: six tests of `tests/test_a_receipt_that_passed_on_a_release_passes_on_it_again.py`.
2. REVIEW-018 was blocked `regate_red` at 15:53Z, classed `main`. That is right.
3. SEL-292 (`d78e86a2`) carries the repair (`0030f31e`). Its full gate ran 7,081 tests green, those six included, and one red:
   `tests/test_sel098_optimistic_launch.py`, which then passed alone on the tip and on main's base. It was blocked at 17:37Z, classed `flake`.
4. `gate_plan.r42_due` re-gates a `main`, `unshared` or `flake` block only after a full pass on main. Main cannot pass before SEL-292 lands.
   So SEL-292 waits for main, and main waits for SEL-292. Every later task's full gate meets the same red.

Factory's tick does not raise a `flake` block, because seldon says it re-gates that class itself. SEL-292 was found only because REVIEW-018
aged. OODA-571 ran the file at about 19:08Z (main `25bd6cbc`: 6 failed; the branch: 20 passed), then redrove SEL-292 by hand with an addendum.

## What factory asks

1. **A kept branch that repairs main's red is re-gated without waiting for a green main.** The records already show the case: a test file
   recorded red on main's base (a `red_alone` base run, or the scheduled red) passed in the blocked branch's own full gate, on a tree that
   holds that base. R42's bound of one re-gate can stay as it is.
2. **When that re-gate is spent or refused, the block says a person is needed,** so that factory's tick raises it.

The rule is yours to choose. Whether main's scheduled red (AD-034-R39's closure) would hold the repair the same way was not checked.

## A second reading, for your judgment

A squiddy merge can turn seldon's main red, and nothing runs seldon's tests when it does. This red was first seen about 50 minutes later, at
the end of an unrelated task's full gate. After SEL-293 (merge gates run a bounded set), such a red may wait for main's next whole run.
Nothing is asked for here beyond a decision on whether that is acceptable.

# ADDENDUM 01 to 2026-12-24_SEL-290_a_failed_record_ends_no_session_a_refused_claim_spends_no_trial_and_a_dead_supervisors_tree_goes: a claim held by a new order also gives the trial back

**Author:** OODA knowledge source on 52a5aa2a (AD-038-R16)
**Date:** 2026-12-24. Read from SEL-295's RESULT, AD-034 ADDENDUM 52 and the code at `5143d6c3`. No test was run. It changes no header, Part or acceptance check. Items 1 (F-02) and 3 (F-04) stand as written.

This is about Part A item 2 (F-03) only. SEL-295 has landed. It moved the launch code and added one more way for a claim to launch nothing after the trial is taken.

## What changed

- **A new refusal.** `_claim` now also refuses when a `precedes` edge was written since the queue was read (AD-034-R71). `_unclaimed` turns that into `HELD_BY_ORDER`, and the pass evaluates the queue again.
- **The launch loops moved.** They are in `dispatch._launch_first` (serial) and `dispatch_worktree._launch_planned` (parallel). Each returns `{refusals, trial}` to its next round. With `trial` true, that round skips both `_usage_limit_gate` and `_usage_limit_claimed`.
- **The return value does not say whether a task launched.** `_launch_inplace`, `_launch_worktree` and `dispatch_lane.launch` return None both for a launch and for a claim refused by a stop file or a moved state. Only the new order has its own value.

## What item 2 must also cover

Read from the code; write a red test for each that holds.

1. **Serial and parallel.** The trial is taken, the claim is held by a new order, and the next round launches nothing (nothing eligible, a gate refuses, or every premise is false). The trial is spent.
2. **The lane's look** (`launch_beside`). It returns `HELD_BY_ORDER` with the trial still claimed, so its next look reads its own claim as a hold for a whole interval.
3. **The build beside a lane task** (`_build_beside_lane`). A build held by a new order is chosen again, and that round asks the gate again. If the build held the trial, the gate reads its own claim as a hold.
4. **A lane task whose claim is refused** in the serial pass. The pass goes on to the build and records `launched`, although the lane task did not launch.

## Two constraints

- **Never launch on a trial that was given back.** If a held claim gives the trial back, the next round must ask the gate and claim again, so `trial` must not be carried as true. The simplest form is one rule at every site: a claim that launched nothing gives the trial back, and the next round asks again. If you keep the trial across rounds instead, give it back wherever the pass ends without a launch, and cover cases 2 and 3 separately.
- **Giving it back must make it due again.** `usage_limit.hold` overwrites `last_trial_at` when it claims, and `next_trial_at` counts from it. Removing `trial` alone leaves every repository waiting the interval.

Keep SEL-295's behaviour: a claim held by a new order writes no `dispatch_refused`, and the queue is evaluated again in the same pass. When that later round launches a task, `launched` is the right outcome. Run `tests/test_an_order_written_during_a_pass_is_kept.py` with the tests the change touches; it has no case with a usage limit in force.

# RESULT: SEL-389, a block for Parts left on purpose now ends at two lanes too, and each Part is judged by its own carrier

**At two lanes** the dispatcher now ends such a block once the carrying task completes, and lets a carrying task start while the block
stands. Before, only a one-lane pass did either.
**A Part that names an open task** is no longer called done because some other task, filed for another Part, completed.

Recall used: seldon:2026-12-30_SEL-386_filing_436c8ed4_is_answered_a_part_a_session_leaves_undone_on_purpose_RESULT, seldon:AD-037-R39, seldon:AD-038-R46, seldon:2026-12-06_SEL-155_a_launch_the_weekly_usage_limit_refused_is_redriven_by_the_dispatcher_RESULT
**Failure class:** none (no failure is recorded; two findings, each shown by a red test) | seen before: first | cause: as filed | change: removes the cause | sfv: unclassed
**Ruling:** AD-037-R39, amended in the register. **Addenda to the task:** none. **Date:** 2026-12-31.

## What was built (Part A)

- **F-01:** one function, `dispatch._before_the_queue`, holds the steps from the sweep to the OODA step, and both passes call it. A step
  added there reaches both. The parallel pass's own step, `_commit_shared`, keeps its place after the reconcile. No other step moved.
- **F-02:** in `settle_left_parts`, a `lands` edge says nothing of a Part while the task its record names is open or done. When that task
  has ended undone, or none was named, the edge counts as before.
- **The ruling:** one dated sentence in section 5 of AD-037 ADDENDUM 24. It narrows what R39 says, so R39 is also amended in the register,
  as SEL-390 did for AD-034-R42.
- **The review's record:** F-01 and F-02 are `fixed` with their tests, both Issues are updated, and the review's check passes.

## Checks

- **Red first:** of the review's five tests, three failed on the old code and the two at one lane passed.
- **Now:** all five pass, with a sixth I added: once a Part's named task is withdrawn, a linked task's completion ends the block.
- **The serial pass's order** is unchanged: `tests/test_dispatch_serial_transcript.py` passes with its recording untouched.
- **Neighbouring tests:** 27 more files pass, `tests/test_dispatch_parallel.py` and SEL-386's own among them; one test in them skips.
  The whole suite was not run.

## What to watch

At the next Part left on purpose in a project at two lanes, the block should end at the first pass after its carrying task completes. It is
refuted if a pass leaves it standing. `docs/evidence/part_left_on_purpose/prediction.md` already says how to read it.

## Limit

The tests' two-lane project is held to one launch at a time, because it has no record allowing two. It runs the same parallel pass code.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.

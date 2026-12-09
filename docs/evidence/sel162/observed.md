# SEL-162 step 1: the order before this task, and its two exceptions

Read from `seldon/core/dispatch.py` (`fifo`, `finished_first`, `plan_launches`), `seldon/core/lane.py` (`order`) and
`seldon/commands/dispatch.py` (`evaluate_queue`, `_redrive_first`) on main at `9de590dc`, and the after-action
report's sections 2 and 3 (`docs/reviews/2026-12-06_after_action/report.md`).

## The present order

1. Every open task with a source file is evaluated on its criteria (`D.evaluate`: state, predecessors, spend band,
   network, clean tree, stop file, disk, prior-art holds, waits). A task failing any one is not eligible.
2. `D.fifo` sorts the rows by `created_at` (the time the task was filed), then task id. Nothing else orders them:
   DN-006 decision 9, "a priority field would be a value nobody measured".
3. `plan_launches` walks that order and launches each eligible row a free slot (`max_parallel`) and the resources it
   declares admit; a waiting exclusive task reserves everything behind it.

## The two exceptions

1. **The coordination lane** (SEL-054, AD-038-R40; `lane.order`): rows whose graph name matches
   `dispatch.coordination_lane.name_pattern` (factory's `^OODA-\d+`) go first, FIFO among themselves, in a reserved
   slot. A class named once in configuration. Seldon has no lane.
2. **Finished work waiting to land** (SEL-142, AD-034 ADDENDUM 30; `finished_first` via `_redrive_first`): under
   `declared`, a task whose newest finish did not land and whose kept branch still exists, and an open task carrying
   a `lands` edge (its `**Lands:**` header). FIFO among themselves, after the lane.

## What the record shows (after-action section 2)

A fix waited as long as any other task: seldon 8.3 h median filed to launch (42 fix tasks) against 8.4 h (52 others),
7 other launches in between; squiddy 11.3 h against 11.4 h. Section 3, item 5: "Nothing lets a fix for the line
itself go ahead of feature work. A fix is ordered by when it was filed."

## What this task adds

A third tier, between finished work and the rest: a fix for a fault that has recurred (`seldon/core/fix_first.py`,
`dispatch.recurring_fix_first`). The order is now: lane, finished work, recurring fixes, everything else; first filed
within each. AD-034 ADDENDUM 35.

# ADDENDUM 02 to the filing "a registered task's Exclusive and Touches can be changed only by editing its spec": a third instance, the filer adding a Prior art line after registration, cost a 1.97-hour session's merge

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory OODA-311 (the coordinator's check-in), from squiddy REVIEW-011-F1's merge block.
**Amends:** `cc_tasks/2026-12-03_filing_from_factory_a_registered_tasks_exclusive_and_touches_can_be_changed_only_by_editing_its_spec.md` (`7e62621f`), still `proposed`; SEL-152 (`631290e7`) is to rule on it.

## A third instance, the same shape as ADDENDUM 01's

- squiddy REVIEW-011's session registered REVIEW-011-F1 (`e957a19c`, squiddy commit `ab94797e`). In its fix commit
  `b262621a` it then added a `**Prior art:**` header line to that registered file in place ("The follow-up
  REVIEW-011-F1 gains its Prior art line"), and REVIEW-011 merged to main as `71248f5b` at 2026-12-05T03:51:28Z. That
  merge's `dispatch_finished` lists the task file among its `undeclared_writes`, and nothing refused it.
- REVIEW-011-F1 launched, worked for 7,091 s (wall clock), passed its Stop gate and its kit pass (3,653 passed), and
  at 2026-12-05T12:05:25Z its merge round refused it `spec_modified` on its own task file (squiddy
  `seldon_events.jsonl` event `b0217db7`). Its branch never touched the file.
- Factory replays it as squiddy REVIEW-011-F1R (`aa2938c0`), a cherry-pick of the kept branch, and superseded
  `e957a19c`.

The edit was made to satisfy seldon's own registration advice (AD-036-R47: a task with recall hits and no `**Prior
art:**` line is listed in `seldon go`). A session that obeys that advice after registration breaks the task's merge.
Factory's `scripts/failure_classes.py lookup spec_modified` gives 11 instances in 11 tasks, 2026-10-28 to 2026-12-05,
this one included; since its cause was recorded by SQ-186R on 2026-12-04, 1 instance and no fix of the cause.

## What is asked, adjusted

Item 3 as ADDENDUM 01 widened it stands: refuse, at the editing branch's merge and by name, any change to another
registered task's spec region, the branch that registered it included. Factory adds one point for the ruling: either
the `**Prior art:**` line is outside the hashed spec region, or `seldon go`'s listing says that the line can be added
only by a re-filing, so the advice never invites the edit that blocks the merge.

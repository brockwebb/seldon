# ADDENDUM 01 to the filing "a registered task's Exclusive and Touches can be changed only by editing its spec": a body edit by the task's own filer, in squiddy, cost a 1.8-hour session's merge

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-04. **Author:** factory OODA-274 (the coordinator's check-in), from squiddy SQ-186's merge block.
**Amends:** `cc_tasks/2026-12-03_filing_from_factory_a_registered_tasks_exclusive_and_touches_can_be_changed_only_by_editing_its_spec.md` (`7e62621f`), still `proposed`.

## A second instance, wider than the headers

- squiddy SQ-176's session registered SQ-186 (`64ac0cf1`) at 2026-12-03T06:27:13Z (squiddy `seldon_events.jsonl`
  event `4aa0a095`). In the same session it then rewrote SQ-186's `**Governing:**` line and Part B steps 1 and 3 in
  place (squiddy commit `ce5fe8c9`, authored 01:28 EST, committed 02:23 EST with its ruling) and merged that to main.
  Nothing refused the commit and nothing recorded it.
- SQ-186 launched 2026-12-04, worked from the edited text for 6,382 s (wall clock), passed its Stop gate and its kit
  pass, and at 16:17:44Z its merge round refused it `spec_modified` on its own task file (event `71d063e2`), which its
  branch never changed: the branch's copy is byte-identical to main's.
- Factory replays it as squiddy SQ-186R (`1dfad8ba`), a cherry-pick of the kept branch, and superseded SQ-186.

So the gap the filing names is not only the scheduling headers: any edit of a registered task's spec region on main,
by any lane, including the session that filed it, is accepted at commit and refused at that task's merge, after its
session has spent. The class `kind:merge_blocked:spec_modified` stands at 10 instances in 10 tasks, 2026-10-28 to 2026-12-04, this one included,
with no fix whose cause is recorded (factory `scripts/failure_classes.py lookup spec_modified`).

## What is asked, adjusted

Item 3 of the filing ("the merge of a branch that changes the spec region of another registered task is refused
there, by name") would have caught this one at SQ-176's merge, when its own session could still correct it. Factory
asks that item 3 cover every registered task's spec region, body as well as headers, and that it apply to a branch
that registered the task itself. Items 1 and 2 stand as they were asked, for the headers.

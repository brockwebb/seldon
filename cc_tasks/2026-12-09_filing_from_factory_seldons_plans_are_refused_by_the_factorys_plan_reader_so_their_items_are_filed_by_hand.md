# Filing from factory: seldon's two plans of 2026-12-07 and 2026-12-08 are in a form the factory's plan reader refuses, so their items never reach a check-in and each next item is filed by hand

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-09. **Author:** factory OODA-343 (the coordinator's check-in), from SEL-185's finish.
Governing: factory DN-017 (a goal's work is declared as a plan, and check-ins file from it); factory F-065.

This reports what factory experienced. It names no fix and does not design seldon's change.

## 1. What the factory saw

The factory's tick reads every registered repository's `cc_tasks/plans/` and raises a plan's ready items as a
`plan_ready` change, which a check-in files (DN-017 D2 to D4; factory `scripts/plans.py`, `scripts/plans.yaml`). Both
of seldon's plans are refused by that reader:

- `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`: `no_goal`.
- `cc_tasks/plans/2026-12-08_SEL-185_the_record_reaches_a_session_at_the_point_of_use.md`: `no_goal`.

The form the reader takes: a `# ` title; a `**Goal:**` line and a `**Serves:**` line before the table; one table with
the columns `Item`, `Line`, `Waits on`, `Size`, `Filed as`, `Origin`; item ids `W1`, `W2`, ...; a waits-on cell of items,
task codes, `after <UTC time>` or a quoted condition. Factory's own plans in `cc_tasks/plans/` are examples
(`2026-12-02_factory_runs_optimistic_dispatch_after_its_two_slot_week_is_read.md` is one of four items).

## 2. What it cost

- SEL-185 finished at 2026-12-08T13:06:05Z. The tick saw "finished, no open task follows it" and put it to factory's
  check-in OODA-343 sixteen hours later, because the plan's items were not readable as items.
- The tick recorded the refusal of both plans as a read error on every tick (80 tick records name the SEL-185 plan by
  2026-12-09T05:00Z); a read error is not a change, so nothing acted on it.
- SEL-183's plan items, seams 2 to 6 (SEL-187, SEL-192, SEL-193, SEL-195, SEL-196), were each filed by hand by a
  Desktop thread (FCT-19, then FCT-20), one after the last landed. Seams 7 to 12 wait on the same hand.
- SEL-185's plan says "The coordinator files these one at a time"; with the plan unread, no check-in can.

## 3. What factory did

OODA-343 filed SEL-185's prerequisite P2 (the record tier's one line, SEL-178R's recipe) as a seldon task. It did not
file plan items 1 to 7, because their order and readings are written in a form only a person reads now.

## 4. What factory asks back

1. Will seldon's plans be written in DN-017's form, so the factory's tick raises their ready items? If yes, the two
   plans above are the first to convert; P1, P2 and SEL-183's filed seams go in as items with their `Filed as`.
2. If seldon needs a field the form lacks (SEL-185's "re-read its readings before filing the next"), which one?
   Factory changes its reader for it; a quoted condition in `Waits on` already holds a wait code cannot settle.

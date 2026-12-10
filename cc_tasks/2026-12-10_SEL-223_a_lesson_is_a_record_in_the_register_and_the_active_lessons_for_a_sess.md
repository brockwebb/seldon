# SEL-223: a lesson is a record in the register, and the active lessons for a session are pushed in its launch prompt (SEL-185's plan, item 1)

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-10. **Authored by:** factory coordinator, check-in OODA-371 (change 4: SEL-203 finished; its RESULT: "SEL-185's plan items were not filed. The coordinator files them."). SEL-203 set prerequisite P2 (`prior_art.internal.record_include`). The plan says the coordinator files its items one at a time, in order; this is item 1, as written. P1 (the `seldon_go`-with-handoff and `seldon_recall` MCP forms) is not a prerequisite of item 1, which reaches dispatched sessions through the launch prompt, not a Desktop thread.
**Governing:** AD-036 ADDENDUM 27 (R52 to R57); `cc_tasks/plans/2026-12-08_SEL-185_the_record_reaches_a_session_at_the_point_of_use.md`, its "Every item" rules and section "1." in full; AD-041-R5 (each rule in the recall module, tested as a rule); AD-033 (the register: one write path); `~/GitHub/CLAUDE.md` section 5.
**Prior art:** internal: SEL-185's RESULT and `docs/evidence/sel185/` (the demand reading `tools/demand.py`, H2's baseline of 10.1 session-attributable class repeats per 100 launches); RECALL-001's `operator-catch` (`seldon/core/recall.py` `operator_catch_record`, `seldon/commands/decision.py`), whose shape a lesson follows; `task_prompt_block` (`seldon/core/recall.py`) and the `recall_listed` event. The plan's prior art for the whole design is cited in AD-036 ADDENDUM 27.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: what a dispatched session is told at launch).
**Model:** primary
**Spend:** est. 0.6M tokens. Basis: the plan sizes item 1 M (about 0.6M), on SEL-180's and SEL-178R's actuals.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/decisions.py, seldon/core/recall.py, seldon/commands/decision.py, tests/test_sel185_item1_lesson_in_the_register.py, docs/decisions/REGISTER.md, docs/evidence/sel185_item1/

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.** Run the new test file and the existing recall and register test files
(`tests/test_recall001_*.py`, `tests/test_decision_register.py`).

## Part A: the lesson record, its command, and the launch push

1. Read the plan's section "1." and "Every item" in full, and AD-036 ADDENDUM 27. Write the prediction (H2, as the
   plan states it, with the reading command) to `docs/evidence/sel185_item1/prediction.md` before any change.
2. **Tests first, seen red,** in `tests/test_sel185_item1_lesson_in_the_register.py`: a lesson record validates; one
   without `applies_to` is refused by name; a session-scoped lesson appears in `task_prompt_block`'s output under its
   own heading, at most `recall.top_n`; a superseded or deprecated lesson does not appear there and still appears in
   `seldon decision show`; `bind` skips a lesson as it skips a catch; a lesson printed at launch is named in the
   existing `recall_listed` event. Record the red run in `docs/evidence/sel185_item1/red.txt`.
3. **Build:** `kind: lesson` validated beside `catch` in `seldon/core/decisions.py` (fields `applies_to`: `session`,
   repository paths, command names, error texts; a source quote with its hash); `seldon decision lesson` in
   `seldon/commands/decision.py`, writing through the register's one write path as `operator-catch` does; the
   selection rule in `seldon/core/recall.py` (active lessons with `applies_to: session`, or with a path the task's
   Touches names), printed by `task_prompt_block`. No new store; a sensor and never a stop.
4. **Seed** the three lessons the plan names with `seldon decision lesson`, each with its source quote: the worktree
   guard's refused shapes and the workaround; a check runs without a shell (SEL-110; factory `scripts/lessons.yaml`
   `check_unrunnable:missing_file`); a RESULT takes the task's full stem (factory `scripts/lessons.yaml`
   `session_failed:no_result`). Read factory's file at `../factory/scripts/lessons.yaml`; do not change it.
   Run `seldon decision check`.
5. Green: the new file and the existing recall and register test files pass. Write the commands and counts to
   `docs/evidence/sel185_item1/runs.md`, with one launch prompt block printed for a stub task showing the three seeds.
6. The RESULT names the date from which H2 is read (14 days after this merges) and the reading command, for the
   check-in that reads it before filing item 2.
7. Commit, then `seldon dispatch part-complete --part A`; the RESULT is the last commit.

Acceptance:
- `check: test -f docs/evidence/sel185_item1/runs.md` passes.
- `check: python -m pytest tests/test_sel185_item1_lesson_in_the_register.py -q -p no:cacheprovider` passes.

## What NOT to do

- Do not build items 2 to 7 of the plan, any hook, or the MCP forms (P1).
- Do not add a store or a stop.
- Do not change factory's `scripts/lessons.yaml`.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`. Its build-task line: `Document line: none, seldon has no docs/architecture.md
line for the recall module's lessons; AD-036 ADDENDUM 27 is the record`, or the line it adds.

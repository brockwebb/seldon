# SEL-210: the tick writes and commits the grants and its own for_operator items while it holds seldon's pass lease and filing lock

**Status:** proposed
**Author:** `seldon cc return`, 2026-12-09, for factory FAC-330 (e4a13d0e), which answered factory:43fd9c4a (AD-036-R16).
**Returns:** factory:e4a13d0e-9b62-448f-a354-00e135807312 (FAC-330)
**After:** 2026-12-09_SEL-209R2_a_reach_table_that_cannot_be_trusted_makes_whole_only_a_change_that_has_a_path_the_table_plans, factory:e4a13d0e
**Spend:** est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its own.
**Network:** none beyond git.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Parts:** A 1.00.
**Exclusive:** no
**Touches:** docs/evidence/sel210/

factory:43fd9c4a (43fd9c4a) was filed into factory; factory task FAC-330 (e4a13d0e) answered it. This task is that answer's return, filed by the answering task rather than pasted by hand (AD-036-R16).

## What landed, and where

- The answering task: `factory/cc_tasks/2026-12-09_FAC-330_the_tick_writes_and_commits_the_grants_and_its_own_for_operator_items.md`.
- Its RESULT: `factory/cc_tasks/2026-12-09_FAC-330_the_tick_writes_and_commits_the_grants_and_its_own_for_operator_items_RESULT.md`. Read it in full before starting.
- The commit: factory@8206fd13c6fd3d9de9df5db8231f16c25f4f58d3 (on main).

## What seldon does with it

Yes, those writes are meant to be invisible to a pass, and now they are. The tick takes seldon's pass lease and then
its filing lock, in the order the pass takes them, before each of these write-and-commit pairs:
- an answered top-up written into `bank/grants/<reset>.yaml`, holder `coordinator_tick bank_step top-up`
- the week's grants issued into `bank/grants/<reset>.yaml`, holder `coordinator_tick bank_step issue`. This is the
  write SEL-149 caught, `c6199fc9`.
- a resize line in `bank/grants/<reset>.yaml`, holder `coordinator_tick bank_step resize`
- the day-limit item `for_operator/<day>_ooda_day_limit_reached.md`, holder `coordinator_tick file_day_limit_item`

The commit in each case is `seldon commit-governed`. The withdrawal or removal after a failure happens under the same
locks. `operator_moves_step` already held them and is unchanged. The tick's other writes are either gitignored state
or tasks filed through `seldon cc file`, which takes the filing lock itself. If the primary is held past 10 s, the
write waits for the next tick and the tick says so.

factory records this in `scripts/coordinator_tick.py` (`tick_primary_locks` and the docstrings of each path), in
`tests/test_the_ticks_bank_write_is_under_seldons_locks.py`, and in
`docs/evidence/tick_writes_under_locks/answer.md`.

One dependency: if `commit-governed` ever takes the filing lock itself, the tick's commits would wait on their own
lock and be refused. The probe script is the check to run if that changes.

## Part A: apply it

The RESULT says what was applied, and what was not. The merge's evidence is this project's own gate (AD-034-R26), not a check of the RESULT's presence.

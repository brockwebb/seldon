# SEL-098: a project may opt in to optimistic dispatch, where undeclared tasks are decided at the merge on their measured write sets, and a kept branch holds what it wrote

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** factory OODA-173 (the coordinator's check-in), from SEL-093's RESULT and
`docs/design/AD-034_ADDENDUM_22_independence_is_validated_on_measured_write_sets_at_the_merge_and_a_precedes_edge_says_its_kind.md`
section 4 item 2. A report from projects in use (F-030 item 4): factory DN-012's 1,752 task-hours of waiting to launch.
**After:** 2026-12-02_SEL-097_a_precedes_edge_says_its_kind_and_a_writes_pair_is_held_apart_but_not_ordered
**Why:** SEL-093 measured that the planner held 96% of co-pending pairs apart, 80% of them needlessly, while only 6%
to 11% of pairs would conflict once ledgers merge by union, and that no prediction made before launch separates the
two. AD-034-R1 as amended, R45 and R46 (accepted by SEL-093) move the decision to the merge round, where the write set
is measured, behind an opt-in record with a baseline and a return rule. This task builds those rulings. It opts no
project in.
**Governing:** AD-034-R1 (amended), AD-034-R45, AD-034-R46; AD-037-R9 as amended (the opt-in record's form);
AD-034 section 6 (no re-gate without overlap); AD-038-R45 (a planted control for each limit).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.5M tokens. Basis: a config key refused at load against a record, a planner branch, a hold with a
bounded wait and its records in `_merge`, a status line and planted controls; above SEL-097's 1.0M because the merge
round changes.
**Network:** none
**Exclusive:** yes
**Parts:** A 0.4, B 0.6.
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: SEL-093's addendum is on seldon's main | check: sh -c "ls docs/design/AD-034_ADDENDUM_22_*.md" | at: launch

Glob and read every sibling `*SEL-098*ADDENDUM*.md`. Read first, in full: AD-034 ADDENDUM 22 (sections 1, 3, 4 and 5),
SEL-093's RESULT and `docs/evidence/sel093/write_sets.md`, AD-037 ADDENDUM 10 (R9's opt-in record), the comment above
`HEADER_EXCLUSIVE` in `seldon/core/dispatch.py`, `plan_launches`, and `_merge` in `seldon/commands/dispatch_worktree.py`.
SEL-097 (the `writes` edge) lands first; keep its planner rule intact.

## Part A: the opt-in and the launch rule

1. `dispatch.concurrency: declared|optimistic`, default `declared`. Refused at load as `optimistic` unless an accepted
   record anchored at AD-034-R45 names the project (R45), the refusal naming the missing record.
2. Under `optimistic`: an absent `Exclusive` header is not exclusive and declares no write set; `Exclusive: yes` still
   runs alone; a declared `Touches` still defers an overlapping declared candidate; two undeclared tasks are never
   held apart at launch.
3. `seldon dispatch status` prints the project's concurrency and, under `optimistic`, R45's reading (the share of
   finishes blocked `rebase_conflict` or `regate_red` on overlapping files, against the record's baseline).
4. Tests in `tests/test_sel098_optimistic_launch.py`: the load refusal without a record; two undeclared tasks launch
   together under `optimistic`; `declared` plans exactly as today (the serial transcript fixture is unchanged).

Acceptance:
- `check: python -m pytest tests/test_sel098_optimistic_launch.py -q` passes.

## Part B: the kept branch's hold (R46)

1. Under `optimistic`, a kept branch holds its measured write set (non-union paths changed since its fork) until it
   lands or is ended. Another task's merge round whose measured writes meet a held path waits, retried each round for
   at most `dispatch.kept_hold_s` (config; its default stated as unmeasured, as R46 says), then proceeds.
2. Records: `kept_hold_waited` (task, holder, paths) and `kept_hold_lapsed` (with the paths), so the first week
   measures `kept_hold_s`. The holding task's redrive goes first among launches.
3. Under `declared` none of this runs (R46).
4. Planted controls (AD-038-R45) in `tests/test_sel098_kept_hold.py`: a merge meeting a held path waits; it proceeds
   and records the lapse after `kept_hold_s`; a merge with no common path is not held; the redrive goes first.
5. The full suite passes (`python -m pytest tests/ -q`).

Acceptance:
- `check: python -m pytest tests/test_sel098_kept_hold.py -q` passes.

## What NOT to do

- Do not opt any project in (no R45 record, no `concurrency: optimistic` in any `seldon.yaml`): each project's opt-in
  is its own record with its own baseline.
- No `dispatch.resources` (AD-034-R49); no change to `max_parallel`.
- Desktop commits to main are not held (ADDENDUM 22 section 5).

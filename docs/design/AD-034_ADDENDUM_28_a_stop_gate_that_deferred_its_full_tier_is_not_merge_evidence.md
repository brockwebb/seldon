# AD-034 ADDENDUM 28: a Stop gate that deferred its full tier is not merge evidence

**Date:** 2026-12-04. **Status:** Accepted. Decided by the coordinator's ruling recorded in SEL-139
(`cc_tasks/2026-12-04_SEL-139_a_full_gate_of_main_completes_sel_112_113_115_116_and_closes_their_filings.md`, Part B),
authored by factory OODA-268 from SEL-132's RESULT ("Limits and observations", first item; "For the next check-in",
item 2). The operator may override it afterwards. Built by SEL-132
(`cc_tasks/2026-12-04_SEL-132_a_stop_gate_that_deferred_its_full_tier_is_not_merge_evidence_and_four_held_tasks_complete_on_a_full_gate.md`,
commit `06196850`), which recorded the narrowing only in its task file and in `gate_evidence`'s docstring, because its
`Touches` did not include `docs/design/`. This addendum puts it on the decision record; it changes no code.
**Amends:** AD-034-R26 (a branch merges only on recorded evidence that a gate passed for its tip). **Reads, does not
amend:** AD-034-R39 (what counts as a merge on a passing full gate), AD-034-R41 as amended by ADDENDUM 27 (only a full
gate completes a held task), AD-034 ADDENDUM 12 (the gate runs what a change touched, and the whole suite only at
declared points).
**Code:** `seldon/commands/dispatch_worktree.py` (`DEFERRED_TO_MERGE_ROUND`, `deferred_full_tier`,
`stop_gate_record`, `gate_evidence`, `_r26_evidence`, and `_merge`'s `owes_full`); `seldon/core/gate_plan.py`
(`full_pass_evidence`, called and not copied); `seldon/commands/dispatch_stations.py` (`_stop_gate_plan`, which
writes `gate: {tier: full, deferred: merge_round}` on the `stop_gate` event).
**Tests:** `tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py` (14: 8 `gate_evidence` cases, 3 merge-round
passes in the dispatch scaffold, 3 return-lookup cases), red first in `docs/evidence/sel132/red_before_fix.txt`.

## 1. Why

The Stop hook does not run a full plan. When the change set needs one, it records the plan on the `stop_gate` event as
`gate: {tier: full, deferred: merge_round}`: the full gate is the merge round's to run. R26 as worded admitted "a Stop
gate that ran and passed an evidential check" as merge evidence, and the finish's Stop-gate reading copies only the
verdict and the check counts, not the plan. So the round accepted the Stop gate's own scoped checks and merged with no
full gate at all. SEL-112 (`779cb8ea`), SEL-113 (`bcf5535e`), SEL-115 (`a141d203`) and SEL-116 (`98d674f6`) all merged
this way (`docs/evidence/sel132/completions.md`), and R41 then refused their completion `blocked_ungated`, correctly,
because none of those merges was a full gate. The plan said a full gate was owed; R26 let the round skip the debt.

## 2. Prior art

- **Guard conditions on transitions** (Harel, "Statecharts: a visual formalism for complex systems", *Science of
  Computer Programming* 8, 1987; UML and SysML v2 statecharts): the transition into `merged` fires only when its guard
  holds. The guard here reads the obligation the earlier state recorded (the deferred full tier); a guard that ignores
  a recorded precondition is not a guard on it.
- **Restart reads the commit record** (Gray and Reuter, *Transaction Processing: Concepts and Techniques*, 1993,
  ch. 9 and 10): what was durably logged is what binds. The `stop_gate` event is that record for the plan, so the
  round reads it by the id the finish's reading names (`stop_gate.event_id`, SEL-072) rather than inferring the tier
  from the copied counts.
- **The one definition** that R39 and R41 already read of a passing full gate of the tip (`gate_plan.full_pass_evidence`, SEL-055,
  SEL-062 F-19, SEL-125). R26 adopts it unchanged for this case rather than writing a third.

## 3. Ruling

AD-034-R26 is amended (record `seldon:AD-034-R26`, an amend event). <a id="AD-034-R26-SEL-139"></a>Amendment 28.1:
when the `stop_gate` event that a finish's Stop-gate reading names recorded its plan as `tier: full` and
`deferred: merge_round`, the only merge evidence for that branch is evidence `gate_plan.full_pass_evidence` admits (a
full `merge_gate` or `regate` that read ok, a full `gate_run`, or a declared pass record not scoped by `tree_paths`).
The Stop gate's own checks, a scoped re-gate and a kept branch's regate are not evidence for it. The merge round runs
both its re-gate and its evidence gate with `full=True` (`gate_plan.plan(full=True)`, reason `requested: --full`) and
merges on that gate's `gate_run`, or blocks the task `regate_red`; a green evidence gate that is still not full is
blocked `ungated` before main moves. A Stop gate that deferred nothing (no plan, a scoped plan, a full plan not
deferred, or a reading with no `event_id`) is read as R26 read it before. R26 is not widened for any source.

## 4. What it does not do

- It rewrites no recorded finish. The four merges above stay recorded on `stop_gate` evidence; they complete once a
  full gate of main's tip passes (R41's second exit, `gate_plan.completion_evidence`), which SEL-139 Part A runs, or by
  the operator's `--ungated`.
- It does not change R41's "only a full gate", the Stop hook's planner, or what a Stop gate that deferred nothing
  counts as.
- SEL-132's other change (a superseded return is not counted by `returns.find_return`) is AD-036-R17's lookup, not
  R26, and is not amended here.

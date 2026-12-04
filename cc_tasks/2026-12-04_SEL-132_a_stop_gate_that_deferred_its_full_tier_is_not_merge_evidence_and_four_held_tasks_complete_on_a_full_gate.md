# SEL-132: a Stop gate that deferred its full tier to the merge round is not merge evidence, and SEL-112, SEL-113, SEL-115 and SEL-116 are completed on a full gate

**Status:** proposed
**Author:** factory OODA-250 (the coordinator's check-in), 2026-12-04, from SEL-125's RESULT, "Limits and observations" first and second items and "For the next check-in" items 1 to 3.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Governing:** AD-034-R41 as amended by ADDENDUM 27 (only a full gate completes a held task; F-03); AD-034-R26 (merge evidence); AD-034-R39 (`full_pass_evidence` in `seldon/core/gate_plan.py`, SEL-125); AD-036-R17 (a return closes its filing).
**Prior art:** SEL-125's reading of R39 and R41 (a gate scoped narrower than the tree is not a full gate); guard conditions on transitions (Harel 1987, statecharts: a transition fires only when its guard holds); Gray and Reuter, Transaction Processing (restart reads the commit record, not the intent to write one).
**Model:** primary
**Spend:** est. 0.6M tokens. Basis: SEL-125 (the same evidence readers, a test file, a full suite run and five completions) measured 163k against a 0.5M estimate; this adds one rule, a merge-round path and the return lookup.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: merge evidence and completion).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/core/returns.py, tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py, docs/evidence/sel132/
**Parts:** A 1.

**Failure class:** paths:seldon:seldon/commands/dispatch_worktree.py | seen before: 4 (seldon:SEL-047, seldon:SEL-074, seldon:SEL-075, seldon:SEL-078) | cause: `gate_evidence` accepts a passing Stop gate with an evidential check as R26 merge evidence even when that Stop gate's own plan recorded `gate: {tier: full, deferred: merge_round}`, so the merge round merged without the full gate it was deferred to and R41 cannot complete the task (record: seldon/commands/dispatch_worktree.py:1677; SEL-112's `stop_gate` event 1d46f5d1) | change: removes the cause

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
Read first: SEL-125's RESULT (all of it, especially "Part B" and "Limits and observations"); `gate_evidence` in
`seldon/commands/dispatch_worktree.py` (near line 1677) and the merge round that calls it; `full_pass_evidence` and
`_merged_on_full_pass` in `seldon/core/gate_plan.py`; `merged_finish` in `seldon/core/completion_gate.py`; the return
lookup that refuses `return_unfiled: 2 files return this task` (if it is not in `seldon/core/returns.py`, name the
file it is in, and change it there).

The coordinator's ruling on SEL-125's question 3, recorded here (the operator overrides afterwards): **no.** A Stop
gate whose own plan deferred a full tier to the merge round is not merge evidence. The plan said a full gate was
required; the merge round runs it (a full `gate_run` of the tip) and merges on that, or blocks. Accepting the Stop
gate there is why SEL-112, SEL-113, SEL-115 and SEL-116 merged and cannot complete under R41.

## Part A: the merge round runs the deferred full gate, and the four held tasks complete

1. Test first, in `tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py`: a finish whose `stop_gate`
   records `gate.tier == "full"` and `gate.deferred == "merge_round"` is not accepted by `gate_evidence` as merge
   evidence; the merge round runs the full gate and merges on its `gate_run` when it passes, or blocks when it fails;
   a Stop gate that deferred nothing is read as before (R26 unchanged). Record the red run in
   `docs/evidence/sel132/red_before_fix.txt`.
2. Change `gate_evidence` and the merge round so the tests pass. Do not copy the full-gate predicate: call
   `full_pass_evidence`.
3. The duplicate returns: FAC-241 and FAC-243 are superseded in factory by FAC-241R and FAC-243R. Read whether the
   return lookup still counts a superseded return. If it does, make it skip a superseded return task (a test in the
   same file), so `return_unfiled: 2 files return this task` no longer refuses SEL-112 and SEL-115.
4. Run the full suite as SEL-125 did and record its tail in `docs/evidence/sel132/full_suite.txt`.
5. With this branch's code, run `seldon cc complete` on SEL-113 (`a0f91444`), SEL-116 (`6852ac41`), SEL-112
   (`d0cedd1b`) and SEL-115 (`c22be401`), then `seldon cc return` on each one completed. A task whose merge evidence
   is still not a full gate stays refused: record the refusal and its reason; do not use `--ungated`. Write every
   command and its output to `docs/evidence/sel132/completions.md`. For any still refused, say in the RESULT what
   full gate of `main` containing its merge commit would admit it.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py tests/test_sel125_r41_reads_a_merged_finish.py -q -p no:cacheprovider` passes.
- `check: test -f docs/evidence/sel132/completions.md` passes.

## What NOT to do

- Do not use `--ungated`, redrive anything, or change R41's "only a full gate".
- Do not edit factory's files; FAC-241 and FAC-243 are already superseded there.
- Do not widen R26 for any other evidence source.

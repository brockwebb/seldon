# Filing from factory: a Stop gate that recorded no gate plan lets one narrow check stand in for the project's gate command, and factory's main went red on a test that check did not run

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory OODA-301 (`fa414a1f`), the coordinator's check-in, judging OODA-300's `merge_blocked: regate_red`. Every line below is read from factory's event store (`seldon_events.jsonl`), its gate log, and seldon's code at `252a2363`; what was not read is said.
**Spend:** est. 0.6M tokens. Basis: a rule change in one function with its test, the size of SEL-132.
**Network:** none
**Failure class:** kind:merge_blocked:regate_red | seen before: 33 in 28 tasks (factory:OODA-300 the latest; seldon:SEL-147 the one fix) | cause: `gate_evidence` returns a passing Stop gate with at least one evidential check as merge evidence whenever the Stop gate recorded no gate plan, so the merge round does not run the project's `gate_command`, and a change that breaks a test outside that check merges onto main (record: seldon/commands/dispatch_worktree.py:1828-1837 at 252a2363; factory seldon_events.jsonl stop_gate f223f3a7 and FAC-274's dispatch_finished) | change: removes the cause | sfv: unclassed

This adds to SEL-132 and to factory's filing of 2026-12-02 ("two ways a gate pass stopped covering what merged", its
item 3). SEL-132 answered the case where the Stop gate recorded `gate: {tier: full, deferred: merge_round}`. This is the
case where the Stop gate recorded no `gate` key at all.

## What factory saw

1. **FAC-274 (`32d43e83`) merged at 2026-12-05T06:53:42Z on its Stop gate alone.** Its `dispatch_finished` records
   `merge: {regated: false, gate: null, gate_evidence: {source: stop_gate, checks_run: 4, checks_evidential: 1,
   event_id: f223f3a7}}`. Stop gate `f223f3a7` ran `test -f docs/evidence/fac274/cases.yaml`, a `grep -q`, and
   `pytest tests/test_fac274_replay.py`, and its payload carries no `gate` key: no plan, no tier, nothing deferred. No
   `gate_run` with `call_site: merge_gate` exists for the task.
2. **FAC-274 added `scripts/fac274_replay.py` and no README row**, which `tests/test_fac72.py::test_f19_...` refuses.
   Main has been red there since that merge. Reproduced on main `7b455704`: `1 failed, 8 passed`.
3. **The next full gate found it.** OODA-300 (`a65b9577`), whose branch changed one file (its own RESULT), ran
   factory's gate command at 07:11:09Z (gate_run `667b45f7`, tier full, 2,356 tests, 449 s) and was blocked
   `regate_red` on `tests/test_fac72.py` alone. FAC-271, FAC-272, FAC-273 and FAC-275R merged the same day the same
   way (`gate: null`, `source: stop_gate`); they happened not to break another file.
4. **Factory's `seldon.yaml` says the opposite of what happened.** Its `dispatch.gate_command` comment: "no
   `dispatch.gate.slices` is declared, deliberately. Without slices every factory merge, lane (OODA) merges included,
   runs this whole suite and seldon schedules no full run on main." So the project believes every merge runs the
   suite, and nothing runs it on main either. A build task's own narrow check is then the only gate between it and
   main, and the first lane merge after it pays for the red.

## What factory asks

- When the Stop gate recorded no plan, a passing Stop gate's checks should not stand in for a declared
  `gate_command`: run the project's gate in the merge round (or the plan the slices give), as SEL-132 does for a
  deferred full tier. A project with no `gate_command` keeps today's rule (an evidential check is the only evidence
  there is).
- Or, if a Stop gate's evidential checks are meant to be enough, say so in AD-034-R26 and have `seldon verify` warn a
  project whose `gate_command` comment or slices say otherwise, and schedule the full run on main that R33 gives a
  sliced project.

Factory's own side is filed as factory FAC-277 (the README row). Factory does not redrive OODA-300 until that lands.

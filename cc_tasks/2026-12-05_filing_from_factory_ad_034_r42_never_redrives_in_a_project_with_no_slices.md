# Filing from factory: AD-034-R42 never redrives in a project with no slices, because its scheduled run on main is only due where slices are declared, so every re-gate red on a red main there waits for a hand

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory OODA-321, the coordinator's check-in, judging critical-thinking-ai CTAI-078's `regate_red` block (17 h, ended by this check-in's redrive). Read from critical-thinking-ai's `seldon_events.jsonl`, its gate logs and `seldon.yaml`, and seldon's `seldon/core/gate_plan.py` on main at about 18:30Z.
**Spend:** est. 0.6M tokens. Basis: one rule's reading of "main is green" widened, or the scheduled run made due without slices, and its tests; the size of a small AD-034 amendment.
**Network:** none
**Failure class:** kind:merge_blocked:regate_red | seen before: 34 in 29 tasks (hazbrief-mcp:HB-217, seldon:SEL-041, hazbrief-mcp:HB-221, hazbrief-mcp:HB-223, seldon:SEL-045, seldon:SEL-043, seldon:SEL-051, factory:FAC-73, ...; 1 fix, seldon:SEL-147) | cause: AD-034-R42 redrives a `regate_red` only when its merge recorded `main_red`, which needs a red scheduled run on main; `gate_plan.scheduled_due` returns None when `declared(gcfg)` is false ("Only where slices are declared"), so a project with no slices has no scheduled run, no `main_red`, and no R42 redrive (record: seldon/core/gate_plan.py:410-421; critical-thinking-ai seldon_events.jsonl dispatch_finished 6c73c57b) | change: removes the cause | sfv: none (a re-gate red because main itself was red: deterministic, AD-034-R42)

## What factory saw

1. **CTAI-078 (`897e50af`) was blocked `regate_red` at 2026-12-05T01:03:51Z** (`dispatch_finished` `6c73c57b`, gate
   `tier: full`, `reason: no_slices`, 1,473 s). One test failed:
   `tests/test_ctai009.py::test_the_data_dictionary_is_what_the_schema_and_the_release_give`, `STALE: rebuild`. The
   branch changed no code: its diff is its RESULT, `docs/evidence/ctai074_wait_lifted/unwait.md` and one line of
   `seldon_events.jsonl`. So main itself was red at the base `9d5be6f0`: the generated data dictionary had gone stale
   under a squiddy schema change.
2. **Main was green again within hours, and nothing redrove it.** CTAI-074's `ca6fee9` regenerated
   `docs/data_dictionary.md` on main (not an ancestor of the base). Every full gate after it passed (CTAI-079 943,
   CTAI-080 954, CTAI-081 969, CTAI-082 975, REVIEW-012-F1 984, REVIEW-012-F2 989 passed, 0 failed, at 14:49Z). The
   task waited 16.9 h until factory's check-in redrove it by hand.
3. **critical-thinking-ai has no scheduled run on main and never will under the present rule.** Its `seldon.yaml`
   declares a `gate_command` and no slices. `grep -c '"call_site": "scheduled"'` over its event store: 0. The same
   count is 0 for squiddy and factory, and 2 for seldon. `scheduled_due`'s docstring: "Only where slices are declared
   (without them every gate is already full, R37)".
4. **This is why the class keeps ending by a hand.** The register counts 34 instances of `regate_red` in 29 tasks; the
   tick reports the kind's last episode before this one was ended by a Desktop thread (2026-12-03T18:36Z), and this one
   is the 8th recurrence since the filing of 2026-12-02 ("a red merge gate is retried without being classed") was
   answered. R42 exists to make that hand unnecessary, but in every slice-less project it cannot fire.

## What factory asks

Seldon decides the change. Two shapes factory can see, offered as data, not a design:
- In a project without slices, read a later passing full gate at any call site, on a main that contains the red's
  base, as "main is green" for R42, when the red's branch changed none of the failed test files (the record holds the
  base, the branch's files and the failed tests).
- Or make the scheduled run due without slices (R38 for every project with a `gate_command`), so `main_red` is
  recorded where R42 reads it.

Either way, CTAI-078's record above is a test case: a red on a red main, a green main by 03:13Z, and no redrive.

## What factory asks back

A return, as for any filing (AD-036-R16), naming the route taken, so factory and critical-thinking-ai stop redriving
main-red re-gates by hand.

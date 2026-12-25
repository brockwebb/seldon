# SEL-300: the test that holds parallel dispatch at one reads each project's own opt-in record

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-25. **Authored by:** factory OODA-586 (the coordinator's check-in), from SEL-290's RESULT and seldon's code at `69b6b2c2`.
**Governing:** AD-037-R9 as amended by AD-037 ADDENDUM 10 (a project runs above one lane while an accepted record anchored at R9 names it and states its baseline).
**Prior art:** internal: `seldon/core/qc.py` `parallel_records` (SEL-113) is how the dispatcher reads a project's opt-in; the test should read the same way. No external search was made: nothing is designed.
**Failure class:** tests/test_dispatch_parallel_held.py | seen before: first | cause: the test looks for every project's opt-in in seldon's register only, and factory's and critical-thinking-ai's records are in their own registers (record: tests/test_dispatch_parallel_held.py:69) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: a test of the dispatcher's settings).
**Model:** primary
**Spend:** est. 0.15M tokens. A reading, not a stop. Basis: one test changed, no product code; under the build class's median actual of 178k.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** tests/test_dispatch_parallel_held.py, docs/evidence/parallel_held_reader/
**Premises:**
- premise: the dispatcher's reader of a project's opt-in exists | check: grep -q "def parallel_records" seldon/core/qc.py

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill. A file outside Touches that the work needs is named in the RESULT.

## Why, in plain words

`test_every_dispatch_block_in_the_portfolio_is_held_at_one` fails on main. SEL-290 read that as "factory and critical-thinking-ai run two lanes with no accepted
record" and filed nothing. The records exist, both accepted, both with a baseline:

- `factory:F-083`, `docs/decisions/register/00155_factory-f-083_supersede.yaml` in factory;
- `critical-thinking-ai:CTAI-179-OPT-IN`, `docs/decisions/register/00012_critical-thinking-ai-ctai-179-opt-in_accept.yaml` in critical-thinking-ai.

This check-in ran the test at 2026-12-25T11Z: 1 failed, 8 passed. It also ran `qc.parallel_opted_in` on both projects: True for both. So the dispatcher is right and
the test is wrong: it builds its readings from `u.scope_repos()` of seldon's register, which is seldon alone.

## Part A: the test reads what the dispatcher reads

1. Reproduce the failure; keep it in `docs/evidence/parallel_held_reader/red.txt`.
2. For each file in the portfolio, take the readings from `qc.parallel_records(<that project>, <its config>)`, seldon's own tree included. Keep the planted
   `max_parallel: 2` with no record: it must still be a finding.
3. Add a case on made-up repositories: one with its record in its own register is no finding, and the same one without the record is.
4. Decide whether a test that reads other projects' live settings belongs in seldon's merge gate. A setting changed in factory turned it red here with no change in
   seldon. The dispatcher already records `parallel_held_to_one` when an opt-in does not count (SEL-113). Keep the live reading only if you can say
   what it catches that this record does not. Write the choice and its reason in the RESULT.
5. Change no product code, no register and no project's `max_parallel`.

Acceptance:
- `check: python -m pytest tests/test_dispatch_parallel_held.py -q` passes.

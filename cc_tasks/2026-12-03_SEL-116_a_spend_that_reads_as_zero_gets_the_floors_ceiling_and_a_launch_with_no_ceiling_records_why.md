# SEL-116: a Spend that reads as zero gets the floor's ceiling, and a launch with no ceiling records why

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03. **Authored by:** factory OODA-209 (the coordinator's check-in), filing SEL-105's ruling on filing `56b7439a`, which SEL-105 ruled fix and left open for the next check-in (four-task limit).
**Answers:** seldon:2026-12-01_filing_from_factory_a_spend_that_reads_as_zero_launches_with_no_ceiling
**Filing answered:** `56b7439a`, `cc_tasks/2026-12-01_filing_from_factory_a_spend_that_reads_as_zero_launches_with_no_ceiling.md`.
**Governing:** SEL-105's ruling on filing 5 (`docs/evidence/sel105/rulings.md`, section "Filing 5, `56b7439a`"), which is this task's design; QC-002 (a strict count outranks `zero`); factory CLAUDE.md section 3 (the spend ceiling is the `Spend` estimate times 1.2) and section 2 (the spend ceiling is a stop kept in code). Prior art: fail-safe defaults (Saltzer and Schroeder 1975): an absent or unreadable limit must not mean no limit.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.3M tokens. Basis: SEL-105's expected Spend for this filing ("0.3M or less"); the build reference class it cites (377 tasks, actual median 226k, 80th percentile 351k); one function's condition, one record field, and their tests.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/stations.py, seldon/core/dispatch.py, seldon/commands/dispatch.py, tests/test_sel116_zero_spend_ceiling.py

Read first: SEL-105's ruling on filing 5, the filing, `stations.spend_ceiling` and both of its callers (the Stop gate
and the dispatcher's hard stop), and `dispatch.spend_tokens`. Glob and read every sibling `*SEL-116*ADDENDUM*.md`.

## Part A: the ceiling for a zero and the record of its absence

1. Write the test first (`tests/test_sel116_zero_spend_ceiling.py`) and see it fail: an estimate of 0 with a
   measured floor gets the ceiling `max(0, floor) × factor`, the same formula the floor already binds by; an estimate
   of `None` with no floor gets no ceiling and the launch record and the `stop_gate` record carry `ceiling_absent`
   with its reason; an ordinary estimate is unchanged.
2. Change `spend_ceiling`'s condition from falsy to `estimate is None`, and write `ceiling_absent` where the ruling
   says. Keep the factor from config.

Acceptance:
- `check: /opt/anaconda3/bin/python -m pytest tests/ -q -p no:cacheprovider -k "sel116 or spend_ceiling or stop_gate"` passes.

## What NOT to do

- Do not change the factor or any floor.
- Do not answer filings `2aa30e8a` or `0ce7f383`.
- Nothing is asked of the operator; write no `for_operator` item.

# SEL-301: one closed task without a closing time no longer hides the line that says what is moving

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-25. **Authored by:** factory OODA-586 (the coordinator's check-in), from arnold's task `3b7d5db6` (its Findings, last line) and seldon's code at `69b6b2c2`.
**Governing:** TRIAGE-001 rule 4 and Part B (the "Moving" line and its counting rules, in `seldon/core/moving.py`); AD-028 (the open states come from the domain's state machine).
**Prior art:** internal: `seldon/core/qc.py` `parallel_baseline` leaves an unreadable time out of its sample and does not read it as zero. No external search was made: nothing is designed.
**Failure class:** none (no class holds seldon/core/moving.py) | seen before: first | cause: `moving_counts` raises on the first closed task with neither `completed_at` nor `updated_at`, and `seldon go` then prints no count at all (record: seldon/core/moving.py:85) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the status line).
**Model:** primary
**Spend:** est. 0.15M tokens. A reading, not a stop. Basis: one function and its test file; under the build class's median actual of 178k.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/moving.py, tests/test_moving.py, docs/evidence/moving_line_undated/
**Premises:**
- premise: a closed task with no time still stops the count | check: grep -q "has neither completed_at nor updated_at" seldon/core/moving.py

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill. A file outside Touches that the work needs is named in the RESULT.

## Why, in plain words

In arnold, the first line of `seldon go` is `Moving: unavailable (ValueError: closed ResearchTask 14a1d5ae-... has neither completed_at nor updated_at)`. I ran it at
2026-12-25T11Z and saw it. That task closed in June: arnold's event store holds the move to `completed` at 2026-06-12T00:22:45Z. Its graph node has no time. So one
old record hides the four numbers for the whole project.

## Part A: count what can be counted, and say what could not

1. Count, read only, the closed tasks with neither time in each registered repository's graph. Write it to `docs/evidence/moving_line_undated/count.md`.
2. Test first, in `tests/test_moving.py`; keep the red run beside the count. A closed task with no time does not stop the line: the other counts are right, and the
   line says how many closed tasks have no closing time. It is never counted as closed this week and never dropped in silence. A time that is there but
   unreadable is a different fault; say in the RESULT whether it still stops the line, and why. Say what happens to any existing test that expects the error.
3. Make the change. With no such task the line reads exactly as today. Check who else reads the counts or the line (`seldon go --json`, `seldon status`, the
   MCP `seldon_go`).
4. Do not write a time onto any task in any graph. Say in the RESULT how the node came to have none, if the record shows it, and whether a new task can still end up so.
5. Run the tests the change touches and keep the green run.

Acceptance:
- `check: python -m pytest tests/test_moving.py -q` passes.

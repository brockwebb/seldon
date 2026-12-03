# SEL-118: the secondary_sweep fallback prompt carries AD-020-R1's prediction lens

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03. **Authored by:** factory OODA-220 (the coordinator's check-in), from SEL-109's RESULT section "A gap found, recorded, not fixed".
**Governing:** AD-020-R1 (`docs/design/AD-020_ADDENDUM_01_the_review_reports_where_the_reader_commits_to_a_prediction_before_being_told.md`: a `[prediction]` lens question in the Tier 3 Secondary Lens Sweep, reported, never blocking); AD-033-R6 (a register record names a consumer only when one reads it). Answers Issue `8adc41a5-61d8-424e-a567-c98898b1df2c`.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.2M tokens. Basis: SEL-109, the ruling this carries out, cost 108,082 tokens; this is one prompt string, one test and one register field.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/audit_dispatch.py, tests/test_mcp_audit.py, docs/decisions/register/pending/
**Premises:**
- premise: AD-020-R1 is on main | check: test -f docs/design/AD-020_ADDENDUM_01_the_review_reports_where_the_reader_commits_to_a_prediction_before_being_told.md

Glob and read every sibling `*SEL-118*ADDENDUM*.md`.

## Why

SEL-109 added AD-020-R1, a reported `[prediction]` lens question in the Tier 3 sweep. The sweep's only machine
carrier is the built-in `secondary_sweep` prompt in `seldon/commands/audit_dispatch.py` `_system_prompt_for` (about
line 100), used by the `seldon_audit` MCP tool and `audit-dispatch`. It still lists only narrative, clarity, visual
and motivation, so the ruling has no consumer, and its register record says `review_only: none` for that reason.

## Part A: the lens in the prompt, and its consumer named

1. Read AD-020, AD-020-R1, SEL-109's RESULT, `_system_prompt_for` and `tests/test_mcp_audit.py`.
2. Test first: a test in `tests/test_mcp_audit.py` that `_system_prompt_for("secondary_sweep")` asks the
   `[prediction]` lens question in AD-020-R1's words (where the reader is asked to commit to a prediction before
   being told) and keeps it reported, not blocking. See it fail on main.
3. Add the lens to the prompt, in AD-020-R1's wording, keeping the four existing lenses.
4. If AD-020-R1's register record says `review_only: none` because no consumer read it, record the consumer now
   (`seldon/commands/audit_dispatch.py` `_system_prompt_for`) in the form AD-033-R6 uses, through `seldon decision`,
   not by editing a numbered record by hand. Close Issue `8adc41a5` with this task's id.
5. Write `cc_tasks/2026-12-03_SEL-118_the_secondary_sweep_fallback_prompt_carries_ad020r1s_prediction_lens_RESULT.md`.

**Not to do:** no new gate or tier (AD-037-R4); no change to any other gate's prompt; no edit to AD-020's base note.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_mcp_audit.py -q -p no:cacheprovider` passes.
- `check: test -f cc_tasks/2026-12-03_SEL-118_the_secondary_sweep_fallback_prompt_carries_ad020r1s_prediction_lens_RESULT.md` passes.

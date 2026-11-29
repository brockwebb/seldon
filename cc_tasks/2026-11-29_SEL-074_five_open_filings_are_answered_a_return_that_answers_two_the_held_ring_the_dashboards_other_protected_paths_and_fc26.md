# SEL-074: five open filings are answered: a return that answers two filings, the held ring, the dashboard's `other`, the protected-paths check, and FC-26 against the operator's root-cause-first decision

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-11-29. **Authored by:** the factory coordinator (factory FAC-110; F-044, DN-003). Reports from projects in use (F-030 item 4).
**After:** 73ad8c5b
**What is known before this starts (nothing re-measured by the coordinator).** Read each filing in full first:
- `d1a92cfa`: `cc_tasks/2026-11-29_filing_from_aacps_ai_policy_a_task_that_answers_two_filings_can_return.md`
- `b5456536`: `cc_tasks/2026-11-29_filing_from_factory_the_held_ring_reached_the_operator_for_a_finished_coordinator_check_in.md`
- `4d672464`: `cc_tasks/2026-11-29_filing_from_factory_the_observability_dashboard_puts_every_worktree_session_under_other.md`
- `029f48fe`: `cc_tasks/2026-11-29_filing_from_factory_seldon_verify_s_protected_paths_check_is_never_run.md`
- `993778c4`: `cc_tasks/2026-11-29_filing_from_factory_fc26_says_a_lesson_closes_only_as_a_gate_the_operator_decided_root_cause_first.md`. AD-032 FC-26 is `proposed` in the register (seq 80 and 176). The operator's decision, recorded as factory F-052, is that the root cause is fixed first and a gate is built only where it is required. Answer this filing in the register: amend, supersede or withdraw FC-26, and record which. Change no code for it unless a consumer of FC-26 (`seldon/core/qc.py`, the FC-29 item (4) wording) has to follow.
**Governing:** factory F-052; seldon AD-032; AD-036-R16/R17 (returns); AD-038-R49 (protected paths); AD-024 (the dashboard). A fix that needs a decision none holds gets an addendum with prior art and a register record, and is not built here.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.0M tokens. Basis: SEL-065 and SEL-066 answered seven filings each. Reference class (factory `scripts/estimate.py --from-state`, 2026-11-29): build: 255 tasks, median 245k actual, 80th percentile 416k, template 550k.
**Parts:** A 0.6, B 0.4.
**Network:** none
**Exclusive:** yes (shared dispatcher and verify code)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: the FC-26 filing is on main | check: test -f cc_tasks/2026-11-29_filing_from_factory_fc26_says_a_lesson_closes_only_as_a_gate_the_operator_decided_root_cause_first.md

Glob and read every sibling `*five_open_filings_are_answered_a_return_that_answers_two*ADDENDUM*.md`.

## Part A: the four code filings

Answer `d1a92cfa`, `b5456536`, `4d672464` and `029f48fe`. Each fix gets a test that fails first. File each reporter's
return (`seldon cc return`). Once `d1a92cfa` is fixed, one return can close both filings it answers. Use it for
aacps-ai-policy's grant-premise filing, which AP-10 answered but could not close.

Acceptance:
- `check: sh -c "grep -q 'd1a92cfa' cc_tasks/*five_open_filings_are_answered_a_return_that_answers_two*_RESULT.md"` passes.

## Part B: FC-26

Answer `993778c4` in the register, as above. Write `## For the consumer` naming what factory's F-047 and FAC-StRS-076
now read.

Acceptance:
- `check: sh -c "grep -q 'FC-26' cc_tasks/*five_open_filings_are_answered_a_return_that_answers_two*_RESULT.md"` passes.
- `check: sh -c "grep -q '^## For the consumer' cc_tasks/*five_open_filings_are_answered_a_return_that_answers_two*_RESULT.md"` passes.

## What not to do

- No FUTURE item, and no SPEC-001 or secrets-standard work (F-030 item 4).
- Write no parallel opt-in record. That needs AD-037-R9's measured demand, which is not measured here.

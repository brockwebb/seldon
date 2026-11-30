# SEL-075: AD-037-R9's demand condition is ruled on, against the operator's words on parallel work and what was measured

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-11-30. **Authored by:** the factory coordinator (Desktop thread FCT-10; F-044, DN-003). A report from a project in use (F-030 item 4).
**After:** 247c3b91
**What is known before this starts (nothing re-measured by the coordinator).** Read the filing in full first:
- `195f99d3`: `cc_tasks/2026-11-30_filing_from_factory_ad037_r9s_demand_condition_cannot_be_met_where_queues_are_refilled_daily.md`. It reports that R9's demand condition measured 0 of 173 tasks over 24 hours, that R9's first reason (the weekly budget binds) has reversed under the operator's decision that the week's allowance is used in full, that its fourth reason closed with SEL-068, and that its second reason (disk) holds today.
- AD-037-R9 says of its own threshold: "No measured basis."
- SEL-068's RESULT, "Open": an accepted record anchored at AD-037-R9 that names a project takes effect for it.
**Governing:** AD-037 (R9); AD-034 (§6, Touches and the merge); AD-038-R4 and AD-037-R25 (session records reach the primary); factory DN-009-D5 and FAC-StRS-077 (the operator's words). A ruling that needs a decision none holds gets an addendum with prior art and a register record.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: a register ruling with an addendum and its prior-art receipts, and code only if the ruling needs it. Reference class (factory `scripts/estimate.py --from-state`, 2026-11-29): build: 255 tasks, median 245k actual, 80th percentile 416k, template 550k; raised because an addendum's prior-art arms have run long here.
**Parts:** A 0.6, B 0.4.
**Network:** none
**Exclusive:** yes (the dispatcher's parallel reading and the register)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: the R9 filing is on main | check: test -f cc_tasks/2026-11-30_filing_from_factory_ad037_r9s_demand_condition_cannot_be_met_where_queues_are_refilled_daily.md

Glob and read every sibling `*ad037_r9s_demand_condition_is_ruled_on*ADDENDUM*.md`.

## Part A: the ruling

1. Read AD-037 §3 R9 and its four reasons, AD-034 §6 and every later AD-034 addendum that bears on Touches, lanes or the merge's re-gate, SEL-068's RESULT, and the filing.
2. For each of R9's four reasons, say from seldon's own record and code whether it holds today: the budget, the disk (including what the dispatcher's disk preflight checks and whether it counts worktrees already on the volume), Touches and semantic conflicts, the blind time.
3. Rule on the demand condition in the register: keep, amend or supersede, with the reason. The ruling is seldon's, from its whole view. The operator's words are in the filing and are the need it answers; they do not say what the condition becomes.
4. If the ruling changes what a project measures or writes to opt in, say exactly what, and what `max_parallel` a first opt-in supports and why.
5. Prior art for the addendum: the internal arm across the registered repositories, and the library arm. Factory-kg holds CAID (arXiv 2603.21489) and CooperBench, read by factory FAC-98 (`factory/cc_tasks/2026-11-29_FAC-98_..._RESULT.md`); cite a passage only from held text.

Acceptance:
- `check: sh -c "grep -q 'AD-037-R9' cc_tasks/*ad037_r9s_demand_condition_is_ruled_on*_RESULT.md"` passes.

## Part B: what the ruling needs, and the return

1. Build only what the ruling needs (for example what `seldon dispatch status` prints, or how `parallel_opt_ins` reads a record), each change with a test that fails first. If the ruling keeps R9 as written, build nothing.
2. File the return to factory (`seldon cc return`), answering `195f99d3`. Write `## For the consumer` saying, in order: whether a project may opt in now; what it measures first; the record it writes; and what it should watch after opting in.

Acceptance:
- `check: sh -c "grep -q '^## For the consumer' cc_tasks/*ad037_r9s_demand_condition_is_ruled_on*_RESULT.md"` passes.
- `check: sh -c "grep -q '195f99d3' cc_tasks/*ad037_r9s_demand_condition_is_ruled_on*_RESULT.md"` passes.

## What not to do

- Write no parallel opt-in record for any project. Each project writes its own after the ruling.
- Change no project's `max_parallel`.
- No FUTURE item, and no SPEC-001 or secrets-standard work (F-030 item 4).

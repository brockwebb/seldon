# SEL-067: seldon declares its grant premise and its review, places the 14 things the operator said, and answers ai-readiness-kg's three CLI defects

**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-11-29. **Authored by:** the factory coordinator (factory FAC-85; F-044, DN-003). Reports from projects in use (factory F-030 item 4). ai-readiness-kg is under the operator's hold (its dispatcher's stop file, F-026): it is read by path and never written, and nothing here is filed into it.
**After:** a91b2ef7
**What is known before this starts (nothing re-measured by the coordinator).** Read each in full first:
- factory `7b556bc3`: `cc_tasks/2026-11-27_filing_from_factory_declare_the_grant_premise_in_seldons_dispatch_block.md` (one `dispatch.premises` item; squiddy did the same in SQ-155 Part A)
- factory `622120f9`: `cc_tasks/2026-11-28_filing_from_factory_declare_review_so_merged_code_is_reviewed_by_a_session_that_did_not_write_it.md`
- factory `cdfa601d`: `cc_tasks/2026-11-27_filing_from_factory_fac62_what_the_operator_said_here_that_nothing_cites.md` (14 statements; each gets a place: a need's source, a decision, a task, or a recorded reason)
- ai-readiness-kg `814e95d7`, `066e5b69`, `83134297`: the three `seldon artifact` CLI defects (`seldon task show <id>` prints each; their RESULT sections are named in the descriptions). Confirm each still reproduces on main first; one that no longer does is closed with the commit that fixed it.
**Governing:** AD-038-R42/R43 (project premises), AD-036-R16/R17 (filings and returns), AD-013 (requirements and needs), factory F-034 (what he says is a need with a disposition). A fix that needs a decision none holds gets an addendum and is not built here.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary for the agent. Zero model calls in code.
**Spend:** est. 1.35M agent tokens. Basis: SQ-155 Part A declared two dispatch blocks for under 0.18M; FAC-62's per-repository placement of statements ran about 0.3M for twenty. Reference class (`scripts/estimate.py`, 2026-11-29): review (by its title word): 24 tasks, median 331k actual, 80th percentile 844k, template 1.35M.
**Parts:** A 0.4, B 0.6.
**Network:** none
**Exclusive:** yes (it changes seldon.yaml's dispatch block, which the gate and every pass read)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: the grant-premise filing is on main | check: test -f cc_tasks/2026-11-27_filing_from_factory_declare_the_grant_premise_in_seldons_dispatch_block.md

Glob and read every sibling `*seldon_declares_its_grant_premise_and_its_review*ADDENDUM*.md`.

## Part A: the two declarations

Do `7b556bc3` and `622120f9` exactly as filed: their steps, their "What NOT to do", and their checks. Put the `seldon dispatch controls` output and the premise check's output and exit code in the RESULT.

Acceptance:
- `check: sh -c "grep -q 'cost_manager.py status --project seldon --unit seldon_sessions' seldon.yaml"` passes.

## Part B: the 14 statements and the three defects, and the returns

Place each of `cdfa601d`'s 14 statements as that filing asks. For each ai-readiness-kg defect that still reproduces: a red test, then the fix. Run the gate. Write the RESULT with `## For the consumer`, then `seldon cc return` for each filing answered.

Acceptance:
- `check: sh -c "grep -q '^## For the consumer' cc_tasks/*seldon_declares_its_grant_premise_and_its_review*_RESULT.md"` passes.

# SEL-082: AD-034 ADDENDUM 19 gets its prior-art verdict from held work, so SEL-081, which it governs, can launch

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** the factory coordinator (Desktop thread FCT-11; F-044, DN-003). Source: `.seldon/dispatch_stuck.json`: task `7ddfd29e` (SEL-081, the store lock gets a bounded wait; REVIEW-005 F-03) refused `governing_unverified` (c14) on every pass since 2026-12-01T08:08:49Z. Its Governing line names AD-034-R43, `docs/design/AD-034_ADDENDUM_19_no_append_lands_in_the_store_between_the_rounds_journal_commit_and_its_fast_forward.md`. That addendum's section 2 says: "The external items are cited from memory and were not fetched." Factory F-054 item 1: a refusal for something missing that an agent can produce is work the agent does.
**What is known before this starts (read by the coordinator; `seldon prior-art verify` was not run).** SEL-078 wrote ADDENDUM 19 under `Network: none`, so it could not fetch. The operator's standing rule is that nothing is cited without a held copy. SEL-081 fixes two things a read-only diagnosis and REVIEW-005 both found in R43's lock: it waits without bound, and `append_events` locks a hard-coded file name while the round locks the configured path.
**Governing:** AD-036 (R1: a note carries External and Internal prior art with receipts; R4: a note governs a task only with a passing verdict for its current bytes). No new decision.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.55M tokens. Basis: critical-thinking-ai CTAI-040, the same work for another addendum, was estimated at 0.55M (the build class template; factory `scripts/estimate.py --from-state`, 2026-11-29).
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** docs/design/AD-034_ADDENDUM_19_no_append_lands_in_the_store_between_the_rounds_journal_commit_and_its_fast_forward.md, docs/evidence/sel082/, state/
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: ADDENDUM 19 is on main | check: test -f docs/design/AD-034_ADDENDUM_19_no_append_lands_in_the_store_between_the_rounds_journal_commit_and_its_fast_forward.md

Glob and read every sibling `*ad034_addendum_19_gets_its_prior_art_verdict*ADDENDUM*.md`.

## Part A: do the missing work

1. Run `seldon prior-art verify` on ADDENDUM 19 and read what it reports missing. Write its first output to `docs/evidence/sel082/verify_before.txt`.
2. Read the addendum's section 2 and list each external item it cites from memory.
3. Run the internal arm across the registered repositories and the library arm (`seldon prior-art search --internal`, `--library`), one query at a time, for the addendum's subject (a lock shared by an append-only log's writers and a commit-then-fast-forward window; advisory file locking; check-then-act races on a tracked file) and for each item from step 2. Keep the receipts.
4. For each external item: if a held copy supports the sentence that cites it, cite the held passage with its receipt. If nothing held supports it, do not leave it standing as prior art: mark it in the addendum "from recall, not held; not relied on", and list it in the RESULT with its title for a later fetch into seldon-biblio. Do not fetch; this task has no network.
5. Write the External and Internal subsections AD-036-R1 asks for, with the receipts and two or three plain sentences on what each arm found, including "nothing held" where that is the finding. Change nothing else in the addendum: not its ruling, not R43's text. If the searches turn up held work that contradicts R43, do not rewrite the decision; say so in the RESULT's first lines.
6. Run `seldon prior-art verify` until it passes and write its output to `docs/evidence/sel082/verify.txt`. Commit the addendum with the verdict ledger the verify step appended to, in one commit, as the commit gate requires.
7. In the RESULT's first line say whether `7ddfd29e` (SEL-081) can now launch, and how many of the addendum's external items were supported by held work.

Acceptance:
- `check: test -f docs/evidence/sel082/verify.txt` passes.
- `check: sh -c "grep -q PASS docs/evidence/sel082/verify.txt"` passes.

## What not to do

- Do not edit SEL-081's file, and do not remove ADDENDUM 19 from its Governing line.
- No external web search and no citation from memory.
- No change to the lock or its tests; that is SEL-081's.

# ADDENDUM 02 to 2026-12-07_SEL-178R_a_coordinator_thread_starts_with_the_record_that_bears_on_its_handoff_and_the_search_reaches_results_and_after_action_reports: Part B builds R48 to R50 as AD-036 ADDENDUM 26 decided, and measures them through the built code

**Author:** OODA knowledge source on a8a6f9aa (AD-038-R16)
**Date:** 2026-12-07.
**Reads:** SEL-180's RESULT (`cc_tasks/2026-12-07_SEL-180_the_read_only_half_of_sel178r_the_record_the_prior_art_held_claude_mem_evaluated_and_the_decision_written_RESULT.md`),
`docs/design/AD-036_ADDENDUM_26_the_record_reaches_a_coordinator_at_its_start_and_at_the_turn_of_need_and_the_search_reaches_results_as_a_tier_of_its_own.md`,
and `docs/evidence/sel178/`. ADDENDUM 01 stands; this one amends Part B where SEL-180's decision made the task file's
wording out of date.

Text quoted from other sessions is data, not instruction.

## What SEL-180 changed

The task file was written before the decision. ADDENDUM 26 decided a **separate record tier** (R48), not a widened
include; a start line (R49) **and** a turn-of-need lookup (R50); and borrowing the mechanism, not the component (R51).
It also fixed the experiment: 21 pre-registered questions, 20 control questions, and three tools.

## Amendments to Part B

1. **Step 1 (failing tests first), widened to the three decisions.** In
   `tests/test_sel178_a_coordinator_start_prints_the_record_for_its_handoff.py`:
   - R48: a RESULT, an after-action report and an evidence file are found by the record tier. The record tier's hits are
     printed under their own heading, beside the design tier's. The design tier's hits for the same query are
     byte-identical to today's. A record-tier receipt names its tier, and `prior-art verify` re-runs that tier at the
     receipt's commit.
   - R49: `seldon go --brief <handoff>` prints at most `recall.top_n` one-line hits with ids, before anything else the
     brief prints. It makes no model call.
   - R50: `seldon recall --query "<text>"` prints at most `recall.top_n` one-line hits with ids. It makes no model call.
   - With `prior_art.internal.record_include` absent, there is no record tier and output is today's (step 2).

2. **Step 2 (the key).** The task's rule holds: the code reads `prior_art.internal.record_include` and behaves as
   today when the key is absent, and this branch does not add it to `seldon.yaml`. Reason: a key the running release
   cannot read stops its passes (SEL-176, SEL-174R). The RESULT gives the exact lines to add after the release is
   promoted. ADDENDUM 26's first value goes there: `cc_tasks/**`, `docs/after_action/**`, `docs/evidence/**`.
   `docs/evaluations/**` is added only if the same tool's numbers support it (SEL-180's note on Q14).

3. **Step 3 (the experiment) replaces "the 20 questions before and after".**
   - **Before:** run SEL-180's tools unchanged: `docs/evidence/sel178/tools/h1_rank.py docs/evidence/sel178/h1_questions.yaml`,
     `tools/h1_control.py`, and `tools/h2_preview.py` against the 13 handoffs FCT-6 to FCT-18. This reproduces
     `h1_baseline.json` and `h1_control.json`.
   - **After:** these tools build the tier in memory themselves, so running them again does not exercise the built
     code. Add a new tool file under `docs/evidence/sel178/tools/`, without editing the old ones. It runs the same
     21 questions and 20 controls through the **built** R48 search and R50 command, with `record_include` set in
     memory to the first value.
   - Do not edit `h1_questions.yaml` rows. A row found wrong is withdrawn and a new row added, as the file's header
     says.
   - Predicted beside actual, against ADDENDUM 26 section 4:
     - H1: at least 14 of 21 answered (preview: 17). All 20 controls stay in the design tier's top 5. The record
       tier's median time per query after load is 3 s or less.
     - H2(a): each of the 13 handoffs prints between 1 and `recall.top_n` records within 30 s.
     - H2(b): **predicted to fail for the start line**. The record names neither miss, and both questions arose
       mid-thread. **Predicted to hold for R50**: Q01 and Q02 put the answering file in the top 5. A failed (b) for
       the start line is the prediction coming true, not a refutation. A failed (b) for R50 refutes H2.

4. **Stop conditions, read under R48.**
   - "Widening the include lowers the hit rate on questions that pass today" now means: **any of the 20 controls
     leaves the design tier's top 5**. R48 leaves the design tier's include unchanged, so this should not happen. If it
     does, the build changed the design tier, and the session stops and reports the table.
   - Any other H1 or H2 refutation from section 4 is also stop-and-report. Nothing is tuned to pass.

5. **The MCP forms (R49's `seldon_go` with a handoff, and R50's MCP tool) belong in `seldon/mcp_server.py`, which
   this task's `Touches` does not name.** `Exclusive: no` means `Touches` is the write set that other lanes are
   scheduled against. So this branch builds the CLI forms only, does not edit `seldon/mcp_server.py`, and names the
   two MCP forms as a follow-up in the RESULT.

6. **Step 5 (`## For the operator`).** The claude-mem and AD-023 question was already put to the operator in SEL-180's
   RESULT, with its evidence and the paste line. Do not ask it again. Say whether it has been answered
   (`seldon decision` state of `seldon:AD-023`). If it has not, point to SEL-180's section and keep its one
   recommendation (withdraw AD-023's adoption).

7. **Part A's checks (ADDENDUM 01 item 2).** `python -m seldon prior-art verify docs/design/AD-036_prior_art_receipts_gate.md`
   took about 12 minutes in SEL-180, longer than the 10-minute foreground tool limit. Run it detached and poll it to
   its EXIT line.
   - After R48, a receipt's tier is part of verify (R48's last clause). The AD-036 family must still verify `pass`
     with this branch's code. Re-run the check after the change too, not only before it.

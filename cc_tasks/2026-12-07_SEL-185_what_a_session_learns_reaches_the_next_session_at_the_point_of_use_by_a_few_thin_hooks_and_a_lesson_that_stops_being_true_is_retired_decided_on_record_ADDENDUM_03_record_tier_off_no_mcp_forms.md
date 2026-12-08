# ADDENDUM 03 to 2026-12-07_SEL-185_what_a_session_learns_reaches_the_next_session_at_the_point_of_use_by_a_few_thin_hooks_and_a_lesson_that_stops_being_true_is_retired_decided_on_record: what SEL-178R built is off until its key is added, and a Desktop thread reaches it only through MCP forms not yet built

**Author:** OODA knowledge source on 1085a84c (AD-038-R16)
**Date:** 2026-12-08
**Source:** `cc_tasks/2026-12-07_SEL-178R_a_coordinator_thread_starts_with_the_record_that_bears_on_its_handoff_and_the_search_reaches_results_and_after_action_reports_RESULT.md`. Also `seldon.yaml` and `seldon/mcp_server.py` at HEAD.

This task names SEL-178R as built before it. SEL-178R is now merged. Read this addendum with the task and ADDENDA 01 and 02. It adds no Part and no Premise, and it does not widen `Touches`. Stop condition 3 still holds: add no `record_include` key here.

## 1. The record tier (R48) is built but is off

- `seldon.yaml` at HEAD has no `prior_art.internal.record_include`. Until that key is added, no search reaches the record tier. SEL-178R's RESULT, "For factory" item 1, gives the line to add once its release is promoted.
- **Part A step 2.** Your four `seldon prior-art search --arm both` runs therefore search only the design tier. Say so beside the receipts. Do not treat a RESULT or after-action report missing from them as evidence that the record lacks it.
- **Part A step 3.** The mapping row for R48 reads "built (`seldon/core/prior_art.py`), off until `record_include` is set". It must not read "held".
- **Cost of a lookup.** This is an input to Part A step 1's "what a hook costs per event":
  - With the key, the first internal search loads the record tier in about 20 s (about 8,500 files). Each query after that takes about 2 s (median 1.99 s).
  - The R49 start line took 2.2 to 6.2 s per handoff.
  - Without the key, `seldon recall` took 19.4 s, because it reads RECALL-001's candidate pool on every run.
  - Use these measured figures when you decide which moments a hook can afford. A process that starts fresh on every event pays the load each time.

## 2. A Desktop thread does not have R49 or R50 today

- Part B step 1 says: "A Desktop thread gets R49's start print and R50's command, which is all it can have." Per SEL-178R's RESULT, that is not yet true.
  - R49 is the CLI `seldon go [--brief] <handoff>`.
  - R50 is the CLI `seldon recall --query`.
  - `seldon_go` with a handoff and a `seldon_recall` tool were **not built**. Both belong in `seldon/mcp_server.py`. SEL-178R states that "a Desktop coordinator reaches R49 and R50 only through them".
- Write the decision to say what is true now: a Desktop thread gets R49 and R50 once their MCP forms exist. Those forms are SEL-178R's open follow-up.
- Put them in the plan of Part B step 3 as an item, or cite them as a prerequisite. File none of them (Part B step 3).
- A coordinator run in Claude Code has both CLI forms today.

## 3. Recording a push already has a port: use it or say why not

- ADDENDUM 01 item 5 requires every push to be recorded. R49 and R50 already record one line per run in `state/prior_art_queries.jsonl`:
  - the line carries `arm: recall`, `purpose: coordinator_start` or `recall_query`, the ids printed and the seconds taken;
  - each line is committed, as a search's line is (AD-036-R11).
- The mapping table names this as what is held for "every push recorded". The decision either extends it with a purpose for each hook moment, or states why a hook push needs a different record (ADDENDUM 02 item 2: a new store needs its own reason).

## 4. The baseline for the hypothesis is measured. Cite it.

- Part B step 1 asks for the baseline of "questions put to the operator whose answer was on record, per handoff". SEL-178R measured it ("Step 4: monitoring"):
  - **3 class A items (4 questions) in 13 coordinator handoffs**, 2026-11-26 to 2026-12-07;
  - class A and class B together were **2.2 per coordinator-day**;
  - both were read by `tools/item3_went_wrong_lists.py` and are a lower bound.
- Use that baseline and that reader. Do not re-derive the figure by another method.
- The dispatched-session baseline (repeats of a failure class already on record, per 100 launches) is still yours to measure.

## 5. A lookup keyed on a long payload: measured, and it bears on hook design

- With conjunctive matching, R50 answered **16 of 21** questions given a few words, and **5 of 21** given the whole question sentence (SEL-178R, "Measured alongside").
- A hook hands seldon an event payload, such as a file path, a command line or an error text. Part A should say how each moment's payload becomes the lookup key, and whether the measured gap applies to it.
- This is not tuned here. It is a constraint on how the rules are designed, and it is recorded so the decision does not assume a payload works as a query.

## 6. AD-023 is already deprecated

- SEL-180's evaluation asked whether claude-mem is still adopted for Wintermute (seldon AD-023).
- SEL-178R found the register has held AD-023 `deprecated` since 2026-10-04 (record 00099).
- Where this task cites `docs/evidence/sel178/claude_mem_evaluation.md`, treat that question as settled. Do not raise it again in "what is not decided".

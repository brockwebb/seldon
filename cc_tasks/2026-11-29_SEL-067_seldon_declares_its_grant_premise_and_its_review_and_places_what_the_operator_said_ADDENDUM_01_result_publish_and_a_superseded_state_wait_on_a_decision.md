# SEL-067 ADDENDUM 01: `seldon result publish` and a `superseded` state for Figure and Result are not built, because each needs a decision no record holds

**Date:** 2026-11-29. **Written by:** SEL-067's dispatched session, under the base task's rule: "A fix that needs a
decision none holds gets an addendum and is not built here."
**Amends:** nothing in the base task. It records two parts of the ai-readiness-kg defects that Part B did not build,
and why.

## 1. `seldon result publish --evidence <report>` (seldon 83134297, item 2)

**What was asked.** "Add `seldon result publish --evidence <rederive report>` that refuses without a PASS report."
(ai-readiness-kg `cc_tasks/2026-09-12_publish_l0_RESULT.md` section 1; ai-readiness-kg's
`scripts/publish_result_states.py` does it today through `transition_state`.)

**What was built instead.** Item 1: `seldon result verify --actor <who> --evidence <path>`. It records the actor on the
`artifact_state_changed` event, and it stores the evidence path as `verified_evidence` in the same commit. A missing
file is refused, and nothing is written.

**Why publish was not built.** "Refuses without a PASS report" needs seldon to say what a PASS report is. Today only
one format exists: ai-readiness-kg's re-derivation report (`{"gate": "PASS", "tagged": N, "rows": [{"name", "verdict":
"reproduces"}]}`). Adopting it would make one consumer's format seldon's contract for every project. Accepting any
file would turn the refusal into a label, which is the defect ai-readiness-kg's script exists to avoid ("A state that
can be set without the evidence is a label, not a state"). seldon's record does not hold either choice. AD-028 governs
Result names, and the Result state machine in `seldon/domain/research.yaml` allows `verified -> published`, but
neither says what evidence a publication needs.

**The decision it needs.** What evidence `verified -> published` requires, and in what form. Here are three
candidates; none is chosen.
- (a) A seldon-defined re-derivation report schema. The form ai-readiness-kg uses would be the first instance.
- (b) A passing `gate_run` record of the commit that publishes the tree (AD-034-R16 to R18's evidence form).
- (c) A Result-level `rederived_by` Script plus a check run at publish time.

Whoever decides should start with the record that already exists: ai-readiness-kg DN-002 decision 3 ("Result states
are real before publication") and its `scripts/publish_result_states.py`, which implements it.

## 2. A `superseded` state for Figure and Result (seldon 814e95d7, item 2)

**What was built.** `superseded_by` now accepts Figure and Result as sources, and Figure as a target, so a retired
twin points to its successor by an edge. `computed_from` now accepts Figure as a source.

**Why the state was not built.** ai-readiness-kg retired its twin Figures and Results by setting `state=superseded`
as a property (`eda_and_charts` RESULT section 7.7). Neither state machine has that state: Figure goes `proposed,
draft, review, published, stale`, and Result goes `proposed, verified, published, stale, rejected`. Name resolution
now skips any node whose `state` is `superseded` or `withdrawn`, whether or not its machine declares that state, so
those nodes no longer block a name. Adding the state to the machines is a lifecycle change to two of the research
domain's central types. AD-028 decided the ResearchTask lifecycle and left these two alone. No record decides theirs.

**The decision it needs.** Whether Figure and Result get a terminal `superseded` state (and from which states), or
whether `superseded_by` plus `stale` is the way to retire them. If the state is added, `seldon artifact update` should
also stop accepting `state` as an ordinary property, because that is how ai-readiness-kg went around the machine.

## What NOT to do

Do not build either part in a task until a record decides it. Do not adopt ai-readiness-kg's report format by
reading it in seldon's code.

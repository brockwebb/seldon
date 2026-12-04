# SEL-133: filing 35f96767 is answered: a second task registered for a plan item already filed is refused by name, and how a plan's items become graph content is decided

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-254 (the coordinator's check-in), answering filing `35f96767`, which had waited 47.8 h with no answering task.
**Answers:** seldon:2026-12-02_filing_from_factory_a_plans_items_and_their_edges_cannot_be_recorded_before_they_are_tasks
**Filing answered:** `35f96767`, `cc_tasks/2026-12-02_filing_from_factory_a_plans_items_and_their_edges_cannot_be_recorded_before_they_are_tasks.md`.
**Governing:** AD-029 (order is recorded only between ResearchTasks that exist; it names the multi-task plan case itself), AD-034 ADDENDUM 22 (a `precedes` edge says its kind, SEL-093), AD-038-R13 (`number_taken`, the model for a refusal by name at registration). Factory F-065 and DN-017 (a goal's work is a plan file; factory FAC-178's `scripts/plans.py` parses it and already refuses `duplicate_filing` inside one plan file). Prior art, as the filing cites it (factory `docs/after_action/2026-12-01_what_is_published_on_declaring_a_workflow_before_it_runs.md`): JES3 dependent job control networks, Oozie workflow definitions, Airflow DAGs and dynamic task mapping (a declared node exists before any run of it), LLMCompiler, Plan-and-Act and CAID (a plan amended as results arrive); idempotency keys (one request key, one effect) for the refusal.
**Failure class:** 35f96767 | seen before: first (no class holds it; the filing records SEL-090 and SEL-091 as one instance, two tasks for one replay) | cause: registration keys a task by number and file only, so nothing ties a task to the plan item it was filed for (record: cc_tasks/2026-12-02_filing_from_factory_a_plans_items_and_their_edges_cannot_be_recorded_before_they_are_tasks.md, "Two tasks get filed for one piece of work") | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.6M tokens. Basis: one registration check with its test (the SEL-126 build class: actual median 226k, 80th percentile 351k) plus one design addendum answering four questions from AD-029, the filing and factory's plan parser.
**Parts:** A 0.6, B 0.4.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/filing.py, tests/test_plan_item_filed_once.py, docs/design/AD-029_ADDENDUM_plan_items.md, docs/evidence/plan_items/

Read first: the filing in full; AD-029 and its addenda in `docs/design/`; `seldon/core/filing.py` (where
`number_taken` is refused at registration); factory's `scripts/plans.py` (the `**Plan:**` header form
`**Plan:** <path>#<item>` or `**Plan:** <repository>:<path>#<item>`, and its `duplicate_filing` rule) and one factory
plan in `cc_tasks/plans/`. Glob and read every sibling `*SEL-133*ADDENDUM*.md`. Name the file that holds the
registration check if it is not `filing.py`, and say so in the RESULT.

## Part A: a second task for one plan item is refused by name

1. Write the test first (`tests/test_plan_item_filed_once.py`) and see it fail: registering a task whose
   `**Plan:**` header names a plan item that a registered, not superseded and not withdrawn task in the same
   repository already names is refused with a code `plan_item_taken` that names the other task's number and id; a
   header naming another repository's plan (`<repository>:<path>#<item>`) is compared on the full reference; a task
   whose holder was superseded or withdrawn registers; a task with no `**Plan:**` header is unchanged; an addendum or
   a RESULT is never read as a holder.
2. Build the check beside `number_taken`. Nothing about plans beyond that header is read in this Part.

Acceptance:
- `check: /opt/anaconda3/bin/python -m pytest tests/test_plan_item_filed_once.py tests/test_numbering.py -q -p no:cacheprovider` passes.

## Part B: the filing's four questions are decided

1. Write `docs/design/AD-029_ADDENDUM_plan_items.md` (this path, so the write stays inside `Touches`; if
   `seldon verify` requires a numbered addendum name, say so in the RESULT rather than renaming). It decides, each with the prior art above that it adopts or
   departs from, and why:
   (1) items before tasks: whether an item is a ResearchTask in a state before `proposed`, an artifact of its own, or
   stays factory's file read by its parser, and what an item-to-item edge is;
   (2) the item-to-task link: the `**Plan:**` header as Part A reads it, or a `seldon cc file --plan-item` flag;
   (3) ready items in `seldon go` and the portfolio brief: built now, planned (a task id), or declined (reason);
   (4) amendments: how an item added after the first filing is recorded as added, with its origin.
   A choice that needs code beyond Part A is planned, not built: name it in the RESULT's `## For factory` section.
2. Write `docs/evidence/plan_items/how_many_plan_headers.md`: the count, across every registered repository's
   `cc_tasks/`, of task files carrying a `**Plan:**` header, and of any two naming one item, with the command that
   produced it.

Acceptance:
- `check: test -f docs/evidence/plan_items/how_many_plan_headers.md` passes.

## For factory

The RESULT has a `## For factory` section with a body (an answering session cannot stop without it, SEL-124): what
factory's tick and `scripts/plans.py` do with what landed, and whether factory's parser stays the reader. If nothing,
its first line is `**Nothing to build:** <reason>`.

## What NOT to do

- Do not edit any registered task's header in place (its merge blocks `spec_modified`, AD-038-R48).
- Do not write any factory file; factory's side is the return.
- Do not build question (3) or (4) here unless Part B decides it is a few lines beside Part A; say which.
- Nothing is asked of the operator; write no `for_operator` item.

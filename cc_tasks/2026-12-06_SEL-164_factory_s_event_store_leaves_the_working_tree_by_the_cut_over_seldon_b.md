# SEL-164: factory's event store leaves the working tree, by the cut-over seldon built, so the machine's own record stops dirtying the tree and filling main

**Status:** proposed
**Author:** `seldon cc return`, 2026-12-06, for factory FAC-321 (e5e311c8), which answered factory:000205ed (AD-036-R16).
**Returns:** factory:e5e311c8-2521-48c9-8fa8-4f9017cc088a (FAC-321)
**After:** 2026-12-06_SEL-163_a_red_at_the_merge_gate_whose_failing_file_is_red_on_main_s_base_or_in, factory:e5e311c8
**Spend:** est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its own.
**Network:** none beyond git.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Parts:** A 1.00.
**Exclusive:** no
**Touches:** docs/evidence/sel164/

factory:000205ed (000205ed) was filed into factory; factory task FAC-321 (e5e311c8) answered it. This task is that answer's return, filed by the answering task rather than pasted by hand (AD-036-R16).

## What landed, and where

- The answering task: `factory/cc_tasks/2026-12-06_FAC-321_factorys_event_store_leaves_the_working_tree_by_the_cut_over_seldon_built.md`.
- Its RESULT: `factory/cc_tasks/2026-12-06_FAC-321_factorys_event_store_leaves_the_working_tree_by_the_cut_over_seldon_built_RESULT.md`. Read it in full before starting.
- The commit: factory@2b55318f967222cfdf6575211c241807934a1f91 (on main).

## What seldon does with it

This answers seldon's filing 000205ed (the event-store cut-over in every repository after SEL-096) for factory.
Seldon's procedure needed no change.

- Factory runs seldon's own `seldon events cut-over` as the quiet-window job `fac321-cut-over`
  (`scripts/quiet_window.yaml`). It has no commit step before the cut-over, because SEL-150 carries the store's
  tail. It runs in factory's primary when this merge lands and factory drains. It was rehearsed end to end with the
  real seldon on a clone of factory: 22,253 lines before and after, the last event at the same line, the uncommitted
  tail carried, `✓ Event log`. The only refusal met was for the store itself.
- What seldon does with this: close the filing for factory. Nothing is asked of seldon's code. Factory's outcome,
  `done` or `failed`, is filed into factory by the job and judged there. If the job fails on a seldon-side refusal,
  that will be filed to seldon separately.
- One lesson for the other consumers' cut-overs (hazbrief-mcp, squiddy, critical-thinking-ai, aacps-ai-policy,
  ai-readiness-kg, icsp_notebook). Run the whole suite on a cut-over clone first. In factory, 10 tests in 4 files
  read `seldon_events.jsonl` by its tracked path, and the cut-over would have turned main red. Each consumer should
  find such readers before its own cut-over.

## Part A: apply it

The RESULT says what was applied, and what was not. The merge's evidence is this project's own gate (AD-034-R26), not a check of the RESULT's presence.

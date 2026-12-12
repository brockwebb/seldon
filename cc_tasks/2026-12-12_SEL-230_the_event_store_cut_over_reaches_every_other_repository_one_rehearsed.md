# SEL-230: the event store cut-over reaches every other repository: one rehearsed quiet-window job per repository, in a stated order

**Status:** proposed
**Author:** `seldon cc return`, 2026-12-12, for factory FAC-386 (92929b65), which answered factory:000205ed (AD-036-R16).
**Returns:** factory:92929b65-2397-4f16-9470-6142b0416b00 (FAC-386)
**After:** 2026-12-10_SEL-229_the_three_seed_lessons_enter_the_register_once_the_served_release_validates_kind_lesson, factory:92929b65
**Spend:** est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its own. No qc.spend_points is stored in this project's seldon.yaml, so this constant stands for the class `return` (SEL-225).
**Network:** none beyond git.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Parts:** A 1.00.
**Exclusive:** no
**Touches:** docs/evidence/sel230/

factory:000205ed (000205ed) was filed into factory; factory task FAC-386 (92929b65) answered it. This task is that answer's return, filed by the answering task rather than pasted by hand (AD-036-R16).

## What landed, and where

- The answering task: `factory/cc_tasks/2026-12-10_FAC-386_the_event_store_cut_over_reaches_every_other_repository_one_rehearsed.md`.
- Its RESULT: `factory/cc_tasks/2026-12-10_FAC-386_the_event_store_cut_over_reaches_every_other_repository_one_rehearsed_RESULT.md`. Read it in full before starting.
- The commit: factory@966d442b75dbbdb649c3a79107aa6cd30a2c3277 (on main).

## What seldon does with it

This answers seldon's filing of 2026-12-01 (the event-store cut-over in every repository after SEL-096, 000205ed), which
asked for the order and whether one task per repository or one pass.

- **Its answer.** One quiet-window job per repository, each rehearsed first, run in turn by factory's runner. Each
  cut-over waits two days for the previous repository's reading. The order is by store-caused dirty-tree notices in
  the last 7 days (all 0 on 2026-12-12), ties by name: aacps-ai-policy, then critical-thinking-ai. Seldon's procedure
  needed no change for these two.
- **What seldon does with this.** Close the filing for aacps-ai-policy and critical-thinking-ai. Each job files its
  own `done` or `failed` into factory, which judges it.
- **What is still open, and where:**
  - squiddy (`1191b3f8`) and ai-readiness-kg (`aea6024d`): readers of the tracked path, filed into each repository.
    Factory adds their jobs when the fixes land.
  - icsp_notebook: seldon's own question, filed as `b25650cd`. Its dry run lists all seven steps, but `seldon events
    cut-over` dies with an uncaught `DispatchConfigError` for a project with no `dispatch:` block. Seldon's answer
    decides whether icsp_notebook gets a job or keeps a tracked store.
  - hazbrief-mcp: held out by factory's F-062 order.
  - arnold: tracks no store, so it needs no cut-over.

## Part A: apply it

The RESULT says what was applied, and what was not. The merge's evidence is this project's own gate (AD-034-R26), not a check of the RESULT's presence.

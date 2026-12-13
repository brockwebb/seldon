# RESULT: SEL-230, the filing stays closed, aacps-ai-policy and critical-thinking-ai are held by factory's two jobs, and every other repository has a record that holds it

**Date:** 2026-12-13. **Task:** `4575b5b8`. **Returns:** factory FAC-386 (`92929b65`), which answered seldon's
filing `000205ed`. **Addenda read:** none exist (`ls cc_tasks | grep SEL-230` lists only the task file).
**Spend:** no model calls. 62,837 agent tokens at `part_complete` Part A (est. 0.1M), wall 107 s.
**Network:** none beyond local git and the local Neo4j.
**Not done, per the dispatcher's launch instructions:** merge, push, `seldon cc complete`.

Recall used: none

The SEL-164 RESULT hit was useful. Its method (read the filing's state, the factory jobs and each store's placement)
and its two scripts were reused unchanged, but they confirmed the task file's approach rather than changing it. The
other hits describe the return's frame (AD-036-R16), the merge's evidence (AD-034-R26) and the store's machinery
(SEL-096, SEL-225, SEL-228). They changed nothing here.

## Part A: apply it

The return asks one thing of seldon: close the filing for aacps-ai-policy and critical-thinking-ai. Nothing is asked
of seldon's code. I read FAC-386's RESULT in full. Commit `966d442b` is on factory's main. The readings are in
`docs/evidence/sel230/applied.md`, made with `docs/evidence/sel164/tools/`.

1. **There was nothing left to close.** In `seldon-factory`, `000205ed` is `completed`, and SEL-164's return closed it
   on 2026-12-09. FAC-386 carries `answers_external: factory:000205ed`. A filing has one state for all its
   repositories, so a per-repository close has no place to be written. The close is recorded instead: the two
   repositories are held by `fac386-cut-over-aacps-ai-policy` and `fac386-cut-over-critical-thinking-ai`, which are in
   `factory/scripts/quiet_window.yaml` in the order the return gives.
2. **The first job has not run.** Its one row in `factory/state/quiet_window.jsonl` (2026-12-12T07:18:46Z) is
   `draining`, held by a stop file the factory coordinator wrote on 2026-12-10. The runner does not lift a stop it did
   not write (F-026). No consumer has been cut over: all six still track `seldon_events.jsonl`, and none has
   `refs/seldon/events`. The hold and each job's `done` or `failed` belong to factory, as the return says.
3. **Every other repository is held by a record.** squiddy by `1191b3f8` and ai-readiness-kg by `aea6024d`, both
   `proposed` in their own graphs. icsp_notebook by seldon's own filing `b25650cd`, which is `proposed` and cited by
   no seldon task yet. hazbrief-mcp by factory's F-062 order. arnold needs no cut-over. So no new filing was made.

## What was not applied

- No seldon code, test or decision changed, because the return asked for none.
- `b25650cd` (the cut-over dies with `DispatchConfigError` in a project with no `dispatch:` block) is not answered
  here. Answering it changes `seldon events cut-over`, and this task touches only `docs/evidence/sel230/`. It stays in
  seldon's queue as its own filing, and its answer decides whether icsp_notebook gets a factory job.
- FAC-386's document line is for factory's `docs/architecture.md`, not seldon's, so it was not applied here.
- No tests were run. The branch adds only evidence and this RESULT, and the dispatcher's gate is the merge evidence
  (AD-034-R26).

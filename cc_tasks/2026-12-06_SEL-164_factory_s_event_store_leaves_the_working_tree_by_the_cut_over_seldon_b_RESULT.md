# RESULT: SEL-164, factory's event store has left the working tree; the filing is closed, and the other six consumers are held by factory's plan W2

**Date:** 2026-12-09. **Task:** `2c1bbd23`. **Returns:** factory FAC-321 (`e5e311c8`), which answered seldon's
filing `000205ed`. **Addenda read:** none exist (`ls cc_tasks | grep SEL-164` lists only the task file).
**Spend:** no model calls. 98,374 agent tokens at `part_complete` Part A (est. 0.1M), wall 255 s.
**Network:** none beyond local git and the local Neo4j.
**Not done, per the dispatcher's launch instructions:** merge, push, `seldon cc complete`.

Recall used: none

The hits describe the cut-over's machinery (SEL-096, SEL-150), the return's frame (AD-036-R16) and the merge's
evidence (AD-034-R26). They agreed with the task file and changed nothing here.

## Part A: apply it

The return asks one thing of seldon: close the filing for factory. Nothing is asked of seldon's code. I read FAC-321's
RESULT in full. Commit `2b55318f` is on factory's main. The readings are in `docs/evidence/sel164/applied.md`, and
`docs/evidence/sel164/tools/` holds the two scripts that reproduce them.

1. **The filing was already closed.** In `seldon-factory`, `000205ed` is `completed` and carries `closed_by_return`
   (this task's file) and `closed_by_task: factory:e5e311c8`. FAC-321 carries `answers_external: factory:000205ed`.
   `seldon cc return` closed the filing when it filed this task (AD-036-R17). Nothing is left to close.
2. **The cut-over has run since the return was written.** FAC-321's RESULT said "not run yet". The quiet-window job
   `fac321-cut-over` ran on 2026-12-06 from 18:12 to 18:13Z and finished `done`:
   - main commit `6642cd95`;
   - 22,355 lines before and after, with the same last event (`042fe579`) at the same line;
   - the tracked file gone;
   - `✓ Event log 22355 events readable`.

   Its `verify` step exited 2, but every finding in it is factory's own and none names the store. The ✗ is a
   bypassed commit hook on DN-021, and the ⚠ are requirements, prior-art drafts and a gate slice. The 48-hour reading
   shows 8 dirty-tree notices before and 0 after, and commits on main fell from 1,015 to 33. Factory was stopped
   for most of that window (DIAG-004), so factory's FAC-341 (proposed, from 2026-12-10T23:00Z) re-reads it over
   passes that evaluated. The judgment is factory's, as the return says.
3. **The closed filing's other scope is still held.** The filing asked for the cut-over in seven repositories. It was
   sent to factory because factory keeps the portfolio list. FAC-321 did factory alone. Six consumers still track
   their store: hazbrief-mcp, squiddy, critical-thinking-ai, aacps-ai-policy, ai-readiness-kg and icsp_notebook
   (`tools/placement.py`). Factory's plan `2026-12-03_seldons_event_store_cut_over_is_read_after_its_week_and_then_reaches_every_repository.md`
   holds them:
   - W1 is seldon's seven-day reading, after 2026-12-10T04:54Z.
   - W2 is one cut-over per repository, and waits on W1 reading no store finding.

   That plan also answers the filing's two questions (the order, and one task per repository), and FAC-320 records
   W2 as the carrier. A new filing would duplicate W2, so none was made.
4. **FAC-321's lesson** says to run the whole suite on a cut-over clone first, because tests that read the tracked
   path turn main red. Each W2 task is authored in factory, where FAC-321's RESULT is the nearest recall hit for
   "event store cut over". The lesson is also recorded in this task and in the evidence. Seldon's command cannot know
   a consumer's readers, so it is unchanged.
5. **Nothing came back as a cut-over refusal.** Factory's filings to seldon dated 2026-12-06 to 2026-12-09 hold none.
   One is a consequence of the new placement, already filed in its own right: "factory's fire seals and pushes its
   event store before it reads seldon's lease".

## What was not applied

- No seldon code, test or decision changed; the return asked for none.
- No filing was made for the six remaining consumers. Factory's plan W2 holds them.
- The full suite was not run. This branch adds only evidence markdown and two read-only scripts. The dispatcher's
  gate is the merge evidence (AD-034-R26).

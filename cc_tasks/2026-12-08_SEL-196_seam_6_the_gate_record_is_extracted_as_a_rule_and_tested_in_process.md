# SEL-196: seam 6, the gate record is extracted as a rule and tested in process

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-08. **Authored by:** factory coordinator, Desktop thread FCT-20, filing the next seam of seldon AD-041's migration on the operator's word of 2026-12-07 15:49 and 20:31 EST. SEL-195 (seam 5) landed. This is the plan's seam 6, as written.
**Governing:** AD-041 (R1, R5, R7); `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` section "6." in full, and SEL-188R's `docs/evidence/sel188/plan_extension.md`; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: the plan section; SEL-188R's classification; the RESULTs of SEL-187, SEL-192, SEL-193 and SEL-195. In seams 4 and 5, one whole-pass test of four was retired and three were kept as the only carriers of their wiring.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: the plan sizes it M, as seam 5 (SEL-195, estimated 0.8M).
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** yes
**Touches:** seldon/commands/, seldon/core/, tests/, docs/evidence/sel196/

Glob and read every sibling ADDENDUM of this file's own stem first.
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch, and the seeds the plan names.

## Part A: count, predict, and total the migration so far

1. From SEL-188R's classification and the newest JUnit: the tests whose claim is the gate record, their seconds, one-claim or two-claim. Write `docs/evidence/sel196/prediction.md` before any change.
2. Write `docs/evidence/sel196/migration_so_far.md`, one page in plain words for the operator: for seams 1 to 5, predicted seconds against measured, whole-pass tests retired against kept, the whole suite's time now against 29.5 minutes, and the gate minutes a rule change costs now against the plan's 1 to 2. Then, from SEL-188R's classification and the kept-to-retired ratio actually seen, a revised estimate of where the suite ends after all 20 seams, with bounds. State plainly whether the plan's 15 to 25 minutes still stands.

## Part B: the plan's seam 6 as written

Extract the gate record as a pure rule; its claims move to in-process tests; a whole-pass test that held only a rule claim is removed; a two-claim test keeps its pass only if a hand-made break of its wiring shows no other test catches it.

## RESULT

`cc_tasks/2026-12-08_SEL-196_..._RESULT.md`: the migration-so-far numbers first, then this seam's tests moved and kept, seconds before and after, predicted against actual.

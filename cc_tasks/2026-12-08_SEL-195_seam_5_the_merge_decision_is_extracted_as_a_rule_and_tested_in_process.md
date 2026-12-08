# SEL-195: seam 5, the merge decision is extracted as a rule and tested in process

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-08. **Authored by:** factory coordinator, Desktop thread FCT-20, filing the next seam of seldon AD-041's migration on the operator's word of 2026-12-07 15:49 and 20:31 EST. SEL-193 (seam 4) landed. This is the plan's seam 5, as written.
**Governing:** AD-041 (R1, R5, R7); `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` section "5." in full, and SEL-188R's `docs/evidence/sel188/plan_extension.md`; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: the plan section; SEL-188R's classification; the RESULTs of SEL-187, SEL-192 and SEL-193. All three saved less than the plan predicted (240 to 750 s against 1,700 to 1,900; 44 s against 7 %; about 25 s with 3 of 4 passes kept as sole wiring carriers), each because fewer tests were affected than the plan counted. Count the tests this seam really moves, and their measured seconds, before predicting.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: the plan sizes it M; SEL-192 (M) was estimated at 0.7M, and this one extracts a rule from about 300 lines of `_merge`.
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** yes
**Touches:** seldon/commands/dispatch_worktree.py, seldon/core/, tests/, docs/evidence/sel195/

Glob and read every sibling ADDENDUM of this file's own stem first.
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch, and the seeds the plan names.

## Part A: count and predict

From SEL-188R's classification and the newest JUnit: the tests whose claim is the merge decision, their seconds, which are one-claim and which two-claim. Write `docs/evidence/sel195/prediction.md`: tests moved, tests kept and why, seconds saved with bounds, what refutes it. If the counted saving is under 60 test-seconds, still extract the rule (AD-041 is about where a rule is tested, and the gate for a merge-decision change is the number that matters), and say so.

## Part B: the plan's seam 5 as written

Extract the merge decision from `commands/dispatch_worktree.py:_merge` as a pure rule; its claims move to in-process tests; a whole-pass test that held only a rule claim is removed; a two-claim test is checked one by one and keeps its pass only if its wiring claim needs it.

## RESULT

`cc_tasks/2026-12-08_SEL-195_..._RESULT.md`: tests moved and kept, seconds before and after, predicted against actual, the gate minutes a merge-decision change now costs, and, across seams 1 to 5, the running total saved against the plan's total.

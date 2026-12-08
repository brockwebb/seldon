# SEL-193: seam 4, launch planning's rule claims move to in-process tests

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-08. **Authored by:** factory coordinator, Desktop thread FCT-20, filing the next seam of seldon AD-041's migration on the operator's word of 2026-12-07 15:49 and 20:31 EST. SEL-192 (seam 3) landed. This is the plan's seam 4, the first rule seam, as written.
**Governing:** AD-041 (R1: a rule is tested in process; R5: a test lives at the layer of its claim; R7: the seam order); `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` section "4." in full, and SEL-188R's `docs/evidence/sel188/plan_extension.md`; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: the plan section; `docs/evidence/sel183/prediction.md` (this seam's hypothesis); SEL-188R's classification (which of this seam's tests are one-claim and which two-claim); SEL-187's and SEL-192's RESULTs (two predictions that missed on the count of tests affected: count the tests this seam really moves before stating seconds).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: the plan sizes it S; SEL-187 (S) was estimated at 0.45M.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** yes
**Touches:** seldon/core/dispatch.py, seldon/core/optimistic.py, tests/, docs/evidence/sel193/

Glob and read every sibling ADDENDUM of this file's own stem first.
**Do not run the whole suite in this session.** Run the files this seam touches, on the base and on the branch, and the seeds the plan names.

## Part A

Do the plan's seam 4 as written: the rule claims listed there move to the in-process tests in `tests/test_dispatch_concurrency.py`, the missing ones are added, and each whole-pass test that held only a rule claim is removed. A two-claim test (a rule claim and a wiring claim) is checked one by one, as SEL-188R's extension says: keep its pass only if the wiring claim needs it, and say which for each.

Before changing anything, write `docs/evidence/sel193/prediction.md`: tests moved, tests kept and why, test-seconds saved with bounds, and what refutes it, from the counted tests and their measured seconds.

## RESULT

`cc_tasks/2026-12-08_SEL-193_..._RESULT.md`: tests moved and kept, seconds before and after, predicted against actual, and the gate minutes a launch-planning change now costs against the plan's 1 to 2 minutes.

# SEL-192: seam 3, the tree is read once per pass state, measured first

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-08. **Authored by:** factory coordinator, Desktop thread FCT-20, filing the next seam of seldon AD-041's migration on the operator's word of 2026-12-07 15:49 EST (separate the dispatcher into modular components) and 20:31 EST (a change tests only what it touches). SEL-187 (seam 2) landed; this is the plan's seam 3, as written.
**Governing:** AD-041 (R5: a test lives at the layer of its claim; R7: the seam order); `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` section "3."; `~/GitHub/CLAUDE.md` section 16.
**Prior art:** internal and held: the plan section above; SEL-183's `docs/evidence/sel183/` (the cProfile summaries); SEL-187's RESULT (its prediction missed because the plan counted tests that do not call the fixture; count the callers here before predicting); SEL-188R's classification and plan extension on main.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.7M tokens. Basis: the plan sizes it M; SEL-187 (size S) was estimated at 0.45M.
**Parts:** A 0.4, B 0.6.
**Network:** none
**Exclusive:** yes
**Touches:** seldon/commands/dispatch*.py, seldon/core/, tests/, docs/evidence/sel192/

Glob and read every sibling ADDENDUM of this file's own stem first.
**Do not run the whole suite in this session.** Re-run the five files the plan names, SEL-184's contract test and SEL-187's equality test, on the base and on the branch.

## Observed (from the plan)

git is 365 s of the five files' 1,556 s (23 %), over 12,965 calls; `ten_passes` makes 623; `tree_state` runs 10 to 11 times in one launching pass; `rev-parse` is 2,013 of `test_dispatch_launch.py`'s 4,059 calls.

## Part A: measure only

Log every git question a pass asks, with the pass state it was asked in, and count the repeats between two writes, over the five files' runs. Write `docs/evidence/sel192/repeats.md`: calls, repeats, share, seconds in repeats, and how many tests reach each repeat. Commit.

## Hypothesis and refutation (the plan's)

Part A finds at least a third of the calls repeat a question already answered in the same state; if so, Part B saves at least 7 % of the five files' time. Refuted if Part A finds fewer than 15 % repeats: then Part B is not built, and the RESULT says so.

## Part B: only if Part A supports it

The pass asks the workspace port once per state and hands the facts to the rules. No test's outcome changes; check that by running the named files on base and branch.

## RESULT

`cc_tasks/2026-12-08_SEL-192_..._RESULT.md`: repeats found, whether Part B was built, seconds before and after on the five files, predicted against actual.

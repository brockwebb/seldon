# SEL-078: the parallel union-merge test stops failing under load, so finished work is not kept off main by a failure it did not cause

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-11-30. **Authored by:** the factory coordinator (Desktop thread FCT-10; F-044, DN-003). A report from a project in use (F-030 item 4); factory F-052: the root cause of a recurring problem is fixed first.
**What is known before this starts (nothing re-measured by the coordinator).**
- SEL-074 (`247c3b91`) finished its work, passed its Stop gate, and was blocked at the merge `regate_red` at 2026-11-30T09:43Z. The full gate ran 4,185 tests in 4,135 s and one failed: `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid` (`{'a': 'blocked'} != {'a': 'completed'}`, line 262). Log: `logs/dispatch/2026-11-29_SEL-074_five_open_filings_are_answered_a_return_that_answers_two_the_held_ring_the_dashboards_other_protected_paths_and_fc26.gate.log`.
- The same test is on record as failing on main, not on the branch under test: SEL-047 (2 of 20 runs on main), SEL-049 and SEL-060 (load-sensitive), SEL-065's RESULT ("fails alone on the base tree `537bb2e`", `main_kept_moving` after 3 attempts), and SEL-068's RESULT (3 of 4 on the branch and 3 of 4 on a clean `git archive main`, side by side under the same load).
- Each red costs a 69-minute gate and holds every task behind it. SEL-074's block holds SEL-075 and factory FAC-132.
**Governing:** AD-034 (the merge and its re-gate; ADDENDUM 16, AD-034-R42, on a re-gate red that is main's); AD-037-R6. A fix that needs a decision none holds gets an addendum with prior art and a register record.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: SEL-049 (dispatcher timing tests made to wait on a condition) is the nearest class member. Reference class (factory `scripts/estimate.py --from-state`, 2026-11-29): build template 550k; raised because reproducing a load failure takes repeated runs.
**Parts:** A 0.5, B 0.5.
**Network:** none
**Exclusive:** yes (the dispatcher's merge code or its tests)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch

Glob and read every sibling `*parallel_union_merge_test_stops_failing_under_load*ADDENDUM*.md`.

## Part A: the cause

1. Reproduce the failure on main under load and alone, with counts (runs, failures), the way SEL-068 did.
2. Find why task `a` ends `blocked`: what moves main during the test (`main_kept_moving`), and whether that is a defect in the test's own setup, in the merge's retry, or a true race the dispatcher can meet in use. Say which, with the evidence.
3. Write the finding in the RESULT's first lines in plain words, including whether a real dispatcher can hit the same thing.

Acceptance:
- `check: sh -c "grep -q 'test_union_merge_of_two_event_appends_is_valid' cc_tasks/*parallel_union_merge_test_stops_failing_under_load*_RESULT.md"` passes.

## Part B: the fix, and its proof

1. Fix the cause Part A found. If the cause is in the merge, the fix gets a test that fails first. If it is in the test's setup, the test is made to wait on its condition, not on time. Do not mark it skipped, expected-to-fail or retried-until-green.
2. Prove it: the test run 20 times under the load that made it fail, with the count in the RESULT.
3. Say in the RESULT whether AD-034-R42 (ruled, not built) is still needed once this lands.

Acceptance:
- `check: python -m dotenv run -- python -m pytest tests/test_dispatch_parallel.py -q -p no:cacheprovider` passes.

## What not to do

- No skip, xfail, rerun plugin or widened timeout as the fix.
- No FUTURE item, and no SPEC-001 or secrets-standard work (F-030 item 4).

# SEL-079: a second parallel-dispatch test fails the merge gate under load, and the file's other timed waits are read for the same cause

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-11-30. **Authored by:** the factory coordinator (Desktop thread FCT-11; F-044, DN-003). A report from a project in use (F-030 item 4); factory F-052: the root cause of a recurring problem is fixed first.
**After:** dec54b2d
**What is known before this starts (read from the gate log by the coordinator; nothing re-run).**
- SEL-076 (`68107b7d`) finished its session and was blocked at the merge (`merge_blocked`) on 2026-11-30. Its gate log, `logs/dispatch/2026-11-30_SEL-076_merge_evidence_is_an_allow_list_of_declared_commands_and_a_verifications_evidence_is_a_tracked_file.gate.log`, ends `1 failed, 4331 passed, 8 skipped in 3087.18s`. The failure is `tests/test_dispatch_parallel.py::test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge`, at line 101: `AssertionError: timed out; states {'a': 'completed', 'b': 'completed'}`. Both tasks had completed when the wait gave up, so what timed out was the condition the test waits on, not the work.
- This is not the test SEL-078 (`dec54b2d`) names (`test_union_merge_of_two_event_appends_is_valid`). It is in the same file, and five dispatchers were running sessions on the machine during the gate.
- It is the third merge in one day held off main by a test in this file: SEL-074 twice (parked, F-027 item 2), SEL-076 once. Each red costs a gate of 51 to 69 minutes and holds every task behind it; SEL-075 and factory FAC-132 wait on this chain.
- Whether this test has failed on main before is not known to the coordinator. SEL-047, SEL-049, SEL-060 and SEL-068 are the tasks that measured this file under load.
**Governing:** AD-034 (the merge and its re-gate; ADDENDUM 16, AD-034-R42, on a re-gate red that is main's); AD-037-R6. A fix that needs a decision none holds gets an addendum with prior art and a register record.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: SEL-078, the same class (a load failure reproduced by repeated runs), was estimated at 0.8M; SEL-049 is the nearest finished member. Reference class (factory `scripts/estimate.py --from-state`, 2026-11-29): build template 550k.
**Parts:** A 0.5, B 0.5.
**Network:** none
**Exclusive:** yes (the dispatcher's merge code or its tests)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch

Glob and read every sibling `*second_parallel_dispatch_test_fails_the_merge_gate_under_load*ADDENDUM*.md`.

## Part A: the cause, and whether it is one cause

1. First step: read SEL-078's RESULT. If SEL-078 already found and fixed what makes this test time out, say so in this RESULT's first lines with the evidence, and do only steps 3 and 4 here.
2. Reproduce the failure on main under load and alone, with counts (runs, failures). Find which condition at line 101 was still false with both tasks `completed`, and whether that is a defect in the test's wait, in what the dispatcher records after completion, or a state a real dispatcher can be left in. Say which, with the evidence.
3. Read every timed wait in `tests/test_dispatch_parallel.py` (`_wait`, `_wait_settled` and their callers) against the causes SEL-078 and this task found. List each test that can fail the same way under load, with the reason, in the RESULT.
4. Write the finding in the RESULT's first lines in plain words: one cause or several, and whether a real dispatcher can hit it.

Acceptance:
- `check: sh -c "grep -q 'test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge' cc_tasks/*second_parallel_dispatch_test_fails_the_merge_gate_under_load*_RESULT.md"` passes.

## Part B: the fix, and its proof

1. Fix the cause Part A found, for this test and for each test step 3 listed. If the cause is in the dispatcher, the fix gets a test that fails first. If it is in a test's wait, the test is made to wait on its condition, not on time. Do not mark anything skipped, expected-to-fail or retried-until-green.
2. Prove it: the whole file run 20 times under the load that made it fail, with the count of red runs in the RESULT.
3. Say in the RESULT whether SEL-076 (`68107b7d`) and SEL-074 (`247c3b91`) can now be redriven, and whether AD-034-R42 (ruled, not built) is still needed.

Acceptance:
- `check: python -m dotenv run -- python -m pytest tests/test_dispatch_parallel.py -q -p no:cacheprovider` passes.

## What not to do

- No skip, xfail, rerun plugin or widened timeout as the fix.
- Do not redrive SEL-076 or SEL-074 from this task; the coordinator does that after this lands.
- No FUTURE item, and no SPEC-001 or secrets-standard work (F-030 item 4).

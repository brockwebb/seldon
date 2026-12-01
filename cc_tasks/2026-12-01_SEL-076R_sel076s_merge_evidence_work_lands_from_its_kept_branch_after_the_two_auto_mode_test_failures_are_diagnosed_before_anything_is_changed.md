# SEL-076R: SEL-076's merge-evidence work lands from its kept branch, after the two auto-mode test failures are diagnosed before anything is changed

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** the factory coordinator (Desktop thread FCT-11; F-044, DN-003), for SEL-076 (`68107b7d`, `merge_blocked: regate_red` twice: 2026-11-30T17:25Z and 2026-12-01T06:55Z; parked under factory F-027 item 2). No check-in filed its replay in the four hours after the second red.
**What is known before this starts (read from the gate logs by the coordinator; nothing re-run).** Round one's red was `tests/test_dispatch_parallel.py::test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge`, whose cause SEL-079 found and fixed. Round two's red, after SEL-077, SEL-078 and SEL-079 had merged, was two other tests: `tests/test_friction002_auto_mode.py::test_a_classifier_breaker_becomes_a_line_stop_with_the_classifiers_reason` (`IndexError: list index out of range`, line 76) and `::test_a_session_with_no_blocks_records_zero_and_is_not_stopped` (same error, line 102). Neither failed in round one's gate on this branch, and SEL-079's own full gate on main passed at 06:05Z. So on the record they fail only on this branch rebased onto today's main. That is an inference from three gate results. Read SEL-076's ADDENDUM 01 and ADDENDUM 02.
**Governing:** AD-034 (R26: a branch merges only on recorded evidence that a gate passed for its tip; the merge and its re-gate). No new decision.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.7M tokens. Basis: a replay (factory's replay class: median about 59k) plus a diagnosis by repeated test runs and a fix of unknown size on a branch of SEL-076's size (its own estimate; read it from its task file).
**Parts:** A 0.5, B 0.5.
**Network:** none
**Exclusive:** yes (the dispatcher's merge code or its tests)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch

Glob and read every sibling `*sel076s_merge_evidence_work_lands_from_its_kept_branch*ADDENDUM*.md`. Find the kept branch from SEL-076's last `worktree_kept` event; do not guess its name.

## Part A: diagnosis, with nothing changed

1. Replay: note this branch's tip, reset to SEL-076's kept branch, rebase onto the tip. A conflict is a finding: abort, restore the tip, write it in the RESULT and end.
2. Run the two tests alone on main and alone on the replayed branch, 10 times each, and give the counts. If they fail on main alone, main is red: say so in the RESULT's first line and stop; that is a different task.
3. If they fail only on the branch: read what the list indexed at lines 76 and 102 is built from, and which of SEL-077, SEL-078 or SEL-079 (its lazy command loading and its edits to callers that read `main.commands`) changed that source, or which of SEL-076's own changes did. One written hypothesis, tested by changing one thing.
4. Write the finding in the RESULT's first lines in plain words: which change on which side broke which assumption, and whether a real dispatcher or session meets the same thing or only the test does.

Acceptance:
- `check: sh -c "grep -q 'test_friction002_auto_mode' cc_tasks/*sel076s_merge_evidence_work_lands_from_its_kept_branch*_RESULT.md"` passes.

## Part B: the fix, and landing

1. Fix the cause Part A found, on this branch, with a test that fails first where the code allows one. No skip, no expected-failure mark, no retry, no changed index guard that hides an empty list.
2. Run the two tests alone 10 times, then SEL-076's own tests, then the full suite once.
3. Carry SEL-076's RESULT forward as this RESULT's body with a first section on the replay. Supersede nothing by hand; say in the RESULT that SEL-076 (`68107b7d`) is superseded by this task once it merges, for the check-in that reads it.

Acceptance:
- `check: python -m dotenv run -- python -m pytest tests/test_friction002_auto_mode.py -q -p no:cacheprovider` passes.

## What not to do

- Do not redo SEL-076's Parts.
- No FUTURE item, and no SPEC-001 or secrets-standard work (F-030 item 4).

# SEL-091: SEL-076's merge-evidence work lands from its kept branch with the import conflict resolved by rule, and the auto-mode red is reproduced the way the gate ran it before anything is fixed

**Status:** proposed
**Author:** factory coordinator, check-in OODA-150, 2026-12-01, from SEL-076R's RESULT (`973525d1`, finished 13:45Z) and OODA-149's drafted next step (OODA-149 stopped at its spend ceiling before filing; its RESULT is on its kept branch, commit `fd55ea1`).
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**What is known before this starts.** SEL-076R stopped at Part A step 1: rebasing SEL-076's kept branch `worktree-velvety-wondering-sunrise` (tip `79d7c6b`, base `1b75aec`) onto main conflicts in `seldon/commands/result.py`'s imports only, because SEL-081 (`9be6f83`) removed `import re` and SEL-076's `4b55a02` adds `import re` and `import subprocess` there. Taking SEL-076's side (`--theirs`) undoes SEL-081's other pyflakes edits and fails `test_sel081_no_pyflakes_message_in_the_package`; main's import block plus `import subprocess` alone passes it, and the other five commits apply cleanly. Both `tests/test_friction002_auto_mode.py` failures of SEL-076's round two passed 10 of 10 alone on main and on a scratch replay. The round-two red came from `pytest tests/ -n 6` with pytest-randomly, both on worker `gw1`, each a `dispatch once` that launched nothing. SEL-076R's hypothesis, not proved: an earlier test's leftover task named `"a"` in the shared test database on the same worker.
**Governing:** AD-034 (R26: a branch merges only on recorded evidence that a gate passed for its tip). No new decision.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: SEL-076R's 0.7M estimate, which stopped at step 1; this adds seeded `-n 6` runs on both sides and a fix of unknown size.
**Parts:** A 0.5, B 0.5.
**Network:** none
**Exclusive:** yes (the dispatcher's merge code and its tests)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch

Glob and read every sibling `*SEL-091*ADDENDUM*.md`, SEL-076R's RESULT, and SEL-076's ADDENDUM 01 (both files) and ADDENDUM 02. Confirm the kept branch exists before step 1; if it does not, say so and end.

## Part A: replay by rule, then reproduce the red as the gate ran it

1. Note this branch's tip, reset to `worktree-velvety-wondering-sunrise`, rebase onto the tip. Resolve `seldon/commands/result.py` by this rule: main's import block plus `import subprocess`, not `import re`. Any other conflict is a finding: abort, restore the tip, write it in the RESULT and end.
2. Run `python -m pytest tests/test_sel081_store_lock_and_reconcile.py::test_sel081_no_pyflakes_message_in_the_package`; it passes.
3. Reproduce the round-two red the way the gate ran it: `tests/test_friction002_auto_mode.py` with its xdist neighbours from the gate log (`logs/dispatch/2026-11-30_SEL-076_*_tracked_file.gate.log`, lines 155 to 266), under `-n 6` with pytest-randomly, at least five seeds per side, on main and on the replay. Give the counts per seed.
4. Test the shared-name hypothesis by changing one thing (for example, renaming one test's task from `"a"`), and say whether the red follows the change. Write the finding in the RESULT's first lines in plain words, and whether a real dispatcher meets it or only the test.

Acceptance:
- `check: python -m pytest tests/test_sel081_store_lock_and_reconcile.py::test_sel081_no_pyflakes_message_in_the_package -q -p no:cacheprovider` passes.
- `check: sh -c "grep -q 'test_friction002_auto_mode' cc_tasks/*SEL-091*_RESULT.md"` passes.

## Part B: fix the cause and land

1. Fix the cause Part A found, red first where the code allows. No skip, no expected-failure mark, no retry, no index guard that hides an empty list.
2. Run the auto-mode file under `-n 6` with the seeds that went red, then SEL-076's own tests, then the full suite once.
3. Carry SEL-076's RESULT forward as this RESULT's body with a first section on the replay. Say in the RESULT that SEL-076 (`68107b7d`) and SEL-076R (`973525d1`) are superseded by this task once it merges, for the check-in that reads it; supersede nothing by hand.

Acceptance:
- `check: python -m dotenv run -- python -m pytest tests/test_friction002_auto_mode.py -q -p no:cacheprovider` passes.

## What not to do

- Do not redo SEL-076's Parts.
- No FUTURE item, and no SPEC-001 or secrets-standard work (factory F-030 item 4).

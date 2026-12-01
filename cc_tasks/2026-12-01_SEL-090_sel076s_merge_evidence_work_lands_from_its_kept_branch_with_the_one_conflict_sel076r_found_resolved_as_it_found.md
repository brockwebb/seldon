# SEL-090: SEL-076's merge-evidence work lands from its kept branch, with the one conflict SEL-076R found resolved as it found

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** the factory coordinator (Desktop thread FCT-11; F-044, DN-003), from SEL-076R's RESULT (merged 13:45Z).
**What is known before this starts (SEL-076R's findings; nothing re-run by the coordinator).**
- SEL-076R stopped at its step 1 because its task said a rebase conflict is a finding. The conflict is one import block in `seldon/commands/result.py`: SEL-081 (`9be6f83`) removed `import re` as unused; SEL-076's fix commit `4b55a02` adds `import re` and `import subprocess` on the same lines.
- The resolution SEL-076R tested on a scratch replay: main's file plus SEL-076's one new import, `import subprocess`; `re` stays out because SEL-076's code does not use it. Taking SEL-076's side of the whole file undoes SEL-081's other edits and fails `test_sel081_no_pyflakes_message_in_the_package`.
- The two `tests/test_friction002_auto_mode.py` failures of SEL-076's second gate did not reproduce: 40 of 40 green alone, on main and on the scratch replay. So they were not this branch's and not main's when run alone. What made them fail inside the full gate is not known.
- That stop was the coordinator's own rule in SEL-076R ("a conflict is a finding: abort"). The same rule kept critical-thinking-ai's CTAI-043 from landing three times. This task does not carry it.
**Governing:** AD-034 (R26: a branch merges only on recorded evidence that a gate passed for its tip; the merge and its re-gate). No new decision.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: SEL-076R did the survey and the scratch replay inside 17 minutes; this applies its resolution, reruns SEL-076's tests and the full suite once, and reads one gate log if the gate is red.
**Parts:** A 1.
**Network:** none
**Exclusive:** yes (the dispatcher's merge code or its tests)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch

Glob and read every sibling `*sel076s_merge_evidence_work_lands_from_its_kept_branch_with_the_one_conflict*ADDENDUM*.md`. Read SEL-076R's RESULT in full first; it names the kept branch and the commits.

## Part A: replay, resolve, land

1. Note this branch's tip. Replay SEL-076's kept branch onto it.
2. Resolve the `result.py` conflict as SEL-076R found: main's file plus `import subprocess`. If main has moved again and there are other conflicts, resolve each by reading what both sides intended and keeping both intentions; write one line per file in the RESULT saying what you did and why. Stop only if two changes cannot both be kept and choosing between them changes behaviour a decision record governs; then say which record.
3. Run SEL-076's own tests, `tests/test_sel081_*`, and `tests/test_friction002_auto_mode.py` alone, then the full suite once.
4. If the merge gate is red after this session ends, the next check-in reads the gate log before anything else. To make that reading possible, put in the RESULT: the two auto-mode tests' durations alone on this machine now, and what at lines 76 and 102 is indexed (which list, built from what), so a red there under gate load can be told from a red caused by this branch.
5. Carry SEL-076's RESULT forward. Say in the first lines that SEL-076 (`68107b7d`) and SEL-076R are superseded by this task once it merges.

Acceptance:
- `check: python -m dotenv run -- python -m pytest tests/test_friction002_auto_mode.py -q -p no:cacheprovider` passes.
- `check: sh -c "grep -q 'import subprocess' seldon/commands/result.py"` passes.

## What not to do

- Do not stop on a conflict because this task did not name it.
- Do not redo SEL-076's Parts.
- No FUTURE item, and no SPEC-001 or secrets-standard work (F-030 item 4).

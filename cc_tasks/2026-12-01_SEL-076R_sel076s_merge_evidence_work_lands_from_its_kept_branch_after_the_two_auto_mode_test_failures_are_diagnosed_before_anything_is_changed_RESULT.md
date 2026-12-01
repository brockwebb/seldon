# RESULT: SEL-076R stopped at Part A step 1. The replay rebase conflicts with SEL-081, so nothing landed. Neither test_friction002_auto_mode failure reproduces alone, on main or on a scratch replay (40 of 40 green)

**Finding, in plain words.**

1. **The replay conflicts.** SEL-081 (`9be6f83`, merged 2026-12-01 06:41 EST, after SEL-076's round two) removed
   `import re` from `seldon/commands/result.py` as unused. SEL-076 Part B's fix commit (`4b55a02`) adds
   `import re` and `import subprocess` on the same lines, so rebasing SEL-076's kept branch onto this tip stops
   there. Step 1 says a conflict is a finding: abort, restore the tip, write the RESULT and end. So I aborted, and
   this branch is back at its launch tip `48c2906`. No Part B work and no SEL-076 code is on it.
2. **The conflict is in one block, the imports, but it has a trap.** If you resolve it by taking SEL-076's side of
   the file (`git checkout --theirs`), you also undo SEL-081's other pyflakes edits to `result.py`. That fails
   SEL-081's gate test `test_sel081_no_pyflakes_message_in_the_package`. The resolution that works is main's
   file plus SEL-076's one new import, `import subprocess`. `re` stays out because SEL-076's code does not use it
   either: pyflakes reports it unused on SEL-076's own side. With that resolution, the scratch replay passes the
   SEL-081 pyflakes test (1 passed). The rest of the rebase (5 commits) applies cleanly.
3. **Neither auto-mode test fails alone.** Both
   `tests/test_friction002_auto_mode.py::test_a_classifier_breaker_becomes_a_line_stop_with_the_classifiers_reason`
   and `::test_a_session_with_no_blocks_records_zero_and_is_not_stopped` passed **10 of 10 on main** (this tip,
   `48c2906`). They also passed **10 of 10 on a scratch replay** of the kept branch onto this tip (`/tmp`, a
   `git clone --shared`, with the resolution from item 2, at `ccb70b2`). Main is not red.
4. **So "the branch breaks them" is not supported.** The round-two red (gate log
   `logs/dispatch/2026-11-30_SEL-076_..._tracked_file.gate.log`, lines 155 to 266) came from the full gate,
   `pytest tests/ -n 6` with pytest-randomly on. Both failures were on the same xdist worker (`gw1`). In each,
   `dispatch once` exited 0 but appended no `dispatch_launched` (line 76) or no `dispatch_finished` (line 102). That
   means the pass chose no task. It does not mean the event list was built differently. That symptom, a pass that
   selects nothing for a task named `"a"`, matches a known trap in this repository: `task_states()` and selection
   look tasks up by name in the shared test DB, so an earlier test's leftover `"a"` on the same worker can make
   one test fail, and it passes alone. I have not proved this; it is the next session's hypothesis to test, not a
   finding. Whether a real dispatcher meets the same thing is not established. A real project does not reuse
   task names, so on what is known only the test does.

**Task:** `cc_tasks/2026-12-01_SEL-076R_sel076s_merge_evidence_work_lands_from_its_kept_branch_after_the_two_auto_mode_test_failures_are_diagnosed_before_anything_is_changed.md` (`973525d1`).
**Branch:** `worktree-spicy-wishing-wilkinson`, launch tip `48c2906`. This RESULT is the only commit on it. Not
merged or completed here.
**Addenda:** none exist for SEL-076R (the glob `*sel076s_merge_evidence_work_lands_from_its_kept_branch*ADDENDUM*.md`
matched nothing). I read SEL-076's ADDENDUM 01 (both files numbered 01) and ADDENDUM 02.
**Kept branch:** `worktree-velvety-wondering-sunrise`, tip `79d7c6b`, base `1b75aec`. It comes from SEL-076's last
`worktree_kept` event (`e4234479`, 2026-12-01T06:55:33Z, `merge_blocked: regate_red`).
**Superseding:** SEL-076 (`68107b7d`) is not superseded by this task, because nothing landed. It stays parked on its
kept branch.

Recall used: none

**Spend:** this session's tokens only. No model or network calls from code. The tokens are in the dispatch log.

## What was done (Part A, as far as the conflict rule allows)

| Step | Done | Evidence |
|---|---|---|
| 1 Replay | rebase onto `48c2906` conflicted at `4b55a02` in `seldon/commands/result.py` (imports only). Aborted, and the branch was reset to `48c2906` | the conflict hunk is in item 1 above |
| 2 Counts, main | 10/10 and 10/10 pass | `/tmp/sel076r/runs.py <tree> 10`: each test run alone, `-p no:randomly`, `PYTHONPATH=<tree>` |
| 2 Counts, replay | 10/10 and 10/10 pass | same script on the scratch clone at `ccb70b2`. `seldon.__file__` was confirmed to load from the clone |
| 3 Source of the list | not reached. Both lists come from `_payloads(p, event_type)` over the test project's event store. They are empty because no launch happened, not because SEL-077, SEL-078 or SEL-079 changed how the list is built | gate log lines 240 to 262 |
| 4 Finding | the four items at the top | n/a |

I ran the scratch replay twice. The first run resolved the conflict with `--theirs` and showed the trap in item 2:
pyflakes flagged `re`, two `seldon.core.graph` imports and two f-strings, all of which SEL-081 had cleared. Its
test counts (also 10/10 and 10/10) are superseded by the second run, which used the correct resolution.

## For the next round (the check-in that files it)

1. Replay the kept branch `worktree-velvety-wondering-sunrise` and resolve the single `result.py` conflict as in
   item 2 above: keep main's import block and add `import subprocess`. Confirm with
   `python -m pytest tests/test_sel081_store_lock_and_reconcile.py::test_sel081_no_pyflakes_message_in_the_package`.
2. To reproduce the auto-mode red, run it the way the gate did: the full file and its xdist neighbours, under
   `-n 6` with pytest-randomly seeds, on both main and the replay. Running each test alone 10 times reproduces
   nothing on either side.
3. Hypothesis to test first: shared-DB name collision on task `"a"` within worker `gw1`. Test it by renaming one
   test's task (changing one thing).

## Commits

- this RESULT only.

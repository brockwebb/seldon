# RESULT: SEL-090. SEL-076's kept branch is replayed onto main with the `result.py` conflict resolved as SEL-076R found. A second collision was fixed: SEL-076's AD-034 ADDENDUM 19 is now 21. Full suite green (4539 passed, 8 skipped)

**Superseding:** once this task merges, it supersedes SEL-076 (`68107b7d`) and SEL-076R. SEL-076's code, tests,
addendum and register records land through this branch. SEL-076R only diagnosed and landed nothing.

**Task:** `cc_tasks/2026-12-01_SEL-090_sel076s_merge_evidence_work_lands_from_its_kept_branch_with_the_one_conflict_sel076r_found_resolved_as_it_found.md`.
**Branch:** `worktree-resilient-mixing-pancake`. Launch tip `ba2ca678` (main). This session did not merge or complete it.
**Addenda:** none. Only the base task file matched `2026-12-01_SEL-090_*`.
**Kept branch replayed:** `worktree-velvety-wondering-sunrise`, tip `79d7c6b`, base `1b75aec`. These are SEL-076R's
RESULT's names, and I checked them with `git log 1b75aec..worktree-velvety-wondering-sunrise` (6 commits).

Recall used: seldon:2026-12-01_SEL-076R_sel076s_merge_evidence_work_lands_from_its_kept_branch_after_the_two_auto_mode_test_failures_are_diagnosed_before_anything_is_changed_RESULT

That RESULT gave the resolution (main's imports plus `import subprocess`) and the `--theirs` trap. I followed both.

**Spend:** this session's tokens only. Code made no model or network calls.

## Part A

| Step | Done | Evidence |
|---|---|---|
| 1 Replay | `git cherry-pick 1b75aec..worktree-velvety-wondering-sunrise` onto `ba2ca678`. Five of the six commits applied cleanly | commits `b8f21c71` to `fcb9ba80`; the resolution is in `c775c808` |
| 2 Conflict | `4b55a02` conflicted in `seldon/commands/result.py`'s import block. Resolved to main's block plus `import subprocess` only. `pyflakes seldon/commands/result.py` is silent | `grep -q 'import subprocess'` passes |
| 2 Second collision | see the per-file lines below. It is not a git conflict, but both changes have to be kept | commit `e9445a6d` |
| 3 Targeted tests | SEL-076 A and B, `test_sel081_*`, `test_friction002_auto_mode.py`, and every other test file the replay touches (sel062c, sel067, sel070a, sel071a, sel072a): **321 passed** (`-n 4`) | this session |
| 3 Full suite | `pytest tests/ -n 6 -q -p no:cacheprovider`, `PYTHONPATH` set to this worktree, dotenv loaded: **4539 passed, 8 skipped, 0 failed in 24 min 57 s, EXIT 0** | `/tmp/sel090_suite.log` |
| Acceptance | `python -m dotenv run -- python -m pytest tests/test_friction002_auto_mode.py -q -p no:cacheprovider`: 6 passed. `sh -c "grep -q 'import subprocess' seldon/commands/result.py"`: exit 0 | this session |

### One line per file resolved (step 2)

- `seldon/commands/result.py`: kept main's import block, which carries SEL-081's removal of the unused `import re`, and
  added SEL-076's `import subprocess`, which its code uses. `re` stays out because SEL-076's code does not use it.
- `docs/design/AD-034_ADDENDUM_19_merge_evidence_is_an_allow_list_...md` became `AD-034_ADDENDUM_21_...`. Main
  already has an ADDENDUM 19 (SEL-078, the store-append rule behind R43) and an ADDENDUM 20 (SEL-081, R44). Both
  came after SEL-076 numbered its own. The content and the line numbers are unchanged, and only the heading number
  changed.
- `docs/decisions/register/pending/*_seldon-ad-034-r26_amend.yaml` and `*_r41_amend.yaml`: the receipt paths now
  point to ADDENDUM 21. The records were re-made through `Register.append_pending`, which re-hashes them, so the new
  provisional ids are `8ced063b…` and `b942e86b…`. No other change. `seldon decision check`: `register: clean`. No
  file referred to the old ids. Main has no amendment to R26 or R41 after SEL-072's (register 00453 and 00454), so
  SEL-076's amendments still sit directly on the current text.
- `seldon/core/dispatch.py`, `seldon.yaml`, `tests/test_sel062_part_c.py`, `tests/test_sel070_part_a.py`,
  `tests/test_sel072_part_a.py` and `tests/test_sel076_part_a.py`: SEL-076's comments and the one refusal message
  (`dispatch.py`, "SEL-076, AD-034 ADDENDUM 21") now say ADDENDUM 21. I did not edit SEL-076's own RESULT, which still
  says "ADDENDUM 19" on two lines. It is the historical record of that session, and this line is its erratum.

## Step 4: reading a red auto-mode test under gate load

**Durations alone on this machine now** (`-p no:randomly --durations=0`, the two tests in one run, dotenv loaded):

- `test_a_classifier_breaker_becomes_a_line_stop_with_the_classifiers_reason`: call 14.44 s, setup 1.47 s.
- `test_a_session_with_no_blocks_records_zero_and_is_not_stopped`: call 9.51 s, setup 0.06 s, teardown 0.70 s.

In this session's full `-n 6` run, both passed.

**What lines 76 and 102 index.**

- Line 76 is `launch = _payloads(p, D.EVENT_LAUNCHED)[-1]`.
- Line 102 is `fin = _payloads(p, D.EVENT_FINISHED)[-1]`.
- `_payloads(p, kind)` (line 41) is `[e["payload"] for e in read_events(p) if e["event_type"] == kind]`. It reads the
  **test's own temporary project** event store (`tmp_path/proj/seldon_events.jsonl`, made by
  `dispatch_scaffold.make_project`). It filters to `dispatch_launched` and `dispatch_finished` respectively.
- Each list is empty only when the one `seldon dispatch once` pass in that test launched nothing, and that pass still
  exits 0. That makes the IndexError a "the pass chose no task" symptom, not a symptom of how the event list is built.

**What this rules in and out for the next reader.**

- `register()` (`tests/dispatch_scaffold.py:127`) already deletes any earlier `ResearchTask {name: "a"}` before it
  registers one (SEL-043 ADDENDUM 01).
- The test database is per xdist worker (`tests/testdb.py`, `seldon-test-p<pid>`).
- The selection path also drops graph tasks whose `source_file` is not in the project (`source_file_missing`,
  `seldon/core/dispatch.py:1613`).
- So SEL-076R's hypothesis, a leftover `"a"` on the same worker, is weaker than it stated. A stale same-name node
  cannot survive into the test.
- A red there under gate load should be read from the pass's own refusal. The test discards `res.output` on the
  breaker test once the exit is 0, and asserts nothing on it in the other test. The likeliest candidates are a
  launch-time refusal sensitive to host load or time, such as a launch gate or a reservation, rather than this
  branch.
- A red caused by this branch would show up in its own tests (`tests/test_sel076_*`) or in the merge-evidence code
  path. These two tests do not touch either.

## SEL-076, carried forward

SEL-076's RESULT (`cc_tasks/2026-11-30_SEL-076_..._RESULT.md`, on this branch) still stands for what the work is:

- Part A: merge evidence is an allow-list of declared command templates (`dispatch.evidence_commands`, default
  pytest), matched word for word on the executed argv. This is REVIEW-004 F-01 and F-09, amending R26 and R41.
- Part B: a verification's evidence is a tracked file, and only live Results' receipts are checked. This is
  REVIEW-004 F-02 and F-03.
- The four Issues (`aa96355f`, `61ded43b`, `a2f9c80a`, `95ffb681`) and their traces are as that RESULT records.

The one correction is the addendum number, now 21. Neither Part was redone.

## Commits

- `b8f21c71`, `b608a2fa`, `c775c808` (carries the `result.py` resolution), `63615d12`, `fe6744c1`, `fcb9ba80`:
  SEL-076's six commits replayed.
- `e9445a6d`: ADDENDUM 19 renumbered to 21, its references updated and the pending records re-made.
- Last: this RESULT.

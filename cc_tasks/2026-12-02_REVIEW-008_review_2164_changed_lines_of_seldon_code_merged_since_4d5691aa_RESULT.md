16 findings (0 blocker, 2 major, 9 minor, 5 note): 0 fixed, 13 queued (to 2 follow-up tasks), 3 declined (3 wont_fix).

# RESULT: REVIEW-008, a review of seldon's code merged from 4d5691aa to e32d3b5c by a session that did not write it

Recall used: none. None of the eight hits changed the approach. The task set the method, and the harness is factory's. The records of REVIEW-007, REVIEW-006 and REVIEW-005 (not hits) set the format and the class rulings.

Spend: 336,138 tokens counted at Part A's `part_complete`, against an estimate of 900k. The reviewer subagent used 198,374 of them. Part B was the `issues` re-run, the suite and this file. No addendum existed.

## Coverage

- `git merge-base --is-ancestor e32d3b5c main` held (exit 0).
- `git diff --no-renames 4d5691aa e32d3b5c`, over the counted globs less the exclusions, gives **2164 changed lines in 49 files**. That matches the task's count.
  - The range covers SEL-081, SEL-082, SEL-084 through SEL-089, and a lint sweep.
- The diff went to `/tmp/wk_b8x3/change.diff` (3,157 lines) as one group.
- One fresh general-purpose subagent ran the task's prompt in order:
  - the scope paragraph naming `CLAUDE.md` and `~/GitHub/CLAUDE.md`;
  - `review_prompt_change.md` with the diff path;
  - `review_prompt_generic.md` verbatim.
- It ran the eight lenses in turn and produced the removed-guard table: 198,374 tokens, 47 tool calls, 6 min 19 s.
- Its report is kept verbatim in `docs/reviews/2026-12-02_REVIEW-008_review_2164_changed_lines_of_seldon_code_merged_since_4d5691aa/reviewer_part1.md`.
- Its 21 lens findings merged into 16 rows. `review.md` gives the live reading behind each verdict.
  - **F-02 was confirmed by running it.** `controls.simple_commands` reads `HOME=/tmp/p; cd && cat g/x` and `export HOME=/tmp/p && cd && cat g/x` in the hook's home.
  - **F-08 was confirmed by running it.** `event_store: null` passes `event_store_refusal`, and the readers then raise `AttributeError`.
  - **F-03 was downgraded from major to minor.** No repository under `~/GitHub` other than seldon holds an `AD-036_*.md`.
- `review_findings.py check` reports "16 finding(s); 13 queued, 3 wont_fix: OK".

## Fixes

None. No finding is in a class this task may fix (`data_loss`, `unbounded_spend` or `operator_authority`). The rulings are in `review.md` § Classes:

- **F-02** is a guard spelling that gets through. It is class `other`, as REVIEW-003, REVIEW-005 and REVIEW-007 classed theirs.
- **F-01 and F-05** let verdict work go past its per-note bound. Each extra filing is still bounded, so neither is spend without bound.
- **F-10** prints the operator's remedy where an agent reads it.

No code was changed and no test was written.

## Follow-up tasks (two, the limit)

Both were checked with `stations.part_criteria(text, "A")` first, which returned `section_found: True` with their checks. Both were then filed with `seldon cc file`. Each carries `**After:**` this task's stem and `**Found in:**` its first finding.

- **SEL-100** (task 42fd05b1): F-01 and F-03 to F-07. File: `cc_tasks/2026-12-02_SEL-100_verdict_work_is_filed_once_per_note_family_counts_a_stalled_filing_and_records_the_filing_in_one_write.md`
  - F-01: verdict work is keyed by note family.
  - F-03: the Governing line of the verdict task does not resolve to a consumer's own AD-036.
  - F-04: a stalled filing counts against the bound.
  - F-05: the filing record is written in the same write as the registration.
  - F-06 and F-07: registration's verify is ordered after its refusals and bounded.
- **SEL-101** (task 2f4826a3): F-02, F-08 to F-11, F-13 and F-14. File: `cc_tasks/2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor.md`
  - F-02: the guard handles a bare `cd` after a line-level `HOME` change.
  - F-08: one accessor for the store path, and a null block refused at load.
  - F-09: the holder record does not depend on `TMPDIR`.
  - F-10: the `kickstart` notice is marked as the operator's step.
  - F-11: registration commits only its own lines.
  - F-13: links are projected idempotently, or the RESULT records that this needs a new decision.
  - F-14: the stale-code notice compares a digest, not mtimes.

## Declined (evidence in `findings.yaml`)

- **F-12, wont_fix.** `dedupe-links` restamps the edge it recreates. The log keeps every assertion (AD-001), and copying an earlier actor onto a new event would make the event name an author it did not have.
- **F-15, wont_fix.** `model_call_ceiling` in the SEL-089 run's config is commented "recorded, not enforced". The run makes no model call: `prior_art.py` names no model client. The run is finished.
- **F-16, wont_fix.** The SEL-084 census skips undecodable lines without counting them. On 2026-12-02 the nine stores it reads held 0 undecodable lines out of 127,594, so the skip changed no number.

## Issues and orphans

- `review_findings.py issues` ran in Part A, after both follow-ups were registered: "16 created or updated, 0 failed". It linked each queued Issue `REMEDIATED_BY` its task.
- The Part B re-run reported "0 created or updated, 0 failed, 16 already done of 16", and the findings table was already current.
- `review_findings.py orphans` lists **13 of 16**: F-01 to F-11, F-13 and F-14, each "fix task not completed (proposed); no VERIFIED_BY test".
  - These are the queued findings. They clear when SEL-100 and SEL-101 complete.
  - The three declined findings are not orphans.

## Suite

- **Command:** `PYTHONPATH=<worktree> python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`, run in this worktree in its own session (`start_new_session=True`, launcher `/tmp/wk_b8x3/run_suite.py`).
- **Result: 4605 passed, 8 skipped in 1081.93s (0:18:01), EXIT=0.** Log: `/tmp/wk_b8x3/suite.log`.
- This branch changes no code. It adds `docs/reviews/`, two task files, this RESULT and event lines, so the run exercised main's code.

## Stop gate: why the Part gate cannot pass on this branch

- The Stop gate's `seldon gate run` (scoped: documents, event_store, task_records) exited 1 with `ImportError: Error importing plugin "seldon_gate_recorder": No module named 'seldon_gate_recorder'`. No test ran.
- **Cause, on main and not in this branch:**
  - `9c8c7d79` (task e460f42c, numbered SEL-094) makes the gate load `seldon_gate_recorder` from a directory it puts first on `PYTHONPATH` (`seldon/core/gate_plan.py:_recorder_env`).
  - Main's `seldon.yaml` gate commands (`dispatch.gate_command`, `dispatch.gate.test_command`) both start with `env PYTHONPATH=.`. That replaces the variable and drops the directory, so every pytest the gate starts fails on import.
  - This is SEL-094 ADDENDUM 01's finding: issue `af026d7e`, and the factory filing `cc_tasks/2026-12-02_filing_from_factory_a_change_to_the_gate_command_cannot_pass_a_merge_gate_that_runs_mains_command.md`.
- **The fix exists.** It is `c0e7eb46`, which changes both commands to `env PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"` and adds a test. It is on `worktree-magical-sauteeing-brooks` and `worktree-jiggly-pondering-nautilus`, not on main (`git branch --contains c0e7eb46`, read 2026-12-02).
- **Not fixed here.** This task may not change code or configuration outside the three classes. A copy of another task's two-line `seldon.yaml` change would also send this branch's gate to the full tier, which runs main's same broken command.
- **The review itself is not in question.** The full suite passed in this worktree (above). That run used the command without the recorder.
- **What lands it:** once `c0e7eb46` (or the filing's general fix) is on main, redrive this task. Its branch needs no change.

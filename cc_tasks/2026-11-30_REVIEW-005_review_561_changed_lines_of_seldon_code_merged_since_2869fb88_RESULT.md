13 findings (0 blocker, 2 major, 7 minor, 4 note): 0 fixed, 9 queued (to 2 follow-up tasks), 4 declined (4 wont_fix).

# RESULT: REVIEW-005, a review of seldon's code merged from 2869fb88 to 2cf974c1 by a session that did not write it

Recall used: none. None of the eight hits changed the approach. The task set the method, and the harness is factory's. REVIEW-003's and REVIEW-004's records were the precedent for the format and the class rulings, but neither was a recall hit.

Spend: about 330k tokens. 298,431 were counted at Part A's `part_complete`, and the reviewer subagent used 163k of them. Part B was the issues re-run, the suite and this file. No session was interrupted.

## Coverage

- `git merge-base --is-ancestor 2cf974c1 main` held.
- `git diff --no-renames 2869fb88 2cf974c1` over the task's counted globs and exclusions came to **561 changed lines in 18 files**, which matches the task's count. That range is SEL-073, SEL-077 and SEL-078.
- 561 is under the 3,000-line limit, so there was one group: `/tmp/chg_r5a/change.diff`.
- One fresh general-purpose subagent ran the task's prompt in order: the scope paragraph, `review_prompt_change.md` with the diff path, then `review_prompt_generic.md` verbatim. It finished all eight lenses and the removed-guard table, using 163k tokens and 50 tool calls in 7 min 11 s. Its report is kept verbatim in `docs/reviews/2026-11-30_REVIEW-005_review_561_changed_lines_of_seldon_code_merged_since_2869fb88/reviewer_part1.md`.
- 22 lens findings and a lint reading merged into 13 rows. `review.md` names each merge.
  - **8 are CONFIRMED.** F-01 and F-02 were confirmed by running `controls.refusal` against this snapshot and against `2869fb88`'s package (`/tmp/chg_r5a/probe/p.py`; the table is in `review.md`).
  - **5 are PLAUSIBLE.** None was shown wrong.
- `review_findings.py check` printed "13 finding(s); 9 queued, 4 wont_fix: OK".

## Fixes

None. No finding is in a class this task may fix (`data_loss`, `unbounded_spend`, `operator_authority`).

- **F-01 and F-02 (major) are the nearest case.** SEL-073 introduced both as regressions in the session guard:
  - a file tool's path holding `$` is no longer refused;
  - `pushd -n`, `popd` and `pushd +N` move the parser's directory where the shell is not.

  All of these were refused at `2869fb88`. AD-038-R44 declares the guard a deny-list of spellings and not complete mediation, and its known gaps do not refuse a launch. REVIEW-003 classed the same kind of finding `other` (its F-03 and F-04), and this record does the same.
- **F-04** (a store-lock wait without a deadline) spends nothing while it waits.

No code was changed and no test was written.

## Follow-up tasks (two, the limit)

Both were filed with `seldon cc file` in Part A, after `stations.part_criteria(text, "A")` returned `section_found: True` with one check for each. Each carries `**After:**` this task and `**Found in:**` its first finding.

- **SEL-080** (task 08adff65) covers F-01 and F-02: the guard's two regressions, their plants and tests, and `cd -`. File: `cc_tasks/2026-12-01_sel_080_the_session_guard_refuses_again_the_paths_sel_073_let_through.md`.
- **SEL-081** (task 7ddfd29e) covers F-03 to F-09. File: `cc_tasks/2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task.md`.
  - F-03: one store path for the lock and the writers.
  - F-04: a bounded lock wait that names its holder.
  - F-05: a restart notice for writers started before the lock.
  - F-06: the reconciler registers as itself, on Desktop's behalf.
  - F-07: the store is committed again after a Desktop registration.
  - F-08: the README lists pyflakes.
  - F-09: the pyflakes gate.

Both acceptance checks run `python -m dotenv run -- ...` without `-f "$SELDON_PRIMARY_CHECKOUT/.env"`. A check runs without a shell, so that variable never expands (the open factory filing `2026-11-30_filing_from_factory_a_check_that_names_an_environment_variable_never_runs`), and `.env` is linked into every worktree.

## Declined (wont_fix, each with evidence in `findings.yaml`)

- **F-10:** a premise's timeout count spanning a hold on another premise's Issue is SEL-077's ruling on REVIEW-004 F-05. It is stated with its Kubernetes `failureThreshold` prior art at `seldon/core/stations.py:1703-1714`.
- **F-11:** the broad except in `_register_committed` misreports only a multi-file call, and its one caller passes one commit's paths (`seldon/core/reconcile.py:526`).
- **F-12:** replacing the store's locking design is a new decision, and AD-034-R43 is the accepted one.
- **F-13:** validating all of `seldon.yaml` against one schema is a new decision.

## Issues and orphans

- `review_findings.py issues` created all 13 Issues in Part A, after the dispositions were set and the follow-ups were registered. Re-run in Part B, it printed "0 created or updated, 0 failed, 13 already done of 13", and the findings table was already current.
- `review_findings.py orphans` lists **9 of 13**: F-01 through F-09, each "fix task not completed (proposed); no VERIFIED_BY test". These are the queued findings. They clear when SEL-080 and SEL-081 complete. The four declined findings are not orphans.

## Suite

- **Run:** `PYTHONPATH=. python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`, in this worktree with its linked `.env`.
- **Result: 4223 passed, 8 skipped in 1736.60s (0:28:56), EXIT 0.** Log: `/tmp/chg_r5a/suite.log`.
- **The first attempt was killed before it finished.** It ran as `nohup sh ... &`, and its pytest controller died at 35%: workers raised "OSError: cannot send (already closed?)" and no EXIT line was written. That attempt had shown one `F` at 6%, and the log does not name the test. The second attempt ran in its own session (`start_new_session=True`, `/tmp/chg_r5a/launch.py`) at load averages of 22 to 78 and was green throughout.
- **This branch changes no code.** It adds `docs/reviews/`, two task files, this RESULT and event lines, so both runs exercised main's code.

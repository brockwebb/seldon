21 findings (0 blocker, 3 major, 14 minor, 4 note): 1 fixed, 18 queued (to 2 follow-up tasks), 2 declined (1 duplicate, 1 wont_fix).

# RESULT: REVIEW-003, a review of seldon's code merged from fe88fb5c to 3b2d2be1 by a session that did not write it

Recall used: none. None of the eight hits changed the approach: the task fixed the method, the harness is factory's, and REVIEW-002's RESULT and record (not a recall hit) were the precedent this run followed, including filing the follow-ups before creating the Issues. Round two's recall hits (the same eight plus SEL-019's RESULT) changed nothing either: ADDENDUM_01 fixed the round's steps.

## Round two (ADDENDUM_01)

- **Replayed tip.** This branch's tip before any commit was `94789f8d` (main's dispatcher record commit). `git reset --hard worktree-shimmering-soaring-snowglobe` (`5ce9f24a`), then `git rebase 94789f8d`: clean, 11 commits replayed, two registration-record commits dropped as already upstream (SEL-072's `b35e9ab`, SEL-073's `15d0d60`). Parts A and B were not redone.
- **Five isolated runs** of `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid` (`python -m dotenv run -- env PYTHONPATH=. python -m pytest ... -q -p no:cacheprovider`, the linked `.env`), 2026-11-29 local:
  1. `1 passed in 40.02s`; load averages 8.91 5.76 7.24
  2. `1 passed in 44.27s`; load averages 7.92 5.89 7.21
  3. `1 passed in 42.53s`; load averages 8.01 6.31 7.30
  4. `1 passed in 39.00s`; load averages 9.63 6.91 7.47
  5. `1 passed in 39.08s`; load averages 6.75 6.51 7.29
- **Judgement.** 0 red in 5, within the addendum's "at most one red, each `main_kept_moving`" rule: the merge gate's one red is the known intermittent at its known rate (SEL-047/SEL-048 2 of 20; `docs/evidence/sel055/README.md` line 25), not a regression from F-05. No comparison run on `main` was needed. The merge gate re-runs.

## Coverage

- `git merge-base --is-ancestor 3b2d2be1 main` held.
- `git diff --no-renames fe88fb5c 3b2d2be1` over the task's counted globs and exclusions came to **879 changed lines in 11 files**, the task's own count (SEL-068, SEL-069 and SEL-070's code).
- Under the 3,000-line limit, so one group: `/tmp/kv_delta_c/part1.diff` (1,441 lines with context).
- One fresh general-purpose subagent ran the task's prompt: the scope paragraph, `review_prompt_change.md` with the diff path, then `review_prompt_generic.md` verbatim. It finished all eight lenses and the removed-guard table: 163k tokens, 50 tool calls, 8 min 2 s. Its report is kept verbatim in `docs/reviews/2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c/reviewer_part1.md`.
- The worktree stood at main `46a4727` (SEL-071 merged past `3b2d2be1`); every location in the record is that snapshot's line, re-read there.
- 24 lens findings and one lint reading merged into 21 rows (merges named in `review.md`). Two lint "unused imports" were declined without a row: they are `# noqa: F401` side-effect imports on their face.
  - 14 CONFIRMED, four of them by running (F-01, F-03/F-04 guard probes, F-06, F-05's red test); 7 PLAUSIBLE. None rejected.
- `review_findings.py check`: "21 finding(s); 1 fixed, 18 queued, 1 duplicate, 1 wont_fix: OK".

## Fix (class `data_loss`)

- **F-05: the worktree lease kept a reaped session's pid as `session_pgid`.** SEL-068 records the inspected session's group at spawn so a pass can end an orphaned session; nothing cleared it. After `_run` returns, the pid is free for reuse while the finish and merge run (up to a full gate). A supervisor dying in that window leaves the next pass to `killpg` whatever group now holds that pid: another dispatched session or an operator's shell job. Fix: `_supervise` drops the field as soon as `_run` returns (`seldon/commands/dispatch_worktree.py:753-756`; `_lease_update` gained `drop=`). Prior art: pidfd (`pidfd_open(2)`) exists because a bare pid names a process only until its parent reaps it.
  - Red first (commit `bda03ef`): `tests/test_review003_session_pgid.py::test_the_lease_stops_naming_the_session_group_once_the_session_has_exited` failed with the lease holding `'session_pgid': 987654` at the finish.
  - Green (commit `105448d`), with the two existing orphan tests in `tests/test_dispatch_parallel.py` (`killed_supervisor`, `orphaned_session_terminated`) still passing: 3 passed.

No other finding is of a fixable class; each call is grounded in `review.md` ("Class"), following REVIEW-001 F-06/F-08 and REVIEW-002 F-04/F-08/F-10.

## Follow-up tasks (2, both `After` this task, each with `**Found in:**` its first finding)

- **`cc_tasks/2026-11-29_SEL-072_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_stations_smaller_review_003_findings.md`** (e4352732): F-01 (evidence classified as a shell list while checks run as argv; free-text patterns), F-02 (unrunnable checks counted), F-09, F-11 (a KLUDGE at its teardown date), F-12, F-14, F-15, F-20, F-21.
- **`cc_tasks/2026-11-29_SEL-073_the_guard_reports_its_unreached_spellings_the_reconcile_block_is_validated_and_the_readme_says_what_ships.md`** (73ad8c5b): F-03 (brace, `$'…'`, `sh -c`, `$(…)` unreported), F-04 (`cd -P`, `pushd`), F-06 (NaN and unknown keys in `reconcile:`), F-07, F-08, F-10, F-16, F-17 (README's Current State), F-18.

## Declined

- **F-13, `duplicate`:** L4-2's untested cases are the test halves of other findings; F-05's test covers one, SEL-072 and SEL-073 owe the rest.
- **F-19, `wont_fix`:** lane tasks meeting only at the rebase is AD-038-R40 as amended by ADDENDUM 20; the alternative changes that ruling, which a review may not.

## Issues and orphans

`review_findings.py issues` created 21 `review_finding` Issues, 0 failed (checkpoint `issues.jsonl` beside the record); each queued one carries `REMEDIATED_BY` its follow-up. The Part B re-run: "0 created, 0 failed, 21 already done of 21".

`review_findings.py orphans` lists **19 of 21**: F-05 ("fix task not completed (in_progress)", clears when this task completes) and the 18 queued findings ("fix task not completed (proposed); no VERIFIED_BY test", clearing when SEL-072 and SEL-073 complete with their tests). F-13 and F-19 are not orphans.

## Suite

`python -m dotenv -f <primary>/.env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`, with `PYTHONPATH` this worktree, on this branch after the fix and the Issues (`224ea24`): **4,042 passed, 8 skipped in 2,638.41 s (0:43:58), EXIT=0**. Green on the first run, `test_union_merge_of_two_event_appends_is_valid` included.

## Departures from the letter

- **The follow-ups were filed and F-05 was fixed before the Issues were created**, so each Issue was created once with its final disposition (the checker's key hashes the whole row; a later re-disposition would make a second Issue). The Part B re-run of `issues` therefore had nothing to do.
- **Spend:** the Part A boundary recorded 297,670 tokens against the 0.5 share of a 1.4M estimate; the reviewer took 163k of it. At the Part B boundary the total was 304,535 tokens against the 1.4M estimate (wall 4,002 s, most of it the 44-minute suite).

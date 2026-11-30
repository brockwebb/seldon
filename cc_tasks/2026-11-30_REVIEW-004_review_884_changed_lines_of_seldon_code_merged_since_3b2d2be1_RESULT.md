13 findings (0 blocker, 2 major, 9 minor, 2 note): 0 fixed, 10 queued (to 2 follow-up tasks), 3 declined (1 rejected, 2 wont_fix).

# RESULT: REVIEW-004, a review of seldon's code merged from 3b2d2be1 to 2869fb88 by a session that did not write it

Recall used: none. None of the eight hits changed the approach. The task fixed the method and the harness is factory's. REVIEW-003's RESULT and record were the precedent, but they were not recall hits.

Spend: about 330k tokens across two sessions (310,280 at Part A's `part_complete`). The first session was interrupted by a transport failure (host_slept) after Part A; this is resume 1.

## Coverage

- `git merge-base --is-ancestor 2869fb88 main` held.
- `git diff --no-renames 3b2d2be1 2869fb88` over the task's counted globs and exclusions came to **884 changed lines in 21 files**, which matches the task's count. That range is SEL-071, SEL-072 and REVIEW-003's F-05 fix.
- 884 is under the 3,000-line limit, so there was one group: `/tmp/kt_magpie_chg/change.diff`.
- One fresh general-purpose subagent ran the task's prompt in order: the scope paragraph, then `review_prompt_change.md` with the diff path, then `review_prompt_generic.md` verbatim. It finished all eight lenses and the removed-guard table, using 181k tokens and 55 tool calls in 9 min 30 s. Its report is kept verbatim in `docs/reviews/2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1/reviewer_part1.md`.
- 23 lens findings merged into 13 rows. `review.md` names each merge.
  - 7 are CONFIRMED. F-01 was confirmed by running a classifier probe (`/tmp/kt_magpie_probe/p.py`).
  - 6 are PLAUSIBLE. One of them, F-11, was shown wrong on reading and is rejected.
- The pyflakes reading's unused imports and empty f-strings are on lines that predate the diff, so they have no row.
- `review_findings.py check` printed "13 finding(s); 10 queued, 1 rejected, 2 wont_fix: OK".

## Fixes

None. No finding is in a class this task may fix (`data_loss`, `unbounded_spend`, `operator_authority`):

- F-01 and F-02 let a merge or a receipt rest on weaker evidence than it claims. REVIEW-003 classed its F-01, the same kind of finding, `other`, and this record follows that.
- The only finding of the data_loss kind, F-11, did not hold. An exception out of `_supervise` unwinds through `dispatch_supervise`'s `finally`. There, `Lease.__exit__` rewrites the lease body whole, without `supervising`, `pgid` or `session_pgid`.

No code was changed and no test was written.

## Follow-up tasks (two, the limit)

Both were filed and registered in Part A. Each carries `**After:**` this task and `**Found in:**` its first finding.

- `cc_tasks/2026-11-30_SEL-076_merge_evidence_is_an_allow_list_of_declared_commands_and_a_verifications_evidence_is_a_tracked_file.md` covers F-01, F-02, F-03 and F-09.
- `cc_tasks/2026-11-30_SEL-077_the_supervisors_inspection_record_premise_timeouts_and_the_smaller_review_004_findings.md` covers F-04, F-05, F-06, F-07, F-08 and F-10.

## Declined

- **F-11 (rejected):** shown wrong. The evidence is in `findings.yaml` and in the Verification section of `review.md`.
- **F-12 (wont_fix):** the removed store read is the teardown already decided for REVIEW-003 F-11's KLUDGE (AD-037 ADDENDUM 09, applied by SEL-072).
- **F-13 (wont_fix):** `seldon.yaml` is seldon's own portfolio config, and a missing factory script fails closed.

## Issues and orphans

- `review_findings.py issues` was re-run in Part B and printed "0 created, 0 failed, 13 already done of 13". Part A created all 13 Issues after the dispositions were already set.
- `review_findings.py orphans` lists **10 of 13**: F-01 through F-10, each "fix task not completed (proposed); no VERIFIED_BY test". They are the queued findings and clear when SEL-076 and SEL-077 complete. The three declined findings are not orphans.

## Suite

The suite ran on 2026-11-30 with `python -m dotenv -f .env run -- python -m pytest tests/ -q -n 6 -p no:randomly`, `PYTHONPATH` set to this worktree and the linked `.env`. It ended **1 failed, 4170 passed, 8 skipped in 4531.73s (1:15:31)**.

- **The one red** is `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`. Task `a` was blocked with `merge_blocked` / `main_kept_moving` after 3 attempts.
- **Re-run alone,** it failed again the same way: `1 failed in 146.24s`, at load averages 15.82 17.91 27.99.
- **Not caused by this branch.** The branch changes no code: it adds only `docs/reviews/`, this RESULT and event lines. The test therefore ran main's code. It is the known load-sensitive intermittent:
  - SEL-047/SEL-048 measured it at 2 of 20.
  - The test's own comment at `tests/test_dispatch_parallel.py:86` describes it.
  - SEL-065 and SEL-068 saw it red on main.
- **Not fixed here.** Fixing it is outside this task's three classes. The merge gate re-runs it.

## Resume notes

Part A's commit `bbcf5f8` and its `part_complete` (primary store, 2026-11-30T10:08:18Z) were already in place, so Part A was not redone. In this worktree, `review_findings.py` run directly from Bash was refused by the worktree git guard ("names git in a form too complex to verify"). It was run through a `/tmp` wrapper script instead, the recorded workaround.

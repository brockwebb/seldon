9 findings (0 blocker, 4 major, 4 minor, 1 note): 0 fixed, 8 queued (to 2 follow-up tasks), 1 declined (1 wont_fix).

# RESULT: REVIEW-006, a review of seldon's code merged from 2cf974c1 to 6b9cfda7 by a session that did not write it

Recall used: none. None of the eight hits changed the approach. The task set the method, and the harness is factory's. REVIEW-005's record (not a hit) was the precedent for the format and for the class rulings.

Spend: 242,504 tokens counted at Part B's `part_complete` (236,216 at Part A's), against an estimate of 900k; the reviewer subagent used 130,704 of them. Part B was the issues re-run, the suite and this file. No session was interrupted. No addendum existed.

## Coverage

- `git merge-base --is-ancestor 6b9cfda7 main` held.
- `git diff --no-renames 2cf974c1 6b9cfda7` over the counted globs, less the exclusions, came to **617 changed lines in 10 files**. That matches the task's count. The range is SEL-074, SEL-075 and SEL-079. `docs/evidence/sel079/*.py` falls under the `docs/**` exclusion.
- 617 lines is one group, written to `/tmp/wk_d6a91/change.diff`.
- One fresh general-purpose subagent ran the task's prompt in order: the scope paragraph naming `CLAUDE.md`, `review_prompt_change.md` with the diff path, then `review_prompt_generic.md` verbatim.
  - It ran the eight lenses and the removed-guard table: 130,704 tokens, 31 tool calls, 4 min 10 s.
  - Its report is kept verbatim in `docs/reviews/2026-12-01_REVIEW-006_review_617_changed_lines_of_seldon_code_merged_since_2cf974c1/reviewer_part1.md`.
- Its 15 lens findings merged into 9 rows. `review.md` names each merge and the live reading behind each verdict.
  - **7 are CONFIRMED.** F-08 was confirmed by running its test alone on this snapshot: it fails with six commands missing.
  - **2 are PLAUSIBLE** (F-05, F-09).
  - **One reviewer citation was dropped as wrong.** `seldon/core/reconcile.py:442` (L2-3/L7-1) is a commit subject, not a block reason.
- `review_findings.py check` printed "9 finding(s); 8 queued, 1 wont_fix: OK".

## Fixes

None. No finding is in a class this task may fix (`data_loss`, `unbounded_spend`, `operator_authority`). The rulings are in `review.md` § Classes.

- **F-03** (lane holds ring into an event no code reads) removes a page on the operator's own words. It takes no authority and spends nothing.
- **F-04 and F-05** concern c12's reservation. One under-reserves a lane launch, and c12's own `free >= need` still holds. The other over-reserves. Neither deletes anything, and REVIEW-001 and REVIEW-003 kept `data_loss` for direct destruction.
- **F-06**: the uncapped `max_parallel` needs an accepted opt-in record, and the allowance week's grant bounds it.

No code was changed and no test was written.

## Follow-up tasks (two, the limit)

Both were filed with `seldon cc file` in Part A, after `stations.part_criteria(text, "A")` returned `section_found: True` with their checks. Each carries `**After:**` this task and `**Found in:**` its first finding. Their checks use `python -m dotenv run --` and do not use `$SELDON_PRIMARY_CHECKOUT`.

- **SEL-082** (task b0ce4240) covers F-02 and F-08. File: `cc_tasks/2026-12-01_sel_082_a_filing_a_return_closes_records_that_return_and_the_readme_test_reads_the_lazy_groups_command_list.md`.
  - F-02: a filing a return closes records that return, and `answers_external` names every filing closed.
  - F-08: `tests/test_sel073_part_b.py:244` reads `list_commands`, not the lazy group's loaded `.commands`.
- **SEL-083** (task 1a74cdad) covers F-03 to F-07 and F-09. File: `cc_tasks/2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk.md`.
  - F-03: a coordinator-owned hold escalates, or has a named reader.
  - F-04: the lane look's c12 reserves running launches.
  - F-05: the reservation is checked against the pass's live set.
  - F-06: `PARALLEL_FIRST_MAX` and the baseline fields are enforced.
  - F-07: a `return_unfiled` remedy, and the prefix constant.
  - F-09: the event-store re-reads are measured.

## Declined (wont_fix, with evidence in `findings.yaml`)

- **F-01:** the reviewer asked to restore the refusal of an `--answers` value that adds a filing. The current behaviour is AD-036-R18 as amended by AD-036-R36 (`docs/decisions/register/00463_seldon-ad-036-r18_amend.yaml`), and `tests/test_sel074_four_filings.py:229` pins it. Reversing it is a new decision. Its provenance gap is F-02, queued.

## Issues and orphans

- `review_findings.py issues` created all 9 Issues in Part A, after the dispositions were set and the follow-ups were registered.
- Re-run in Part B, it printed "0 created or updated, 0 failed, 9 already done of 9", and the findings table was already current.
- `review_findings.py orphans` lists **8 of 9**: F-02 to F-09, each "fix task not completed (proposed); no VERIFIED_BY test". These are the queued findings. They clear when SEL-082 and SEL-083 complete. F-01 (wont_fix) is not an orphan.

## Suite

- **Run:** `PYTHONPATH=. python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`, in this worktree. It ran in its own session (`start_new_session=True`, `/tmp/wk_d6a91/launch.py`).
- **Result: 4253 passed, 8 skipped in 1281.39s (0:21:21), EXIT 0.** Log: `/tmp/wk_d6a91/suite.log`.
- **This branch changes no code.** It adds `docs/reviews/`, two task files, this RESULT and event lines, so the run exercised main's code.
- **F-08's test passed inside the full suite but fails when run alone.** That is the finding: under xdist, whether it passes depends on what earlier tests in the same worker loaded.

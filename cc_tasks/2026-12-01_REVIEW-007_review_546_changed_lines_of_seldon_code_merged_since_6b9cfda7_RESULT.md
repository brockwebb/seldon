11 findings (0 blocker, 3 major, 7 minor, 1 note): 0 fixed, 7 queued (to 2 follow-up tasks), 4 declined (2 rejected, 2 wont_fix).

# RESULT: REVIEW-007, a review of seldon's code merged from 6b9cfda7 to 4d5691aa by a session that did not write it

Recall used: none. None of the eight hits changed the approach: the task set the method and the harness is factory's. REVIEW-006's and REVIEW-005's records (not hits) were the precedent for the format and the class rulings.

Spend: 265,637 tokens counted at Part A's `part_complete`, against an estimate of 900k; the reviewer subagent used 133,987 of them. Part B was the `issues` re-run, the suite and this file. No addendum existed.

## Coverage

- `git merge-base --is-ancestor 4d5691aa main` held (exit 0).
- `git diff --no-renames 6b9cfda7 4d5691aa` over the counted globs, less the exclusions: **546 changed lines in 7 files**, matching the task's count. The range is SEL-080 (the guard's literal file-tool paths and directory-stack builtins) and SEL-083 (REVIEW-006 F-03 to F-07 and F-09).
- One group, written to `/tmp/snap_k7q2/change.diff` (867 diff lines).
- One fresh general-purpose subagent ran the task's prompt in order (scope paragraph naming `CLAUDE.md` and `~/GitHub/CLAUDE.md`, `review_prompt_change.md` with the diff path, `review_prompt_generic.md` verbatim): eight lenses and the removed-guard table, 133,987 tokens, 35 tool calls, 5 min 23 s. Its report is kept verbatim in `docs/reviews/2026-12-01_REVIEW-007_review_546_changed_lines_of_seldon_code_merged_since_6b9cfda7/reviewer_part1.md`.
- Its 13 lens findings merged into 11 rows; `review.md` gives the live reading behind each verdict.
  - **F-02 was confirmed by running it**: a probe of this snapshot's `controls.refusal` (`/tmp/probe_k7q2/p.py`) refuses `cd ~ && cat <guarded>` but not `cd && ...`, `builtin cd ~ && ...` or `command cd ~; ...`.
  - **F-08 was rejected by running it**: factory, the only consumer above `max_parallel: 1`, keeps its opt-in (`factory:F-061` parses under this snapshot; `parallel_opt_ins` gives `{'factory'}`).
  - The reviewer's L1-1 was downgraded from major to minor (F-03): the refusal is the R9 hold's ordinary form; the defect is a line that does not say nothing launches.
- `review_findings.py check`: "11 finding(s); 7 queued, 2 rejected, 2 wont_fix: OK".

## Fixes

None. No finding is in a class this task may fix (`data_loss`, `unbounded_spend`, `operator_authority`); the rulings are in `review.md` § Classes. F-01 (the c12 reservation releasing early for a serial launch) is classed `other` as REVIEW-006 classed F-04/F-05, and F-02 (a guard spelling passed) as REVIEW-003 and REVIEW-005 classed theirs. No code was changed and no test was written.

## Follow-up tasks (two, the limit)

Both were filed with `seldon cc file` after `stations.part_criteria(text, "A")` returned `section_found: True` with their checks. Each carries `**After:**` this task's stem and `**Found in:**` its first finding.

- **SEL-086** (task edd956c0): F-01, F-03 to F-07. `cc_tasks/2026-12-01_SEL-086_the_serial_launch_keeps_its_disk_reservation_and_the_r9_cap_reads_its_window_and_dates.md`
  - F-01: `live_launches` reads the pass lease's task, so a running serial launch keeps its reservation.
  - F-03: the `first_max` hold line says the pass launches nothing; a `_pass` test at `max_parallel: 3`.
  - F-04: a baseline over a window other than 7 days opts nothing in.
  - F-05: an undated reading does not pin the cap.
  - F-06: the `inspect.getsource` test becomes a behaviour test.
  - F-07: the measurement script reads the store's configured path.
- **SEL-087** (task b39752be): F-02. `cc_tasks/2026-12-01_SEL-087_the_session_guard_follows_a_bare_cd_and_a_wrapped_cd_or_lists_them_as_known_gaps.md`. The guard follows a bare and a wrapped `cd`, or lists them in `KNOWN_GAP_SPELLINGS`, so `limits_tried` never reports `ok` over them.

## Declined (evidence in `findings.yaml`)

- **F-08 rejected:** no existing opt-in is revoked (above), and a non-conforming record is refused with its reason, not silently.
- **F-09 rejected:** `Read $HOME/<guarded>` names a literal `$HOME` directory; a file tool does not expand `$` (SEL-080's premise, REVIEW-005 F-01).
- **F-10 wont_fix:** tracing an R9 baseline to an event is a new decision; AD-037-R9 as amended asks the record to state the line as printed, with its receipt.
- **F-11 wont_fix:** a structured `block_outcome` beside `block_reason` changes AD-038-R7's one stored property; `held_remedy`'s docstring records the choice, and the legacy branch is tested.

## Issues and orphans

- `review_findings.py issues` created all 11 Issues in Part A, after the follow-ups were registered (its first run refused, correctly, while they did not yet exist). Re-run in Part B: "0 created or updated, 0 failed, 11 already done of 11"; the findings table was already current.
- `review_findings.py orphans` lists **7 of 11**: F-01 to F-07, each "fix task not completed (proposed); no VERIFIED_BY test". These are the queued findings; they clear when SEL-086 and SEL-087 complete. The four declined findings are not orphans.

## Suite

- **Run:** `PYTHONPATH=. python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6` in this worktree, in its own session (`start_new_session=True`, `/tmp/snap_k7q2/run_suite.py`).
- **Result: 4290 passed, 8 skipped in 1871.38s (0:31:11), EXIT 0.** Log: `/tmp/snap_k7q2/suite.log`.
- This branch changes no code: it adds `docs/reviews/`, two task files, this RESULT and event lines, so the run exercised main's code.

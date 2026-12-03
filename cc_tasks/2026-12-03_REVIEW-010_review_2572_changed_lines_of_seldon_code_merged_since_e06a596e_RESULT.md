18 findings (6 major, 8 minor, 4 note); 2 fixed, 2 queued, 14 declined (13 wont_fix, 1 duplicate).

# RESULT: REVIEW-010, 2572 changed lines of seldon's code merged since e06a596e

**Date:** 2026-12-03. **Branch:** `worktree-zany-swimming-gray`. **Record:**
`docs/reviews/2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e/` (`review.md`,
`findings.yaml`, `issues.jsonl`, `reviewer_part1.md`).

Recall used: none

## Coverage

- `aa3a642d` is an ancestor of `main` (`git merge-base --is-ancestor`, exit 0).
- Counted files: 35 files, 2572 lines (re-counted by script, matching the task), one group, one diff written to
  `/tmp/wk1203a/change_one.diff`. One fresh general-purpose subagent ran the harness on it (factory's
  `review_prompt_change.md` and `review_prompt_generic.md`, verbatim), with no subagents, no suite and no reading of
  `cc_tasks/`, `handoffs/` or `docs/evidence/`. It used 250k tokens over 59 tool uses. Its report is
  `reviewer_part1.md`, verbatim.
- The reviewer read the disk at this worktree's base (`16ad76fb`). That is later than the range's end, and SEL-103's
  cut-over had already set `event_store.placement: common_dir`, so the `common_dir` code the range added is live in
  seldon. `review.md` says so.
- I read the live line behind every finding:
  - F-01 and F-02 ran red on a `git archive` copy of the unfixed base: 3 failed, 2 passed
    (`docs/evidence/review010/red_before_fix.txt`). After the fix: 5 passed.
  - F-03 and F-04 were confirmed by probe (`/tmp/wk1203a/scripts/probe.py`).
  - F-16 duplicates REVIEW-002 F-04.

## Fixes (class data_loss), each test-first

- **F-01** `seldon/core/events.py`: under `common_dir`, `append_events` refuses with `StoreMissing` when the store is
  missing after the restore and HEAD's history ever tracked the store's file (`_history_elsewhere`). The refusal names
  the fetch line. A repository that never had a store still creates one.
  - Before the fix, a plain clone of seldon (no `refs/seldon/*` refspec) would have started a second, history-less log
    on its first write.
  - Test: `tests/test_review010_event_store_integrity.py::test_an_append_in_a_clone_that_has_not_fetched_the_ref_refuses_and_starts_no_second_history`,
    plus a guard test that a repository with no store history still creates one.
- **F-02** `seldon/core/event_ref.py` `append_findings`, read by `seldon/commands/verify.py` `check_event_log`:
  `verify` now fails a `common_dir` store that does not begin with the bytes `refs/seldon/events` holds. It uses the
  seal's own test.
  - Before the fix, the pass only printed that refusal, and verify passed the store.
  - Tests: `::test_verify_fails_a_common_dir_store_rewritten_after_its_seal`,
    `::test_verify_fails_a_common_dir_store_truncated_below_its_seal`, and
    `::test_verify_passes_a_common_dir_store_appended_after_its_seal`.
  - Live check: seldon's own store passes ("18412 events readable"; `append_findings` returns `[]`).

Commit `a62595d8`.

## Follow-up tasks (two, each `**After:**` this task, `**Found in:**` its finding, Part A confirmed by `part_criteria`)

- **SEL-119** `cc_tasks/2026-12-03_SEL-119_r45s_opt_in_refuses_a_baseline_that_counted_no_finish.md` (task
  15a1d449) takes F-03. A zero-finish AD-034-R45 baseline currently counts as an opt-in, and R45's return rule can
  then never fire.
- **SEL-120** `cc_tasks/2026-12-03_SEL-120_the_session_guard_reads_home_appends_printf_v_and_read_as_moving_the_lines_home.md`
  (task b449fd68) takes F-04. The guard misses `HOME+=`, `printf -v HOME` and `read HOME` before a bare `cd`.

## Declined

F-05 to F-15, F-17 and F-18 are `wont_fix`, each recorded below the work bar (DN-016) with its reason in
`findings.yaml`. F-16 is `duplicate` of REVIEW-002 F-04 (the guard's userspace denylist; PL-018). Of these:

- **F-05** (minor, reviewer's major): an unauthenticated `withdrawn_in_store` record. I declined it as the store's
  trust model, not a replay defect: a forged `artifact_deleted` line is just as strong.
- **F-14** (minor, reviewer's major): the README does not name the refspec. I declined it because F-01's refusal now
  names the fetch line at the point of need.

## Factory defect met, and the outlet used

`review_findings.py issues` failed F-01 to F-04 with `cannot read .../seldon_events.jsonl`. The cause is in factory:
`task_id` reads the tracked store path, and that file left seldon's tree at the SEL-103 cut-over. Every later seldon
REVIEW with a fixed or queued finding will hit the same failure.

- This task may not touch factory, and both of its follow-up slots were used. So the defect went to the Hive as
  note 5 (what fails, the line, the fix: resolve the path through `seldon.core.events.store_path`).
- To finish here, I made `seldon_events.jsonl` a temporary symlink in this worktree pointing to the real store
  (`/Users/brock/GitHub/seldon/.git/seldon/events.jsonl`), re-ran `issues`, and removed the symlink at once. Nothing
  was committed with it.
- All 18 Issues now exist, and `check` is OK.

Also seen: `seldon cc file` under `common_dir` prints "event lines were NOT committed (store_not_in_tree); the
dispatcher refuses every task on c7 until they are". Under `common_dir` there is nothing to commit and c7 does not
apply, so the warning is stale wording. It was not filed (no slot left); it is noted here.

## Orphans (`review_findings.py orphans`)

4 of 18 are orphans:
- F-01 and F-02: fix task not completed (`in_progress`). They clear when this task completes.
- F-03 and F-04: fix task `proposed`, no VERIFIED_BY yet. They clear when SEL-119 and SEL-120 complete.

## Checks

- `review_findings.py check --record .../findings.yaml`: 18 findings; 2 fixed, 2 queued, 1 duplicate, 13 wont_fix:
  **OK**.
- Full suite (`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -n 6`): **4924 passed, 8
  skipped in 1536 s (25 min 36 s), EXIT=0**.

## Spend

About 420k tokens at Part A (the part-complete reading said 416,202, including the reviewer's 250k), against an
estimate of 900k. Wall clock about 1 h 15 min, including the 25-minute suite.

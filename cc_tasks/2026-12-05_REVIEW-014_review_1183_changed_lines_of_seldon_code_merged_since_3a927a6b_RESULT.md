19 findings (2 major, 10 minor, 7 note); 0 fixed, 1 queued (SEL-148), 18 declined (1 rejected, 17 wont_fix).

# RESULT: REVIEW-014, 1183 changed lines of seldon's code merged since 3a927a6b

**Task:** `cc_tasks/2026-12-05_REVIEW-014_review_1183_changed_lines_of_seldon_code_merged_since_3a927a6b.md` (no addenda). **Date:** 2026-12-05.
**Record:** `docs/reviews/2026-12-05_REVIEW-014_review_1183_changed_lines_of_seldon_code_merged_since_3a927a6b/`, which holds:
- `review.md`, with the findings table rendered from the record;
- `findings.yaml`;
- `reviewer_part1.md`, the reviewer's report verbatim;
- `issues.jsonl`.

Recall used: none

## Coverage

- **Range:** `3a927a6b..25072c8c`. `25072c8c` is an ancestor of `main` (exit 0).
- **Counted:** 19 files and 1183 lines, re-counted by script to match the task's number.
- **The change:** SEL-130 to SEL-135 and SEL-137 (SEL-135 is the fix code read with it, DN-016).
- **How it ran:** one group and one diff, written to `/tmp/r14prep/change_one.diff`.
  - One fresh general-purpose subagent reviewed it with the three-part prompt: the scope paragraph, the change
    prompt and the generic prompt.
  - It ran no subagents and did not run the suite. It did not read `cc_tasks/`, `handoffs/` or `docs/evidence/`.
  - It used 224k tokens over 69 tool uses.
- **What the reviewer read:** the disk at `998e13e9`, later than the range end, so every location is a line there.
  SEL-138 merged into `seldon/` after the range end and is not reviewed here.
- **Checking:** I read the live line behind every finding.
  - F-02 is confirmed on reading the holder query (`seldon/core/filing.py:312`) against `cc.py:1594-1597`.
  - F-04 is confirmed by probe: `says_why` returns `True` for an empty `**Prior art:**` line and for `**Prior artifacts:**`.
  - F-11 is confirmed by grep: nothing reads `network_read_failed` or `network_outside_header`.
  - F-01 is rejected: the reviewer's narrow hold is ruled out by AD-036-R44 (operator ruling 2); a new hold is a new
    decision this task may not take.
  - F-09 is declined as data loss: removing a landed `parts_not_in_merge` tree, untracked files named, is REVIEW-012
    F-01's remedy, which SEL-135 tested.
- **Duplicates:** I searched every `docs/reviews/*/findings.yaml`; none. REVIEW-012's egress finding was the raise out
  of `_run` (fixed by SEL-135), not F-11's missing reader.

## Fixes (Part B step 1)

None. No finding is of class `data_loss`, `unbounded_spend` or `operator_authority`.

## Follow-up tasks (one, `**After:**` this task, test-first)

- **SEL-148:** `cc_tasks/2026-12-05_SEL-148_a_filing_that_quotes_a_plan_item_is_not_that_items_holder.md`, task
  `fcf6659d`, registered and committed by `seldon cc file`. It takes **F-02** (major): `plan_item_refusal`'s holder
  query reads filings, so a filing that quotes a `**Plan:**` line refuses the task that answers it
  (`plan_item_taken`). Red test first in `tests/test_sel148_filing_is_no_plan_holder.py`; fix excludes
  `task_kind: filing` from the holders.
- Checked before filing: `part_criteria(text, "A")` returns `section_found: True` with one read-only check; factory's
  `touches_lint.py` returns OK; it carries a `**Failure class:**` line (`failure_classes.py lookup` of
  `seldon/core/filing.py` returned an unrelated class, `paths:seldon:seldon.yaml`, so the line says `none` with the
  cause read from the code).

## Orphans (`review_findings.py orphans`)

1 of 19 findings is an orphan: F-02, "fix task not completed (proposed); no VERIFIED_BY test". It clears when SEL-148
completes. No fixed finding is listed.

## Suite

`python -m dotenv -f .env run -- python -m pytest tests/ -q -n 6 -p no:cacheprovider` with `PYTHONPATH` set to this
worktree, run on this branch: the review record and the filed SEL-148 task file on top of `998e13e9`, with no code
change. Result: **5294 passed, 8 skipped in 2602.58s (43 min), EXIT=0**.

Part B step 3's re-run of `issues` was not needed: the one `issues` run already carried every final disposition
(19 created or updated, 0 failed), and no disposition changed after it.

`review_findings.py check` returns OK: 19 findings; 1 queued, 1 rejected, 17 wont_fix.

## Notes for the next REVIEW

- Factory's `review_findings.py` still reads `<repo>/seldon_events.jsonl` (line 302). I ran `issues` with the
  temporary link to `.git/seldon/events.jsonl` and removed it after; not committed.
- `seldon cc file` again printed the stale `store_not_in_tree` warning, harmless after the cut-over.

## Spend

353,209 tokens metered at Part A's boundary (`part_complete`), against an estimate of 950k. Part B's figure is on
its own `part_complete` record.

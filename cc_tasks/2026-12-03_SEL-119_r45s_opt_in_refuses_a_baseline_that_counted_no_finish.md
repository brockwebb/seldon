# SEL-119: R45's opt-in refuses a baseline that counted no finish

**Status:** proposed
**Author:** REVIEW-010 (a dispatched session that did not write the reviewed code), 2026-12-03, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e
**Found in:** seldon:docs/reviews/2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e/review.md#F-03
**Governing:** AD-034-R45 (a project opts in to optimistic dispatch by an accepted record that states its baseline as `seldon dispatch status` prints it; it returns to declared when the reading is above that baseline), SEL-098.
**Prior art:** Pre-registration of a comparison baseline (Nosek et al. 2018, "The preregistration revolution", PNAS): a baseline that measured nothing cannot be the comparator; `seldon.core.optimistic.parse_reading_words`'s own docstring already states the rule ("no finish in the last N days" is not a baseline).
**Spend:** est. 150k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/optimistic.py, tests/
**Parts:** A 1.

REVIEW-010 F-03 (major, CONFIRMED by probe on 2026-12-03): an accepted record anchored at AD-034-R45 whose statement reads `last 7 days: 0 finish(es), 0 blocked on overlapping writes (0 rebase_conflict, 0 regate_red on overlap)` and names `merge=union` parses to a baseline with `share: None` and `problem: None` (`seldon/core/optimistic.py:196`, `:220`), so it counts as an opt-in. `state()` (`:264`) then can never find the reading above it (`above` needs `base["share"] is not None`), so R45's return-to-declared rule never fires. `seldon dispatch status` never prints this form for an empty window (`reading_words` prints "no finish in the last 7 days"), so the record states a baseline status did not print.

## Part A: a zero-finish baseline does not count, test-first

1. Write the red test first (`tests/test_sel119_zero_finish_baseline.py`) and run it red on this code: the record above gives `readings(...)[repo][0]["problem"] == READING_NO_BASELINE`, and `load_settings` with `dispatch.concurrency: optimistic` and only that record raises `OptimisticConfigError` naming the record. Add the zero-finish statement to the parametrize in `tests/test_sel098_optimistic_launch.py` that lists the refused statements, if it has one.
2. Fix `readings` so a parsed baseline with `finishes == 0` is `READING_NO_BASELINE` (or a new `READING_*` with its words in `problem_words`). Run the test green.
3. Run `seldon dispatch status` in this checkout and record its R45 line in the RESULT (seldon runs `declared`, so the line is unchanged).

**This task may not:** change R45's window, its share rule or the `declared` default; touch another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel119 or sel098"` passes.

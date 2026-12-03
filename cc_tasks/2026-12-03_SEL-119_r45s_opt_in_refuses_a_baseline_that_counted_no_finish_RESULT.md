# RESULT: SEL-119, R45's opt-in refuses a baseline that counted no finish

**Task:** SEL-119. **Found in:** seldon:docs/reviews/2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e/review.md#F-03.
**Branch:** `worktree-dynamic-gathering-stroustrup`, based on main at `4191317e`.
**Commits:** `85500488` (fix and tests), and the commit carrying this RESULT.
**Addenda:** none. A glob for `2026-12-03_SEL-119_*ADDENDUM*.md` found nothing.

Recall used: none

- The hits were AD-034-R45 and SEL-098 (both on the task's **Governing:** line, read from there) and SEL-093's
  RESULT (measured write sets, not this rule). No hit changed the approach.

Spend: recorded at the Part A boundary by `seldon dispatch part-complete --part A` (see its `part_complete` event);
estimate 150k tokens.

## Part A: a zero-finish baseline does not count

**Test first.** `tests/test_sel119_zero_finish_baseline.py` (3 tests) and one new case in
`tests/test_sel098_optimistic_launch.py`'s refused-statement parametrize, carrying the F-03 statement
(`last 7 days: 0 finish(es), 0 blocked on overlapping writes (0 rebase_conflict, 0 regate_red on overlap)` and
`merge=union`). Run red on `4191317e`'s code: 4 failed (all three SEL-119 tests and the new parametrize case), 4 passed.
The tests assert:
- `readings(...)["proj"][0]["problem"] == READING_NO_BASELINE`;
- `load_settings` with `concurrency: optimistic` and only that record raises `OptimisticConfigError` naming
  `proj:OPT-0` and "states no baseline";
- `state()` under `optimistic` with only that record has no opt-in and no "baseline in" clause.

**The fix (`seldon/core/optimistic.py`, `readings`).** `problem` is `READING_NO_BASELINE` when the parsed baseline is
absent or its `finishes` is 0. The existing words ("states no baseline as status prints it") are true for this form:
status prints "no finish in the last 7 days" for an empty window, never the figures. No new `READING_*` was needed.
`parse_reading_words` is unchanged (it still returns the figures it reads; the counting rule lives in `readings`).
R45's window, its share rule and the `declared` default are unchanged.

**`seldon dispatch status` in this checkout** (step 3), the R45 line, unchanged since seldon runs `declared`:

```
  concurrency  : declared (AD-034-R1: `Exclusive` absent means yes; optimistic needs an accepted record anchored at AD-034-R45)
```

## Checks

- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel119 or sel098"`:
  34 passed, 4,975 deselected (288 s).
- Full suite (`-n 6`, same environment) on `85500488`: 5,001 passed, 8 skipped, 0 failed in 2,376 s.
- `pyflakes` on the three changed files: clean.

## For factory

Nothing to build: the change is inside seldon's R45 reader; no consumer runs `optimistic`.

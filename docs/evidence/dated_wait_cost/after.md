# What a waiting task costs a pass after SEL-358

**About 0.5 s to review and 0.6 s to evaluate, against 4.3 s and 2.5 s before, on the same input and a similar load.**

Old and new code run in turn with `time_review.py` against factory, 2026-12-28, 11 candidates and 6 waiting tasks:

| Round | Tree | Load | One review, wall s (median) | The same, CPU s | One candidate, wall s (median) | Whole evaluation, wall / CPU s |
|---|---|---|---|---|---|---|
| 1 | before | 94 | 5.23 | 2.80 | 3.73 | 57.3 / 19.7 |
| 1 | after | 116 | 0.93 | 0.45 | 0.86 | 25.6 / 8.8 |
| 2 | before | 119 | 4.12 | 3.07 | 2.17 | 33.8 / 20.5 |
| 2 | after | 93 | 0.53 | 0.41 | 0.57 | 17.1 / 8.5 |
| 3 | before | 92 | 4.53 | 2.90 | 2.93 | 48.1 / 19.9 |
| 3 | after | 92 | 0.43 | 0.43 | 0.60 | 16.3 / 8.7 |

Seldon's own queue, one round (9 candidates, 1 waiting task): review 2.18 to 0.65 CPU s, evaluation 12.3 to 8.1 CPU s, at loads of 114 and 162.

- **The machine was far busier than SEL-350's** (loads of 92 to 119, against 22 to 41). The CPU seconds are the figure to trust: a review takes about a seventh
  of what it took, and an evaluation less than half.
- **Work counted, factory's 6 waiting tasks:** copies of the store in the reviews 18 before, 0 after. YAML parses in the reviews 30 before, 13 after. In the
  evaluation 160 before, 71 after, and each project's `seldon.yaml` is now parsed once.

## The rows say the same

`compare_rows.py` on the rows both trees evaluated:

- **factory:** 35 rows in both, 2 unverified notes on them, the same in both.
- **seldon:** 21 rows in both, no unverified notes in either.
- The only field that differs is the free disk space (`c12.free_bytes`), which moves by itself.

## What is left

- **In a review:** `git` on the two sibling repositories, one look at each sibling's lease, and the check itself. All three are live readings, so they are made again.
- **In a candidate:** the model registry and lock are parsed five times (`seldon/models.py`) and the usage-limit registry once. These are small files and were not touched.
- **In an evaluation:** four copies of the store, however many tasks wait.

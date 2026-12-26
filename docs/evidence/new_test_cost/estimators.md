# Which run to charge, and what a file with none is charged (SEL-329 steps 3 and 4)

Read 2026-12-26 from the five projects whose stores hold scoped gates with per-test times. Script: `estimators.py`, whose docstring says how
each figure is made.

**Chosen: the newest run.** On the typical error the newest, the mean of the last 2 and the medians of the last 3 to 10 are alike. The budget is
a total, and there the newest is nearest the actual in every project but critical-thinking-ai (0.97 to 1.07); the medians fall short and the
largest run overshoots by up to 4.3 times.

**Chosen for a file with no run: the median of the other new files' newest times.** Its typical error is the smallest in all four projects that
have new files. It falls short in total (0.14 to 0.84 of the actual), since a few new files are slow; the file is then timed by its first run.

## factory: 665 scoped gates read, 383 files timed

| estimate (20992 forecasts) | median error, s | at or above the actual | total / actual |
|---|---|---|---|
| newest | 0.17 | 50% | 0.99 |
| mean of last 2 | 0.18 | 54% | 0.98 |
| median of last 3 | 0.17 | 50% | 0.93 |
| median of last 5 | 0.17 | 49% | 0.89 |
| median of last 10 | 0.17 | 48% | 0.86 |
| median of all | 0.20 | 45% | 0.78 |
| largest of last 5 | 0.39 | 80% | 1.45 |
| largest of all | 3.28 | 94% | 4.32 |

First recorded time of 130 new files: median 1.6 s, mean 5.9 s, quartiles 0.3 and 5.4 s, largest 50.7 s.
- charged the table's mean, 37.8 s: median error 36.2 s, at or above the actual 98%, total / actual 6.36
- charged the table's median, 13.6 s: median error 12.6 s, at or above the actual 87%, total / actual 2.29
- charged the median of the other new files' newest times (123 forecasts): median error 2.0 s, at or above the actual 57%, total / actual 0.76

The two clocks, 316 tabled files: gate time / unit seconds, median 0.06; totals 0.08.

## seldon: 220 scoped gates read, 450 files timed

| estimate (4580 forecasts) | median error, s | at or above the actual | total / actual |
|---|---|---|---|
| newest | 3.89 | 52% | 0.99 |
| mean of last 2 | 4.03 | 56% | 0.99 |
| median of last 3 | 3.84 | 51% | 0.92 |
| median of last 5 | 4.02 | 51% | 0.91 |
| median of last 10 | 4.00 | 51% | 0.89 |
| median of all | 3.96 | 50% | 0.87 |
| largest of last 5 | 8.24 | 78% | 1.47 |
| largest of all | 21.13 | 87% | 2.11 |

First recorded time of 125 new files: median 18.1 s, mean 74.7 s, quartiles 3.8 and 79.5 s, largest 957.0 s.
- charged the table's mean, 101.4 s: median error 91.6 s, at or above the actual 78%, total / actual 1.36
- charged the table's median, 36.6 s: median error 35.0 s, at or above the actual 59%, total / actual 0.49
- charged the median of the other new files' newest times (109 forecasts): median error 26.4 s, at or above the actual 51%, total / actual 0.84

The two clocks, 331 tabled files: gate time / unit seconds, median 0.30; totals 0.43.

## squiddy: 87 scoped gates read, 253 files timed

| estimate (669 forecasts) | median error, s | at or above the actual | total / actual |
|---|---|---|---|
| newest | 0.33 | 47% | 0.97 |
| mean of last 2 | 0.37 | 48% | 0.96 |
| median of last 3 | 0.32 | 45% | 0.95 |
| median of last 5 | 0.35 | 44% | 0.95 |
| median of last 10 | 0.34 | 43% | 0.93 |
| median of all | 0.34 | 40% | 0.91 |
| largest of last 5 | 0.43 | 67% | 1.15 |
| largest of all | 0.48 | 70% | 1.19 |

First recorded time of 59 new files: median 4.7 s, mean 11.5 s, quartiles 2.2 and 14.6 s, largest 86.2 s.
- charged the table's mean, 51.0 s: median error 46.2 s, at or above the actual 95%, total / actual 4.41
- charged the table's median, 20.0 s: median error 16.0 s, at or above the actual 85%, total / actual 1.73
- charged the median of the other new files' newest times (53 forecasts): median error 3.7 s, at or above the actual 32%, total / actual 0.29

The two clocks, 209 tabled files: gate time / unit seconds, median 0.14; totals 0.13.

## critical-thinking-ai: 52 scoped gates read, 146 files timed

| estimate (375 forecasts) | median error, s | at or above the actual | total / actual |
|---|---|---|---|
| newest | 0.26 | 52% | 1.07 |
| mean of last 2 | 0.28 | 57% | 1.10 |
| median of last 3 | 0.26 | 56% | 0.95 |
| median of last 5 | 0.29 | 54% | 0.90 |
| median of last 10 | 0.41 | 58% | 0.91 |
| median of all | 0.47 | 61% | 0.90 |
| largest of last 5 | 0.62 | 78% | 2.11 |
| largest of all | 2.50 | 82% | 2.70 |

First recorded time of 14 new files: median 1.1 s, mean 10.0 s, quartiles 0.3 and 2.7 s, largest 101.8 s.
- charged the table's mean, 59.4 s: median error 58.3 s, at or above the actual 93%, total / actual 5.92
- charged the table's median, 21.2 s: median error 20.5 s, at or above the actual 93%, total / actual 2.12
- charged the median of the other new files' newest times (13 forecasts): median error 2.4 s, at or above the actual 38%, total / actual 0.14

The two clocks, 83 tabled files: gate time / unit seconds, median 0.03; totals 0.09.

## arnold: 69 scoped gates read, 233 files timed

| estimate (6175 forecasts) | median error, s | at or above the actual | total / actual |
|---|---|---|---|
| newest | 0.14 | 51% | 0.98 |
| mean of last 2 | 0.16 | 55% | 0.96 |
| median of last 3 | 0.15 | 51% | 0.91 |
| median of last 5 | 0.16 | 52% | 0.87 |
| median of last 10 | 0.17 | 48% | 0.82 |
| median of all | 0.16 | 39% | 0.68 |
| largest of last 5 | 0.33 | 80% | 1.46 |
| largest of all | 0.57 | 85% | 1.86 |


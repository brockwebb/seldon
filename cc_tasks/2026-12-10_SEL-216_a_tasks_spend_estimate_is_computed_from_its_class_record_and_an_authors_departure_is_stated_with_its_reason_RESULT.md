# RESULT: SEL-216, stopped at its stop condition. A refusal on departing from the class's computed estimate would refuse tasks that machines write and no author can give a reason for: seldon's returns and factory's tick check-ins and reviews

**Stopped. No code changed.** The task's stop condition fired: "If computing the estimate at registration would
refuse a task that is filed by a machine with no author to state a reason (the dispatcher's filings, a return),
stop and say which, changing nothing."

It would, under every rule I tried. The class is the one the record uses (`stations.task_class`: `**Kind:**`, else the
file-name prefix). The computed estimate is the class's median or 80th-percentile actual. The tolerance is 2x, 3x, or
one or two of the class's own standard deviations of ln(actual / estimate). Every combination refuses machine-written
tasks: returns (written by `seldon cc return`), factory's coordinator tick check-ins (`OODA`), its review tasks
(`REVIEW`), and, at the narrower tolerances, its diagnosis tasks (`DIAG`), whose 450k is the same figure seldon's
spend investigation is filed at. Their headers say "no model wrote this file".

Only `docs/evidence/sel216/` and this RESULT are committed. No test was written, because the tests in item 2 would
pin a rule that cannot be built as worded.

**Date:** 2026-12-10. **Task:**
`cc_tasks/2026-12-10_SEL-216_a_tasks_spend_estimate_is_computed_from_its_class_record_and_an_authors_departure_is_stated_with_its_reason.md`.
No addenda.
**Recall used:** seldon:2026-11-29_SEL-066_seven_open_filings_about_filing_governed_commits_the_reconciler_and_the_cost_dashboard_are_answered_RESULT
(its 9ba1d312 row says why the printed class is factory's opaque command and why printing never refuses. That set
the question in item 1: seldon's record or factory's command.)

## Which machine-written tasks would be refused

The record is `seldon qc spend-points --rows`: 1,716 rows over every registered repository on 2026-12-10, 1,582 of
them with a ratio. `docs/evidence/sel216/stop_condition.py` reads each row's task file and sorts it by who wrote
its Spend line:
- **`return`:** 61 rows, `seldon cc return`'s default header, "est. 0.1M tokens. Basis: applying a change another
  repository landed".
- **`tick_template`:** 468 rows, the header "Generated from templates/...; no model wrote this file", from factory's
  `scripts/coordinator_tick.py`.
- **`authored`:** 1,053 rows, everything else.

The output is `docs/evidence/sel216/stop_condition.out.txt`. To rerun it:
1. `seldon qc spend-points --rows > /tmp/sel216/rows.jsonl`, from this repository.
2. `python docs/evidence/sel216/stop_condition.py "$PWD"`.

**What each machine writer puts in its Spend line, against its class's median actual (classes of 30 or more rows):**

| Writer | Class | Rows | Spend written | Class median actual | Departure |
|---|---|---|---|---|---|
| `seldon cc return` (`returns.DEFAULT_HEADERS`) | HB | 13 | 100k | 303k | 3.03x below |
| `seldon cc return` | SQ | 3 | 100k | 208k | 2.08x below |
| `seldon cc return` | SEL / CTAI / FAC | 2 / 9 / 27 | 100k | 162k / 146k / 136k | 1.36x to 1.62x below |
| factory tick, `templates/ooda_task.md` | OODA | 370 | 100k to 400k | 83k | up to 4.8x above |
| factory tick, review template | REVIEW | 64 | 0.9M to 1.6M | 360k | 2.5x to 4.4x above |
| factory tick, diagnosis template | DIAG | 33 | 450k | 286k | 1.57x above |
| seldon dispatcher, `spend_investigation.SPEND_TOKENS` | DIAG | 0 so far | 450k | 286k | 1.57x above |

**How many past registrations each rule would have refused:**

| Computed estimate | Tolerance | Authored | Return | Tick template |
|---|---|---|---|---|
| median actual | 2x | 796/1015 | 16/60 (HB 13, SQ 3) | 163/468 (OODA 101, REVIEW 62) |
| median actual | e^sd(class) | 810/1015 | 16/60 | 327/468 (incl. DIAG 33) |
| median actual | 3x | 578/1015 | 13/60 (HB) | 63/468 |
| median actual | e^2sd(class) | 442/1015 | 0/60 | 130/468 (OODA 101, REVIEW 29) |
| p80 actual | 2x | 558/1015 | 54/60 | 64/468 |
| p80 actual | e^2sd(class) | 184/1015 | 3/60 (SQ) | 30/468 (OODA) |

No row refuses nothing machine-written. The widest tolerance, about 2.4x to 5.6x by class, still refuses 101 of the
tick's OODA check-ins. It is also wide enough to let through the 2.5x bias the task was filed to correct.

**Why no author is there to state a reason:**
- **A return** is written and registered in the consumer's tree in one call, under that tree's filing lock
  (`returns.py:880-896`). Its Spend is the default header unless the producer's RESULT section sets one. A refusal
  there unlinks the file, and the producer's `cc complete` then holds the task on `return_unfiled` (R41).
- **The tick's OODA, REVIEW and DIAG tasks** are rendered from templates by `coordinator_tick.py`. On a refusal it
  would file nothing, and no one is told.
- **The dispatcher's spend investigation** (`spend_investigation.py`, 450k, DIAG) and its verdict work
  (`verdict_work.py`, 150k a note) are filed by `filing.file_task` as actor `dispatcher`. A refusal is recorded once,
  as `spend_investigation_refused` or a verdict-work refusal, and the investigation the kill depends on never runs.

## Why this is a class problem first (the prior art, read)

Flyvbjerg 2006 ("From Nobel Prize to project management", held at `factory/corpus/inbox/flyvbjerg2006nobel.pdf`;
excerpts in `docs/evidence/sel216/flyvbjerg2006_excerpts.txt`) makes three points that bear on this:
- **Step 1 (p. 8):** "The class must be broad enough to be statistically meaningful but narrow enough to be truly
  comparable with the specific project." Classing by file prefix puts a 100k return in HB, beside build tasks whose
  median is 303k. The return is not comparable with them. On its own record, a return's actuals sit near its 100k
  (the newest 15 run 56k to 146k). The refusal above is the class being wrong, not the return's estimate.
- **The percentile (p. 13):** "The 50% percentile is pertinent to the investor with a large project portfolio, where
  cost overruns on one project may be offset by cost savings on another." The 80th suits "a high degree of certainty
  that cost overrun will not occur". Seldon runs a portfolio with no stop at the estimate. SEL-170 left one kill at
  10x, and the deviation points are records. So the median is the pertinent figure. Factory's template figure is the
  80th percentile ("a template's Spend").
- **Departures (p. 14):** "Only if project managers have evidence to substantiate that they would be significantly
  better at estimating ... would the managers be justified in using lower uplifts." That is the `**Spend departure:**`
  idea in item 2, and it presumes an author.
- **The form of the correction:** Flyvbjerg applies the class's correction as an uplift on the author's own estimate,
  read from the distribution of actual over estimate. Item 2 instead tests the author's figure against an outcome
  figure. Both are reference class forecasting. Only the uplift form corrects a templated estimate without needing
  anyone to state a reason.

Kahneman and Tversky 1979 is not held. The graphs arm found neither paper
(`docs/evidence/sel216/prior_art_graphs_search.txt`, receipts included). Flyvbjerg 2006 was found by a file search of
factory's `corpus/inbox/`.

## Where the class figure should come from (item 1, decided on the evidence; nothing built)

**From seldon's own record (`qc.spend_rows` and `stations.task_class`), stored as parameters, not from factory's
command.**
- **The same class on both sides.** The error the operator wants to watch fall is measured on seldon's
  `dispatch_finished` rows, under seldon's class. An estimate from factory's classes (`lessons.yaml`) would be judged
  under a class it was not made from, and SEL-170 found the two class the same task differently.
- **A figure registration can read.** Factory's command prints text from a periodic summary (`state/lessons.json`).
  Registration can only print it (SEL-066), not record or test a number from it.
- **Stored, as SEL-170 stored the deviation points.** Reading the record live takes about 15 s over nine
  repositories (this session's run), which is too slow for registration. Instead, `seldon qc spend-points --write`
  would store each class's median actual beside `mean_log`/`sd_log`. Registration reads that block at no cost, and
  the same records give the same figure.

This needs one thing first: **a class that sorts tasks by kind of work, not by file prefix** (Flyvbjerg's step 1). At
minimum, returns and the tick's OODA, REVIEW and DIAG tasks each get their own class. That is a `stations.task_class`
change, outside this task's Touches. It also changes the class every finish record carries, which factory's FAC-324
table reads, so it is a decision for the coordinator.

## What should happen next (for the coordinator; not filed, because the stop says change nothing)

One option, recommended: **machine writers take the computed estimate; only authored tasks are tested for departure.**
1. Fix the class first, as above, so returns and tick templates are classed by their kind of work.
2. Have the machine writers write the class's stored median into their Spend line, instead of a constant:
   - `returns.DEFAULT_HEADERS["Spend"]`
   - `spend_investigation.SPEND_TOKENS`
   - `verdict_work`'s per-note figure
   - factory's tick templates

   Then they cannot depart. SEL-140 already did this for verdict work, by hand.
3. Only then would registration refuse an authored departure that carries no stated reason, with both figures
   recorded on the registration.

The alternative is to exempt actors other than `cc` from the refusal and record their departure. I did not do this,
because it would keep the templated bias the record shows (OODA estimates are 1.7x their actuals; REVIEW 3x).

To act on this, the coordinator files the follow-up from a Claude Code session in `~/GitHub/seldon`:
1. Write `cc_tasks/<date>_SEL-<n>_...md`, carrying steps 1 to 3 above and citing this RESULT.
2. `seldon cc register cc_tasks/<that file>`

## Error of actual over estimate, before and after (item 4)

- **Before:** SEL-170's figures stand (`docs/evidence/sel170/spend_points.out.txt`, `series.out.txt`). The overall
  median ratio is 0.395 (mean ln -0.93, sd 0.68), and the recent 14 days are no better. By class, the median ratio
  runs from 0.26 (HB) to 0.62 (DIAG).
- **After:** there is none, because nothing was built.

## For factory

- **`estimate.py` gives the 80th percentile as "a template's Spend".** Flyvbjerg 2006 p. 13 ties the 80th to a
  stand-alone budget that must not overrun, and the 50th to a portfolio where overruns and underruns offset. Seldon
  no longer stops at the estimate, so the median is the figure for prediction.
- **The tick's templates carry constants far above their classes' actuals.** OODA's 100k to 400k sits against an 83k
  median actual; REVIEW's 0.9M to 1.6M against 360k; DIAG's 450k against 286k. These are the largest machine-written
  departures in the record (`docs/evidence/sel216/stop_condition.out.txt`). If registration refused on departure,
  the tick's filings would be refused first.
- **Seldon's class (file prefix) and factory's (`lessons.yaml`) both need to separate returns and templated work**
  before either computes an estimate from them. A shared class definition is what SEL-170 found the control chart
  lacks most, and the same holds here.

## Checks

- `check: python -m pytest tests/test_sel216_spend_estimate_from_the_record.py -q`: **not run. The file does not
  exist**, because the stop condition forbids building it.
- The acceptance `judgment:` is answered above: the class figure should come from seldon's stored record, with
  Flyvbjerg 2006 read.
- Nothing under `seldon/` or `tests/` changed, so no test the change touches exists to run.

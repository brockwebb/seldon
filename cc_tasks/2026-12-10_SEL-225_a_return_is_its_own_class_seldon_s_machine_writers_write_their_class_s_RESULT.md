# RESULT: SEL-225. A return is its own class, seldon's two machine writers write their class's stored median as Spend, and registration records the author's departure from it. Nothing is refused

**Date:** 2026-12-10. **Task:**
`cc_tasks/2026-12-10_SEL-225_a_return_is_its_own_class_seldon_s_machine_writers_write_their_class_s.md`. No addenda.
**Recall used:** seldon:2026-12-10_SEL-216_a_tasks_spend_estimate_is_computed_from_its_class_record_and_an_authors_departure_is_stated_with_its_reason_RESULT,
seldon:2026-12-06_SEL-170_the_last_spend_stop_the_band_becomes_a_record_and_the_deviation_points_are_stored_as_parameters_as_sel158s_two_addenda_said_RESULT.
- SEL-216 set the order, the figure (the median, Flyvbjerg 2006 p. 13) and where it comes from (seldon's record,
  stored).
- SEL-170's reconstruction rule (`qc.spend_rows`) explains why the `return` class already has 100 rows.

## What changed

- **The class** (`stations.task_class`, `CLASS_RETURN`). A task whose header block carries `**Returns:**` is classed
  `return`. Every other class is unchanged: `**Kind:**`, then the file prefix, then `unnumbered`. A `**Returns:**`
  line in a body does not count.
- **The stored figure** (`qc.spend_points`, `qc.STORED_MEDIAN_ACTUAL`). Each class with at least `min_class_n` rows
  now carries `median_actual`: its finished sessions' median actual tokens, by nearest rank. `seldon qc spend-points`
  prints it, and `--write` stores it beside `mean_log`/`sd_log`. The overall block keeps SEL-170's keys.
- **The writers** (`reference_class.machine_spend`).
  - A return's default Spend is `returns.default_spend(config)`. A RESULT section's Spend or `returns.headers.Spend`
    still overrides it.
  - A spend investigation's Spend is `spend_investigation.spend_line(points)`.
  - Each writes `est. <median> tokens. Basis: the class `<c>`'s median actual over <n> finished sessions, stored
    <date> in qc.spend_points ...`.
  - A class under `min_class_n`, no stored block, or an unreadable block keeps the constant, followed by a sentence
    saying why.
- **Registration** (`reference_class.registration_spend`, `cc._register_task_file`). It records `spend_estimate`,
  `spend_class` and, when the class has a stored median, `spend_class_median`, `spend_class_n`,
  `spend_class_stored` and `spend_departure` (author / median) on the task's `artifact_created`. An unreadable block
  is recorded as `spend_class_error`. It prints one line ("recorded, nothing is refused"). The properties are
  registration-owned and documented in `seldon/domain/research.yaml`.
- **Outside the declared Touches:**
  - `seldon/commands/dispatch_worktree.py`: one argument, passing `qc.spend_points` to
    `spend_investigation.file_for_finish`. Its only caller, so the investigation could not read its class median
    without it.
  - `seldon/domain/research.yaml`: documents the seven new properties.

  Both will show as undeclared writes on the finish, which is an audit, not a refusal.

## The stored medians per class, with n (`seldon.yaml` `qc.spend_points`, computed 2026-12-10)

The record was 1,747 finished sessions in 9 repositories, 1,613 with a ratio
(`docs/evidence/class_estimate/spend_points_write.out.txt`).

| Class | n | Median actual (tokens) | Who writes it now |
|---|---|---|---|
| `return` | 100 | 82,158 | `seldon cc return`'s default (was 100,000) |
| DIAG | 37 | 285,823 | seldon's spend investigation (was 450,000); factory's diagnosis template |
| OODA | 376 | 83,553 | factory's tick template |
| REVIEW | 64 | 359,649 | factory's tick template |
| SEL | 233 | 167,152 | authored |
| FAC | 330 | 147,336 | authored |
| HB | 144 | 324,298 | authored |
| SQ | 125 | 215,059 | authored |
| CTAI | 92 | 178,027 | authored |
| unnumbered | 77 | 209,290 | authored |

Classes under 30 rows store nothing, so their writers keep their constants: AP 7, AR 1, ATTR 1, DESK 1, DISP 7,
HOOK 1, LOOP 1, MCP 2, NUM 1, PA 2, PRUNE 1, RECALL 4, SEC 1, STATION 1, STD 3, SUITE 1.

**Why `return` already has 100 rows.** Finishes before 2026-12-06 carry no recorded `spend`, so `qc.spend_rows`
reconstructs them with the current `task_class` (SEL-170's rule). Those 100 returns are now classed `return`. The 16
returns finished since then keep the prefix they were recorded under (FAC 10, CTAI 4, SEL 2). Their median, 81,852,
agrees with the stored 82,158 (`return_rows.py`, `return_rows.out.txt`). From this merge on, a return's finish
records `return`.

**What else the write moved.** Taking returns out of FAC, HB, SEL and CTAI, and adding the newest 55 finishes, also
changed those classes' `sd1` to `sd3`. FAC's `sd2` went from 1.33 to 0.90, HB's from 1.43 to 0.94, and SEL's from
1.42 to 1.14. These are SEL-170's deviation points, which act on nothing (a `spend_point_passed` record). No stop, kill
point or band changed. Expect more `spend_point_passed` records on those classes, and fewer false ones on returns,
whose own `sd2` is 3.86.

## Departure ratios registration now records

This session registered nothing, so there are no live registration records to read. Read from today's SEL task files
against the stored block with `registration_spend` (`departures_2026-12-10.out.txt`), the departures from SEL's
167,152 run from 0.90 (SEL-220, 150k) to 4.79 (SEL-213, SEL-218 and this task, 800k). The median of the 15 is 3.59.

This is SEL-170's bias seen from the other side. Today's authored SEL estimates run about 3.6 times the class median.
The whole SEL record's median actual/estimate of 0.33 (about 3x) says the same.

## Checks

- `check: python -m pytest tests/test_a_class_median_is_written_by_machine_writers_and_a_departure_is_recorded.py -q`
  passes: 13 passed (`green.out.txt`). It was red first: 12 failed and 1 passed (`red.out.txt`). The one that passed
  is "every other class is unchanged", which held before the change too.
- `check: test -s docs/evidence/class_estimate/observed.md` passes.
- These existing test files cover the changed code and all pass: sel158, sel066 part B, sel170, sel077 part B,
  sel071 part B, sel126, sel013r, sel052, above_band, precedence (206 passed, `-p no:randomly`). The whole suite was
  not run, per the task.

## What was not done (per the task)

- **No refusal on Spend.** Registration records and never refuses.
- **The next step is the refusal of an authored departure with no stated reason** (SEL-216's step 3). It opens when
  factory's tick templates (OODA, REVIEW, DIAG) write the stored median instead of their constants. Until then a
  refusal would refuse them first, which is SEL-216's stop condition.
- **Nothing in factory was touched.**
- **`verdict_work`'s per-note figure (150k, `dispatch.verdict_work.spend_tokens`) is unchanged.** SEL-216 listed it,
  but this task names two writers. Its files carry a `PA` or project prefix and no class of their own yet, so the
  class would need deciding first. This is a candidate next task.

## For factory

- **Where the stored medians are:** seldon's `seldon.yaml`, `qc.spend_points.classes.<class>.median_actual`, with
  `n` beside it and the date in `qc.spend_points.computed`. They are recomputed by `seldon qc spend-points --write`
  from seldon. That command reads every registered repository, so it can also be run from factory to store factory's
  own copy, if factory's `seldon.yaml` names `recall.audit.repositories_from`.
- **The tick's templates should read them in place of their constants.** Today's figures, with the constants they
  replace:
  - OODA: 83,553 (constants 100k to 400k);
  - REVIEW: 359,649 (constants 0.9M to 1.6M);
  - DIAG: 285,823 (constant 450k).

  This is what opens the refusal above.
- **`estimate.py`'s "template's Spend" is the 80th percentile.** Seldon writes the 50th. Flyvbjerg 2006 p. 13 ties
  the 50th to a portfolio whose overruns and underruns offset, which is seldon's case with no stop at the estimate.
- **FAC-324's table reads a new class, `return`, from the date this merges.** Returns finished before it keep their
  repository prefix in the finish record (16 of them since 2026-12-06).

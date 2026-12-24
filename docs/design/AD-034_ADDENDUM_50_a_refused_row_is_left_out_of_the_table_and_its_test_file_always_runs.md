# AD-034 ADDENDUM 50: a refused row is left out of the reach table, and its test file always runs

**Date:** 2026-12-24. **Status:** Accepted. Decided in the task that builds it, SEL-289
(`cc_tasks/2026-12-23_SEL-289_one_test_file_whose_recording_is_refused_no_longer_throws_away_the_oth.md`, filed by
factory OODA-554). The operator may override it afterwards.
**Amends:** AD-034-R38 (Amendment 50.1), whose Amendment 33.1 says a test file left in error writes no table; AD-034-R30
(Amendment 50.2), whose Amendments 44.1 and 47.1 say which unit "makes no table". No new ruling.
**Reads, does not amend:** AD-034-R31 as amended by ADDENDUM 32 (a test file the table does not hold always runs);
Amendment 43.1 (a re-record keeps the pairs a faster run dropped).
**Code:** `seldon/core/gate_reach.py` (`table_from_checkpoint`, `carry_forward`, `write_table`, `Table`),
`seldon/commands/dispatch_gate.py` (`record_reach`), `seldon/core/gate_plan.py` (`plan`).
**Tests:** `tests/test_a_refused_row_is_left_out_of_the_reach_table.py`.
**Evidence:** `docs/evidence/refused_rows_left_out/` (`red.txt`, `readers.md`, `replay.md`).

## 1. Why

Seldon's last four scheduled recordings (2026-12-20 to 12-23, 60 to 84 minutes each) were each thrown away for one
refused row among about 400. The committed table passed its two-day limit, and 19 of the next 20 merge gates ran the
whole suite. The code's reason was that "a table with a hole would say a test reaches nothing". That holds for a short
row that is kept. A row that is left out says nothing, and the planner already runs every test file the table does not
hold.

## 2. Prior art

### External

- **Ekstazi** (Gligoric 2015, `gligoric2015phd`, section 3.2.1, p. 39, read in the held copy): "if the dependency matrix
  has no information for some entity, then the entity is selected to be run". *Followed:* a test file with no believable
  record has no information, so it runs, and the others are selected by theirs.
- saved receipt: 74e79b934c5bfd7b

  By the lines the search printed, one row is about selecting regression tests (`lesson:2026-02-22_arXiv_2502_18449`,
  how a repair agent gathers them), and none is about a test with no recorded dependencies.

### Internal

- ADDENDUM 32: a test file the table does not hold always runs. *Followed;* this rests on it.
- ADDENDUM 33: "a unit still in error blocks the table". *Departed from:* only a recording that did not finish, or has
  no good row, now does.
- SEL-267, SEL-274 and SEL-280: what refuses a row. *Followed,* unchanged.
- ADDENDUM 43: pairs kept from the previous table. *Followed,* and extended over a recording that refused the row.
- saved receipt: 7bb884c5843b2296
- saved receipt: 5d19de8c2d03d355

## 3. The rulings, as amended

<a id="AD-034-R38-SEL-289"></a>Amendment 50.1, of AD-034-R38: A test file whose row is refused after its retries is left out of the reach table, and the table is written from the other rows and committed. The table and the `gate_reach_recorded` event name each left-out file with its reason in `refused_rows`, a mapping of test file to reason, which the event carries, empty or not, whenever its outcome is `recorded` or `current`. The outcome is `recorded`. A left-out file runs in every scoped plan made from that table. The pairs Amendment 43.1 would have kept for it are held in the table's `held_reach`, which selects nothing, until a recording brings its row back or their code changes. No table is written when a test file has no row, when the recording crossed its wall ceiling, or when no row is good. No limit is set on how many files may be left out.

<a id="AD-034-R30-SEL-289"></a>Amendment 50.2, of AD-034-R30: Where Amendments 44.1 and 47.1 say a unit makes no table, its row is refused: the unit is left out of the table as Amendment 50.1 says. What refuses a row is unchanged.

## 4. What follows from it

- **No limit, because each left-out file only adds a test run.** With every row but one refused, a gate runs what it
  runs under a stale table, the whole suite less at most one file. A limit would trade that for the stale table itself.
- **The budget does not count a left-out file's time,** since its row held the seconds. It runs whatever the budget is.
- **A reader that raises only an outcome other than `recorded` no longer sees a refused row.** It has to read
  `refused_rows`. Factory's tick is one such reader.
- **The recorder's version is unchanged,** so no project's table goes stale for this.
- **Rejected: keeping the previous table's row for the file.** Its test or its code may have changed since, and the
  planner cannot tell that from a fresh row.

## 5. What to watch

Seldon's next `gate_reach_recorded` event reads `recorded`, whatever `refused_rows` holds. A file that stays in
`refused_rows` over several recordings has a fault of its own to fix.

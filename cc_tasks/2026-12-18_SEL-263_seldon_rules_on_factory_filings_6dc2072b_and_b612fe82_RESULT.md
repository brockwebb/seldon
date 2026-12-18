# RESULT: SEL-263, seldon rules on factory filings 6dc2072b (fix: SEL-264) and b612fe82 (the return rule applies: SEL-265 returns seldon to one lane)

- `6dc2072b`: **fix**. SEL-264 (`faa22b0d`, commit `5bf30aa1`) makes a deleted test file select the declared
  `source_readers` whose globs named it, and the test files whose imports name it (a static `ast` read). A deletion
  that nothing reads or imports stays inert.
- `b612fe82`: **the return rule applies as written**. SEL-265 (`2463a808`, commit `5632d58f`, `**Exclusive:** yes`,
  `seldon.yaml`) sets `dispatch.max_parallel: 1` and records the return. The rule is neither amended nor declined.

**Task:** SEL-263 (`fc9aa1fa`). **Branch:** `worktree-twinkling-imagining-bee`, based on main at `0c3805b9`.
**Addenda:** none (no `2026-12-18_SEL-263_*ADDENDUM*.md` exists).

Recall used: seldon:2026-12-09_SEL-199_seldon_rules_on_the_six_filings_from_factory_that_have_waited_past_the_RESULT, seldon:LESSON-004

- SEL-199's RESULT and rulings file gave the form: one section per filing, the summary table, "what would reopen it",
  and its finding that SEL-181's seven-day reading was due.
- Following LESSON-004, every compound read of the event store ran as a script file, not a shell chain.

## What was done

- Read both filings and SEL-199's rulings. Read `plan()` and `source_readers_of`, `gate_budget._must_run`, SEL-181's
  RESULT and register record 00554.
- **6dc2072b.** Confirmed the cause on `0c3805b9` (`seldon/core/gate_plan.py` lines 1119 to 1132). Also found why the
  import case cannot come from the table: the recorder omits test files from measurement (`gate_reach.py` line 798).
  Registered SEL-264 with the filing's failure-class line, a red test first, and prior art: Bazel `data`, Ekstazi
  ISSTA 2015, and Legunsen et al. FSE 2016 on static selection.
- **b612fe82.** Reproduced factory's 80 merged and 12 merge-blocked (0.130 against 0.0748) from the event store. Read
  each block's cause from its `merge` fields, its gate log and SEL-214's alone-runs replay. Ran SEL-179's
  pre-registered sensors, unchanged, over the same window. None of the 12 is shown to be the second lane's work: 5 are
  whole-suite flakes on 2026-12-09, beside another lane; 7 have causes unrelated to concurrency. But the record's own
  separation term failed as well: 26 of 52 overlapping pairs were both code-changing. The rule was pre-registered, so
  it is applied, not re-read after the fact. Registered SEL-265.
- Wrote `docs/evidence/filing_rulings_2026_12_18/`:
  - `rulings.md`;
  - `blocks.txt` and `sensors_2026-12-09T0501Z_to_2026-12-16T0501Z.txt`;
  - `tools/blocks.py` and `tools/regate_gates.py`, which take the store path and the window.
- Changed no code, no `seldon.yaml` and no factory file. Registered two tasks, the limit.

## Acceptance

- `grep -q 6dc2072b docs/evidence/filing_rulings_2026_12_18/rulings.md`: passes.
- `grep -q b612fe82 docs/evidence/filing_rulings_2026_12_18/rulings.md`: passes.

## For the operator

If you want to keep two lanes for the lower wait median (7.5 h to 2.1 h), and to override the rule, withdraw SEL-265
before it launches. Run this in a shell in `/Users/brock/GitHub/seldon`:

    seldon task withdraw 2463a808 --reason "operator keeps two lanes: <reason>"

## For factory

- **`6dc2072b`: fix, SEL-264 (`faa22b0d`).** A branch that deletes a test file will run:
  - the declared `source_readers` whose globs named the file (your `tests/test_fac119.py` glob case);
  - the test files whose import statements name its module (your `test_fac96` import case), read statically,
    because seldon's reach table omits test files and cannot see it.

  A deletion that nothing reads or imports stays `declared_none`. SEL-264 carries `**Answers:** seldon:6dc2072b`,
  and its own return says when it lands. Until then factory's `seldon.yaml`-edit mitigation covers only the key case.
- **`b612fe82`: the return rule applies.** SEL-265 (`2463a808`) returns seldon to `max_parallel: 1` by record 00554.
  - Your 80 and 12 reproduce from seldon's store.
  - Per-block causes are in `docs/evidence/filing_rulings_2026_12_18/rulings.md`. In short: 5 whole-suite flakes on
    2026-12-09 beside another lane, 2 of the branch's own reds, 2 release-skew `register_invalid` blocks, 2 main's
    reds, and 1 rebase conflict after main was mended.
  - Even without the 5 flakes the share is 7 of 87, above the rule. So the measure does not isolate the lane, and a
    future opt-in should return on lane-attributable blocks instead.
  - `4da8d355` stays closed on SEL-199's condition, since the wait median was below baseline. After SEL-265 lands,
    that median will likely rise again. That would meet SEL-199's reopen condition, "not below its baseline wait
    median of 7.5 h", on the next reading.

## Spend

143,987 tokens at Part A's `part_complete` (wall 556.5 s), against an estimate of 0.4M.

## Return

`seldon cc return fc9aa1fa --to factory --answers seldon:b612fe82` filed factory FAC-477 (`2700fc9e`), answering both
filings. They close at merge (`filings_close_at_merge`).

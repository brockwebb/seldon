# RESULT: SEL-189, where each other repository's test time goes, read from its own gate records

- **critical-thinking-ai (the book):** it has the bottleneck. Every merge runs the whole suite: 1,010 tests, a
  median of 1,461 s. 94 % of that time is in 101 tests that re-run generators or checkpointed loops over the real
  tree, each of which replays the ledger. Half of the gate tests machinery that belongs in squiddy, seldon or
  factory. Under 5 % checks anything true only of the book.
- **hazbrief-mcp:** it has the bottleneck, half treated. A whole brief is the costly fixture: 17 % of tests reach one
  and hold 68.5 % of the time. 89 live-page tests still assemble a fresh brief each, 3,450 test-seconds. Full gates
  take a median of 3,683 s.
- **factory:** it does not have the bottleneck. The whole suite is 437 test-seconds. Its gate costs are how often
  the suite runs and host load. Its first seam is one test: a nested pytest of 77 tests, about 10 % of every full
  gate.
- **squiddy:** the bottleneck is only in pockets, about 4 % of its time. The slow part is real data and model loads
  in deliberate tiers, one quadratic replay, and a serial whole-suite gate (a median of 3,467 s). Its gate keeps no
  per-test record.

**The guard, in three lines:**
1. Per merge, the share of new test files that build a heavy fixture. It would have shown the book at 71 % in its
   first week and hazbrief at 46 % in its fourth.
2. Per merge, the seconds per test of the new tests, against the suite's median. Then gate wall time on an
   individuals chart. All of it is read from the JUnit and `gate_run` events every gate already writes.
3. `~/GitHub/CLAUDE.md` section 5 should carry AD-041-R5: a rule's first test calls the rule. Each product's
   instructions should say that its code tests belong to the unit that owns the code. Both are the operator's to
   rule on; nothing was built.

**Date:** 2026-12-08. **Task:** `cc_tasks/2026-12-07_SEL-189_where_each_other_repositorys_test_time_goes_read_from_its_own_gate_records_so_the_same_bottleneck_is_not_built_there.md`.
**Addenda:** ADDENDUM 01 (who should own each test and script in a product repository), read first and done first.
**Evidence:** `docs/evidence/sel189/` (`README.md` indexes it). Committed `238f9af2`.

Recall used: seldon:2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured_RESULT

SEL-183's RESULT supplied the method this task copies: the JUnit ranking, the growth-by-month split on `git log`, and
the R1/R2/W classes. It also supplied the lesson that a tool named `*_test.py` is collected by the gate. The other
recall hits were read and changed nothing.

## Part A

| step | done | where |
|---|---|---|
| 1. JUnit and gate wall per repository | yes. squiddy has no gate JUnit and no `gate_run` events (stop condition 1, in part): its 13 kit-pass gate logs give totals, and SQ-141's run of 2026-11-15 is its newest per-test record | `data/*_gate_records.json`, `*_junit_profile.json`, `squiddy_gate_logs.json` |
| 2. heavy fixtures of the costliest 20 files, counted across each suite | yes | each `<repository>.md` section 2; `work/*_reading.md` |
| 3. growth by month (and ISO week, since three repositories are one to three months old) | yes | `data/*_growth.json`; markers in `tools/heavy_markers.json` |
| 4. the costliest 10 files classed R1/R2/W | yes. squiddy's ten are ranked by marker, not seconds, and say so | `<repository>.md` section 4 |
| 5. verdict and first seam per repository | yes. For squiddy, the slow part is named instead of forcing the pattern | `<repository>.md` section 5 |
| 6. per-repository files and `summary.md` | yes | |
| 7. filings | two filed, into the repositories that have the bottleneck (see below). factory has no filing because it does not have it. squiddy has none because its slow part is not this pattern (step 5) | |
| 8. `guard.md` | yes, proposed only | |
| 9. this file | yes | |

**ADDENDUM 01:** item A is `book_ownership.csv`, covering every file under `tests/` (95) and `scripts/` (432,
counted recursively). The coordinator's "72" counted top-level entries, 65 of which are task directories. Item B's
totals are in `data/book_ownership_totals.md`:

| class | files | share of the gate's test-seconds |
|---|---:|---:|
| machinery | 192 | 50 % |
| inspection | 27 | 15 % |
| product | 29 | 24 % by file class, under 5 % by what runs |
| residue | 279 | 11 % |

Items C and D are in `critical-thinking-ai.md` sections 7 and 8. What decides that a product has a gate is
AD-034-R26: with no gate command, a task blocks `ungated`. `dispatch.gate_command` has no default and no stated
content. CTAI-024 copied factory's and aacps-ai-policy's form (the whole local `tests/`) under "no new decision".
Section 5, applied inside a product, filled that gate with task-named tests. squiddy decides none of it.

**Filings (each a report; neither designs a fix):**
- critical-thinking-ai: `cc_tasks/2026-12-08_filing_from_seldon_the_book_s_suite_is_1_010_tests_and_1_461_s_a_gate.md`
  (task `f4da20f4`, commit `5005769e`).
- hazbrief-mcp: `cc_tasks/2026-12-08_filing_from_seldon_89_live_page_tests_assemble_a_whole_brief_each_and.md`
  (task `744fe588`, commit `9970cd55`).
- Both registrations warned `store_dirty_before_registration`: their event lines were not committed. Each
  repository's `seldon_events.jsonl` already held uncommitted lines from other writers before the filing. The book
  had 14 changed lines, some from before this session. hazbrief had 1, from before. Their logs show the standing
  dispatcher reconciling exactly this (`reconciled by the standing dispatcher (event_store, AD-038-R1)`). The task
  lets this session write in another repository only through `seldon cc file`, so the lines were left for that
  reconciliation. Until it runs, the warning says those dispatchers refuse tasks on c7; both repositories are
  stopped tonight.

## How the reading was done

Five reader sessions read the sources in parallel, one per repository and one for the book's `scripts/`. Each was
given the measured JSON. They wrote `work/*`, citing `file:line`. This session spot-checked one concrete claim per
reading against the source:
- the book's 27 SIGKILL files;
- factory's `test_fac127.py:89` nested pytest;
- hazbrief's `/ask` tests calling `check_answer` (`model_author.py:296`);
- a sample of the book's residue and inspection rows.

It also re-derived the growth and the ownership totals with its own tools. The readers' scripts are kept in
`tools/readers/`.

## Checks

- `test -f docs/evidence/sel189/summary.md` and `test -f docs/evidence/sel189/guard.md`: both present.
- No code or test changed anywhere. No test suite ran, here or elsewhere. The only writes outside this worktree
  are the two filings, made by `seldon cc file`. No stop, alert or check-in was added.
- No file under `docs/evidence/sel189/` matches pytest's `test_*.py` or `*_test.py` (SEL-183's trap).
- `python -m squiddy.secret_scan` over the 107 evidence files: exit 0.

## Spend

The tools made no model calls. `seldon dispatch part-complete --part A` recorded 1,510,083 tokens and 3,118 s of
wall time (event `adef5d04`), against the 0.8M estimate, 89 % over. The
five readers used about 1.15M tokens between them (252k, 197k, 239k, 270k and 195k), above the task's 0.8M estimate.
The estimate's basis, SEL-183's measurement half, did not include classifying 527 files for ADDENDUM 01.

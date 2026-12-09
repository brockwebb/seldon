# SEL-196 Part A: the gate record's tests, counted, and the prediction

**Date:** 2026-12-08. **Written before the first change** (base `d8ebc92a`). **Task:**
`cc_tasks/2026-12-08_SEL-196_seam_6_the_gate_record_is_extracted_as_a_rule_and_tested_in_process.md` (no addenda).
**Governing:** AD-041-R1, R2, R5, R7, R8; plan item 6
(`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`); SEL-188R
`docs/evidence/sel188/plan_extension.md` (R7, "gate plan and record").

## Scope: plan item 6 as written

Plan item 6 extracts two decisions:

1. **Coverage** (`core/gate_record.py:coverage`, base :245-258). Given the ledger's lines and the lines a round read
   and did not commit, newest first, the first line whose commit has the tip's tree (apart from the ledger and the
   housekeeping) decides: a pass covers, a fail is `recorded_fail`, no such line is `no_line`. The loop asks git for
   each line's tree difference and asks `housekeeping` which paths are union files.
2. **The record step** (`commands/dispatch_worktree.py:_ensure_record`, base :2513-2541). Given the coverage before,
   whether the caller may run the command, the newest `gate_recorded` for this tree, the run's outcome, the dirt it
   left and the coverage after, the step either hands the round a tip to merge or refuses with `pass_unrecorded`,
   `gate_unrunnable` or `uncommitted_changes`.

`GR.parse` (:115) is pure already.

**The rule module is `seldon/core/gate_record_rule.py`.** It holds:
- `coverage_decision`, the coverage loop;
- `without_running`, the step when the caller may not run the command, or when the tip is covered;
- `after_running`, the step after a run;
- `must_run`, the switch between those two;
- `refusal`.

The coverage loop reads one tree difference per line, newest first, and stops at the first line that decides. A
squiddy ledger holds hundreds of lines. Reading every line's difference first would add two git calls per line to
every merge round. **So the loop takes the two readers as arguments** (`difference(commit)`, `housekeeping(paths)`),
and the rule tests pass dictionaries. The rule itself imports only the standard library and touches no git. This
departs from AD-041-R1's "rules take records" only in that two of the records are read lazily. The RESULT records
the departure.

SEL-188R's R7 stage is wider: 187 scaffold tests and 414 s, including the evidence gate (`test_sel076_part_a`), the
gate plan (`test_sel041_*`), the scheduled gate and the computed limit. This task does item 6 as written, as SEL-193
and SEL-195 did items 4 and 5. The rest of R7 is left to its own filings.

## The tests whose claim is the gate record

All in `tests/test_sel024_gate_record.py`. Classes are SEL-188R's (`classification_all.md` :402-427). Seconds come
from two whole-suite gate JUnits (`tools/item6_seconds.py`). No gate after SEL-186 ran this file.

| test | SEL-188R | claims | SEL-172 s | SEL-186 s |
|---|---|---|---:|---:|
| `test_absent_or_none_asks_for_no_record` | R1, moves | `GR.parse`, in process already | 0.10 | 0.00 |
| `test_a_malformed_declaration_refuses_at_load[×8]` | R1, moves | `GR.parse` refuses (in process) + `load_dispatch_config` maps it to `DispatchConfigError` (on a scaffold project) | 22.73 | 15.19 |
| `test_a_declaration_loads_and_parses_again_unchanged` | R1, moves | the loaded block is `GR.parse`'s output (on a scaffold project) | 2.74 | 2.05 |
| five `coverage` tests on a scratch repository | R2, moves | rule 1 | 3.77 | 2.84 |
| two `GR.run` tests | R2, moves | `run`'s classification (not item 6's rule) | 0.14 | 0.30 |
| `test_fixture_a_tip_with_a_record_merges` | W | wiring | 58.72 | 16.74 |
| `test_fixture_branch_line_discard_merges_the_recorded_commit_and_no_line` | W | wiring | 62.46 | 18.05 |
| `test_fixture_a_tip_without_a_record_is_refused[fail-recorded_fail]` | R2 + W | rule 2 after a run + wiring | 63.60 | 13.14 |
| `test_fixture_a_tip_without_a_record_is_refused[none-no_line]` | R2 + W | rule 2 after a run + wiring | 35.53 | 10.73 |
| `test_fixture_a_gate_with_ruff_absent_is_gate_unrunnable_and_opens_a_huddle` | R2, "moves" | rule 2 (`gate_unrunnable`) + wiring: the huddle, the restored ledger | 35.72 | 10.99 |
| `test_no_declaration_merges_as_today` | R2, "moves" | `if gr:` in `_merge` + wiring: no `gate_record` key, no `gate_recorded` | 60.33 | 14.34 |
| `test_fixture_a_regate_whose_gate_outlasts_lock_wait_does_not_refuse_a_concurrent_filing` | W + R2 | wiring (the lock) | 69.31 | 31.30 |
| **file** | | | **415.1** | **135.7** |

The plan's "R2 tests (199 s)" are the four R2 whole-pass tests plus the seven scratch-repository tests in SEL-172's
terms: 195.2 + 3.9. Its "R1 load tests (26 s)" are the nine load tests: 25.5. In SEL-186's terms, the same tests hold
49.2 + 3.1 and 17.2.

**SEL-188R classed two whole-pass tests as one-claim "moves"** (the huddle test and the no-declaration test). SEL-195
found one such test to be the only carrier of its wiring. So all four R2 whole-pass tests are decided as two-claim
tests here: each stays unless a hand-made break of its wiring is caught by another test (SEL-193's method). The three
W tests are wiring tests that AD-041-R5 keeps. They are not decided.

**The nine load tests are not whole-pass tests.** Each builds a scaffold project only to have a `seldon.yaml` to load.
`load_dispatch_config(project_dir, config=...)` loads a block in process, so they move to in-process tests: the
`GR.parse` half as it is, and the load wiring on a minimal block.

**Which files reach the record step** (the reach table, `state/reach_table.json.gz`, recorded at `38a53fb0`):
`_ensure_record` and `_coverage` are reached by `test_sel024_gate_record.py` alone; `record_pass` also by
`test_gate_record_computed_limit.py`; `GR.coverage` also by `test_sel076_part_a.py`. No other test file declares a
`gate_record` (grep). So a break of the record step's wiring can be caught only in these three files, and the
breaks run over them. A break of `if gr:` (no declaration) is caught by any merging test. It runs over
`test_dispatch_serial_transcript.py`, which pins the merged finish's `merge` payload, and `test_dispatch_parallel.py`.

| break | what it breaks | predicted to be caught by |
|---|---|---|
| WB1 | `_merge` ignores the record step's refusal and merges the tip | `[fail]`, `[none]`, the huddle test |
| WB2 | the coverage after the run is read on the old tip, not the new one | `tip_with_a_record_merges`, `[fail]` (its reason becomes `no_line`) |
| WB3 | a run whose outcome is not `pass` commits no ledger line | `[fail]` alone (the line is left uncommitted, so the round refuses `uncommitted_changes`) |
| WB4 | an unrunnable gate opens no huddle | the huddle test alone |
| WB5 | the merge payload carries `gate_record: null` when nothing is declared | `test_dispatch_serial_transcript.py` and the no-declaration test |
| WB6 | an undeclared project is refused `pass_unrecorded` | every merging test |
| WB7 | `load_dispatch_config` stops calling `GR.parse` | `test_gate_record_computed_limit.py` (it reads parsed keys) and the kept load wiring test |

Narrowing the file set to the files that reach the step can only miss a test that catches a break. That error makes
a test look like the only carrier, so it is kept and not retired. It errs toward keeping coverage.

## Hypotheses

- **H1. The rule claims move cheaply.** The new rule tests (`tests/test_gate_record_rule.py`) take **under 0.05 s of
  call time each and under 0.5 s of call time in total**. SEL-195 found that a file's JUnit seconds under xdist are
  mostly setup charged to each worker's first test, so the bound is on call time (`--durations`). *Refuted if* the
  call times sum to 0.5 s or more.
- **H2. Two of the four whole-pass tests are retired and two kept.** My reading before the breaks:
  - `[none]` is **retired**: its wiring (WB1) is also caught by `[fail]` and the huddle test, and no break is caught
    by it alone. Its rule claim (`no_line` after a run) moves to a rule test.
  - `test_no_declaration_merges_as_today` is **retired**: WB5 is caught by the serial transcript and WB6 by every
    merging test.
  - `[fail]` is **kept**: WB3 is caught by it alone.
  - The huddle test is **kept**: WB4 is caught by it alone.

  *Refuted if* the breaks retire a different set.
- **H3. The saving is about 42 test-seconds in SEL-186's terms** (17.2 s from the nine load tests moving in process,
  10.7 s for `[none]` and 14.3 s for the no-declaration test). The band is **17 to 66 s**, from only the load tests
  moving to all four whole-pass tests retired, less the new tests' seconds. In SEL-172's terms the point estimate is
  121 s and the band 25 to 220 s. **The plan's 150 to 200 s (SEL-172) is refuted at the point estimate**, because it
  counted every R2 whole-pass test as moving, and two of them are expected to stay. The saving is read from the
  retired tests' own seconds, not from file totals (two runs of the same files have differed by 199 and 415 test-s).
  *Refuted if* the retired and moved tests' seconds in this session's base run fall outside the band.
- **H4. Every rule break is caught in process.** The rule breaks (`tools/breaks.py`):
  - RB1: the oldest covering line decides, not the newest;
  - RB2: a housekeeping path breaks the tree identity;
  - RB3: a tip with no covering line whose last record was unrunnable is refused `pass_unrecorded`, not
    `gate_unrunnable`;
  - RB4: after a run, the step merges without the coverage after;
  - RB5: a refused tip with no record at all no longer says the record was deferred to the filing lock.

  On the branch, each is caught by a test in `tests/test_gate_record_rule.py`. On the base I expect RB1 and RB2 to be
  caught by the scratch-repository tests, RB4 by `[fail]` and `[none]`, and **RB3 and RB5 by no test**: no test drives
  the step with `run_record=False` and a tree left unrecorded. *Refuted if* a rule break is caught on the branch only
  by a whole-pass test, or by none.
- **H5. Nothing changes behaviour (AD-041-R8).** Every test of `tests/test_sel024_gate_record.py`,
  `tests/test_gate_record_computed_limit.py`, `tests/test_sel076_part_a.py` and
  `tests/test_dispatch_serial_transcript.py` that passes on the base also passes on the branch, unedited except for
  docstrings, the retired tests and the nine load tests rewritten in process. The seeds named for R7 still fail the
  kept tests they reach: the common five (S04, S13, S14, S15, S21, each alone) and S06, S11, S17. Some of them
  reach none of these files, and zero failures from them is then expected, not a miss. *Refuted if* any kept test
  changes outcome.
- **H6. A gate-record change already costs well under the plan's 1 to 2 minutes, and it barely moves.** Today a change
  to `_ensure_record` selects 1 file, 136 s (1.3 % of SEL-186's suite, 0.4 min at 5.75), and a change to
  `GR.coverage` 2 files, 291 s (2.9 %, 0.8 min). After: about **94 s and 249 s**, less the retired seconds, plus the
  new rule file. *Refuted if* `tools/rule_share.py` gives either above 300 s after.

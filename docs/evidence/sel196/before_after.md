# SEL-196: before and after

**Base:** `225c6864` (the prediction's commit; code as at `d8ebc92a`). **Branch:** `03ce223b`. Every run is a
`git archive` copy under `/tmp/sel196/brk/<label>`, run by `tools/breaks.py` and `tools/run.sh` (`-n 4`,
`-p no:randomly`, `--durations=0`). The JUnits are in `data/junit/`, and each run's failing tests are in
`hand_made_breaks.txt`.

## 1. The two-claim decisions (AD-041-R5)

| break | base: caught by | branch: caught by |
|---|---|---|
| WB1: the round ignores the step's refusal (first site) | the huddle test only | the huddle test only |
| WB1b: WB1, and the lease's re-check never blocks | `[fail]`, `[none]`, the huddle test | `[fail]`, the huddle test |
| WB2: the coverage after the run read on the old tip | `tip_with_a_record_merges`, `[fail]` | the same two |
| WB3: a failing run's line left uncommitted | `[fail]` only | `[fail]` only |
| WB4: an unrunnable gate opens no huddle | the huddle test only | the huddle test only |
| WB5: `gate_record: null` in an undeclared merge | both serial-transcript cases and the no-declaration test | both serial-transcript cases |
| WB6: an undeclared project refused `pass_unrecorded` | both serial-transcript cases and the no-declaration test | both serial-transcript cases |
| WB7: the loader stops parsing the declaration | 17 tests: the nine load tests, every `test_fixture_*`, the no-declaration test, `test_record_pass_*` | not re-run (the load tests now run in process, and the other carriers are unchanged) |
| WB8: the lease's re-check alone never blocks | **no test** | **no test** |

The decisions follow from the table.
- **`[none-no_line]`, retired.** No break was caught by it alone. Its wiring, WB1b, is also caught by `[fail]` and by
  the huddle test.
- **`test_no_declaration_merges_as_today`, retired.** WB5 and WB6 are caught by both cases of
  `test_dispatch_serial_transcript.py`, whose scaffold declares no record. WB7 is caught by 16 other tests.
- **`[fail-recorded_fail]`, kept.** It is the only test that catches WB3.
- **The huddle test, kept.** It is the only test that catches WB1 and WB4.

**Two sites.** The round checks the coverage twice:
- once in the record step;
- once inside the lease, after its journal commit moves main, at `_merge`'s `if gr:` under `now != main_sha`.

So a refusal the first site drops is caught again at the second, unless it is a refusal for another reason. That is
why WB1 is caught by the huddle test alone, and why RB4 is caught by no test on the base. SEL-195 found the same shape
for the union check.

**WB8 is a coverage gap.** No test catches the lease's re-check alone being broken. Every test that reaches the
re-check also had its record step refuse first, or merge a covered tip.

## 2. Rule breaks (H4)

| break | base: caught by | branch: caught by |
|---|---|---|
| RB1: the oldest line decides | `test_sel024::test_a_newer_fail_for_the_same_tree_is_not_a_pass` | that test, and 3 rule tests |
| RB2: housekeeping breaks the tree identity | 1 scratch-repository test, 2 whole-pass tests | the same 3, and 1 rule test |
| RB3: an unrunnable last run refused `pass_unrecorded` | **no test** | 1 rule test |
| RB4: no coverage check after a run | **no test** (the lease's re-check masks it) | 2 rule tests |
| RB5: the `filing_lock` deferral dropped | **no test** | 1 rule test |

Every rule break is caught in process on the branch. Three of the five were caught by no test before.

## 3. No behaviour changed (AD-041-R8, H5)

- **Base:** 190 of 190 passed, in `test_sel024_gate_record`, `test_gate_record_computed_limit`, `test_sel076_part_a`
  and `test_dispatch_serial_transcript`. The run took 163 s.
- **Branch:** 210 of 210 passed: the same files less the two retired tests, plus the 22 rule tests. The run took
  160 s.
- **Test edits:**
  - The kept whole-pass tests are unedited apart from their docstrings.
  - The nine load tests load the same declarations in process.
  - The serial transcript passed without being re-recorded.
- **Seeds, each alone, on the branch** (the R7 list):
  - S04, S06, S13, S14, S15, S17 and S21 each fail every kept whole-pass test of the gate record.
  - S11 (`qc.parallel_opt_ins`) fails nothing in these files. None of them opts into parallel, so this was expected
    (prediction H5).

## 4. Seconds

From the retired and moved tests' own seconds, as every seam since SEL-193 has read them:

| | SEL-172 gate | SEL-186 gate | this session's base run |
|---|---:|---:|---:|
| `[none-no_line]` (retired) | 35.53 | 10.73 | 10.44 |
| `test_no_declaration_merges_as_today` (retired) | 60.33 | 14.34 | 28.75 |
| the nine load tests (moved in process) | 25.47 | 17.24 | 19.86 |
| **their total** | **121.3** | **42.3** | **59.1** |
| the nine load tests after (branch run) | | | 0.04 |
| `test_gate_record_rule.py`, 22 tests (branch run) | | | 1.1 (setup; calls 0.26) |
| **saving** | **about 120** | **about 41** | **about 58** |

- **File totals:** `test_sel024_gate_record.py` went from 152.0 to 102.3 test-s (base run to branch run), plus 1.1
  for the new file. The two runs were 2 minutes apart on the same machine. As before, the file totals are a weaker
  instrument than the tests' own seconds.
- **Call times:** the rule file run alone and serially on a quiet machine: 22 tests passed, every call under 0.005 s,
  1.04 s of wall (`data/rule_file_quiet.txt`). In the loaded branch run, two calls took 0.11 s and 0.08 s, each the
  first test on its worker.

## 5. Selection (H6)

From `data/selection_share.txt` (`tools/rule_share.py`, SEL-186's JUnit, the reach table at `38a53fb0`):
- **A change to `coverage_decision`** selects 2 files: 291 s before, **249 s after** (2.5 %, 0.7 min).
- **A change to `must_run`, `without_running` or `after_running`** selects 1 file: 136 s before, **94 s after**
  (0.9 %, 0.3 min).

Both were under the plan's 1 to 2 minutes before this seam.

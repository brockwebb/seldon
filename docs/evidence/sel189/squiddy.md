# SEL-189: squiddy, where its test time goes

**Date:** 2026-12-08. **Read-only:** no test and no kit pass was run; sources, the pass ledger, gate logs and git
history were read. The detailed reading is `work/squiddy_reading.md`.

## 1. The suite and the gate (step 1)

**Squiddy keeps no gate JUnit and no `gate_run` events** (stop condition 1, in part). Its merge gate is the kit pass,
`python -m squiddy.kitpass record-pass --checkout .`: the whole suite, serially, in a clean clone
(`squiddy/kit.yaml` `max_overlapping_runs: 1`, DN-060 R-254). What exists instead:

| record | what it gives | source |
|---|---|---|
| 13 merge-gate logs, 2026-11-27 to 12-05 | per gate, tests and seconds: 2,992 tests / 2,081 s rising to 3,657 / 5,052 s; **median 3,467 s** (1,846–5,052) | `data/squiddy_gate_logs.json` (`tools/squiddy_gate_logs.py`) |
| the pass ledger `kit/ledger/passes.jsonl` (159 lines) | totals per pass; newest 2026-12-06: 3,709 passed in 3,758 s | the reader's table, `work/squiddy_reading.md` §1.1 |
| SQ-141's measured run, 2026-11-15 (`~/.cache/squiddy/sq141/full_plain/junit.xml`, contended host) | the newest per-test record: 2,883 tests, 194 files, 4,603.6 test-seconds | `data/squiddy_junit_profile.json` |

From the SQ-141 JUnit: the costliest 10 % of tests hold **92.1 %** of the seconds, the costliest 10 % of files 81.8 %,
the median test 0.025 s. One test, PA-001's nested re-run of 1,227 tests, held 1,802 s (39 %); DN-062 removed that
re-run on 2026-11-26. Without it: 2,868 tests in 2,800.7 s, and 52 tests (1.8 %) hold 60 %. The record predates 829
of today's tests. Seconds per test in the gate logs went from 0.70 (11-27) to 1.38 (12-05); the reader could not
separate test growth from host contention (the same collected count runs 1.2–1.55× apart pass to pass).

## 2. Heavy fixtures (step 2)

The five files that hold 48.5 % of the run without PA-001 (SQ-141 JUnit):

| file | seconds | what it builds before it asserts |
|---|---:|---|
| `tests/test_x001_conformance.py` | 446.9 | the real library graph: in a kit pass's clean clone a replay of 773 MB of tracked ledger, then a deepcopy per test |
| `tests/egress/test_egress_tier.py` | 436.3 | the real sentence encoder, loaded about 8 times, one child process each, under a closed network (by design: X-002, INC-001) |
| `tests/test_sq102_extraction_record.py` | 188.4 | one 183 s outlier; its sibling tests take 0.6 s (unexplained) |
| `tests/test_sq086r_cost_one_rule.py` | 154.8 | pure computation made quadratic: `spend.reserve` re-reads config and rescans the ledger per recorded call (`squiddy/spend.py:951`) |
| `tests/test_f001_runs.py` | 131.6 | whole factory runs (`fy.run`) and SIGKILL-and-resume |

Across the current 296 test files (`tools/heavy_markers.json`; seconds from the 11-15 JUnit, so files added since
count 0 s): child process 75 files / 2,713 s; nested pytest or kit pass 15 / 1,941 s (PA-001); factory run 50 /
606 s; graph build 46 / 446 s; git 22 / 219 s; Neo4j 8 / 58 s. The markers predict seconds poorly (Spearman 0.36, by
the reader).

## 3. Growth (step 3)

| month | new test files | heavy | share | s per test of that month's files (11-15 JUnit) |
|---|---:|---:|---:|---:|
| 2026-09 | 86 | 34 | 40 % | 0.62 |
| 2026-10 | 91 | 52 | 57 % | 3.12 (PA-001's month) |
| 2026-11 | 79 | 39 | 49 % | 1.22 (files before 11-15 only) |
| 2026-12 | 40 | 23 | 57 % | not in any per-test record |

Weekly shares swing between 20 % and 80 % (`data/squiddy_growth.json`). The share using a heavy marker has been
about half since October, with no trend; there is no per-test record for the newest 829 tests.

## 4. Ten files classed (step 4)

Ranked by marker, not by seconds, because the record that has seconds is three weeks old: 54 R1, 65 R2, 41 W, 8
W-adapter tests of 168. Most R2 tests cost under 0.5 s each. Squiddy's conformance gates are already pure functions
over a `Ctx` with `planted(...)` overrides, and x001 items 22, 23 and 25 check in milliseconds three rules that f001
re-checks end to end.

## 5. Verdict (step 5)

**Squiddy has the anti-pattern only in pockets, about 4 % of its time, and its slow part is something else.** The
pockets are narrow tests that run a whole factory, record-pass or repin to check one branch: about 100–110 s of the
2,800 s run (`test_f001_runs.py` R2 tests about 46 s, `test_sq010_repin.py` about 26 s, `test_m002_layers.py`
10.6 s, and others). If cut, its first seam would be `factory.decide` (`squiddy/factory.py:3578-3605`) as a pure
node-state function.

**What the slow part is instead:**
1. **Data volume in deliberate real-data tiers:** x001's library gates over the real library graph (447 s).
2. **Real model loads by design:** the egress tier's encoder loads (436 s).
3. **A quadratic pure computation:** the sq086r cost replays (155 s).
4. **The gate's shape:** the whole suite serially in a clone on every merge. Test selection was measured and
   rejected for squiddy (SQ-141 C.3), and side-by-side runs swapped the host (SQ-140).
5. **Host contention on memory-heavy tests:** they run 3.0–3.4× slower under load, against 1.54× for the whole run.

Forcing AD-041's seam onto squiddy would address about 4 % of its time. A fresh per-test record from a kit pass is
the missing sensor: squiddy cannot tell where its last 829 tests' seconds go.

## 6. Filing

None: the slow part is not this anti-pattern (task step 5). The missing per-test record is carried into `guard.md`
as a sensor, not filed as a finding.

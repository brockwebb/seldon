# SEL-189: factory, where its test time goes

**Date:** 2026-12-08. **Read-only:** no test was run; sources, gate records and git history were read. The detailed
reading is `work/factory_reading.md`.

## 1. The suite and the gate (step 1)

| measure | value | source |
|---|---:|---|
| newest whole-suite JUnit | FAC-321's gate, 2026-12-06 17:44Z, one worker | `data/factory_gate_records.json` |
| tests / files | 2,595 / 216 | `data/factory_junit_profile.json` |
| test-seconds | **437.3** | same |
| costliest 10 % of tests (260) hold | 68.7 % | same |
| costliest 10 % of files (22) hold | 48.4 % | same |
| median test | 0.027 s | same |
| gate wall, last 20 gates | median 242 s; full median 513 s (448–644); scoped median 73 s (22–416) | `gate_run` events in its store |

Wall exceeds test-seconds by about 2 % (median 12.5 s over 192 whole-suite runs, 2026-12-02 to 12-06): collection,
imports, the conftest's temp-dir work. The 450–640 s spread of full gates is host load: the same 114-test `lane`
selection summed 18–85 s across nine runs on 2026-12-06. The full suite ran 192 times in 4.5 days while it grew from
1,521 to 2,595 tests.

## 2. Heavy fixtures (step 2)

**No factory test drives the seldon dispatcher, runs a `seldon` CLI process, calls `make_project` or touches Neo4j**
(0 files for each). By test (the 71 tests of 1 s or more hold 192.4 s, 44 % of the suite):

| mechanism | tests | s |
|---|---:|---:|
| §15.8 SIGKILL-and-resume across a child | 12 | 52.8 |
| a nested pytest session (fac127 item 2: 38.4 s; fac228: 3.7 s) | 2 | 42.1 |
| live data of the real tree (the 7 MB manifest parsed afresh in 8 tests, about 11 s) | 15 | 25.0 |
| the tool's CLI or MCP server as a child per test | 15 | 23.1 |
| stop or ceiling timing with deliberate holds | 10 | 22.8 |
| a scratch git repository per test | 12 | 14.5 |
| coordinator `World` ticks | 4 | 9.2 |
| a fixed sleep joined by the test | 1 | 3.0 |

By file (`tools/heavy_markers.json`; a file's whole seconds count once per kind): child python process 46 files /
224.5 s; real-tree scan 28 / 151.7 s; literal sleep ≥ 0.1 s 24 / 131.0 s; SIGKILL 17 / 101.3 s; scratch git 27 /
95.2 s. 75 of 216 files use one and hold 322.7 of 437.3 s, but in most of them one test uses it and the rest are pure.

## 3. Growth (step 3)

| week | new test files | heavy | share | s per test, heavy files | s per test, the rest |
|---|---:|---:|---:|---:|---:|
| 2026-W45 | 2 | 1 | 50 % | 2.30 | 0.00 |
| 2026-W47 | 1 | 1 | 100 % | 0.33 | |
| 2026-W48 | 73 | 30 | 41 % | 0.20 | 0.08 |
| 2026-W49 | 140 | 43 | 31 % | 0.38 | 0.08 |

The share is falling, and a heavy factory file costs 0.2–0.4 s per test against seldon's scaffold files at several
seconds.

## 4. The costliest 10 files, classed (step 4)

| class | tests | seconds | share |
|---|---:|---:|---:|
| R1 | 65 | 13.1 | 9 % |
| R2 | 82 | 16.9 | 12 % |
| W-adapter | 9 | 5.1 | 4 % |
| W | 21 | 103.5 | 75 % |

The rules are already pure functions over a board (`premise_waits`, `queue_now`) with cheap tests; the seconds are
in a few wiring tests, mostly the §15.8 kill tests the constitution requires, which wait on wall-clock delays.

## 5. Verdict (step 5)

**Factory does not have the anti-pattern in seldon's form, and has it only mildly in its own.** Its nearest general
fixture, the in-process coordinator `World` (41 files), costs 0.2–0.4 s per test. Its suite is 437 test-seconds.
Its gate cost comes from how often the suite runs (192 full runs in 4.5 days, which FAC-312's slices now cut) and
from host load, not from how each test is built.

**First seam is one test:** `tests/test_fac127.py:89-100` runs a child pytest session over 77 tests to reproduce
FAC-119's failure, which was one test. It took 38.4 s here and a median of 58.2 s (27–156 s) across 192 whole-suite
runs: about 10 % of every full gate, 3.3 hours in 4.5 days. A 0.5 s static check in the same file
(`:103-120`) already guards the cause. Next: the kill tests' fixed delays (60.4 s in 13 tests; the waiting share is
estimated from the delays, not measured) and the live manifest parsed in 8 tests (about 11 s).

## 6. Filing

None. The task files one only into a repository that has the anti-pattern; factory's one costly test is reported
here and in the summary.

# SEL-189: hazbrief-mcp, where its test time goes

**Date:** 2026-12-08. **Read-only:** no test was run; sources, gate records and git history were read. The detailed
reading (every one of the costliest 20 files, the costliest 10 classed test by test, regexes at three earlier
commits) is `work/hazbrief_reading.md`.

## 1. The suite and the gate (step 1)

| measure | value | source |
|---|---:|---|
| newest whole-suite record | the scheduled gate of 2026-12-04 06:16Z: two JUnits of one run, a parallel step (`-n auto`, 6 workers, 8,692 tests) and a `loadgroup` step (3 workers, 96 tests) | `data/hazbrief-mcp_gate_records.json` |
| tests / files | 8,789 / 201 | `data/hazbrief-mcp_junit_profile.json` |
| test-seconds | 14,350.8 (across workers) | same |
| costliest 10 % of tests (879) hold | **97.2 %** | same |
| costliest 10 % of files (20) hold | 76.3 % | same |
| median test | 0.009 s | same |
| gate wall, last 20 gates | median 3,236 s; **full median 3,683 s** (2,270–5,339, one 7,200 s timeout); scoped median 570 s | `gate_run` events in its store |

## 2. Heavy fixtures (step 2)

The general fixture is **one full brief**: a replay of the recorded evidence store through every channel, derivation
and render of `orchestrator.assemble`, 2 to 120 s per brief under gate load. It reaches tests three ways:

| primary kind (each test counted once, AST reach through helpers) | files | tests | seconds | share |
|---|---:|---:|---:|---:|
| live page run: `web.BriefRun(sid, start)` with `start` a fresh `assemble` | 8 | 89 | 3,450 | 24.0 % |
| HB-223's run-shared store, `R.replayed` | 7 | 391 | 2,273 | 15.8 % |
| the store, `R.brief` | 22 | 591 | 1,688 | 11.8 % |
| the test's own fresh assembly (patched replay, golden master) | 25 | 436 | 2,421 | 16.9 % |
| engine records re-derived (`scichem.derive`, frames, tables) | 7 | 94 | 805 | 5.6 % |
| subprocess (kill/resume, collect-only, evidence tools) | 59 | 155 | 734 | 5.1 % |
| `threat.build` per test | 5 | 50 | 564 | 3.9 % |
| Chrome with no live run | 16 | 32 | 182 | 1.3 % |
| none of these | 195 | 6,950 | 2,233 | 15.6 % |

**1,507 of 8,789 tests (17 %) reach a full brief and hold 9,832 of 14,351 test-seconds (68.5 %).** Seldon's AD-041
figure was 28 % of tests holding 78 %. Of the store's 3,851 charged seconds, about 1,375 are computation (one
replay per brief and key) and about 2,476 are other workers blocked on the same locks, which JUnit counts as test
time.

## 3. Growth (step 3)

New test files per ISO week whose source today uses a full-brief fixture (store, fresh assembly, live run or Chrome;
`tools/heavy_markers.json`), from `data/hazbrief-mcp_growth.json`:

| week | new files | heavy | share | s per test, heavy files | s per test, the rest |
|---|---:|---:|---:|---:|---:|
| 2026-W43 | 59 | 5 | 8 % | 2.38 | 0.91 |
| 2026-W44 | 16 | 2 | 12 % | 1.42 | 0.88 |
| 2026-W45 | 30 | 7 | 23 % | 4.63 | 0.06 |
| 2026-W46 | 48 | 22 | 46 % | 4.22 | 2.99 |
| 2026-W47 | 35 | 7 | 20 % | 2.32 | 1.17 |
| 2026-W48 | 12 | 5 | 42 % | 0.52 | 0.19 |
| 2026-W49 | 1 | 0 | 0 % | | 4.54 |

The "rest" column is not clean: a file that reaches a brief through a helper it imports is missed by a source regex
(W46's 2.99 s). The reader's counts of the same regexes at three commits show the spread directly: a file that
assembles a whole brief itself, 7 of 75 test files on 2026-11-01, 39 of 175 on 11-20; HB-223 (11-24) moved 30 onto
the store and 26 still assemble their own.

## 4. The costliest 10 files, classed (step 4)

All ten: **R1** 975 tests / 4,708 s; **R2** 244 / 1,289 s; **W** 104 / 2,419 s. The R1 seconds are not rule work:
2,870 s are the store's charge on the first test per brief; 641 s are `test_hb131_panels.py`'s six `/ask` refusal
tests whose rule is `model_author.check_answer` (`src/hazbrief/brief/model_author.py:296`) but which each start a
fresh live run to reach it; 231 s are hb155's live run per brief; 474 s (hb172's `scichem.derive`) and 189 s (hb189's
`threat.build`) are genuine per-item computation. Live-run tests by class: R1 13 / 873 s, R2 24 / 1,044 s, W 48 /
1,433 s.

## 5. Verdict (step 5)

**It has the anti-pattern, in a replay form, and it is half-treated.** The general fixture is a whole brief rather
than a whole dispatcher. HB-223 already stopped each module replaying its own copy (a store that replays each
brief once per run). Two things remain:

- **A fresh whole run per test, in 8 files.** 89 live-page tests take 3,450 s (24 % of test-seconds); 37 of them
  (1,917 s) check a rule that is already a function or a `BriefRun` method, not the stream.
- **Testing the rule without the fixture: not begun.** 1,052 tests in 31 files load a 2.5–10 MB replayed brief to
  check one field or one pure function. Each is cheap now, but together they keep the 58 store replays (about 3,851
  charged seconds, waits included) in every run.

**First seam, with the seconds behind it:** `web.BriefRun`'s injected `start` (`web.py:162-170`, called at
`:403-410`). If tests feed it the store's events, 89 tests and 3,450 s no longer assemble a brief. The plainly safe
part is the 37 R1/R2 tests, 1,917 s. Two tests whose subject is a mid-run check must stay fresh
(`orchestrator.py:886-889`, `web.py:331-349`).

**Not the anti-pattern, kept separate:** engine-record re-derivation (805 s), `threat.build` per test (564 s), the
seed-store data pass in `test_evidence_replay.py` (243 s), the suite collected twice in `test_hb194_serial_step.py`
(192 s), and kill/resume subprocesses (about 230 s). Side finding: `test_hb131_panels.py:873-875` is
`xfail(strict=True)` and spends 46.7 s every gate running to its expected failure.

## 6. Filing

One `**Kind:** filing` was filed into hazbrief-mcp with `seldon cc file` reporting sections 1 to 5 (name in the
RESULT). It designs no fix.

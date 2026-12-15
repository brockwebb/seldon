# SEL-260 step 1: why R57's windows kept neither file in SEL-236's and SEL-246's plans

Read on main from seldon's event store (`.git/seldon/events.jsonl` in the primary checkout, 25,783 lines on
2026-12-15) by `cause.py` beside this file; its output is `cause_out.txt`. Each figure below is from that output.

## The two gates

| Line | Task | Change set | Selected | Planned | Wf | We |
|---|---|---|---|---|---|---|
| 24774 | SEL-236 (`365c8f57`) | `d4fd54dc97c92bc3` | 264 files, 20,752.6 unit-s | 28 files, 998.9 unit-s | 12 h | 48 h |
| 25151 | SEL-246 (`34ab2540`) | `9298f2d02d743685` | 177 files, 17,957.4 unit-s | 22 files, 996.3 unit-s | 12 h | 48 h |

Both files are in each gate's `left_out`. Neither has an entry in `always`.

## What each window read

| File | Newest failure on record before the gate | Its age at 24774 / 25151 | Newest run | Its age at 24774 / 25151 |
|---|---|---|---|---|
| `tests/test_dispatch_serial_transcript.py` | line 19532, 2026-12-04T19:43Z, a full merge gate | 200.2 h / 213.5 h | line 24589, the green scheduled run of 12-13T01:35Z | 2.3 h / 15.7 h |
| `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py` | line 22808, 2026-12-09T15:20Z, SEL-168R's full merge gate | 84.6 h / 97.9 h | line 24589, the same run | 2.3 h / 15.7 h |

- **Failed within Wf (12 h)?** No. The newest failures were 84.6 h to 213.5 h old.
- **Not run within We (48 h)?** No. The green scheduled run 2.3 h and 15.7 h earlier had run every file.
- **New, or one of R31's or R39's files?** No. Neither was in the table's unheld files, the changed tests, the last
  gate's failures, or a red main's files (main was green).

So R56 put each file among the shuffled rest, and at 1,000 unit-seconds the shuffle did not reach it.

## The cause

R57 is Elbaum 2014's priority 1. It keeps a file whose **history** predicts a failure: it failed recently, or it has
not run recently. These two files fail with a **kind of change**:

- the transcript fails when a change adds or changes a field of an event the serial pass writes and the fixture is
  not re-recorded;
- the source-reader check fails when a change adds a test that reads source as text and does not declare it.

Between such changes both files pass, and the daily scheduled run keeps them recently run. Their history therefore
never shows the signal R57 reads at the time it matters. The filing's "6 and 5 failures since 12-06" are almost all
**after** the escape: the 12-14 scheduled run and the gates that met the same red (lines 25351 to 25428). Before
SEL-236's gate, the record held one failure of the source-reader check since 12-06 and none of the transcript. A
longer Wf is not the answer. At 96 h, the longest Elbaum studied (p. 6), it would have kept only one of the four
(file, gate) pairs: the source-reader check at SEL-236's gate (84.6 h). The transcript's 200.2 h and 213.5 h, and the
source-reader check's 97.9 h at SEL-246's gate, are still outside it. Every flaky file would also run in every plan
that selects it for four days (ADDENDUM 34, R57's marked flake cost).

The task's line: `cause: R57 keeps a selected file only by its history (failed within 12 h, unrun within 48 h); both
files fail with a kind of change and between such changes pass in the daily scheduled run, so at SEL-236's and
SEL-246's gates their newest failures were 84.6 h and 200.2 h old and their newest runs 2.3 h and 15.7 h old, and the
budget's shuffle left them out (record: seldon event store lines 24774 and 25151; cause_out.txt)`.

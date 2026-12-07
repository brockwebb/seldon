# SEL-175 step 2: the wall time of the scheduled gate and of one whole recording, on seldon's suite

No model calls: tokens 0. Machine: the operator's 10-core Mac, shared with the dispatcher's in-flight sessions.

## The scheduled whole gate (`gate_command`, `-n 6`)

From the event store's `gate_run` records (`tools/gate_walls.py`, output `data/gate_walls.json`, read 2026-12-06):

| reading | n | wall seconds |
|---|---|---|
| scheduled runs on main (call site `scheduled`), both passed | 2 | 2,445 and 2,634 |
| passing full gates at any call site, median | 45 | 2,449 |
| the same, newest 10, median | 10 | 2,161 |
| SEL-171's whole suite on its branch (`-n 6`, RESULT) | 1 | 2,231 |

## One whole recording with the packaged recorder

`python -m seldon.core.gate_reach record` (this branch's code, `seldon.yaml`'s `record` block) over a shared clone of
main's `38a53fb0`, with seldon's siblings linked beside it and the primary's `.env` copied in (`tools/setup_measure.py`,
SEL-169's `make_clone.py` method), 5 workers. Progress log: `data/record_progress.txt`.

| | value |
|---|---|
| units (test files) | 322 (SEL-169: 321; the new one is SEL-171's test file) |
| first pass wall | 3,960 s (66 min); pilot: 20 units in 203 s, projected 51 min for the rest |
| unit-seconds, newest row per unit | 18,682 (SEL-169: 26,017) |
| Python processes measured | 11,945 (SEL-169: 11,626) |
| units in error (timeout, crash), hook errors | 0, 0 |
| units whose pytest exited non-zero | 7 on the first pass; 5 after one retry |
| retry of the 7 (same call in the built recorder; here a second call, as the in-run retry was added after the first pass) | 451 s wall |
| table | 322 units, 3,023 (file, function) rows |

The 5 that still fail fail the same way in SEL-169's recording of 5c86077 (`/tmp/sel169/reach_v2_final2.jsonl`, the
checkpoint SEL-171's table was made from): `test_dispatch_first_article`, `test_go`, `test_qc_chart`, `test_sel063_part_b`
and `test_sel114_promotion` exited 1 there too. They fail in a clone under `/tmp`, not in the instrument. The two that
passed on retry (`test_dispatch_disk`, one test; `test_sel054_identity_and_controls`, one error) were load: the first
pass ran beside this session's own test runs. `test_dispatch_disk`'s first row had lost 18 functions to its failing
test, which is why the built recorder now re-runs a unit whose pytest exits non-zero (AD-034 ADDENDUM 33 section 5).

## The two choices

| | wall time |
|---|---|
| (a) the recording IS the scheduled run | about 4,000 to 4,400 s (the recording alone) |
| (b) a second pass after a passing gate | about 6,400 to 6,900 s (2,161 to 2,634 s of gate, then the recording) |

(b) costs about 4,000 to 4,400 s more than today's scheduled run, and about 2,200 to 2,600 s more than (a). The choice
and its reasons are AD-034 ADDENDUM 33 section 3: (b).

## The instrument did not change

`tools/compare_tables.py` (`data/compare_tables.json`) compares this table with SEL-171's (SEL-169's recorder, 5c86077).
67 files changed between the two commits. On the files that did not change:

- 314 of 321 shared test files record exactly the same (file, function) pairs;
- the other 7 differ by one pair each, and it is the same pair: `tests/testdb.py:_pid_alive`, the test database's
  stale-owner check, which runs only when another process's leftover database is found (timing, not the instrument);
- 4 pairs only in SEL-169's table, 3 only in this one, all of them that function.

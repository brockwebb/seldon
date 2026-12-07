# SEL-183: the five costliest scaffold files, instrumented

Each file run alone and serially under the three instruments of `profile.md` section 1 on 2026-12-07, in this
worktree at `cc735777`. `tools/instrumented.py` ran the first file and `tools/instrumented_files.py` the other four.
`tools/analyse_files.py` attributes each moment of a test's time to the innermost running child, and the rest to the
test process. The probe column counts only the controls' planted requests (`seldon dispatch tool-gate` children,
AD-038-R45). Supervisors and stub sessions are counted under "other children". `tools/five_files.py` made the table.

| file | tests | wall s | probe (`tool-gate`) s | git s (calls) | hooks s | other children s | in-process s | of it Neo4j s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `test_dispatch_launch` | 35 | 377 | 131 (35%) | 103 (4059) (27%) | 20 (5%) | 4 | 120 (32%) | 8.6 |
| `test_dispatch_parallel` | 15 | 463 | 148 (32%) | 131 (4847) (28%) | 42 (9%) | 64 | 78 (17%) | 10.8 |
| `test_sel054_identity_and_controls` | 21 | 326 | 229 (70%) | 34 (836) (10%) | 9 (3%) | 2 | 53 (16%) | 5.0 |
| `test_sel098_kept_hold` | 13 | 179 | 32 (18%) | 43 (1605) (24%) | 15 (9%) | 31 | 58 (32%) | 5.4 |
| `test_sel024_gate_record` | 24 | 210 | 77 (37%) | 53 (1618) (25%) | 21 (10%) | 4 | 54 (26%) | 8.0 |
| **all five** | 108 | 1556 | 617 (40%) | 365 (12965) (23%) | 106 (7%) | 105 | 363 (23%) | 37.8 |

`test_sel054_identity_and_controls` is the controls' own file, where the probe is what the tests are about. Leaving it
out, the probe is 388 s of 1,230 s (32 %).

## Setup phase (`tools/setup_totals.py`)

Only `test_dispatch_launch` builds its project in a fixture. The other four call `make_project` inside the test, so
their setup column does not show what their fixture costs.

```
test_dispatch_launch: setup 61 s of 377 s (16%), 1.74 s a test
test_dispatch_parallel: setup 3 s of 463 s (1%), 0.19 s a test
test_sel054_identity_and_controls: setup 2 s of 326 s (0%), 0.07 s a test
test_sel098_kept_hold: setup 2 s of 179 s (1%), 0.16 s a test
test_sel024_gate_record: setup 2 s of 210 s (1%), 0.10 s a test
all five: setup 70 s of 1556 s (4%)
```

## Python children by command (`tools/argv_breakdown.py`)

The lines below list how many child processes of each command ran and their total wall time. Children overlap: for
example, `dispatch supervise` runs alongside the session it supervises.

```
### test_dispatch_parallel
  169    147.7 s  dispatch tool-gate
  164     14.2 s  hooks prepare-commit-msg
  138     16.2 s  hooks pre-commit
  138     14.6 s  hooks commit-msg
   19    165.7 s  dispatch supervise
   20     67.1 s  claude -p (stub sessions)

### test_sel054_identity_and_controls
  283    228.6 s  dispatch tool-gate
   86      8.8 s  hooks (three kinds)
    4      0.0 s  mint.py
    2      5.7 s  claude -p (stub sessions)

### test_sel098_kept_hold
  149     16.1 s  hooks (three kinds)
   39     32.3 s  dispatch tool-gate
    6     66.8 s  dispatch supervise
    6      8.4 s  claude -p (stub sessions)

### test_sel024_gate_record
   91     77.4 s  dispatch tool-gate
  205     21.0 s  hooks (three kinds)
    4      2.1 s  recorder.py (gate record)
    4      5.4 s  claude -p (stub sessions)
```

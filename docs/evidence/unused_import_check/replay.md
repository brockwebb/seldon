# SEL-381: is the unused-import check kept, replayed on SEL-363's change

**Yes, on both of SEL-363's gates, at the cost the check really has. At the cost it has on a machine at load 70, the second gate
still leaves it out.** So `must_run` makes the check likely, not certain: it is taken inside the budget.

`replay.py` rebuilds each gate from its record and runs `gate_plan.plan` on it. It reproduces the store's own plan for all ten gates.
Outputs: `replay_first_run.txt`, `replay.txt`.

## 1. SEL-363's two gates

The task cites gate `ccf24913`. That is SEL-361's gate, 14 minutes before SEL-363 was launched. SEL-363's are store lines 31984 and
31988 of 2026-12-29. Both selected the old file and left it out. The second is the one it merged on.

| What the check is charged | Seconds charged | Gate 31984: kept, planned | Gate 31988: kept, planned |
|---|---:|---|---|
| As recorded, the old file | 45.3 | no, 996.3 | no, 996.1 |
| First run: no row, never timed (the median of files gates have timed) | 21.9, 34.7 | yes, 994.1 | **no**, 996.1 |
| First run: a row recorded at load 70 | 52.3 | yes, 998.0 | **no**, 996.1 |
| First run: a row, not declared under `must_run` | 52.3 | no, 997.1 | no, 996.1 |
| Second run: no row, timed by one gate | 14.8 | yes, 997.3 | yes, 998.7 |
| Second run: a row at the table's pace | 17.6 | yes, 998.5 | yes, 995.4 |

**Predicted:** kept, and planned seconds within 1,000. The seconds held everywhere. The first run refuted "kept" for gate 31988, and
the second run's two charges were chosen after reading it. Why they are the right ones:

- **At gate 31988 the declared checks had 88.5 s of the 1,000.** Three test files the change itself edited took the rest: 446.6, 314.4 and
  150.5 s. The source-reader check, also declared, takes 65.7. That leaves 22.8.
- **52.3 s is this machine under load.** Recorded side by side with `tests/test_sel077_part_b.py`, which makes the same scan and holds
  other tests, the new file took 0.87, 0.91 and 0.87 of its seconds. The table holds that file at 19.3, so the new one is about 17.6.
- **The median is charged only to a file no gate has timed.** This task's own gate times it, since the change adds it. 14.8 s is the slowest
  plain run seen here; the quickest was 2.5.

## 2. The later changes

Eight more gates, of the seven changes that landed after SEL-363. Every one had left the old file out.

| Variant | Kept, of 8 |
|---|---:|
| No row, never timed | 8 |
| A row at load 70 | 8 |
| A row, not declared | 0 |
| Timed by a gate | 8 |
| A row at the table's pace | 8 |

Standing alone would not have been enough: undeclared, the check is left out of all ten.

## 3. Which files lose their place

At the table's pace, on SEL-363's gates:

- **31984:** `tests/test_finished_work_lands_first.py`. `tests/test_sel167_unrunnable_announced_and_bang_refused.py` gains one.
- **31988:** `tests/test_a_document_whose_file_is_gone_is_retired.py` and
  `tests/test_a_round_whose_only_difference_is_volatile_output_reads_as_no_progress.py`.

Over the eight later gates one to five files lose theirs, a different set each time, because the order is shuffled. `replay.txt` names them.

## 4. What selects the new file

- **Until main's next recording** it has no row. A file under `tests/` with no row is a candidate of every plan the table makes
  (`always.not_in_table`), and a changed module of `seldon/` then puts it with the declared checks. All ten gates show it, with reason
  `not_in_table, must_run, new`.
- **After it** the row holds 160 paths under `seldon/` that it reads and the nine directories it lists. A changed module selects it by the first, a
  new module by the second. `tests/test_sel274_a_gate_counts_only_what_ran.py` records the real file and checks the first.

## 5. The check finds the fault

Run on SEL-363's commit `32fd6e9f`, the new file fails with one message:
`seldon/commands/dispatch_stations.py:648: 'seldon.commands.dispatch as C' imported but unused`.

`red.txt` holds the configuration tests failing before `seldon.yaml` named the file.

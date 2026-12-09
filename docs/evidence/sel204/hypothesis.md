# SEL-204 Part A step 3: the hypothesis, as numbers, before the build

Written 2026-12-09 before any code of Part B. The replay is `docs/evidence/sel204/replay.py`, which reads the nine
stores through DIAG-003's own loader (`docs/evidence/diag003/stores.py`, unchanged) and groups records by launch as
`readings_recomputed.py` does. `--rule hypothesis` computes the amended rule in the script itself; Part C runs
`--rule built`, which calls the built `stations.inspect(..., exited=True)`. The stores are live, so the totals have
moved since DIAG-003's 05:19Z read (1,441 launches with a Part record then; 1,463 now).

The run on the rule as written (`python docs/evidence/sel204/replay.py --rule hypothesis`, 2026-12-09):

```
launches with a part_complete: 1463
  with a milestone today: 76 (5.2%)
  answerable (a stop_gate of the launch answers one of its part_complete records): 1447
  answerable launches that get a milestone by this rule: 1447 of 1447
groups of 2+ part_complete records at one token count: 204
  with more than one CPI by the old rule: 196
  with more than one CPI by this rule: 0
Part readings computed by this rule: 2400; median CPI 2.394
  below 0.8 by the old rule: 169; by this rule: 115 (a row each, no huddle)
cpi huddles written in the window (old rule, as recorded): 7
cpi huddles this rule opens: 0
```

(115, not DIAG-003's 80: DIAG-003's status-date rule allowed 1% over the reading's token count; the amended rule
counts exactly "no higher than", AD-037-R36 (a). Neither number decides anything now: no line is read.)

## The hypothesis

H1. **Every answerable launch gets its milestones.** Replayed through the built `stations.inspect(..., exited=True)`,
every one of the 1,447 answerable launches gets a `milestone` for every `part_complete` a `stop_gate` of its own
answers: 1,447 of 1,447, against 76 of 1,463 launches with a Part record today (5.2%). Bound: zero answerable
launches without a milestone.

H2. **One reading per token count.** Of the 204 groups of two or more `part_complete` records of one launch at one
token count, 196 get more than one CPI by the old rule; by the built rule, 0.

H3. **No huddle on the hand line.** The built rule opens 0 cpi huddles over the window (7 were written by the old
rule; 169 readings fell below its line). Bound: 0. Each reading stays a `milestone` row with its `cpi`, `earned` and
`actual`.

## What refutes it

- H1: any answerable launch whose answered Part gets no milestone from the built inspection (the replay lists them),
  or a unit test in which a session that exits right after its Stop gate passes reaches the merge round without its
  milestones.
- H2: any group at one token count with two CPIs from the built rule.
- H3: any `huddle` with `opened_by: cpi` emitted by the built inspection.

If the Part C replay refutes any of the three, the task stops and reports, as the task file directs.

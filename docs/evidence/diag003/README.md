# DIAG-003 evidence: the failure class `kind:huddle:cpi`

Written by seldon DIAG-003 on 2026-12-09 (read window: the stores as they stood at 05:19Z). Every script here reads
and writes nothing but its own output; each was run from this directory with
`python <script> > <output>`. The stores are live, so a later run moves the totals by the launches since.

The nine event stores read (`stores.py`): seldon and factory at `.git/seldon/events.jsonl` of their primary checkouts,
the others at `seldon_events.jsonl` (squiddy, hazbrief-mcp, ai-readiness-kg, icsp_notebook, arnold, aacps-ai-policy,
critical-thinking-ai). Every line parsed as JSON. The class register's "9 line(s) of seldon's store did not parse"
are its first nine lines, which carry no timestamp (the earlier launch of this task found them; its files are in the
kept worktree `elegant-frolicking-anchor`, not here).

| file | made by | what it holds |
|---|---|---|
| `episodes.txt` | `episodes.py` | the launch, `part_complete`, `stop_gate`, `milestone`, `huddle`, `huddle_closed` and finish records of the six tasks behind the class's seven instances, in store order with store line numbers |
| `readings_taken.txt` | `readings_taken.py` | every `milestone` the stations wrote (118 in 74 tasks): by position in its task, its CPI, the task's last reading and finish; every huddle and whether it was closed |
| `readings_recomputed.txt` | `readings_recomputed.py --list` | section 1: which launches got a reading, by what their Stop gate did. Section 2: the reading the station's rule gives at every `part_complete` of every launch (2,353 readings in 1,381 launches), and the same by a status-date rule (earned = the shares of every Part recorded at a token count no higher than the reading's, within 1%); then each of the 169 readings below 0.8 |
| `when_a_reading_is_taken.txt` | `when_a_reading_is_taken.py` | launches since 2026-10-18 by how long the session ran on after its first `stop_gate` record, and how many got a milestone |
| `by_size_and_week.txt` | `by_size_and_week.py` | readings below 0.8 by the tokens planned for the Part, tokens at a launch's first Part record, the final reading of each launch, and the count by ISO week |
| `low_first_parts.txt` | `low_first_parts.py` | of the 115 first-of-several readings below 0.8, how many sit on a task whose last recorded Part reads 0.8 or above (114); the state walk of DISP-c7 and DESK-002R, whose finishes predate the outcome field |
| `small_estimates.txt` | `small_estimates.py` | the 28 launches with an estimate of 60,000 tokens or less, and every `hard_stopped` launch with a Part record |

`by_size_and_week.py` and `small_estimates.py` read `/tmp/diag003/counterfactual_rows.json`, which
`readings_recomputed.py` writes: run that one first.

What the outputs measure, and what they do not:

- A Part's position (`first`, `middle`, `last`, `only`) is its place among the `part_complete` records of one launch,
  not among the Parts the task declares. An `only` row can be one Part of several that was the only one recorded.
- The estimate is the launch's `criteria.c4.declared_tokens`. 60 of the 1,441 launches with a Part record have no
  recomputed reading: the launch record carries no declared estimate, or the Part record no tokens or share.
- The 1% tolerance of the status-date rule is this diagnosis's choice, made to treat records written seconds apart
  as one reading. It is not a rule of seldon's.
- "Session ended" in `when_a_reading_is_taken.txt` is the launch record's time plus the finish's `wall_clock_s`, a
  proxy good to a few seconds (some rows are negative by that much).
- Factory's `scripts/silent_intervals.py count --days 14` was re-run for 2026-11-25T05:16Z to 2026-12-09T05:16Z as
  the task asks (2,000 rows, outputs kept in /tmp only). It holds no row of this kind: a CPI huddle holds no work.
  The rows naming the class's tasks are FAC-49's block on `hard_stopped: spend_ceiling` (0.126 h, ended by check-in
  OODA-020, which filed FAC-49R) and queue rows of other kinds.

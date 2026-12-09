# SEL-204 Part C: the replay on the built rule, predicted beside actual

Run 2026-12-09 on this branch after Part B (`b2438d26`), with the worktree's own code first on the path (the
installed `seldon` is the primary checkout's, which has no `exited` argument):

```
PYTHONPATH="$(pwd -P)" python docs/evidence/sel204/replay.py --rule built
PYTHONPATH="$(pwd -P)" python docs/evidence/sel204/replay.py --rule hypothesis   # same instant, for the side-by-side
python docs/evidence/sel204/open_cpi_huddles.py
```

`--rule built` calls the built `stations.inspect(..., exited=True)` over each launch's records with the earlier
`milestone`, `huddle` and first-article records taken out. The stores are live: 1,480 launches with a Part record at
this run, against 1,463 when `hypothesis.md` was written.

## Output, built rule

```
rule: built
launches with a part_complete: 1480
  with a milestone today: 76 (5.1%)
  answerable (a stop_gate of the launch answers one of its part_complete records): 1461
  answerable launches that get a milestone by this rule: 1461 of 1461
  answerable launches with an answered Part and no milestone by the built rule: 0
groups of 2+ part_complete records at one token count: 202
  with more than one CPI by the old rule: 194
  with more than one CPI by this rule: 0
Part readings computed by this rule: 2377; median CPI 2.395
  below 0.8 by the old rule: 169; by this rule: 113 (a row each, no huddle)
cpi huddles written in the window (old rule, as recorded): 7
cpi huddles this rule opens: 0
```

## Predicted beside actual

| Hypothesis (`hypothesis.md`) | Predicted | Actual (built rule) | Verdict |
|---|---|---|---|
| H1: every answerable launch gets its milestones | 1,447 of 1,447 (bound: 0 without) | 1,461 of 1,461; 0 answerable launches with an answered Part and no milestone | holds |
| H2: one reading per token count | 0 of 204 groups split (old rule 196) | 0 of 202 groups split (old rule 194) | holds |
| H3: no huddle on the hand line | 0 cpi huddles (bound 0) | 0 cpi huddles; 113 readings below 0.8 stay `milestone` rows | holds |

None of the three is refuted, so the task goes on.

Why the built counts differ a little from the hypothesis rule at the same instant (`--rule hypothesis` printed 204
groups, 196 split, 2,417 readings, 115 below 0.8):

- The built replay counts groups over the *answered* Parts only (those a `stop_gate` answers, the only ones a
  milestone is written for); the hypothesis rule counted every Part record. Two groups have an unanswered member.
- The built rule reads the estimate from the task file at the repository's path, as the station does; the hypothesis
  rule read the launch's `c4.declared_tokens`. Forty readings have a task file no longer on disk (renamed or removed),
  so the station's CPI is `None` for them, as it would have been live.

## The monitoring numbers (AD-037 ADDENDUM 15 section 7)

- **Share of finished launches with a `part_complete` that have a `milestone`**: 76 of 1,480 (5.1%) in the stores
  on 2026-12-09 under the old rule; the built rule reaches 1,461 of 1,461 answerable launches in the replay. The live
  number moves only as launches run on the merged build; read it again with this script.
- **cpi huddles open with no cause**: 6 (`open_cpi_huddles.py`; the six DIAG-003 named). The built rule opens none,
  so the count can only stay 6 or fall as they are closed.

## What was built beyond the decision's text

`inspect(..., exited=True)` also skips first-article inspection (station b): a first article is a live loop's, and a
first-article failure writes a `session_stop` of kind `line`, which after the exit would only reclassify the finish
(`dispatch_worktree` reads every `session_stop` of the launch). R36 says the exit inspection "writes no hard stop and
reaps nothing"; the build writes no stop of any kind. The spend look (`spend_estimate_passed`) is still taken, once
per launch, as SEL-158 defines it.

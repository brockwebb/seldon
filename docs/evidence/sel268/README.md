# SEL-268 evidence: a re-record keeps the reach a faster run dropped from unchanged code

Task: `cc_tasks/2026-12-20_SEL-268_filing_499060fd_is_answered_a_re_record_keeps_the_reach_a_faster_run_dropped_from_unchanged_code.md`.
Decision: `docs/design/AD-034_ADDENDUM_43_a_re_record_keeps_a_units_reach_that_a_faster_run_dropped_from_unchanged_code.md`.

## 1. Observation and source

Squiddy SQ-235 recorded its reach table by hand on `fc96ff2a` and compared it with SQ-230's table, recorded on
`a1334333` (squiddy `docs/evidence/sq235/recorded_vs_committed.md`, `data/comparison.json`; read in squiddy's
primary, not copied). Of 322 units in common, 11 differ. 7 gained `squiddy/init.py::render_held`, a function added
between the two commits. 4 lost `squiddy/kitpass.py::_group_rss` and `::count_outcomes`, although `kitpass.py` did not
change. Seen once, in one comparison. It is a fault class rather than an event because the cause is structural (below):
any unit whose reach depends on a timer will show it whenever host speed varies.

## 2. Cause, and its record

`seldon/core/gate_reach.py` `table_from_checkpoint` built each unit's row from the newest recording alone, and
`record_reach` replaced the committed table with it. The two functions are called only from `kitpass.run_once`'s
heartbeat thread, first beat at 60 s. The 4 units' nested runs took 148.6, 76.6, 36.9 and 99.6 s under SQ-230 and
60.3, 34.6, 19.2 and 32.0 s under SQ-235 (the filing's numbers, from `comparison.json`). Reproduced on seldon's
scaffold: `red.txt` (the committed table lost `pkg/clock.py::beat` after a second recording on unchanged code).

## 3. What was read

- Gligoric 2015 PhD thesis, held at factory `corpus/inbox/gligoric2015phd.pdf`, text extracted with `pdftotext` to
  `/tmp`. Read: p. 61 "Flaky Tests" and "Parameterized Tests", p. 24 (merging sessions with no intervening changes).
  Quoted in the addendum, section 2.
- SEL-169's design note, sections 5 and 7 (Ekstazi's method at NameRTS's grain).
- Hilton, Bell and Marinov (ASE 2018) and Shi, Bell and Marinov (ISSTA 2019): factory's Library door was asked
  (`library.py want "<title>" --for SEL-268 --project seldon`, 2026-12-20). The answer for each: `NOT IN THE CATALOG`.
  Not read. Cited as the filing's, **requires verification**.

## 4. Hypothesis and refutation condition

Stated before the replay and the sample recording were run. Neither was committed before it ran: the session wrote
the statements and ran the experiments in one turn.

- **H1 (squiddy replay).** Given SQ-230's committed table as `previous` and SQ-235's hand-recorded table as the new
  rows, in squiddy's repository, the blob rule carries exactly the 8 pairs `kitpass.py::{_group_rss, count_outcomes}`
  for the 4 named units and nothing else. The 7 `render_held` units gained a pair and lost none. **Refuted if** any
  other pair is carried, or any of the 8 is not.
- **H2 (seldon sample).** On two back-to-back recordings of 12 seldon test files, with only a document changed between
  them, the rows built with the previous table equal those built without it wherever nothing was lost, and a table
  built by main's code is byte-identical to one built by this branch with no previous table. **Refuted if** any row
  differs other than by a pair named in `carried`.
- **Bounds.** The table grows by at most the union of pairs observed on identical bytes of each file. On squiddy's
  case that is 8 pairs in 4 of 326 units. A change to either heartbeat function would plan 4 more test files (about
  200 unit-seconds at SQ-235's speeds, more on a slow host). The cost falls to 0 at the first change to `kitpass.py`.

## 5. Experiment and numbers

**Replay over squiddy's record** (`tools/sel268_squiddy_replay.py`, run 2026-12-20 with `PYTHONPATH` set to this
worktree, `carry_forward` against squiddy's repository):

```
previous: squiddy table committed in 068f75124b recorded on a133433304 recorder edc2b555eda8
new: SQ-235 hand table recorded on fc96ff2a34 recorder 43dbc503340d
as the rule runs (version = the new table's recorder): {"from": "a133433304a9ec60db04dd1bcaa4ee153b7116e8", "pairs": 0, "reason": "recorder_changed: the previous table was made by recorder edc2b555eda8, this one is 43dbc503340d; a changed instrument reuses no old row", "units": 0}
blob rule alone (recorder check met): {"from": "a133433304a9ec60db04dd1bcaa4ee153b7116e8", "pairs": 8, "reason": null, "units": 4}
  tests/test_sq010_disk_budget.py {"squiddy/kitpass.py": ["_group_rss", "count_outcomes"]}
  tests/test_sq015_completion_is_a_verifying_trace.py {"squiddy/kitpass.py": ["_group_rss", "count_outcomes"]}
  tests/test_sq092_lock.py {"squiddy/kitpass.py": ["_group_rss", "count_outcomes"]}
  tests/test_sq141_one_order_per_merge.py {"squiddy/kitpass.py": ["_group_rss", "count_outcomes"]}
```

H1 predicted 8 pairs in 4 units and nothing else. Actual: 8 pairs in 4 units, nothing else. **H1 holds.** The
squiddy pair of tables straddles SEL-267's hook change, so the rule as built carries nothing for that exact pair
(`recorder_changed`; addendum section 4 gives why the recorder check stays).

**Squiddy's current table** (`tools/sel268_sq_now.py`, 2026-12-20). The scheduled run committed it in `260751e5`,
recorded on `bc2d726d` by recorder `43dbc503340d`, the current one. `kitpass.py` is unchanged from `bc2d726d` to
squiddy's head `ad0bab64`.

| unit | seconds | `_group_rss` | `count_outcomes` |
|---|---|---|---|
| `test_sq010_disk_budget.py` | 47.8 | no | no |
| `test_sq015_completion_is_a_verifying_trace.py` | 31.5 | no | no |
| `test_sq092_lock.py` | 17.0 | no | no |
| `test_sq141_one_order_per_merge.py` | 38.1 | yes | yes |

The units that reach `_group_rss` in it are `test_sq010_kit_pass`, `test_sq140_side_by_side` and
`test_sq141_one_order_per_merge`. `test_sq167_kit_pass_pins_its_environment` and `test_sq177_record_pass_covered`,
which SQ-235 counted among the 4 other units reaching it, no longer do. That is a second instance of the same class in
squiddy's newest table. From the next scheduled re-record, these 3 units keep both functions while `kitpass.py` and
their test files are unchanged, whatever the host's speed.

**Seldon sample**: `same_rows.md`. 12 of 12 rows equal, tables byte-identical without a previous table, 0 carried.
**H2 holds.**

## 6. Monitoring

The one number: `carried_pairs` on each `gate_reach_recorded` event (and `carry.pairs` in the committed table), per
project, with `carry_reason` when nothing could be compared.

- seldon: next re-record predicted `carried_pairs: 0` with `carry_reason: recorder_changed` (committed table
  `edc2b555eda8` against `43dbc503340d`). After that, predicted 0 or a few: 0 of 12 sampled units dropped a pair.
- squiddy: next re-record predicted `carry_reason` absent. `carried_pairs` will be greater than 0 whenever a faster
  host's run drops a heartbeat pair from `test_sq010_kit_pass`, `test_sq140_side_by_side` or
  `test_sq141_one_order_per_merge`. In the table, the units that reach `kitpass.py::_group_rss` stay a superset of
  those 3 until `kitpass.py` changes.

A pair that is never dropped, however long it is carried, is not a fault. A carried count that grows without bound
while code is unchanged would mean a unit's reach is not converging, which is a finding to report. No hold or alert
is added.

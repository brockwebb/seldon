# SEL-158 Part A step 1: what the code does today with a session that passes its estimate

Read 2026-12-06 on the task branch's base (`741e3589`). Line numbers are of that commit.

## The factor

- `seldon.yaml:452` `dispatch.stations.spend_ceiling_factor: 1.2`, comment at line 451: "Inherited from every QC/SQ
  task's stop condition: the estimate plus 20 percent." No measured basis (factory FAC-280 found none).
- `seldon/core/stations.py:119` the same default in `STATIONS_DEFAULTS`, with the same basis ("INHERITED").
- Read by `load_stations_config` (`stations.py:204`, finite-number check) and by the controls' fingerprint
  (`seldon/core/controls.py:1378`, `limits_spec`), so a changed factor re-runs the controls.

## Where the ceiling is computed

- `stations.spend_ceiling` (`stations.py:852`): `ceiling = max(estimate, floor) x factor`. The floor is
  `spend_floor` (`stations.py:813`), the median first-inspection reading over the last `floor_launches` (10) finished
  launches (DISP-001R). SEL-116: a zero estimate gets the floor's ceiling; the ceiling is absent (`ceiling_absent`,
  reason `estimate_unreadable` or `zero_estimate_no_floor`) only for a `None` estimate or a zero with no floor.
- Its callers:
  1. the inspector, station (d): `stations.inspect` (`stations.py:2055`), lines 2174-2180;
  2. the Stop gate: `stations.stop_gate` (`stations.py:1832`), lines 1984-1989, called from
     `seldon/commands/dispatch_stations.py:573` with the floor measured at line 567;
  3. the launch record: `seldon/commands/dispatch.py:3306` (`_station_fields`), which records only `ceiling_absent`;
  4. the planted control: `seldon/core/controls.py:1290` (`spend_control`), run before a launch by `try_limits`
     (line 1398).

## Where the stop is written and carried out

- **The inspector** (`stations.py:2170-2180`): every `poll_interval_s` while the holder (or a parallel supervisor)
  waits on the session (`seldon/commands/dispatch.py:3145`, `holder_inspector` in `dispatch_stations.py:97`), it reads
  `launch_tokens` from the session's log. When `used > ceiling` and no `spend_ceiling` hard stop exists for this
  launch, it writes `session_stop` `{station: dispatcher, kind: hard, reason: spend_ceiling, reading: {tokens, ...}}`.
  It does this whatever the session is doing: no reading of progress enters the decision.
- **Delivery**: the PreToolUse tool gate (`dispatch_stations.py:706`) refuses the session's next tool call while an
  unanswered hard stop exists and records `andon_halted`; `seldon dispatch boundary` and `part-complete` halt
  (`_halt_if_stopped`, `dispatch_stations.py:215`, exit 3) the same way.
- **The reap** (`stations.py:2192-2217`): a hard stop with no `andon_halted` after `reap_after_intervals` x poll, of a
  session whose log has not grown in that interval, is returned as `reap`; the holder ends the session's process group
  (`dispatch.py:3145-3149`) and records `andon_reaped` (`dispatch_stations.py:108`).
- **The Stop gate** (`stations.py:1984-2040`): when a declared Part's check fails and `tokens >= ceiling`, the verdict
  is `ceiling`: the session may end, and the gate returns a hard stop `reason: spend_ceiling` with the failures;
  `stop_gate_command` writes it and answers it at once with `andon_halted` `stop_reason: spend_ceiling`
  (`dispatch_stations.py:580-587`), so nothing is reaped. Under the ceiling a failing check blocks the end
  (`verdict: block`); two identical refused rounds end it as `no_progress` (LOOP-001).
- **The finish** (`seldon/commands/dispatch_worktree.py:1260-1268`): `launch_hard_stops` (line 1329) reads every hard
  stop of this launch; any one makes the outcome `hard_stopped`, and `_finish_unmerged` (line 3047) blocks the task
  with reason `hard_stopped: spend_ceiling` (line 3065), keeps the worktree and branch, and never merges or completes
  it, whatever the Stop gate or the RESULT said (SEL-042, AD-034-R25).

## What the finish record carries about spend today

`dispatch_finished` (`dispatch_worktree.py:1218-1226`) carries `model_receipt`, `classifier_blocks`, `stop_gate`,
wall clock, but no estimate, no token count and no ratio. The tokens appear only on a `stop_gate` record (`tokens`,
`ceiling`) and on the hard stop's `reading`, so a session that never reached its Stop gate, or ended without a
declared Part, leaves no estimate-against-actual pair on record.

## The band

`seldon.yaml:186` `dispatch.standing_band_ref: ../squiddy/squiddy/spend.yaml#job_token_cap_default` (2,000,000
today), resolved by `seldon/core/dispatch.py:1559` (`resolve_standing_band`). Read only at registration and launch
(c4, `above_band`): a task whose Spend declares more than the band is not launched unattended. Nothing reads it while a
session runs: a session past the band is stopped today only because the 1.2 ceiling of any estimate at or under the
band is below it, except where the floor binds.

## No progress

There is no supervisor-level no-progress stop for a running session. What exists:

- the Stop gate's `no_progress` verdict (two refused rounds with the same check output), which lets a session END
  rather than stopping a running one;
- the reap's log-growth reading (`log_growth_s`, `stations.py:1558`), read only after a hard stop already exists,
  to defer the reap of a session still writing its log;
- the check runner's `gap_stop_s` (SEL-095, SEL-144), which stops a CHECK with no output, not a session.

So step 2's "no progress for the supervisor's existing no-progress interval" has nothing to read. Per the task's stop
condition, the band is the only hard bound this task keeps; the missing piece is proposed in the RESULT.

## The sweep lane

`seldon.yaml:677-680` `prune.token_cap: 0`, `token_stop_factor: 1.2`; `seldon/core/prune.py:125` `SpendGuard` raises
`PruneCeiling` once `spent > cap x factor`, so with a zero cap the first charged token stops it. Independent of the
stations code; this task does not touch it.

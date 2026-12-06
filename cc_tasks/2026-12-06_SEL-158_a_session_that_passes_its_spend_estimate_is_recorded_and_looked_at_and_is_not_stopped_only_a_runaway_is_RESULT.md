# RESULT: SEL-158, a session that passes its spend estimate is recorded and looked at, and is not stopped; only a runaway is

**Done.** The dispatcher no longer stops a session for passing its spend estimate. When a session's tokens pass
`Spend` times `spend_ceiling_factor` (over the measured floor), the inspector writes one `spend_estimate_passed` record
per launch. The record holds the task, child session, estimate, tokens, ratio, look point, factor, binding term, floor,
class and band. The inspector then rings `notify` with outcome `spend_estimate_passed`, the route a held task's ring
takes, and the session runs on. The one hard spend stop left is the band: tokens past `job_token_cap_default`, read
through `dispatch.standing_band_ref` as c4 reads it. Its reason is `band`, never `spend_ceiling`. The inspector and the
Stop gate both use it. Every `dispatch_finished` now carries `spend: {estimate, actual, ratio, class,
passed_estimate}`, whether or not the session passed its estimate. The sweep lane's zero cap is unchanged. Since
2026-11-28, 13 sessions were hard-stopped at `spend_ceiling`. No kept branch was lost, and one (CTAI-076) had its
unfinished remainder redone by a replay.

**Date:** 2026-12-06. **Task:**
`cc_tasks/2026-12-06_SEL-158_a_session_that_passes_its_spend_estimate_is_recorded_and_looked_at_and_is_not_stopped_only_a_runaway_is.md`.
There were no addenda (globbed: none). It answers `cc_tasks/2026-12-05_filing_from_factory_the_dispatcher_stops_a_live_session_at_1_2_times_i.md`.
**Recall used:** seldon:2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why_RESULT
(the look point keeps SEL-116's floor rule and `ceiling_absent`, so a zero Spend still gets a look at the floor);
seldon:2026-12-06_SEL-157_after_action_on_2026_12_01_to_12_06_what_went_wrong_in_what_order_what_fixed_it_and_how_a_fix_reaches_the_front_of_the_queue
(step 4 reads the four stores the way SEL-157's evidence `lib.py` does, using the moved seldon store).

## Part A

1. **What the code did.** This is written to `docs/evidence/sel158/observed.md`, with file and line, read on base
   `741e3589`. In short: `stations.spend_ceiling` gave `max(estimate, floor) x 1.2`. The inspector
   (`stations.inspect`) wrote `session_stop {kind: hard, reason: spend_ceiling}` once tokens passed it, whatever the
   session was doing. The tool gate and the boundary commands delivered the stop, and the holder reaped a session
   that did not answer. The finish then blocked the task `hard_stopped: spend_ceiling` and never merged it. The Stop
   gate let a failing session end at that ceiling with the same stop. The band was read only at launch (c4). No
   finish record carried estimate and actual together.
2. **Tests first, seen red.** `tests/test_sel158_a_passed_estimate_is_a_look_not_a_stop.py` has 17 tests, run on
   planted sessions with no model call. On the base code 16 failed and 1 passed
   (`docs/evidence/sel158/red_before.txt`). The one pass is the sweep lane's zero-cap guard, which must stay as it is.
   Each item of step 2 has a test:
   - past estimate x factor: not halted, one look record with task, estimate, tokens, ratio and class. Three polls
     write one record, and a relaunch looks again. End to end through `seldon dispatch once`, a stub session at 5,000
     tokens against `est. 1000` waits for its look record, ends, and its finish is `merged`;
   - the look rings `notify` once over three polls (`spend_estimate_passed <task id>`), both through
     `inspect_in_flight` and end to end;
   - a runaway: past the band the stop is `band` with `{tokens, band}`. No reading of any size writes
     `spend_ceiling`. End to end, a stub at 60,000 tokens against a 50,000 band is blocked `hard_stopped: band` and
     its branch is kept. An unreadable `standing_band_ref` is a `station_error`, and the inspection still runs;
   - `stations.finish_spend` gives estimate, actual, ratio, class and passed_estimate, at 0.4 and at 1.5 of the
     estimate. Both end-to-end finishes carry `spend`. A missing log or Spend line reads as None, never a guess;
   - the lane: `prune.token_cap: 0` with `SpendGuard` still raises `PruneCeiling` on the first charged token.
3. **Made them pass.**
   - `seldon/core/stations.py` adds `EVENT_SPEND_ESTIMATE_PASSED` and `STOP_REASON_BAND`. `inspect(..., band=)`
     writes the look once per launch (keyed on the child session) and the `band` stop. `stop_gate(..., band=)` makes
     the band its ceiling and records the old product as `look_at`. New helpers: `task_class`, `spend_measure`,
     `finish_spend`.
   - `seldon/commands/dispatch_stations.py` adds `session_band` (resolves the band reference and returns an error
     when it cannot) and `ring_spend_look` (calls the shared `_run_notifier`). Both `inspect_in_flight` and the Stop
     hook command pass the band. The gate's `andon_halted` carries the stop's own reason.
   - `seldon/commands/dispatch_worktree.py`: `finish_session` writes `spend` on both of its finish records.
   - `seldon/core/controls.py`: the planted control is now `band` (twice a planted band must be stopped), plus a
     `spend_look` admit row (a session past its look and under the band must be looked at and not stopped).
   - `seldon.yaml`: the key `spend_ceiling_factor` is kept, because the launch record and the controls'
     fingerprint read it. Its comment now says it is where the look is taken, not where a session is stopped.
   - No other stop changed: check timeouts, an andon pulled by the session or the operator, `task_terminal`,
     `disk_ceiling`, interruptions and the usage limit are untouched.
   - Six existing test files pinned the old stop, and each now reads the new rule. FRICTION-002 has one test past
     the look that blocks and one at the band that stops. In DISP-001R, past the floor is a look that carries the
     floor. In the andon test, 1.3M is a look and 2.1M is the band stop. In SEL-116, `look_at` is checked and the
     zero-Spend inspector looks. In SEL-054 the controls are `band` and `spend_look`. The serial transcript was
     re-recorded and carries an erratum. It equals the pre-change fixture once the spend rows, the `spend` keys and
     the HEX numbering are removed (`docs/evidence/sel158/transcript_check.py` prints `True`; a planted rename of one
     kept row prints `False`). `tests/dispatch_scaffold.py`'s stub gained a `usage_tokens` option for the end-to-end
     tests.
4. **The record of the stops** (`docs/evidence/sel158/stops.md`, produced by `stops.py`, output `stops.out.txt`).
   Since 2026-11-28 there were **13** `hard_stopped: spend_ceiling` finishes: factory 6, critical-thinking-ai 4,
   seldon 1 (SEL-157), squiddy 0. All 13 were written by the inspector. What became of them:
   - 8 landed later by an `R` replay;
   - 4 OODAs were taken up by the next OODA;
   - 1 (factory OODA-149) is still only on its kept branch;
   - **0 lost**: every kept branch still exists with at least one commit;
   - **1 had work redone**: CTAI-076 was stopped before its build ("catalog runs reverted, build not run"), and
     CTAI-076R ran the rest at 0.8M. The filing counts this as lost work.

   None of the 13 came near the 2,000,000 band, so under SEL-158 none would have been stopped. None of the 13 records
   was changed.
5. **Whole suite:** see Checks.

### Stop condition: there is no no-progress detector for a running session

Step 2 assumed "the supervisor's existing no-progress interval". It does not exist. What exists is the Stop gate's
`no_progress` verdict (two identical refused rounds let a session end), the reap's log-growth reading (read only
after a hard stop exists) and the check runner's `gap_stop_s` (for a check, not a session). As the stop condition
says, I invented none here, and **the band is the only hard bound kept**. The band was neither raised nor removed.

**Proposed task (not filed here):** "a running session that writes nothing to its log for its kind's gap is stopped
as `no_progress`". The inspector already reads `log_growth_s` of the session's log every poll. The stop would follow
the shape of `gap_stop_s` (SEL-095, SEL-144: look first, then one hard stop) and use the same staged looks. The gap
would be measured from the log-growth distribution of finished launches, not configured from a guess. That is the
second runaway bound F-079 item 2 names.

### What I decided, and why

- **The class** recorded is the task's `**Kind:**` header (a filing, a return), else its file token's prefix (`SEL`,
  `FAC`, `OODA`), else `unnumbered`. Factory's own classes come from its configured rules (`scripts/lessons.py`
  `task_class`), so seldon does not copy them. Each record carries `source_file`, so factory can apply its own rules.
- **The check-in route** is the store record (factory's coordinator tick reads the stores) plus `notify`, which is
  the route `_held` takes for a held task (SEL-052). The ring is `ok: true` with outcome `spend_estimate_passed`, so a
  notify template keyed on the outcome can tell it from a block.
- **At the Stop gate**, a failing session past its look keeps being refused. The no-progress rule (two identical
  rounds) still ends it, and the band still stops it. Without a band the gate has no spend ceiling and says so on
  stderr.
- **Outside Touches.** The change reached `seldon/core/stations.py`, `seldon/core/controls.py`,
  `seldon/commands/dispatch_stations.py`, `tests/dispatch_scaffold.py`, six existing test files and the transcript
  fixture. These are where the stop lives (F-054 item 4: a stop is changed where it lives). `seldon/core/qc.py`,
  `seldon/core/dispatch.py` and `seldon/commands/dispatch.py` needed no change.
- **Docs not changed:** `docs/design/AD-037_...` still describes the 1.2 hard stop. Its amendment is an AD addendum,
  which is outside this task's Touches. It is proposed together with the task above.

## Checks

- `python -m pytest tests/test_sel158_a_passed_estimate_is_a_look_not_a_stop.py`: 17 passed (2 of them end to end
  with Neo4j).
- The affected files together (FRICTION-002, SEL-054, andon, DISP-001R, SEL-116, SEL-040, SEL-065, SEL-062, SEL-087,
  SEL-042, SEL-158): 206 passed.
- `tests/test_dispatch_serial_transcript.py`: 2 passed on the re-recorded fixture.
- The pyflakes gate (`tests/test_sel081_store_lock_and_reconcile.py -k flake`): passed.
- Whole suite (`python -m dotenv -f .env run -- env PYTHONPATH=<worktree> python -m pytest tests/ -q -p no:cacheprovider
  -n 6`, on commit `2bd565db`): **1 failed, 5494 passed, 8 skipped in 2,310 s**, EXIT=1
  (`docs/evidence/sel158/suite.txt`). The one failure was
  `tests/test_stop_gate_dirt_after_checks.py::test_a_writing_check_at_the_ceiling_is_held_like_a_failing_check`, a
  seventh test that pinned the old 1.2 ceiling (1,300 tokens against `est. 1000 tokens`). It now drives the band
  (55M in the scaffold) and asserts the stop's reason is `band`, and that file passes 6 of 6. The whole suite was not
  re-run after that test-only change. The dispatcher's merge gate runs it again.

## For factory

What landed answers the filing's three questions:

1. **Yes.** Passing `Spend` times `spend_ceiling_factor` is now a look: one `spend_estimate_passed` record per launch
   in the repository's store, carrying `task_id`, `child_session_id`, `source_file`, `estimate`, `tokens`, `ratio`,
   `look_at`, `factor`, `binding`, `floor`, `class` and `band`. It also rings `notify` once, with
   `SELDON_NOTIFY_OUTCOME=spend_estimate_passed`. The session is not stopped and merges on a green gate like any
   other. Every `dispatch_finished` now carries `spend: {estimate, actual, ratio, class, passed_estimate}` for the
   estimate-against-actual chart (F-079 item 1).
2. **The runaway bound is the band**: `job_token_cap_default` through `standing_band_ref`, 2,000,000 today. A session
   past it gets `session_stop {kind: hard, reason: band}`, is blocked `hard_stopped: band`, and keeps its worktree and
   branch, as a kept branch does now. Its work lands by a replay from that branch. A no-progress bound does not exist
   in seldon yet. It is proposed in this RESULT (the "Stop condition" section) and was not invented here.
3. **What factory can do now:**
   - Replace F-079 item 4's sentence ("The stop at 1.2 times the estimate is seldon's dispatcher's, kept in code ...
     It stays in force until seldon answers") with: seldon answered in SEL-158, the 1.2 point is a look, and the one
     spend stop is the band.
   - Make the same change in factory's architecture doc and `CLAUDE.md`, where they say the 1.2 stop is seldon's.
   - Stop sizing a task so that its ceiling holds (`scripts/estimate.py` may size for prediction alone). Stop
     replaying a task only because it hit `hard_stopped: spend_ceiling`, since no new one will be written.
   - Have the coordinator tick read `spend_estimate_passed` (or the `spend` key on `dispatch_finished`) for the
     check-in and for `state/lessons.json`, and apply factory's own `task_class` to `source_file`.
   - OODA-149's kept branch `worktree-proud-chasing-lecun` is the one stop whose work landed nowhere
     (`docs/evidence/sel158/stops.md`), so it is factory's to land or drop.

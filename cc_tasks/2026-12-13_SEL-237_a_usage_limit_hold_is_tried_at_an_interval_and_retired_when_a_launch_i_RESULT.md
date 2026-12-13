# RESULT: SEL-237. A usage-limit hold now lets one launch through each hour and is retired when that launch is served. A task the limit refused is redriven when the hold ends. `DISPATCH_STOP` beside the record stops every dispatcher on the machine

**What changed.** Before, the machine's usage-limit record held every dispatcher until the reset its refusal stated,
and nothing could learn that it was over. Now:

1. **The hold is tried.** While the record is in force, a pass that finds the trial due (every
   `refresh.usage_limit_trial_every_s` in the model registry, 3600 s) claims it under a lock beside the record. Its
   first launch, the one it would make anyway, goes through as the trial, and its line says so.
   - **Refused:** the finish rewrites the record with the new reading and the trial count, and the hold stands.
   - **Served:** the record is retired at the session's first inspection, renamed
     `usage_limit.json.lifted_<UTC>_by_trial_<repo>_<id8>`, and `usage_limit_lifted` is written with `held_s`,
     `trials` and `stale_s`.
   - **Neither:** the trial is void, and the next one is due one interval after its claim.
   - **Parallel pass:** the trial is one launch.
2. **The redrive follows the hold.** A task blocked `usage_limit` is redriven at its stated reset, or on the first
   pass that finds no record in force, whichever comes first.
3. **One stop file, and a verb.**
   - `DISPATCH_STOP` beside the record stops every pass with the stop line it already printed, plus the file's path.
     `dispatch status` names it.
   - `seldon dispatch usage-limit` shows the record. `--lift --reason <text>` retires it by the same function, as
     `_by_<actor>`, and writes the event.
4. **Ruled** in `docs/design/AD-038_ADDENDUM_28_...md`: AD-038-R56 and R57 are new, and AD-038-R53 and R54 are
   amended. The four register records are pending and are numbered at merge.

**What the measurements and the replay found.**

- **A refused launch is free.** OODA-382's and SEL-147's refused launches each billed 0 tokens: `total_cost_usd: 0`,
  and one `<synthetic>` turn. The CLI ran 3 to 5 s; the claim-to-finish was 21 s, with 10 records and one empty kept
  worktree (`before.md` section 1). The hypothesis's first claim holds.
- **No reading dates his reset.** No session wrote a `rate_limit_event` between 08:40:24Z and 22:15:06Z on
  2026-12-12, because nothing launched. The first reading after the rename read `allowed`, 0.04, and **still named
  `resetsAt` 2026-12-19T02:00Z**. The provider's stated reset never moved, so only a launch could tell. His reset
  is bounded by the notes: after 08:40Z, at or before 17:15Z.
- **The record is retired within the predicted 1.1 h.** The replay ran the built module over the day, with two
  dispatchers at their logged cadences (`replay.md`). It retired the record **0.87 h** after a 17:15Z reset and
  **1.03 h** after a 13:00Z reset. On the day itself the record held **4.9 h and 9.2 h** past those times. No two
  trials fell inside one interval (9 and 5 trials, each 3,600 s or more apart).
- **The `stale_s` prediction was missed.** The replay found 3,974 s and 4,154 s, against the predicted 3,900 s (the
  interval plus one poll). The prediction left out the inspector's tick and the launch. The bound is the interval,
  plus one pass interval, plus one inspection, plus the launch (4,231 s at today's values). The rule was not tuned to
  the prediction; the addendum states the measured bound. None of the hypothesis's refutation lines was met.

**Failure class:** factory:queue | seen before: 4 (seldon:SEL-217, seldon:SEL-218, factory:FAC-373, factory:FAC-397) | cause: the usage-limit hold is read only from the stored refusal and ends only at the reset time that refusal stated, nothing launches under it so nothing takes a newer reading, no verb retires it, and a task it refused is redriven only at that same time; a plan reset before the stated time left every dispatcher holding for over eight hours until a hand renamed the file, and the file then served as the only stop that reaches every dispatcher (record: seldon docs/evidence/diag010/evidence.md sections 2 to 4; seldon/core/usage_limit.py lines 191 to 196 and seldon/core/redrive.py lines 159 to 195 at 85b89cf5) | change: removes the cause | sfv: T4

What the replay found against it: the provider's `resetsAt` did not move with his reset, so no rule that reads the
stated time could end the hold. Under the built rule the record of 2026-12-12 would have been retired 0.87 to 1.03 h
after his reset, instead of 4.9 to 9.2 h, by the dispatchers' own act and on the record (`usage_limit_lifted`).
Each hour cost one refused launch and no token.

Recall used: seldon:AD-038-R53, seldon:AD-038-R54

- AD-038-R53 and R54 (SEL-155) are the rulings this task amends. Their text set the amendments' scope: R54's hold
  stands between trials, and R53's once-per-stop redrive and its exclusion from the resumes are kept.
- AD-034-R21 was read in `redrive.py` (a probed reason) and not adopted: its probe reads no limit.
- The SEL-234, SEL-155, SEL-040, SEL-217 and SEL-218 RESULTs were not opened. SEL-155's module and tests were read
  directly.
- Not hits, and read: squiddy's DN-042 ADDENDUM 02 (R-275, the same half-open trial for a lane's breaker), which this
  follows with two stated departures; DIAG-010's RESULT and evidence; factory FCT-23 and FCT-24 (through DIAG-010's
  quotes); factory `scripts/silent_intervals.yaml` lines 52 to 60 and 160 to 163 (the stop line and the lifted-file
  forms, kept).

## Evidence

All of it is under `docs/evidence/usage_limit_trial/`:

- `hypothesis.md`: committed before any change, in 3776fced.
- `prior_art.md`: R-275, and the search for a held copy of the half-open rule. None was found, so the rule stays
  "requires verification".
- `before.md`, `readings_2026-12-12.json` (195 readings from 5,178 logs) and `ooda382_records.json`.
- `red_before_fix.txt`: 19 of 19 new tests failed on main's code.
- `replay.md` and `replay.json`.
- `tools/`: `readings.py`, `ooda382.py`, `replay.py` and `records.py`.

## Checks

Run from this worktree:

- `python -m pytest tests/test_a_usage_limit_hold_is_tried_and_retired.py tests/test_usage_limit_stop_is_redriven_at_its_reset.py -q -p no:cacheprovider`:
  passed, at Part A's station.
- `test -f docs/evidence/usage_limit_trial/replay.md` and `test -f docs/evidence/usage_limit_trial/before.md`:
  pass.
- `python -m pytest tests/test_one_stop_file_stops_every_dispatcher.py -q -p no:cacheprovider`: passed, at Part B's
  station.
- The two new files with SEL-155's: 29 passed in 118 s.
- The test files the change touches: 328 passed in 219 s, at `-n 6`. They were `test_dispatch.py`,
  `test_dispatch_parallel.py`, `test_go.py`, `test_dispatch_launch.py`, `test_finish_rule.py`,
  `test_dispatch_own_record.py`, `test_models.py`, `test_dispatch_concurrency.py`, `test_disp001r_stations.py` and
  `test_cadence_pass.py`.
- The full suite was not run; the merge gate selects it.
- The Stop gate's first round failed on two tests, and both are fixed:
  - **This task's parallel test raced** the trial's supervisor, which still held the pass lease while it merged. The
    test now waits for that merge to settle before the next pass. It then passed three runs of three serially.
  - **`test_sel114_release_pin::test_no_code_path_reads_current_but_repin_and_the_release_commands` was already red
    on main.** SEL-236 (`5a91bd8f`) added a read of `REL.current` in `commands/dispatch._current_hint`. SEL-114's
    rule keeps every such read in `seldon/release.py`. The scoped gate found it because this task touches
    `commands/dispatch.py`. The read-only lookup moved, unchanged in behaviour, to `release.current_holding`;
    `test_a_task_runs_on_a_release_that_holds_its_change.py` and `test_sel114_release_pin.py` pass, 68 of 68 with
    this task's files.
- `seldon prior-art verify` was not run on the addendum: addenda are exempt from the gate.

## Not done, and why

- Nothing under `~/.local/share/seldon/` was written, renamed or deleted. Every test uses its own models home, and
  the graph tests assert it. `usage_limit.json.lifted_2026-12-12` is as it was.
- Factory's OODA-382 was not touched. It is released by AD-038-R56's redrive on factory's first pass that runs this
  code, since no record is in force there now. Factory reaches this code at its next release pin.
- Factory was not changed. FAC-407 reads a held pass in factory's age watch.
- No held copy of Nygard's or Fowler's half-open rule could be read under `Network: none`. If the Library later
  acquires one, a check-in should confirm the rule as `prior_art.md` section 3 states it.

## Spend

307,809 tokens at Part B's `part_complete` record (wall 1,406 s), against an estimate of 900k: 34 percent.

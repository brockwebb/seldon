# RESULT: SEL-204, a Part's CPI reading counts every Part recorded by that token count, is taken for every launch, and opens no huddle on the hand line

**Done.** The station now reads earned value at a status date. A Part earns every Part whose `part_complete` carries
a token count no higher than its own, so Parts recorded together get one reading. The reading is taken once for every
inspected launch, after its session exits and before its merge round. A CPI reading opens no huddle: the 0.8 line
(`cpi_huddle_below`) is withdrawn, and a `seldon.yaml` that still carries it is refused by name. Every milestone keeps
`cpi`, `earned` and `actual` as rows for R8's chart.

The replay on the built rule confirmed all three predictions (`docs/evidence/sel204/replay.md`):

- 1,461 of 1,461 answerable launches get their milestones (76 of 1,480 launches with a Part record have one today).
- 0 of 202 groups of Parts recorded at one token count get more than one CPI (194 did under the old rule).
- The new rule opens 0 cpi huddles. The 113 readings below 0.8 stay `milestone` rows.

The decision is AD-037 ADDENDUM 15 (new ruling AD-037-R36, amending R6 (c)), written in Part A.

**Date:** 2026-12-09. **Task:** `cc_tasks/2026-12-09_SEL-204_a_parts_cpi_reading_counts_every_part_recorded_by_that_token_count_is_taken_for_every_launch_and_opens_no_huddle_on_the_hand_line.md` and its ADDENDA 01 (resume after the operator's restart; see "Resumed"), 02 (the merge gate was red; see "Gate red") and 03 (Parts recorded again; see "Recorded again").
**Recall used:** none. The hits (SEL-203, DIAG-003's kept worktree, SEL-158, DESK-002R, SQ-019, SEL-183, SEL-144, SEL-111) were read by title and reason. SEL-158 and DIAG-003's evidence came in through the task file and Part A's `prior_art.md`, not through recall.
**Spend:** Part A 188,935 tokens at its `part_complete` (the earlier session); Part B 147,618 tokens at its `part_complete` in the second launch (est. 0.6M for the task), wall 948.4 s to Part B; Part C at 16:56:39Z in the same launch. The third launch (ADDENDA 02 and 03) re-recorded A, B and C at 76,365 tokens.

**Failure class:** kind:huddle:cpi | seen before: 6 (seldon:DISP-c7, seldon:DESK-002R, squiddy:SQ-019, factory:FAC-49, factory:FAC-163, seldon:SEL-183) | cause: station c divides the shares of only the Parts written before a Part by the session's whole token count since launch, so a first Part carries the launch's reading-in and every Part recorded with it, and it takes the reading only when an inspection happens to run after the Stop gate's record, by when the session that could state a cause is ending or gone (record: seldon/core/stations.py:2164-2200 and docs/evidence/diag003/readings_recomputed.txt) | change: removes the cause | sfv: none (a rule that computes a reading from the wrong denominator; no state was lost, drifted, injected or superseded)

## Resumed (ADDENDUM 01)

The second launch got a fresh worktree on `8203eaa2` (main) without Part A. I cherry-picked the six commits of
`main..worktree-sprightly-noodling-leaf` in order, and all six applied cleanly: `9ddfe4d8`, `2897945c`, `fe076eff`,
`21e519d3`, `abe99927`, `c7da1916`. They were `41d1c5fb` to `963a00f4` on `worktree-synthetic-sparking-abelson`.
Part B started from `963a00f4`, the cherry-picked `c7da1916`. Part A was not redone, and `part-complete --part A` was
not run again in that launch.

## Gate red (ADDENDUM 02)

This launch (third) got a fresh worktree on main `10815dab`, without the second launch's work. I cherry-picked the
eight commits of `main..worktree-synthetic-sparking-abelson` in order (`41d1c5fb` … `e538e5b2`); all applied cleanly
and are `a2ae8d8e` to `756320bf` here. The fix started from `756320bf` (the cherry-picked `e538e5b2`). Parts A to C
were not redone.

- **`test_sel014r_replay_overnight_chain.py`: this branch's, fixed.** Alone on `756320bf` it failed with
  `DispatchConfigError: dispatch.stations.cpi_huddle_below is withdrawn by SEL-204`: the replay loads each older
  commit's `seldon.yaml` under today's code. The replay now pops `stations.WITHDRAWN_KEYS` from each older
  `dispatch.stations` block, beside the existing `recall` pop, with a comment saying why. The refusal of a live config
  is unchanged. Alone after the fix: 2 passed. The file is outside the Touches header (recorded as undeclared).
- **`test_sel054` and `test_sel184`: not this branch's.** Run alone three times each on this branch and on base
  `8203eaa2` (detached `/tmp` worktree, removed): 12 of 12 green, at loads 15.7 to 26.9
  (`docs/evidence/sel204/regate_red_reproduction.md`). Neither file was changed. Their red also happens without this
  branch's work: gate_run `0c9fee86` (this task, full tier, load 8 rising to 39) and task `e51134eb`'s gate at
  2026-12-09T13:51:22Z (`worktree-twinkly-herding-teacup`, without SEL-204). The next check-in should file it against
  the real guard probe under the whole-suite gate, not against SEL-204.
- **Touched tests on the rebased build:** the SEL-204 file, `test_dispatch_milestone`, `test_qc_chart`,
  `test_sel065_seven_filings`, `test_disp001r_stations`, `test_friction001_stations_tree` and
  `test_sel014r_replay_overnight_chain`: 71 passed.

**Failure class:** test:seldon:tests/test_sel014r_replay_overnight_chain.py | seen before: 2 (seldon:DIAG-008, seldon:SEL-204) | cause: the replay loads each older commit's seldon.yaml under today's code, and SEL-204 withdrew dispatch.stations.cpi_huddle_below, which today's loader refuses by name, so every older config with the key raised DispatchConfigError (record: seldon/core/stations.py:184-212 WITHDRAWN_KEYS; logs/dispatch/2026-12-09_SEL-204_…gate.log lines 300-345, gate_run 0c9fee86) | change: removes the cause

## Recorded again (ADDENDUM 03)

`git merge-base --is-ancestor` exited 1 for both recording branches (`worktree-sprightly-noodling-leaf` for A,
`worktree-synthetic-sparking-abelson` for B and C): their commits came into this branch as cherry-picks, so those
launches' `part_complete` records will not count at the merge. I ran `seldon dispatch part-complete` for A, B and C
in this launch (records `0c6c975e` A, B, C, each at 76,365 tokens, wall 999.9 s to 1,010.1 s). Those tokens are this
launch's work (cherry-picks, the ADDENDUM 02 fix and its twelve probe runs), not the Parts' own work, so a Part CPI
reading must not add them to the Parts. The Parts' own readings are the earlier ones: A 188,935, B 147,618 tokens.
All three were recorded at one token count, the case AD-037-R36's status-date rule reads as one reading.

## Part A (the earlier session, cherry-picked)

- `docs/evidence/sel204/prior_art.md`: what each source says on when earned value is read, who explains a variance,
  and a hand-set limit against a computed one.
- `docs/design/AD-037_ADDENDUM_15_...md`: AD-037-R36. Its two register records are in
  `docs/decisions/register/pending/`.
- `docs/evidence/sel204/hypothesis.md`: H1 to H3 as numbers, with what would refute each.

Both checks pass.

## Part B

- **Tests first.** `tests/test_sel204_a_part_reading_counts_what_is_recorded_and_is_taken_for_every_launch.py` has
  11 tests, all red on the base (`docs/evidence/sel204/red_on_base.txt`, base `963a00f4`) and all green on the
  build. They cover:
  - (i) three Parts at one token count get one CPI, and a lower count earns only what was done by it;
  - (ii) a session that exits right after its Stop gate passes gets its milestones before `_run` returns, so before
    `finish_session`. Also: both launchers bind the exit inspection, it waits for the stations lock, it writes no
    stop and reaps nothing, and a failure becomes a `station_error`;
  - (iii) a second inspection answers nothing again;
  - (iv) a low reading opens no huddle, the withdrawn key is refused naming AD-037-R36, and `seldon.yaml` loads
    without it.
- **Build.**
  - `stations.complete_by`: the status-date rule.
  - `stations.inspect(..., exited=True)`: milestones and the spend look only. No first articles, no stop of any
    kind, no reap.
  - `dispatch_stations.inspect_after_exit`: blocking on the stations lock, and total.
  - `_run(..., on_exit=)`: called after the `EXIT=` line and the egress read. Wired in the serial holder
    (`dispatch.py`) and the worktree supervisor (`dispatch_worktree.py`) through
    `dispatch_worktree.SUPERVISOR_EXIT_INSPECTOR`.
  - `stations_live()['exited']` reports the binding beside R9's precondition, not inside `all`, so a missing reading
    holds no dispatch.
  - `cpi_huddle_below` moved from `STATIONS_DEFAULTS` to `WITHDRAWN_KEYS`, and was removed from `seldon.yaml`'s
    `stations` block. `docs/conventions/dispatched_session_protocol.md` now describes milestones and huddles as built.
- **Tests that pinned the withdrawn behaviour, amended with erratum notes:**
  - `test_dispatch_milestone.py`: the cpi plant now asserts no huddle.
  - `test_qc_chart.py`: the row counts 0 huddles.
  - `test_sel065_seven_filings.py`: `cpi_huddle_below` left `FINITE_KEYS`.
- **Run (not the suite).** 21 files: the new one, `test_disp001r_stations`, `test_friction001_stations_tree`, and
  every station, chart, `_run` and supervisor test file that imports what changed. Result: 289 passed, 1 skipped,
  1 failed. The failure was `test_qc_chart`'s amended pin: the chart omits `huddles` when there are none. I fixed the
  assertion, and that file passes with the new one (17 passed). The acceptance check
  `python -m pytest tests/test_sel204_...py -q -p no:cacheprovider` passes (11 passed).

**Departures from the task, stated:**

- **A file outside the Touches header.** `seldon/commands/dispatch_worktree.py` is not in the header but was
  edited. The worktree supervisor's `_run` call is there, and AD-037-R36 names `finish_session` as the seam.
- **No stop of any kind after exit.** R36 says the exit inspection "writes no hard stop and reaps nothing". The
  build writes no stop of any kind and skips first articles, because any `session_stop` after the exit would
  reclassify the finish (`replay.md`, last section).

## Part C

- `docs/evidence/sel204/replay.md` puts predicted beside actual. H1, H2 and H3 all hold.
- **The one number that shows the fix worked:** the share of finished launches with a `part_complete` that have a
  `milestone`.
  - Today it is 76 of 1,480 (5.1%).
  - The built rule gives 1,461 of 1,461 answerable launches in the replay.
  - To read it again from the stores once launches run on the merged build: `docs/evidence/sel204/replay.py`.
- **Second number:** cpi huddles open with no cause. 6 today (`docs/evidence/sel204/open_cpi_huddles.py`). The built
  rule adds 0.

### The six open cpi huddles, for the operator or a check-in to close

These are not closed by this task. Each line is run in the named repository's primary checkout (Claude Code or a
shell), in any order. The causes are DIAG-003's, from `docs/evidence/diag003/episodes.txt`.

seldon (`~/GitHub/seldon`):

```
seldon dispatch huddle cc_tasks/2026-10-14_DISP-c7_prior_art_log_lives_in_calling_repo.md --id ac19fab1 --cause "first Part carried the launch's reading-in: 166,313 tokens at Part A against a 90,000 plan; the task ended at 56% of its estimate (DIAG-003)" --gate "AD-037-R36 (SEL-204): status-date earned value, read once after exit, no CPI huddle"
seldon dispatch huddle cc_tasks/2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured.md --id fcee030c --cause "Parts A and B recorded together at ~636k tokens, read with only the Parts written before each; the launch's overrun (818,081 of 700,000) is the job-level reading (DIAG-003)" --gate "AD-037-R36 (SEL-204): status-date earned value, no CPI huddle; the job's spend signal is spend_estimate_passed (SEL-158)"
seldon dispatch huddle cc_tasks/2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured.md --id ccca9c61 --cause "Part B recorded with A at ~636k tokens; same launch overrun as fcee030c (DIAG-003)" --gate "AD-037-R36 (SEL-204): status-date earned value, no CPI huddle; the job's spend signal is spend_estimate_passed (SEL-158)"
```

squiddy (`~/GitHub/squiddy`):

```
seldon dispatch huddle cc_tasks/2026-10-21_SQ-019_ai_readiness_kg_onto_the_kit.md --id b9e604b3 --cause "Part A recorded with B at ~691k tokens and read with A's share alone; by the status date both were complete (CPI 1.45) (DIAG-003)" --gate "AD-037-R36 (SEL-204): status-date earned value, no CPI huddle"
```

factory (`~/GitHub/factory`):

```
seldon dispatch huddle cc_tasks/2026-11-27_FAC-49_squiddy_sq_152_a_render_fails_closed_a_route_derived_text_expectation.md --id 2efb790f --cause "estimate 50,000 below the launch's reading-in (105,926 tokens at the single Part; no first Part record in the stores is under 42,844); a job-level overrun, not a Part variance (DIAG-003)" --gate "AD-037-R36 (SEL-204): no CPI huddle; the job's spend signal is spend_estimate_passed (SEL-158)"
seldon dispatch huddle cc_tasks/2026-12-01_FAC-163_work_that_is_stuck_held_or_silently_refused_is_found_by_the_factory_itself_and_starts_its_own_diagnosis_decided_from_the_weeks_record_and_held_prior_art.md --id fb698502 --cause "A, B and C recorded within six seconds at 499,414 tokens; A read with its own share alone (0.60) where the status date earns all three (3.00); read 5 s after the task completed (DIAG-003)" --gate "AD-037-R36 (SEL-204): status-date earned value, read once after exit, no CPI huddle"
```

## Checks

- `test -f docs/evidence/sel204/prior_art.md`: passes.
- `test -f docs/evidence/sel204/hypothesis.md`: passes.
- `python -m pytest tests/test_sel204_a_part_reading_counts_what_is_recorded_and_is_taken_for_every_launch.py -q -p no:cacheprovider`: 11 passed.
- `test -f docs/evidence/sel204/replay.md`: passes.
- `ls cc_tasks/*SEL-204_*_RESULT.md`: this file.

## Not done here

- Factory's `scripts/lessons.py` and register are untouched. It reads `huddle` by `opened_by`, and from now on no
  record has `opened_by: cpi`; factory's side is its own task.
- No earlier `huddle` or `milestone` record was closed or rewritten.
- Whether a job-level excursion on FC-15's chart should open a huddle remains the operator's future design (SEL-158
  ADDENDUM 02 item 3).

# RESULT: SEL-170. Seldon stops no session for spend; the one spend stop is a parameter that is off until it is set

Seldon stops no session for spend. The band is now a record, not a stop, and the Stop gate has no spend ceiling.
The first time a session passes each of these points it gets one record and nothing else: the old factor look, two
and three standard deviations of ln(actual/estimate), and the band. None of these rings anyone. The deviation points
are parameters in `seldon.yaml` (`qc.spend_points`), and `seldon qc spend-points` computes them from the record of
1,694 finished sessions. They act on nothing.

ADDENDUM 01 adds one spend stop, `dispatch.stations.spend_kill_multiple`. The code reads it as off when the key is
absent, and this branch does not set it. A kill stops the session (`spend_kill`), writes a `spend_killed` record, and
its finish files one read-only investigation task. The stopped tree is kept until that investigation lands.

**Date:** 2026-12-10. **Task:**
`cc_tasks/2026-12-06_SEL-170_the_last_spend_stop_the_band_becomes_a_record_and_the_deviation_points_are_stored_as_parameters_as_sel158s_two_addenda_said.md`.
I read both addenda first. ADDENDUM 01 (one kill point at 10 times the estimate, and a kill files an investigation)
overrides the task file in that one respect. ADDENDUM 02 (the record corrects the estimate, and the series is fit for
a control chart) adds the questions answered below.
**Recall used:** seldon:2026-12-06_SEL-158_a_session_that_passes_its_spend_estimate_is_recorded_and_looked_at_and_is_not_stopped_only_a_runaway_is_RESULT
(SEL-158's list of where each spend stop lives and which tests pinned it showed me what to undo here. Its trap, the
seventh pinning test that a grep for `spend_ceiling` misses, is why I also searched for `== "ceiling"`.)

## Part A

1. **Read.** I read SEL-158's RESULT and both of its addenda. SEL-158's ADDENDUM 02 overrides its ADDENDUM 01: no
   check-in question, and no stop at any point. SEL-170 ADDENDUM 01 then puts back exactly one spend stop, as a
   parameter.
2. **Tests first, seen red.** `tests/test_sel170_no_session_is_stopped_for_spend.py` holds 30 tests on planted
   sessions, with no model call. On the base code 23 failed and 7 passed (`docs/evidence/sel170/red_before.txt`).
   - 6 of the 7 passes are the malformed-key cases. The base already refuses any unknown key, so these could not fail
     there.
   - The 7th is the Stop gate called without a band, which already blocked a failing session before this change.
   - 2 of the 30 run end to end through `seldon dispatch once` with Neo4j.

   The tests cover:
   - Past the band, a session is not halted. It gets one `spend_point_passed {point: band}` and merges on a green
     gate, end to end.
   - Each of the factor look, `sd2`, `sd3` and the band is recorded once per launch. Three polls write no second
     record, and a relaunch records again. Each record carries its multiple, its basis (`class` or `overall`), its
     `n` and the date the points were computed.
   - No code path writes a hard stop with reason `spend_ceiling` or `band`. This is checked by a syntax-tree search of
     every module (the string `spend_ceiling` anywhere, a `reason` key mapped to either word, a call passing `"hard"`
     with either, and the old constant). The only spend reason any stop is written with is `spend_kill`, written only
     in `stations.py`.
   - The Stop gate does not fail a session for spend. A failing session at 50 times the band is refused, not ended
     with a stop. A passing one ends.
   - The deviation points are read from configuration. No number of `qc.spend_points` (nor 1.55 or 2.99) is a float
     literal in the four modules that act on spend. A class with 30 or more rows uses its own points. With no block
     configured, no deviation record is written. A malformed block is a `station_error` and the inspection still runs.
   - The recompute command gives the same values for the same records: two runs give equal output, and a second
     `--write` leaves `seldon.yaml` byte-identical. `--rows` prints one line per finished session.
   - ADDENDUM 01 section 4:
     - Past 10 times its estimate, a session is stopped once (`spend_kill`). It gets `spend_killed` with its estimate,
       tokens, multiple and last tool calls.
     - End to end, it finishes `hard_stopped: spend_kill`, one investigation task is filed and registered, and its
       branch and worktree are kept.
     - At 9.9 times it is not stopped.
     - With the key absent, no multiple stops it, even 100 times.
     - A malformed multiple (0, -1, NaN, inf, a word, a boolean) is refused at load.
3. **Made them pass.** Where each change is, listed below.
4. **Whole suite:** see Checks.

### Each place changed (file:line on this branch)

- `seldon/core/stations.py`:
  - :86 `EVENT_SPEND_POINT_PASSED`, the point names, :94 `STOP_REASON_SPEND_KILL`, :95 `EVENT_SPEND_KILLED`.
  - :196 `spend_kill_multiple: None` (off), :199 `spend_investigation_model: judge`, with their validation at :300 and
    :307.
  - :1033 `last_actions`, the stopped session's last tool calls for the kill record.
  - :2176 the Stop gate's verdict is `pass` or `block`, with no spend ceiling.
  - :2255 `inspect(..., points=)`.
  - :2405 the deviation and band records.
  - :2429 the kill.
- `seldon/commands/dispatch_stations.py`:
  - :110 no ring. `ring_spend_look` is deleted.
  - :131 `session_points` reads `qc.spend_points`.
  - :637 the Stop hook passes no band.
- `seldon/core/controls.py`: :1298 `PLANTED_KILL_MULTIPLE`, :1338 `spend_control` (rows listed under Checks), :1469 the
  controls' fingerprint carries the multiple.
- `seldon/core/spend_investigation.py` (new): renders and files the investigation, once per stopped session, and
  provides `investigation_open`.
- `seldon/commands/dispatch_worktree.py`:
  - :3209 the blocked finish files the investigation when the stop is `spend_kill`.
  - :3240 `_file_spend_investigation`.
  - :3781 `sweep_stale_kept` keeps a stopped tree while its investigation has not landed.
- `seldon/core/qc.py`: :549 the constants, :577 `spend_rows` (the record), :685 `spend_points`, :745 `points_for`,
  :773 `write_points_block`.
- `seldon/commands/qc.py`: :262 `seldon qc spend-points [--rows] [--json] [--write] [--kill-multiple]`.
- `seldon/core/sync.py`: :107 the two investigation events are audit-only, as verdict work's are.
- `seldon.yaml`:
  - `qc.spend_points` (from :814, with the comment that the points act on nothing and that "Where a stop might later
    be placed is future design and is the operator's decision").
  - The `spend_ceiling_factor` comment is corrected: it rings nobody, and the band stops nothing.

### Where a spend stop was removed (file:line on base `7ed3c460`)

- `seldon/core/stations.py:2333-2335`: the inspector's `band` hard stop.
- `seldon/core/stations.py:1948, 2103-2106, 2154-2157`: the Stop gate's `band` ceiling (`verdict: ceiling`) and its
  hard stop.
- `seldon/commands/dispatch_stations.py:639-644`: the Stop hook passing the band as that ceiling.
- `seldon/commands/dispatch_stations.py:103-104, 123-143`: the ring at the look (`ring_spend_look`), removed rather
  than justified. A ring goes to the operator's `notify`, which is a check-in by another route.
- `seldon/core/controls.py:1320-1335`: the planted control that required the band to stop a session. It is now an
  `admit` row.

**The stop condition did not fire.** Each removed line wrote only the `band` reason. The disk ceiling, `task_terminal`,
the first-article line stops, the andon, the reap, the stop file, interruptions and the usage limit are untouched.
`tests/test_dispatch_andon.py` and `tests/test_sel040_interrupted_session_resumed.py` pass as before.

**The sweep lane (`prune.token_cap: 0`) is unchanged.** Its `SpendGuard` raises `PruneCeiling` on the first charged
token, so a lane declared to make no model call is stopped by its first model call. It is a separate guard from the
dispatcher's stations, and `test_a_lane_whose_cap_is_zero_is_still_stopped_by_its_first_charged_token` still pins it.

### The parameter values the command printed (2026-12-10)

`seldon qc spend-points` printed these (`docs/evidence/sel170/spend_points.out.txt`; stored by `--write`).

The record: 1,692 finished sessions across 9 registered repositories. 1,558 of them have a ratio. 134 are excluded: 90
with no readable estimate, 32 with a zero estimate, and 12 with no actual. The rows run 2026-10-17 to 2026-12-10.

Multiples of the estimate: sd1, sd2 and sd3 are exp(mean + k·sd) of ln(actual/estimate).

| class | n | median | sd_log | sd1 | sd2 | sd3 | max |
|---|---:|---:|---:|---:|---:|---:|---:|
| **overall** | 1,558 | 0.395 | 0.684 | 0.78 | **1.56** | **3.08** | 11.82 |
| OODA | 372 | 0.618 | 0.439 | 0.90 | 1.40 | 2.17 | 1.96 |
| FAC | 358 | 0.345 | 0.653 | 0.69 | 1.33 | 2.55 | 11.82 |
| SEL | 220 | 0.332 | 0.708 | 0.70 | 1.42 | 2.88 | 6.09 |
| HB | 161 | 0.236 | 0.862 | 0.60 | 1.43 | 3.39 | 3.19 |
| SQ | 125 | 0.375 | 0.562 | 0.69 | 1.22 | 2.14 | 1.46 |
| CTAI | 109 | 0.328 | 0.770 | 0.86 | 1.85 | 4.00 | 3.37 |
| unnumbered | 77 | 0.313 | 0.521 | 0.50 | 0.84 | 1.42 | 0.97 |
| REVIEW | 64 | 0.322 | 0.585 | 0.56 | 1.00 | 1.80 | 1.13 |
| DIAG | 34 | 0.630 | 0.347 | 0.88 | 1.25 | 1.76 | 1.11 |

- **Small classes:** 16 classes have fewer than 30 rows (31 rows in all, the largest AP with 9 and DISP with 7). They
  use the overall points.
- **Agreement with SEL-158 ADDENDUM 01:** that addendum measured sd2 at 1.55 and sd3 at 2.99 on factory's 1,133-task
  `lessons.json`. This independent build from the stores gives 1.56 and 3.08.

## SEL-170 ADDENDUM 01: the kill point

**The parameter.** `dispatch.stations.spend_kill_multiple` is the one spend stop. It is a multiple of the task's own
`**Spend:**` estimate, taken over the measured floor as the look is (`max(estimate, floor) × multiple`), so a zero or
tiny estimate is not killed at its first token.

- Its comment in `STATIONS_DEFAULTS` says it is the operator's placeholder of 2026-12-07, to be tightened from the
  record, with its range computed as the deviation points are, and that `seldon qc spend-points --kill-multiple <m>`
  prints where it sits.
- The code reads it as off when the key is absent. This branch does not add the key.

**Where 10 sits.** On the whole record, 10 times the estimate is 4.72 standard deviations of the log above the mean. In
the last 14 days it is 4.85. On the XmR chart below it is 5.2 sigma. On the overall points, 10 is 3.2 times sd3.

**From the record: one session passed 10 times its estimate.** It is factory's FAC-92
(`2026-11-29_FAC-92_critical_thinking_ai_ctai_028_the_hive_the_grant_premise_and_review_ar.md`): estimate 10,000
tokens, actual 118,170, ratio 11.82. It did not finish well: it was blocked `hard_stopped: spend_ceiling` on 2026-11-29
under the old stop. The operator's recollection of "one task at about 11 times" is confirmed.

That ratio comes from an estimate below the cost of loading a session. Against the floor the kill uses (the median
first-inspection reading, about 100k), 118k is about 1.2 times, so this kill point would not stop it.

No session that finished well would have been stopped at 10. The next largest ratios are 6.09 (SEL-059, merged), 5.19
(FAC-56, merged) and 4.88 (SEL-064, merged) (`docs/evidence/sel170/series.out.txt`). I did not change the value.

**Ready step, after the release that reads the key is promoted.** Run `seldon release status` to check that the promoted
release holds SEL-170's merge. Then add this line under `dispatch.stations:` in `seldon.yaml`, directly below
`spend_ceiling_factor: 1.2`, and commit it:

```yaml
    # SEL-170 ADDENDUM 01: the one spend stop, 10 times the task's own estimate (over the measured floor); the
    # operator's placeholder of 2026-12-07, to be tightened from the record (`seldon qc spend-points`). A kill files
    # one read-only investigation. Remove the line to turn the stop off.
    spend_kill_multiple: 10
```

A release that does not know the key refuses the whole `dispatch:` block (SEL-174R ADDENDUM 02, SEL-176), so this step
must not come first. The controls try the code path at 10 whether or not the key is set (`spend_kill`,
`spend_kill_under`), and with it unset they also check that nothing is stopped (`spend_kill_off`).

**What a kill does (section 2).**
1. The inspector writes `spend_killed`: the task, the session, the source file, the estimate, the tokens at the stop,
   the multiple, the kill point, its binding term and floor, the ratio, the class, and the last 10 tool calls from the
   log. Then it writes the hard stop `spend_kill`. The tool gate delivers the stop, or the reap backs it up, as for
   any hard stop.
2. The finish blocks the task `hard_stopped: spend_kill` and files one investigation through `filing.file_task`
   (written, committed and registered, actor `dispatcher`, no model call). The task is numbered under `DIAG`, runs on
   `dispatch.stations.spend_investigation_model` (default `judge`, the role DIAG-001 to DIAG-005 run on; the registry
   holds no role named for root cause), and is estimated at 450k, as those diagnoses are.
   - It is read-only.
   - It names both skills (`diagnosing-bugs`, `fixing-a-fault`).
   - It asks why the session went out of control, whether it was progressing or stuck, and which of let it finish /
     restart it clean after a named fix / withdraw it fits.
   - It changes nothing.

   Once per stopped session: the store's `spend_investigation_filed` and the task's registration property
   (`spend_investigation_for`) are both read first.
3. The branch and worktree are kept. A blocked task keeps both already. `sweep_stale_kept` now also keeps the tree
   while the investigation has no landed finish, even if the stopped task is redriven or withdrawn first.
4. The choice among the three ends is the coordinator's. Nothing here decides it.
5. Nothing else was added: no other stop, hold, ring or check-in. A refused filing is recorded once as
   `spend_investigation_refused` and printed.

**Section 3, the series.** The rows are one per finished session: the `dispatch_finished` records in each repository's
own event store. There is no periodic summary file in seldon. `seldon qc spend-points --rows` reads them as one table
across repositories.

The estimate a new task is given is **not** computed from that table. Factory's `scripts/estimate.py --from-state`
prints a reference class from `state/lessons.json`, the build factory's tick writes. That file is a periodic summary.
Registration prints it, and the author's Spend stands (ADDENDUM 02 item 3 below). I filed the follow-up as SEL-216.

## SEL-170 ADDENDUM 02: the record and the estimate

1. **The series is usable.** It holds 1,694 rows on the day of `series.py` (two more sessions had finished since
   `spend-points` ran), one per `dispatch_finished`, from 2026-09-16 (ai-readiness-kg) to 2026-12-10. Each row carries
   estimate, actual, ratio, class, outcome and finish time, and `seldon qc spend-points --rows` prints them.
   - **Source of each row:** 143 rows carry SEL-158's recorded `spend`. The 1,551 older rows are reconstructed by the
     same function the finish uses (`stations.finish_spend` over the task file and the launch's log; every log is
     still on disk).
   - **Weakness of a reconstructed row:** its estimate is the task file's Spend as it reads today.
   - **Rows with no ratio:** 134, for the reasons above.
   - **Sessions with no row:** 7 launches have no finish record (critical-thinking-ai 1, factory 2, seldon 2, squiddy
     2). They are in flight or their holder ended without a finish. Every finished session has a row.

   (`docs/evidence/sel170/series.out.txt`, produced by `series.py`.)
2. **How wrong are estimates, and is it improving?** Sessions use about 0.39 of their estimate: the median ratio is
   0.395, and the mean of ln(ratio) is -0.93, so estimates run about 2.5 times the actuals.
   - **Shape:** close to log-normal overall (skew of the log -0.20). It is left-skewed in OODA, REVIEW and DIAG, whose
     estimates are templated, and right-skewed in FAC (+0.77) and CTAI (+0.54).
   - **Recent 14 days against the whole record:** the overall median is 0.397 against 0.395, and sd_log is 0.661
     against 0.684. The error is not shrinking.
   - **By class:** SQ's recent median fell to 0.267 from 0.375, meaning more over-estimated. HB's recent spread is
     wider (sd_log 0.98 against 0.86).

   The per-class side-by-side is in `spend_points.out.txt`.
3. **Does the record correct the estimate? No.** Registration prints factory's reference class beside the author's
   Spend (`seldon/core/reference_class.py`, SEL-066, "printing only"), and the stored Spend line is the author's,
   unchanged. It happened again on the day: registering SEL-216 printed "own estimate 600k, 3.16 x the class's median
   actual", and the 600k stands.

   **Filed:** `cc_tasks/2026-12-10_SEL-216_a_tasks_spend_estimate_is_computed_from_its_class_record_and_an_authors_departure_is_stated_with_its_reason.md`
   (task `b49bb50a`, committed on this branch). It carries this evidence. Nothing of it is built here.
4. **Is the series fit for a control chart?** The data are individual observations, one session per point, with no
   natural rational subgroup. That calls for Wheeler's individuals and moving-range (XmR) chart on ln(actual/estimate),
   in finish order, with sigma estimated from the average moving range (mR-bar / 1.128). This is the reading FAC-324's
   spec takes from factory's held SPC sources.

   I read FAC-324's RESULT, not the held copies themselves. SEL-158 ADDENDUM 01 names no source beyond Shewhart's
   method of limits from standard deviations.

   On the whole record (`series.out.txt`):
   - The overall centre is 0.396 times the estimate, with natural process limits of 0.061 to 2.55. 11 points are above
     and 23 below.
   - 10 times the estimate is **5.2 sigma above the centre**.
   - Per class, 10 times sits between 5.4 sigma (CTAI) and 11.7 sigma (OODA).

   What the series still lacks:
   - **A stable class definition.** Seldon classes by the file token or `**Kind:**`, and factory by its own rules
     (`lessons.yaml`). The two give different classes for the same task.
   - **Enough rows in small classes.** 16 classes are under 30 rows. Wheeler's limits want about 20 to 30 points
     before they are trusted.
   - **Consistent estimates.** The reconstructed rows read today's Spend line, and the estimating process changed over
     the window (templates, SEL-140's measured verdict-work estimate). A chart of the error should start where the
     process is stable, or be drawn in phases.
   - **Uncensored rows.** Sessions stopped before 2026-12-06 under the 1.2 rule are truncated at the stop, so their
     actuals understate the uncontrolled ratio.

   What this RESULT gives FAC-324's table:
   - The rule that fills `spend.estimate/actual/ratio/class` for the 1,551 finishes older than SEL-158
     (`stations.finish_spend` over task file and log, as `spend_rows` does). The table does not have to start at
     2026-12-06.
   - The `spend_point_passed` (`point` sd2, sd3 or band) and `spend_killed` records, as dated, task-keyed `stop`-class
     rows.
   - The XmR figures above as a first reading.

## For factory

- **Seldon no longer stops a session at the band.** Past the band, the Stop gate and the inspector write
  `spend_point_passed {point: band}` and the session keeps working. When the kill key is set, the only spend stop
  reason a finish can carry is `hard_stopped: spend_kill`. `spend_ceiling` and `band` stops end with this merge.
  Older finishes still carry them.
- **New records for FAC-324's table**, each dated, keyed by task and child session, and written once per launch:
  - `spend_point_passed`: `point` is `sd2`, `sd3` or `band`; it carries `multiple`, `at`, `binding`, `basis`
    (`class`/`overall`), `basis_n` and `computed`.
  - `spend_killed`: carries estimate, tokens, multiple, kill point, ratio, class and the last 10 tool calls.
  - `spend_investigation_filed` / `spend_investigation_refused`.
  - `spend_estimate_passed` is unchanged and now also carries `point: factor`.
- **The 1,551 finishes older than SEL-158 can be filled** with `spend.estimate/actual/ratio/class` by the rule
  `seldon qc spend-points --rows` uses (`stations.finish_spend` over the task file and the launch log). The table does
  not need to start at 2026-12-06. The weakness: those estimates are the Spend line as it reads today.
- **The parameters** are in seldon's `seldon.yaml` under `qc.spend_points`, overall and per class (n ≥ 30), with their
  counts and the date computed. They act on nothing. The XmR figures above are a first reading for the chart: centre
  0.396, UCL 2.55, and 10 times at 5.2 sigma.
- **A class definition shared between seldon and factory** is what the chart lacks most. Seldon classes by file token
  or `**Kind:**`, and factory's `lessons.yaml` by its own rules. SEL-216 (filed) makes registration compute the
  estimate from the class record, and will need the same definition.

## What I decided, and why

- **The factor look keeps its own record** (`spend_estimate_passed`, now with `point: factor`). The other points are
  `spend_point_passed`. Factory was told in SEL-158's RESULT to read `spend_estimate_passed`, and renaming it would
  break that.
- **The deviation points use the same basis as the look and the kill:** `max(estimate, floor) × multiple`. A ratio
  against the bare estimate would put every zero-Spend task past every point at its first token.
- **The parameters live under `qc:`, not `dispatch.stations`.** They act on nothing and are quality-control readings.
  The running release ignores unknown `qc` keys, so the stored block is safe to merge before promotion. That would not
  be true of a `dispatch.stations` key.
- **The recent window ends at the newest row,** not at today, so the same records give the same values whatever day the
  command runs.
- **Investigation number prefix `DIAG`:** seldon's read-only diagnoses carry it.
- **Outside Touches.** `seldon/core/stations.py`, `seldon/core/controls.py`, `seldon/commands/dispatch_stations.py`,
  `seldon/core/sync.py`, the new `seldon/core/spend_investigation.py`, seven existing test files and the transcript
  fixture. These are where the stops live (F-054 item 4), as in SEL-158. `seldon/core/dispatch.py` and
  `seldon/commands/dispatch.py` needed no change.
- **Not changed:** `docs/design/AD-037_*.md` still describes SEL-158's band stop and older ones. Its amendment is an AD
  addendum, which is outside this task.

## Checks

- `tests/test_sel170_no_session_is_stopped_for_spend.py`: 30 passed.
- The affected files together: 219 passed. These are SEL-204, FRICTION-002, SEL-054, the dirt-after-checks gate, andon,
  SEL-158, SEL-062, SEL-184, DISP-001R, SEL-116, SEL-040, the serial transcript, SEL-170, SEL-175 and SEL-095.
- Seven existing test files pinned the band stop, the ring or the gate's ceiling. Each is restated to the new rule:
  - `test_friction002_stop_hook_gate.py`: two tests.
  - `test_sel054_identity_and_controls.py`: the spend controls, including the `spend_kill` row in `try_limits`.
  - `test_stop_gate_dirt_after_checks.py`: a writing check past the band is refused.
  - `test_dispatch_andon.py`: the band is a record.
  - `test_sel158_...`: eight tests restated. Its band end-to-end test moved into SEL-170's file.
  - `test_dispatch_serial_transcript.py`: re-recorded, with an erratum.
- **The serial transcript was already red on the base.** I ran it from a `git archive` copy of `7ed3c460`: 2 failed.
  The fixture predates SEL-167's `checks_unrunnable`/`parts_with_no_check_run` and SEL-163's `failed_files`. The
  re-recording equals the pre-change fixture once those keys and SEL-170's control rows are removed
  (`docs/evidence/sel170/transcript_check.py` prints `True`; a planted rename prints `False`).
- **Pyflakes gate:** passed.
- **Whole suite** (`python -m dotenv -f .env run -- env PYTHONPATH=<worktree> python -m pytest tests/ -q -n 6`, run on
  `fa4600bf`): 5,915 passed, 8 skipped, in 35 min 24 s, `EXIT=0` (`docs/evidence/sel170/suite.txt`). The later
  commits change only a `seldon.yaml` comment, this RESULT and the evidence.

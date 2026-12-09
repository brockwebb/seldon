# RESULT: DIAG-003, why the failure class `kind:huddle:cpi` recurs with no cause stated

**What keeps producing it.** The reading, not the tasks. A CPI huddle is opened by seldon's milestone station when a
Part's earned share over its spent share falls below 0.8. The station computes that from the wrong pair of numbers and
takes it at a moment set by chance:

- It divides the shares of only the Parts written before a Part by the session's whole token count since launch. A
  first Part therefore carries the launch's reading-in and every Part recorded together with it. Three of the seven
  instances (DESK-002R, SQ-019, FAC-163) are sessions that recorded two or three Parts within seconds; counted
  together they read 1.05, 1.45 and 3.00. A fourth (SEL-183's Part A) is a second huddle for one reading.
- It takes the reading only when an inspection happens to run after the session's Stop gate has written its record.
  By the station's own rule 169 Part readings fell below 0.8 in the nine event stores; it took 7. Since 2026-10-18
  every one of those huddles was written within seconds of the session's last Stop-gate record or after the task had
  finished, so the only party that could state a cause was ending or gone. None is closed.

Five of the six tasks finished their work (three merged; two completed before finishes carried an outcome). The one
that failed, FAC-49, failed on `hard_stopped: spend_ceiling`, which is another kind with its own disposition and a
stop SEL-158 has since removed. "No cause stated" recurs because the cause was stated once, by DESK-002R's session on
2026-10-17, in a `huddle_closed` record and a RESULT line that neither the lessons nor the class register read, and
because factory's lessons hold no disposition for the kind.

**Sure of:** the rule (read in the code), the counts (replayed from the stores by the scripts in
`docs/evidence/diag003/`), what became of each task, and that 162 of 169 low readings were never taken.

**Not sure of:**
- Which caller wrote the 27 readings that were written after their session had exited (most of them in factory). I
  traced one (FAC-163: a pass that was refused `lease_held` inspected for the holder) and did not trace the others.
- What the earned-value sources AD-037 cites say about a reading per Part and who explains a variance. AD-037 holds a
  web receipt for them, not a held copy; I did not read them. SEL-204's Part A does, before it decides.
- The size of the counted-together effect depends on a 1% token tolerance that is my choice (80 readings below 0.8
  instead of 169).

**The one observation that would settle the rest:** one inspection run as each session exits, for the next ten
launches that record a Part. If every one gets its milestones, and each reading equals what
`docs/evidence/diag003/readings_recomputed.py` gives for it, then the count of this kind has been a count of when a
poll landed, and SEL-204's replay number (75 of 1,441 launches read today) is the one to watch.

**SFV class:** kind:huddle:cpi | sfv: none (a rule that computes a reading from the wrong denominator; no state was lost, drifted, injected or superseded)

**Failure class:** kind:huddle:cpi | seen before: 6 (seldon:DISP-c7, seldon:DESK-002R, squiddy:SQ-019, factory:FAC-49, factory:FAC-163, seldon:SEL-183) | cause: seldon's milestone station divides the shares of only the Parts written before a Part by the session's whole token count since launch, so a first Part carries the launch's reading-in and every Part recorded with it, and it takes the reading only when an inspection happens to run after the Stop gate's record, by when the session that could state a cause is ending or gone (record: seldon/core/stations.py:2164-2200 and docs/evidence/diag003/readings_recomputed.txt) | change: removes the cause | sfv: none (a rule that computes a reading from the wrong denominator; no state was lost, drifted, injected or superseded)

Recall used: seldon:2026-12-03_DIAG-002_why_queue_not_moving_keeps_waiting_diagnosed_read_only_RESULT, seldon:2026-10-17_DESK-002R_desktop_rulings_commit_with_their_register_records_resumed_RESULT, squiddy:2026-10-21_SQ-019_ai_readiness_kg_onto_the_kit_RESULT

DIAG-002's RESULT is why each instance was laid beside its own task's record before any cause was attributed to the
count. DESK-002R's RESULT line 3 is where the class's cause was already stated. SQ-019's RESULT line 5 ("both Parts
recorded at the end") named the second half of it.

This is the task's second launch. The first (2026-12-09T00:37Z) ended `session_failed` after 15 minutes on the
account's model limit (HTTP 429) and filed nothing. Its uncommitted evidence is in the kept worktree
`elegant-frolicking-anchor`; I read its coverage count as a cross-check (it found 27 of 1,348 one-round launches with
a milestone and 34 of 61 with two or more rounds; mine, five hours later, 29 of 1,363 and 34 of 62) and used nothing
else of it.

**Spend:** 332,920 tokens at the Part A record (`seldon dispatch part-complete --part A`, wall 2,280 s) against the
450k estimate, this launch only; the first launch's 15 minutes are on its own record. No model call by any script.

## What was read

- The nine registered event stores, every line (`docs/evidence/diag003/stores.py`); the six tasks' files and RESULTs;
  `seldon/core/stations.py`, `seldon/commands/dispatch.py`, `seldon/commands/dispatch_stations.py`; AD-037 and AD-032;
  SEL-158 and its first addendum; factory's `scripts/lessons.py`, `lessons.yaml`, `failure_classes.py`,
  `age_watch.py`, `state/lessons.json`, `state/failure_classes.json`, DN-019, FAC-146's page and the held
  `systematic-debugging`.
- `scripts/failure_classes.py lookup kind:huddle:cpi`: 7 instances in 6 tasks, 0 fixes, no cause.
- `scripts/silent_intervals.py count --days 14`, re-run for 2026-11-25T05:16Z to 2026-12-09T05:16Z: no row of this
  kind. A CPI huddle holds no work; nothing waited on one.

## The seven instances

Store line numbers are in `docs/evidence/diag003/episodes.txt`. "Counted together" is the reading with every Part
recorded at that token count earned.

| instance | station's reading | what the record shows | counted together | the task |
|---|---|---|---|---|
| seldon DISP-c7, Part A, 2026-10-14 | 0.54 | Part A planned at 90,000 tokens; 166,313 spent at its record, the launch's reading-in included | 0.54 | last Part record at 56% of its estimate; completed |
| seldon DESK-002R, Part A, 2026-10-17 | 0.63 | A and B recorded 3 s apart at 142,675 and 142,932 | 1.05 | ended at 26% of its estimate; the session closed the huddle with this cause (line 11388) |
| squiddy SQ-019, Part A, 2026-10-21 | 0.51 | A and B recorded 10 s apart, at the end | 1.45 | ended at 69%; merged |
| factory FAC-49, Part A, 2026-11-27 | 0.47 | a one-Part return estimated at 50,000; 105,926 spent | 0.47 | hard-stopped on `spend_ceiling` in the same second; replayed as FAC-49R by OODA-020 |
| factory FAC-163, Part A, 2026-12-02 | 0.60 | A, B and C recorded in 6 s at 499,414; reading written 5 s after the task was completed and its worktree removed | 3.00 | ended at 33%; merged |
| seldon SEL-183, Part A, 2026-12-07 | 0.33 | A and B recorded 14 s apart at 635,217 and 636,128 | 0.66 | see next row |
| seldon SEL-183, Part B, 2026-12-07 | 0.66 | A and B together cost 91% of the estimate for 60% of the plan | 0.66 | ended at 117% (final reading 0.86); merged; its RESULT says why (lines 113 to 116) |

By cause: three instances are Parts recorded together, one is a duplicate of another reading, one is a first Part
carrying the launch, one is an estimate under what any launch spends before its first Part, and one (SEL-183, read
once) is a real overrun inside a task that then merged 17% over.

## The conditions

### 1. The station's reading is the shares of the Parts so far over the session's whole spend

- `seldon/core/stations.py` lines 2158 to 2176: `inspect` walks the `part_complete` records in order, appends each
  Part to `completed`, and calls `cpi(parts, completed, p.get("tokens"), estimate)`; lines 951 to 961: earned is the
  planned share of `completed`, actual is `tokens / estimate`; `tokens` is the session's count since launch
  (`docs/conventions/dispatched_session_protocol.md` line 13 to 15). Lines 2198 to 2200 open the huddle.
- Sessions record Parts together: 285 of 571 first-of-several Part records share their token count with another Part
  (`readings_recomputed.txt`, section 2). The protocol asks for a record "at each Part boundary"; half do it at the
  end, and SQ-019's RESULT says so in words.
- A first Part carries the launch. Tokens at a launch's first Part record: median about 132,000, 5th percentile
  56,181, minimum 42,844 (`by_size_and_week.txt`). A first Part planned at 131,000 tokens or less reads below 0.8 in
  46 of 77 cases; one planned above 300,000, in 13 of 298.
- By position, readings below 0.8 by the station's rule: first of several 115 of 571, middle 14 of 391, last 1 of
  552, only Part recorded 39 of 839. A launch's final reading has a median of 2.56 and is below 0.8 in 40 of 1,391.
- Where it could have been caught: at DESK-002R, whose session wrote the cause on 2026-10-17; at QC-002's own first
  readings (12 of the first 14 launches got one).

### 2. The reading is taken by timing, after the session can answer it

- `stations.py` lines 2172 to 2174: since FRICTION-002 (merged 2026-10-17) a milestone waits until a `stop_gate`
  record answers its `part_complete`. `seldon/commands/dispatch.py` lines 3255 to 3260: the holder inspects only
  while the session's process lives, every `poll_interval_s` (300 s in seldon, factory and squiddy), and the loop
  ends at exit. The Stop gate runs as the session ends.
- Launches with a Part record that got a milestone: 12 of 14 before 2026-10-18; 63 of 1,427 since. Stop gate passed
  first time: 29 of 1,363. Stop gate refused at least once (the session works on): 34 of 62. Session ran on 300 s or
  more after its first Stop-gate record: 26 of 26; under 60 s: 32 of 1,386, most of those written after the session
  had exited (`readings_recomputed.txt` section 1; `when_a_reading_is_taken.txt`).
- 25 of the 118 milestones were written after their launch's finish record. FAC-163's (factory store lines 11656 to
  11669): a pass refused `lease_held` at 02:23:00, the task completed at 02:23:02, its worktree was removed at
  02:23:06, and that pass wrote the three milestones and the huddle at 02:23:07 (`dispatch.py` lines 1097 to 1100,
  `inspect_for_held_lease`).
- Of the 169 readings below 0.8, a milestone exists for 7. By week, the readings below 0.8 and those taken: W42 2 and 2, W43 23
  and 1, W44 24 and 0, W45 18 and 0, W46 17 and 0, W47 3 and 0, W48 49 and 1, W49 26 and 1, W50 7 and 2
  (`by_size_and_week.txt`). The class's "recurrence" is this sample.
- Closed against open: the two huddles opened before FRICTION-002 were read mid-session, and one was closed by its
  session with a cause. The five since were written at the end or after it; none is closed. `seldon go` lists open
  huddles; no record shows anyone acting on that list.
- Where it could have been caught: FRICTION-002 moved the checks to the Stop hook and kept the milestone as "the
  reading of that record"; no test asks that a launch which ends right after its gate gets a milestone.

### 3. The line 0.8 is a hand number its own decision said to replace

- AD-037-R6 (c), `docs/design/AD-037_in_process_quality_control_for_dispatched_sessions.md` line 227: "CPI below 0.8
  opens a huddle without stopping. No measured basis; FC-15's charted ratio replaces it once 10 tasks exist."
  `stations.py` lines 115 to 117 and `seldon.yaml` line 544 still hold 0.8; `stations.chart` (line 2586) draws the
  chart from 10 rows and nothing reads its limits for the huddle.
- Since SEL-158 (2026-12-06; factory F-079) a launch past its look point writes `spend_estimate_passed`, which
  reaches the check-in. That is the same quantity, read once per launch, from parameters SEL-158's first addendum
  asks to be computed from the record.

### 4. The count holds a reading that stops nothing as a failure, and reads a cause from one place only

- factory `scripts/lessons.py` lines 336 to 337 class every `huddle` event as an occurrence `huddle:<opened_by>`;
  `scripts/age_watch.py` lines 2626 to 2638 and 2677 to 2688 call a task with such an event a "task that failed".
  AD-037-R6 (c): the huddle does not stop. Outcomes above.
- `state/lessons.json`: `huddle:cpi`, "3 events in 30 days, the last on 2026-12-07, with no disposition (DN-006
  decision 2)". `scripts/lessons.yaml` has 33 dispositions and none for it.
- The register reads a cause from a fix's `**Failure class:**` line or a lessons disposition. The cause on record
  since 2026-10-17 is in seldon's store line 11388 (`huddle_closed`, by the session) and DESK-002R's RESULT line 3.
- This did what DN-019 D4 intends: a repeat with no stated cause got one diagnosis. Whether a reading that stops
  nothing belongs among "tasks that failed" is DN-019's W4 reading to answer; the counts here are for it.

### 5. An estimate under what any launch spends before its first Part (answered already)

- 28 launches carried an estimate of 60,000 tokens or less: 26 of them launched 2026-11-27 to 11-30, one on 10-30
  and one on 12-06. 21 of the 28 read below 0.8 by the station's rule, and FAC-49 is the one whose reading was taken
  (`small_estimates.txt`). No launch has recorded a first Part under 42,844 tokens.
- factory `scripts/lessons.yaml` lines 147 to 153 (OODA-280, FAC-266): "returns hand-set at 10k to 80k" is named as a
  cause of the spend-ceiling stops and recorded as removed; SEL-158 removed the stop itself.

## Is / is not

| | is | is not |
|---|---|---|
| which Part | the first of several recorded (115 of 571 below 0.8; 5 of the 7 instances) | the last (1 of 552; none of the 7) |
| how the Parts were recorded | with another Part at the same token count (82 of 285 first Parts below 0.8) | one at a time (33 of 286) |
| the Part's planned tokens | 131,000 or less (46 of 77 first Parts below) | above 300,000 (13 of 298) |
| when a reading is taken | the session works on 300 s or more after its first Stop-gate record (26 of 26), or the gate refuses once (34 of 62) | the gate passes first time and the session exits (29 of 1,363) |
| when a huddle gets a cause | opened mid-session, before 2026-10-18 (1 of 2 closed, by the session) | opened at or after the end, since (0 of 5) |
| what the task did | merged or completed (5 of 6 tasks; 140 of the 169 low readings sit on merged launches) | failed for spend (FAC-49 alone, on `spend_ceiling`, since removed) |
| what waited | nothing: no row in factory's 14-day count | any task, slot or queue |

## Hypotheses, one at a time

1. **The huddle is mostly Parts recorded together and first Parts carrying the launch.** Confirmed by replay: 89 of
   the 169 low readings disappear when Parts at one token count are earned together, and 114 of the 115 low first
   Parts sit on a task whose last recorded Part reads 0.8 or above by the station's own rule
   (`low_first_parts.txt`). Would be refuted by: low readings spread evenly over positions.
2. **Whether a reading is taken depends on the session outliving a poll after its Stop gate.** Confirmed: 26 of 26
   against 32 of 1,386. Decisive observation left: the ten-launch trial at the top.
3. **The tasks themselves overran.** Refuted for five of six: final shares 26%, 33%, 56%, 69% of estimate, and 117%
   for SEL-183, which merged. True of FAC-49 (212% of a 50,000 estimate).
4. **Nobody states a cause because nobody is told.** Partly: `seldon go` lists open huddles in every session. What
   the record shows is narrower: since FRICTION-002 the huddle is written when its session is ending or gone. Not
   tested: whether a later session reading `seldon go` could have closed one; none did.

## The fix recommended for each condition

- Conditions 1, 2 and 3, in seldon: **SEL-204**, filed. One reading per token count with every Part recorded by then
  earned; the reading taken for every launch as its session exits; no huddle on the hand line, the launch's spend
  signal being SEL-158's look. Its Part A reads AD-037's and AD-032's sources before deciding and writes its
  hypothesis as replay numbers; it adds no stop.
- Condition 4, in factory: **FAC-337**, filed. `huddle:cpi` gets its disposition in `scripts/lessons.yaml`, a filing
  that names SEL-204, so the lessons stop raising the signal and the register counts the kind from its answer. It
  changes no code. I filed nothing for the wording "tasks that failed": that is DN-019 W4's.
- Condition 5: nothing filed. Answered by OODA-280's disposition and SEL-158.
- The six open cpi huddles (seldon `ac19fab1`, `fcee030c`, `ccca9c61`; squiddy `b9e604b3`; factory `2efb790f`,
  `fb698502`) are left open: closing them writes to three repositories' stores, which this read-only task does not
  do. SEL-204 Part C lists the closing line for each.

## Fixes already filed by others

- none

## Filed

- seldon: cc_tasks/2026-12-09_SEL-204_a_parts_cpi_reading_counts_every_part_recorded_by_that_token_count_is_taken_for_every_launch_and_opens_no_huddle_on_the_hand_line.md
- factory: cc_tasks/2026-12-09_FAC-337_the_lessons_give_huddle_cpi_its_disposition_a_filing_to_seldon_sel204_so_the_kind_is_counted_from_its_answer.md

## About the two filed

SEL-204 is task `0c6c975e` (commit `01832d40` on seldon's main), estimated at 0.6M. FAC-337 is task `22342eec`
(commit `e2e68219` on factory's main), estimated at 0.15M. Each draft passed `touches_lint` before filing and each
`**Failure class:**` line parses by `failure_classes.parse_line`. SEL-204 waits on this task by its `**After:**`
header, because its observation is this RESULT and `docs/evidence/diag003/`.

## Checks

Run from this worktree on 2026-12-09, after the evidence commit:

1. `sh -c "ls cc_tasks/*DIAG-003_*_RESULT.md"`: prints this file; exit 0.
2. `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`:
   exit 0. The branch changes only `docs/evidence/diag003/` (16 files) and this RESULT.
3. `coordinator_tick.py verify-diag ... --home seldon --root /Users/brock/GitHub/factory`: exit 0.

       verify-diag .../cc_tasks/2026-12-08_DIAG-003_why_the_failure_class_kind_huddle_cpi_recurs_diagnosed_read_only_RESULT.md: 2 new task(s): OK
         seldon: cc_tasks/2026-12-09_SEL-204_a_parts_cpi_reading_counts_every_part_recorded_by_that_token_count_is_taken_for_every_launch_and_opens_no_huddle_on_the_hand_line.md (600k tokens)
         factory: cc_tasks/2026-12-09_FAC-337_the_lessons_give_huddle_cpi_its_disposition_a_filing_to_seldon_sel204_so_the_kind_is_counted_from_its_answer.md (150k tokens)
       spec-edits ... against main: 0 cc_tasks/ file(s) changed: OK

   Its first run failed on four lines of prose I had put under `## Filed`, where every line is read as a filing; the
   prose is now under its own heading. The path defect DIAG-001 and DIAG-002 reported for this check is gone: the
   factory filing is found from a seldon-dispatched session.

No code, configuration or other task's file was edited. Written outside this repository: the two filings (each by
`seldon cc file`, which commits and registers its one file), and whatever `failure_classes.py lookup` refreshes in
factory's gitignored `state/` when its copy is older than ten minutes.

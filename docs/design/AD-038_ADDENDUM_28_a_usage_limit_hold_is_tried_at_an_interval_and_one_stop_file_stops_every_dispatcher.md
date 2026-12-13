# AD-038 ADDENDUM 28: a usage-limit hold is tried at an interval and retired when a launch is served, and one stop file stops every dispatcher

**Date:** 2026-12-13. **Status:** Accepted. Implemented by SEL-237
(`cc_tasks/2026-12-13_SEL-237_a_usage_limit_hold_is_tried_at_an_interval_and_retired_when_a_launch_i.md`), filed by
DIAG-010 from its RESULT, conditions 1, 2 and 4. The operator may override it afterwards.
**Answers in substance:** factory's graph note `d729bb17` (2026-12-12, a Desktop thread: "the usage-limit hold cannot
see a reset applied before its recorded time"), which has no file; closing it is factory's.
**Amends:** AD-038-R53 (when a `usage_limit` stop is redriven) and AD-038-R54 (how long the hold lasts), both of
ADDENDUM 26. **New:** AD-038-R56, AD-038-R57.
**Code:** `seldon/core/usage_limit.py` (`trial_every_s`, `hold`, `next_trial_at`, `bind_trial`, `served`,
`observe_trial`, `void_trial`, `retire`, `stop_path`; `remember` carries the hold); `seldon/core/redrive.py`
(`_time_has_come`); `seldon/core/dispatch.py` (`machine_stop_path`, `present_stop`, c8, `dispatch_on`);
`seldon/commands/dispatch.py` (`_usage_limit_gate`, `_bind_usage_limit_trial`, `_observe_usage_limit_trial`,
`_trial_watch`, the pass's stop, `status`, the verb `usage-limit`); `seldon/commands/dispatch_worktree.py` (the
parallel pass's one trial, the supervisor's bind and watch, the finish's settle); `models/registry.yaml`
(`refresh.usage_limit_trial_every_s: 3600`).
**Tests:** `tests/test_a_usage_limit_hold_is_tried_and_retired.py` (12),
`tests/test_one_stop_file_stops_every_dispatcher.py` (7), and SEL-155's
`tests/test_usage_limit_stop_is_redriven_at_its_reset.py` (10) unchanged and passing. Red first on main's code:
`docs/evidence/usage_limit_trial/red_before_fix.txt`.

## 1. Evidence

From DIAG-010 (`docs/evidence/diag010/evidence.md` sections 2 to 4) and this task's step 2
(`docs/evidence/usage_limit_trial/before.md`):

- 2026-12-12T08:40:27Z: factory OODA-382's launch was refused, and the record named a reset of 2026-12-19T02:00:00Z.
  The refusal was true: the week was used up at 08:15:52Z.
- He reset the plan before 17:15Z (factory FCT-23 line 10: "4% used" at 12:15 EST). Every dispatcher went on holding:
  factory printed the hold on 154 passes, to 22:07:10Z. At 22:10Z he renamed the file; nothing in seldon recorded it.
- No session wrote a reading of the limit between 08:40:24Z and 22:15:06Z, because nothing launched. The first reading
  after the rename (22:15:06Z) was `allowed`, utilization 0.04, and **its `resetsAt` was still 2026-12-19T02:00Z**. The
  provider's stated reset did not move when the plan was reset. Only a request could have told.
- A refused launch bills nothing. OODA-382's and SEL-147's results read `total_cost_usd: 0`, zero tokens, and one
  `<synthetic>` turn. The CLI ran 3 to 5 s; claim to finish took 21 s; ten records and one empty kept worktree.
- OODA-382 stayed blocked "until 2026-12-19T02:00:00Z" after the rename: `_time_has_come` read only its finish.
- Between 23:58Z and 01:28Z the same file was back under its first name, as "the pause switch" (factory FCT-24 lines
  112 and 113). Each repository has its own `dispatch.stop_file`; nothing else stops all of them.

## 2. Prior art

### Internal

- squiddy R-275 (DN-042 ADDENDUM 02, SQ-147, 2026-11-26) built the half-open state for a lane's spend breaker, from
  the same shape: "A lane the breaker has stopped makes no calls, so it adds no outcome, so the window never moves."
  One trial after a cool-down; the trial's error re-opens, any answer closes; a void trial; every transition a row.
  Followed here, with the two departures below.
- seldon's own `usage_limit.py` (SEL-155) rested the hold on RFC 6585 section 4 and RFC 9110 section 10.2.3 and said
  "no probe is needed". Kept for the reset time; departed from for what a reset time cannot tell (section 1).
- SEL-040's `interruption.probe` is a TCP connect to the API host; it reads no limit, so it cannot stand in.
- factory's `scripts/silent_intervals.yaml` already reads a lifted stop as `.lifted_` and `_by_` in the file's name
  (`stop_lifted_marker`, `stop_lifted_by`). The retired record takes the same forms.

### External

- **The circuit breaker's half-open state** (Nygard, *Release It!*, 2007; Fowler, "CircuitBreaker", 2014). An open
  breaker lets one request through after a timeout. Success closes it; failure re-opens it and restarts the timeout.
  **Requires verification:** no held copy was read. The task's `Network: none` gates the Library. A search of
  squiddy's newest Library export, every repository under `~/GitHub` and the interpreter's site-packages found no text
  that states the rule (`docs/evidence/usage_limit_trial/prior_art.md` section 3). It is used as squiddy R-275 used
  it: the pattern as commonly described.

**Followed:** one trial per interval, machine-wide, under a lock; its refusal re-opens the hold and restarts the
interval; its serving closes it. **Departed, twice:** (1) the trial is the launch the pass would make anyway, a whole
session in another process, so its answer is read from its stream: at the first inspection after a model served it,
or at its finish. (2) A void trial (ended neither served nor refused) does not make the next launch the trial at
once. The next trial waits one interval after the void one's claim, so a launch that fails before its first record
cannot be retried on every pass of every repository.

## 3. Rulings

- **Amends AD-038-R54: the hold lasts while the record is in force and its trial is not due; once an interval it lets one launch through, and a served launch ends it (AD-038-R56).**
- **Amends AD-038-R53: a `usage_limit` stop is redriven at its stated reset or once no usage-limit record is in force, whichever is first (AD-038-R56).**
- **AD-038-R56. While the machine's usage-limit record is in force, a pass that finds its trial due (`refresh.usage_limit_trial_every_s` in the model registry, 3600 s, after the newer of the record's last reading and its last trial) claims the trial under a lock beside the record and lets its own first launch through as the hold's one trial on the machine; a refused trial rewrites the record with its reading, `trials` and `last_refused_trial_at`, carrying `first_recorded_at`, and the hold stands; a trial a model served retires the record, renamed beside itself as `usage_limit.json.lifted_<UTC>_by_trial_<repository>_<task id8>`, and writes `usage_limit_lifted` with `held_s`, `trials` and `stale_s`; a trial that ends neither is void, and the next is due one interval after its claim; and a task blocked `usage_limit` is redriven at its stated reset or on the first pass that finds no record in force, unless its finish's refusal was never written to the record.**
  The pass says on its line that a launch is the trial. The trial is the first launch the pass would make anyway, with
  no new session kind and no made-up prompt. A refused trial is the `usage_limit` finish SEL-155 already classes, and
  it bills no tokens (`before.md` section 1). A served trial is retired by its inspector within one poll of the first
  model turn, or at its finish if the session ended sooner. In the parallel pass the trial is one launch; the rest wait
  for its answer. A pass that cannot read the interval holds as R54 had it, and says so. There is no default in code.
  `stale_s` is the time from the last refused trial (or from the first refusal, with none) to the retire. It bounds
  how long the record was untrue: at most the interval, one pass interval, one inspection and the launch (4,231 s at
  today's values; `replay.md` found 3,974 s and 4,154 s, past the task's "interval plus one poll"). **The interval is re-read** from the
  `usage_limit_lifted` events: a `stale_s` near the interval on most served retires says a shorter interval would end
  stale holds sooner, at the cost of `trials` refused launches (about 21 s of a pass and ten records each). A `trials`
  count above about 24 a day says a longer one costs nothing. The two holds on record lasted 0.9 h and 13.5 h.
- **AD-038-R57. The machine has one stop file, `DISPATCH_STOP` beside the usage-limit record, which every pass reads where it reads its project's own `dispatch.stop_file` and obeys the same way (the line `dispatch is stop_file; nothing evaluated` followed by the file's path, a `dispatch_observed_stop` once per appearance, `stopped` in the last pass); `seldon dispatch status` names it; and `seldon dispatch usage-limit` shows the record (its type, reset, who read it, its trials and the next trial) or says there is none, and with `--lift --reason <text>` retires it by R56's function as `..._by_<actor>` and writes `usage_limit_lifted` with the reason.**
  Once a served trial retires the record, the record can no longer pause the machine, and on 2026-12-13 it was used
  that way. A rename by hand writes no event. The verb is the supported hand that factory's `d729bb17` asked for. It
  is not a pause: the stop file is.

## 4. What is not changed

- R54 stands between trials. A fresh record whose trial is not due holds every launch as before; nothing shortens,
  lengthens or skips it.
- R53's classification, its once-per-stop redrive and its exclusion from AD-034-R22's resumes are unchanged.
- The projects' own `dispatch.stop_file` keeps its meaning. A project's stop wins the line when both are present.
- The record of 2026-12-12 (`~/.local/share/seldon/usage_limit.json.lifted_2026-12-12`) is left as it is. Factory's
  OODA-382 is not redriven by hand: R56's redrive releases it on factory's next pass once this is released to
  factory. Factory's age watch reads a held pass in its own task (FAC-407).

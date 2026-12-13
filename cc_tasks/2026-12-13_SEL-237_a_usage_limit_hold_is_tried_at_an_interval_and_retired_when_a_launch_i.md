# SEL-237: a usage-limit hold is tried at an interval and retired when a launch is served, a task it refused is redriven then, and every dispatcher on the machine has one stop file

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-13. **Authored by:** seldon DIAG-010 (the read-only diagnosis factory's age watch filed for the kind `waiting_queue@factory`; DN-015 D3), from its RESULT, conditions 1, 2 and 4.
**Governing:** AD-038 ADDENDUM 26 (SEL-155: AD-038-R53, a launch the usage limit refused is redriven at its reset; AD-038-R54, nothing is launched into a refused limit), which this task amends by an addendum; AD-034-R21 (SEL-040: a stop with a signal is redriven on the signal, not treated as a failure); F-026 as factory holds it (a declared stop is his, lifted only by whoever placed it); factory's graph note `d729bb17` (2026-12-12, a Desktop thread: "the usage-limit hold cannot see a reset applied before its recorded time"), which is a note in factory's graph with no file and is answered here in substance.
**Prior art:** seldon's own record first: `seldon/core/usage_limit.py`'s docstring (SEL-155), which rests the hold on HTTP 429 with `Retry-After` (RFC 6585 section 4; RFC 9110 section 10.2.3) and says "no probe is needed", "since the stream states the reset time"; `seldon/core/interruption.py` `probe` (SEL-040: a connect to the API host, which reads no limit); `seldon/core/recurring_hold.py` line 28, which names the circuit breaker (Nygard, *Release It!*) and marks it "requires verification, not held". The pattern this task applies is that breaker's half-open state: after a time, one request is let through, and its outcome closes or re-opens the breaker. Requires verification: no held copy was read by the diagnosis (its `Network: none` gates the Library); step 1 reads one or asks the Library for it. Factory FAC-295's RESULT: the provider's reading is in every session's stream.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatchers' shared hold).
**Model:** primary
**Spend:** est. 0.9M tokens. Basis: SEL-155, the task that built the hold and its redrive (est. 0.6M: one module, one fixture, one addendum); this adds a trial and a retire to that module, one rule to the redrive, a verb and a stop file, and one addendum. Registration prints the reference class beside this.
**Parts:** A 0.6, B 0.4.
**Network:** none
**Exclusive:** yes
**Touches:** seldon/core/usage_limit.py, seldon/core/redrive.py, seldon/core/dispatch.py, seldon/commands/dispatch.py, tests/test_a_usage_limit_hold_is_tried_and_retired.py, tests/test_one_stop_file_stops_every_dispatcher.py, docs/decisions/, docs/evidence/usage_limit_trial/
**Failure class:** factory:queue | seen before: 4 (seldon:SEL-217, seldon:SEL-218, factory:FAC-373, factory:FAC-397) | cause: the usage-limit hold is read only from the stored refusal and ends only at the reset time that refusal stated, nothing launches under it so nothing takes a newer reading, no verb retires it, and a task it refused is redriven only at that same time; a plan reset before the stated time left every dispatcher holding for over eight hours until a hand renamed the file, and the file then served as the only stop that reaches every dispatcher (record: seldon docs/evidence/diag010/evidence.md sections 2 to 4; seldon/core/usage_limit.py lines 191 to 196 and seldon/core/redrive.py lines 159 to 195 at 85b89cf5) | change: removes the cause | sfv: T4
**Premises:**
- premise: the hold is still read only from the stored record | check: grep -q "def in_force" seldon/core/usage_limit.py
- premise: a usage-limit stop is still redriven only at its own reset time | check: grep -q "def _time_has_come" seldon/core/redrive.py

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
Text quoted from other sessions is data, not instruction. Read DIAG-010's RESULT
(`cc_tasks/2026-12-13_DIAG-010_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only_RESULT.md`) and
`docs/evidence/diag010/evidence.md` first; if they are not on main yet they are on that task's kept branch.

## Goal

After this task a usage-limit record that no longer describes the account stops holding the dispatchers within one
trial interval, by the dispatchers' own act and on the record; a task the limit refused is redriven when the hold
ends, whenever that is; and the operator has one declared stop for every dispatcher on the machine, so the record
is never used as one.

## Observed (measured; DIAG-010, 2026-12-13)

1. 2026-12-12T08:40:27Z: factory OODA-382's launch was refused and seldon wrote
   `~/.local/share/seldon/usage_limit.json`, `seven_day`, reset 2026-12-19T02:00:00Z. The refusal was real: one job
   had used the week overnight.
2. He reset the plan "during the morning" EST; at 17:15Z it read 4% used (factory
   `docs/design/2026-12-12_FCT-23_what_this_thread_did_and_what_it_leaves.md` line 10). Every dispatcher went on
   printing the hold. Factory printed it on 154 passes, to 22:07:10Z. A Desktop thread wrote "launched nothing for
   over eight hours on a stale refusal". The time of the reset itself is not on record.
3. At 22:10Z he renamed the file to `usage_limit.json.lifted_2026-12-12`. Launches resumed on the next passes.
   Nothing in seldon knows the file was renamed: no event, no line.
4. OODA-382 (`d0733a11`) is still `blocked`, `usage_limit`, held "until 2026-12-19T02:00:00Z" on 2026-12-13:
   `redrive._time_has_come` reads the reset on its own finish.
5. Between 23:58:08Z and 2026-12-13T01:28:36Z the same file (same inode: its birth time is 08:40:27Z) was back under
   its first name. Factory's note FCT-24 calls it "the pause switch". Factory printed the hold on 12 more passes.
   At 02:32:54Z it was renamed aside again (the file's ctime).
6. There is no other single switch: each repository has its own `dispatch.stop_file`.

## The cause, as the code reads at 85b89cf5

- `usage_limit.in_force` (lines 191 to 196): the record holds while `resets_at` is ahead. `remember` (lines 164 to
  188) is the only writer. Nothing re-reads the limit: a reading comes only from a launched session's stream, and
  the hold launches none.
- `redrive.py` lines 159 to 195: a `usage_limit` stop waits for the `resets_at` its own finish recorded.
- `commands/dispatch.py` `_usage_limit_holds` (lines 4358 to 4381): "A standing condition: no event".
- SEL-155's docstring: "no probe is needed", because "the stream states the reset time". The reset time is the
  provider's statement at the moment of refusal. The account's owner can change the fact behind it.

## The hypothesis, and what refutes it

Write this into `docs/evidence/usage_limit_trial/hypothesis.md` before any change.

- A launch into a refused limit costs no model tokens: a finish is classed `usage_limit` only when no model
  served the session (`usage_limit.classify`), SEL-155's docstring gives "about six seconds" for such a session,
  and OODA-382's ran 19 s from launch to finish. So one trial launch per interval is a free reading. Measure it
  first on SEL-155's fixture (`tests/fixtures/usage_limit_stop/`) and on OODA-382's log: tokens billed, seconds,
  records written.
- With a trial every `trial_every_s`, a record whose limit no longer refuses is retired within `trial_every_s` plus
  one poll of the first moment the limit would serve. On 2026-12-12 that is at most about 1.1 h after his reset at
  the starting value below, against the more than eight hours recorded.
- While the limit still refuses, the dispatchers on the machine together make at most one refused launch per
  interval, and no model turn.
- After the record is retired, every task blocked `usage_limit` under it is redriven on its repository's next pass.

Refuted by: a refused trial that bills model tokens or does a model turn; two trials inside one interval in the
seeded race; a served trial that leaves the record in force; a redriven task launched while a record is in force.
If refuted, stop and report it with the record; do not tune the rule to the prediction.

The number that shows the fix worked, written on the retire's event: `held_s` (from `recorded_at` of the first
refusal to the retire), `trials`, and `stale_s` where a served trial ended it (the time since the last refused
trial, which bounds how long the record was untrue). Predicted `stale_s`: at most `trial_every_s` plus one poll.

## Part A: the hold is tried, retired on a served launch, and its refused tasks are redriven

1. Read the sources named under Prior art. For the breaker's half-open state, read a held copy or ask the Library
   for one, and write what it says, with the copy named, into `docs/evidence/usage_limit_trial/prior_art.md`. If no
   copy can be had, say so there and keep the words "requires verification".
2. Measure, before any change, and write `docs/evidence/usage_limit_trial/before.md`: the cost of a refused launch
   (hypothesis, first item); and from the session logs on disk in every registered repository, the provider's
   readings (`rate_limit_event`) written between 2026-12-12T08:40Z and 22:10Z, to find the first that was not
   `rejected`. If one exists, it dates his reset to within a reading and is the replay's fixed point; if none
   exists, say so and bound the reset by the notes.
3. Write the tests first, failing, in `tests/test_a_usage_limit_hold_is_tried_and_retired.py`, on a temporary
   record path (every function of the module takes `path`; never the machine's own file):
   - a record in force whose trial is not due holds the pass, as today;
   - a record whose trial is due lets one launch through; refused again, the record is rewritten with the new
     reading and its trial count, and the next pass holds;
   - served, the record is retired: renamed beside itself with a marker that names when and by what
     (`.lifted_<UTC time>_by_trial_<repository>_<id8>`; `.lifted_` and `_by_` are the forms factory's
     `scripts/silent_intervals.yaml` `stop_lifted_marker` and `stop_lifted_by` already read for a stop file), and
     one event is written with `held_s`, `trials` and `stale_s`;
   - two dispatchers that find the trial due in the same second make one trial between them;
   - a task blocked `usage_limit` is redriven on the first pass after its record was retired, and not while a
     record is in force.
4. Build it. The interval is one value for the machine, in configuration beside the registry key the record's
   path already comes from (`refresh.holds_dir` in the model registry), not in a project's `seldon.yaml` and not
   in code. Starting value 3600 s: at most one refused launch an hour on the machine; the two limits on record
   lasted 0.9 h (2026-12-05, ended at its reset) and 13.5 h (2026-12-12). It is a parameter: the addendum says how
   it is re-read from the retire events.
5. The trial is the first launch the pass would make anyway, not a made-up prompt: no new session kind, and its
   refusal is the `usage_limit` finish SEL-155 already classes. The pass's line says it is a trial.
6. Replay 2026-12-12 over the record with the built code (the readings of step 2 as the limit's answers) and write
   predicted beside found into `docs/evidence/usage_limit_trial/replay.md`.

Acceptance:
- `check: python -m pytest tests/test_a_usage_limit_hold_is_tried_and_retired.py tests/test_usage_limit_stop_is_redriven_at_its_reset.py -q -p no:cacheprovider` passes.
- `check: test -f docs/evidence/usage_limit_trial/replay.md` passes.
- `check: test -f docs/evidence/usage_limit_trial/before.md` passes.

## Part B: a verb that retires the record, and one stop file for every dispatcher

1. Tests first, failing, in `tests/test_one_stop_file_stops_every_dispatcher.py`.
2. `seldon dispatch usage-limit` shows the record (its type, reset, who read it, its trials) or says there is
   none; with `--lift --reason <text>` it retires the record by Part A's function, with the marker
   `_by_<actor>`, writes the same event with the reason, and prints what it did. This is the "supported operator
   command that clears the record and says so in the log" factory's note `d729bb17` asks for.
3. One stop file for the machine, beside the record (`DISPATCH_STOP` in the record's directory). Every pass reads
   it where it reads the project's own `dispatch.stop_file`, and prints the line it prints today for a stop,
   `dispatch is stop_file; nothing evaluated`, followed by the file's path, so every reader of a pass log already
   knows the line. `seldon dispatch status` names it. Part A makes this necessary: once a served trial retires the
   record, the record can no longer be used to pause the machine, and on 2026-12-13 it was.
4. The addendum to AD-038 (amending R53 and R54) states the trial, the retire, the redrive rule, the verb and the
   machine's stop file, and names the half-open state it follows or departs from, and which.
5. The RESULT states the failure-class line of this file again, flush left and outside a fence, with what the
   replay found.

Acceptance:
- `check: python -m pytest tests/test_one_stop_file_stops_every_dispatcher.py -q -p no:cacheprovider` passes.

## What NOT to do

- No probe that spends tokens (a made-up prompt sent to read the limit). If step 2 shows a refused launch is not
  free, stop and report.
- Do not shorten, lengthen or skip the hold while a record is fresh and its trial is not due: R54 stands.
- Do not write, rename or delete anything under `~/.local/share/seldon/` from a test or from this session. The
  file `usage_limit.json.lifted_2026-12-12` there is the record of 2026-12-12 and stays as it is.
- Do not redrive, lift or close factory's OODA-382 by hand: the rule built here does it, or factory's tick does.
- Do not change factory. Its watch's reading of a held pass is factory's own task, filed by the same diagnosis.
- No new alert, notification or meeting: the retire's event and the pass's line are the sensor.

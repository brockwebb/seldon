# RESULT: SEL-116, a Spend that reads as zero gets the floor's ceiling, and a launch with no ceiling records why

**Task:** SEL-116. **Answers:** seldon:2026-12-01_filing_from_factory_a_spend_that_reads_as_zero_launches_with_no_ceiling
(filing `56b7439a`).
**Branch:** `worktree-immutable-noodling-cosmos`, based on main at `32b357e3`.
**Commits:** `fc2730e6` (code and test), `aa97c679` (serial transcript re-recorded, erratum, evidence script), and the
commit carrying this RESULT.
**Addenda:** none. A glob for `*SEL-116*ADDENDUM*.md` found nothing.

Recall used: none

- The hits were SEL-105 and QC-002 (both named on the task's **Governing:** line, read from there), SEL-071, and five
  term-overlap decisions (AD-037-R11, R6, R9, AD-028, AD-034-R12). AD-037-R11 is the ceiling's "larger of estimate and
  floor" rule that `spend_ceiling` already implements; the ruling names the same formula. No hit changed the approach.

Spend: 94,129 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 3,337 s), against the 0.3M
estimate.

## Part A: the ceiling for a zero and the record of its absence

**Test first.** `tests/test_sel116_zero_spend_ceiling.py`, 14 tests, ran red before the fix (10 failed, 4 passed: the
reader premise and the three ordinary-estimate cases) and green after.

**The ceiling (`seldon/core/stations.py`, `spend_ceiling`).**
- The condition is `estimate is None`, not falsy. A zero is an estimate below the floor, so
  `max(0, floor) x factor` applies with `binding: floor`, the formula the floor already binds by.
- The ceiling is absent in two cases only, and the result then carries `ceiling_absent: {reason, estimate}`:
  - `estimate_unreadable` (`CEILING_ABSENT_UNREADABLE`): the estimate is `None`. Registration's c4 already refuses it.
  - `zero_estimate_no_floor` (`CEILING_ABSENT_ZERO_NO_FLOOR`): the estimate is 0 and no floor is measured yet.
- An ordinary estimate is unchanged, with or without a floor. The factor is still read from config
  (`spend_ceiling_factor`); no factor or floor was changed.

**The callers.**
- The Stop gate (`stations.stop_gate`) copies `ceiling_absent` into its `stop_gate` record when the ceiling is absent.
  Its floor was already measured for every launch (`dispatch_stations.stop_gate_command`).
- The inspector's hard stop (`stations.inspect`, station d) measured the floor only `if estimate`, so a zero got no
  floor and no ceiling there. It now measures it for any estimate that is not `None`. A test drives `inspect` over a
  zero-Spend session above the floor's ceiling and sees the `spend_ceiling` hard stop.
- The launch record (`commands/dispatch.py`, `_station_fields`, now `(project_dir, cfg, chosen, events=None)`)
  computes the same ceiling over `spend_floor` at launch and writes `ceiling_absent` into `dispatch_launched` when it
  is absent. It writes nothing extra when a ceiling exists.

**Not changed.** `seldon/core/dispatch.py` (named in **Touches:**) is unchanged: `dispatch.spend_tokens` still reads a
`zero` line as 0, which the ruling keeps; the fix is in the ceiling, and a test pins the reader's premise.

**The serial transcript.** Its scenario's tasks declare `**Spend:** zero model calls.` and no floor is measured when
they launch, so both `dispatch_launched` lines gained
`"ceiling_absent": {"estimate": 0, "reason": "zero_estimate_no_floor"}` and
`test_dispatch_serial_transcript.py` failed on the first full run. Re-recorded on this code. The re-recording equals
main `32b357e3`'s fixture once exactly those two keys are removed (`docs/evidence/sel116/transcript_check.py`: 2 keys,
`True`; a planted change to one reason reads unequal). An erratum in the test's docstring says so.

## Checks

- `check: /opt/anaconda3/bin/python -m pytest tests/ -q -p no:cacheprovider -k "sel116 or spend_ceiling or stop_gate"`:
  37 passed (run with `PYTHONPATH=.` under `python -m dotenv -f .env run`, `-n 6`).
- Full suite (`-n 6`, the same environment) on `fc2730e6`: 4,995 passed, 8 skipped, 2 failed in 2,375 s. Both
  failures were the serial transcript's two parametrizations, fixed by the re-recording above; after it the transcript
  test and the SEL-116 test pass (16 passed). The full suite was not re-run after the re-recording, which changed only
  the fixture, a docstring and an evidence script.
- pyflakes is clean on the changed files apart from the two pre-existing `# noqa: E402,F401` imports in
  `commands/dispatch.py`.

## Open

- Filings `2aa30e8a` and `0ce7f383` were not answered here (the task's What NOT to do).
- A floor of zero cannot occur (`spend_floor` takes the median of positive readings only), so a zero estimate with a
  measured floor always gets a positive ceiling.

## For factory

**Title:** read SEL-116's answer to filing 56b7439a: a Spend that reads as zero gets the floor's ceiling
**Nothing to build:** the change is in seldon's dispatcher, which factory runs through seldon's current release; no factory file, setting or task header changes.

The filing asked what ceiling a launch gets when its Spend reads as zero, and whether a launch with no ceiling should
be recorded. SEL-116 answered both in `seldon/core/stations.py` `spend_ceiling`:

- A Spend that reads as zero is an estimate below the measured floor, so the ceiling is `max(0, floor) x factor`,
  the formula the floor already binds by (`binding: floor`). The factor and the floors are unchanged.
- A ceiling is absent in two cases only, and each is now on the record as `ceiling_absent: {reason, estimate}` in
  the `dispatch_launched` and `stop_gate` records: `estimate_unreadable` (no estimate; registration's c4 already
  refuses that) and `zero_estimate_no_floor` (a zero estimate before any floor is measured).
- The inspector's hard stop now measures the floor for a zero estimate too, so a zero-Spend session above the floor's
  ceiling gets the `spend_ceiling` hard stop.

FAC-139's count `launched_with_no_spend_ceiling` can read `ceiling_absent` from `dispatch_launched` from now on,
instead of inferring it from the Spend line. That is a reading change factory may make when it next runs the tally;
it is not a task this return asks for.

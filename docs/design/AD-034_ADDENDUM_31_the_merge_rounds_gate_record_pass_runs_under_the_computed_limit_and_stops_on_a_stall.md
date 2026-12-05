# AD-034 ADDENDUM 31: the merge round's gate_record pass runs under the computed limit and stops on a stall

**Date:** 2026-12-05. **Status:** Accepted. Decided in the task that builds it, SEL-144 (`156f9f96`,
`cc_tasks/2026-12-04_SEL-144_filing_16479e62_is_answered_the_merge_rounds_gate_record_pass_takes_the_computed_limit_and_stops_on_a_stall.md`),
answering factory filing `16479e62`. The operator may override it afterwards.
**Amends:** AD-034-R16 (SEL-024: the merge round runs the declared `gate_record` command), as to the bound it runs
under, which was the declared `timeout_s` alone.
**Reads, does not amend:** AD-034 ADDENDUM 23 (SEL-095: the computed check limit, `check_limits.limit_for`); AD-036
ADDENDUM 23 (SEL-104: R38's stall interval, a different stall, of a filing); factory DN-013 sections 4.4 and 4.5.
**Code:** `seldon/core/gate_record.py` `pass_limit`, `run`, `GATE_RECORD_DEFAULTS`; `seldon/core/stations.py`
`_run_watched` (the hang stop's wake, `progress`); `seldon/commands/dispatch_worktree.py` `record_pass`.
**Tests:** `tests/test_gate_record_computed_limit.py`. **Decision, measurements and prior art:**
`docs/evidence/gate_record_limit/decision.md`.

## 1. Why

The merge round's own pass was bounded by `dispatch.gate_record.timeout_s` alone, a hand number squiddy re-derived six
times (13,709 s at SQ-172) as its runs grew past each value; the Stop gate already computes the limit of the same
command from its recorded runs (SEL-095). And nothing stopped a pass that made no progress: a hang held squiddy's
merge round for the whole of `timeout_s`, about 3.8 hours.

## 2. Prior art

factory DN-013 4.4 ("`S_gap = 2 × the longest recorded gap between progress marks`"; a hang "is caught by the gap
stop, at the first look that finds no progress") and 4.5 (`min_samples`), verified in factory's tree; seldon's SEL-095
computation, read as is. The CI form of the same rule, a job stopped on no output for an interval rather than on a
wall clock (Jenkins' `timeout(activity: true)` and the Build Timeout plugin's "No Activity" strategy, against GitLab
CI's wall-clock job `timeout`), is stated from memory: the fetches were refused (the task's Network is `none`) and
the library arms hold none of them (receipts in the decision file).

## 3. Ruling

<a id="AD-034-R55"></a>
- **AD-034-R55. The merge round's `gate_record` pass runs under the limit the Stop gate computes for the same command in the same repository (`check_limits.limit_for` over the event store's recorded runs and the command's nested ledger, with `dispatch.stations.check_limit`), with `dispatch.gate_record.timeout_s` as the hand value, which alone bounds a command with no recorded runs; and a pass that makes no progress for `dispatch.gate_record.stall_s` seconds (default 600, measured: twice the longest unchanged-progress span of squiddy's passing passes, rounded up) is stopped and recorded with outcome `stalled`, its tail naming the interval, where progress is a new output line that is not a repeat of the line before it once the stations' `no_progress_volatile` patterns are masked, or a change to the ledger or a declared `progress_paths` file.**

Its parts, as built:

1. **The limit.** `gate_record.pass_limit` is `limit_for` with `hand_s = timeout_s` and the gap stop set to
   `stall_s`; `limit_for` is unchanged, so the Stop gate's limits are too. With no history the stop is `timeout_s`
   (`basis: hand`), as before.
2. **The stall.** `stations._run_watched` wakes when the time since the last progress reaches the gap stop, not only
   at its looks, and stops the process group as a hang (`limit_hang`); `gate_record.run` names that outcome `stalled`.
   For a Stop-gate check (no `progress`, gap stop equal to the stop) the wake never comes before the point to stop.
3. **The record.** The round's looks and outcome are `limit_look` / `limit_outcome` rows with `call_site:
   gate_record`, and the outcome row carries `max_progress_gap_s`; `gate_recorded.gate` carries the limit it ran
   under (`limit`) and, for a stop, `limit_reason`.

## 4. What it does not do

- It changes no project's `seldon.yaml`; squiddy keeps `timeout_s` as its no-history value and needs no further
  re-derivation of it.
- It does not count the round's own `gate_recorded` runs as samples (that would change the Stop gate's limits).
- A `stalled` pass is not a pass: the round refuses `pass_unrecorded`, as for a failure.

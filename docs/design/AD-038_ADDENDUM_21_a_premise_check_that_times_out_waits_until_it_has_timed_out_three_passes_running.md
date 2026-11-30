# AD-038 ADDENDUM 21: a premise check that times out waits until it has timed out three passes running

**Date:** 2026-11-29. **Status:** Accepted. Implemented by SEL-072
(`cc_tasks/2026-11-29_SEL-072_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_stations_smaller_review_003_findings.md`),
from REVIEW-003's finding F-20
(`docs/reviews/2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c/review.md`).
**Amends:** AD-038-R27 (a timed-out premise check).
**Code:** `seldon/commands/dispatch.py` (`_premise_timeouts`, `_premise_review`); `seldon/core/stations.py`
(`STATIONS_DEFAULTS["premise_timeouts_before_unrunnable"]`, `EVENT_PREMISE_TIMED_OUT`, `premise_timeout_streaks`);
`seldon.yaml` (`dispatch.stations.premise_timeouts_before_unrunnable`).
**Tests:** `tests/test_sel072_part_b.py` (three passes end to end: two waits, then the Issue).

## 1. Evidence

1. **F-20.** ADDENDUM 20 made a premise check killed at `check_timeout_s` `unrunnable` at once, an Issue and c13's
   hold, so that a hanging check could not wait forever. One slow pass under load (a check near its timeout) then
   needed a person to resolve an Issue; before SEL-070 such a check was a wait.

## 2. Prior art

This task's Network line is `none`, so none of these was fetched for it. They are cited from memory and unverified.

- **Kubernetes probes' `failureThreshold`** (default 3): a probe that fails or times out is counted, and the
  container is acted on only after that many consecutive failures. The same question: a check that gave no answer in
  time. Its default is taken; seldon has no measured basis of its own.
- **Airflow sensors in `mode="reschedule"`** (R27's own): a condition not yet answered releases its slot and is asked
  again next pass.

## 3. Rulings

- **Amends AD-038-R27: A premise line may end `| at: launch`; registration records it unevaluated (`at_launch`), and station (a) evaluates it with the task's other premises before the session starts; a launch premise whose check runs and fails is a wait, not a false premise: the launch is refused `premise_waiting` once per episode of the same premises waiting, with no Issue and no stuck streak, the premise is run again on every pass, and the task launches on the first pass where it holds; a wait that passes `dispatch.stations.premise_wait_timeout_s` (seven days unless declared), counted from the later of its episode's first record and the date the premise names, becomes a false premise (`wait_expired`) with its Issue; a premise check that timed out is a wait until it has timed out on `dispatch.stations.premise_timeouts_before_unrunnable` (three unless declared) consecutive passes in one episode (each pass's timeouts recorded as `premise_timed_out`; a pass on which it gave a reading, a launch or the escalation itself ends the count), and then it is unrunnable with its Issue; c13 releases a premise refusal only when every premise it recorded ran and failed and is a launch premise now, and while a refusal's Issue is open the same premises file no second Issue.**
  F-20. A hanging check is still bounded: three passes, then the Issue.

## 4. What this does not change

- A check that could not run for another reason (127, a usage error, a missing file) is unrunnable at once, as before.
- `review_premises` itself still reads a timeout as `unrunnable` (it has no history); the count is station (a)'s, in
  the dispatcher, which reads the event store.

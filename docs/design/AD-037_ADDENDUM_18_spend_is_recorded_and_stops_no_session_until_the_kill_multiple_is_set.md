# AD-037 ADDENDUM 18: spend is recorded and stops no session until the kill multiple is set

**Date:** 2026-12-22. **Status:** Accepted. Written by SEL-273 Part B
(`cc_tasks/2026-12-22_SEL-273_a_re_merge_a_launch_hold_and_a_release_link_keep_the_bounds_their_rules_state.md`), from
REVIEW-016 finding F-12.
**Amends:** AD-037-R6 (d) (Amendment 18.1) and AD-037-R11 (Amendment 18.2). No new ruling.
**Reads, does not amend:** AD-037-R12 (a hard stop is delivered at a tool boundary), which holds for every hard stop
that is written.
**Code:** none changes here. `seldon/core/stations.py` (`STATIONS_DEFAULTS["spend_kill_multiple"]`, `inspect`,
`spend_ceiling`, `stop_gate`) has behaved as this note says since SEL-170 merged.
**Tests:** `tests/test_sel273_re_merges_holds_and_release_links_keep_their_bounds.py` (F-12's), and SEL-170's own,
`tests/test_sel170_no_session_is_stopped_for_spend.py`.

## 1. What was wrong

AD-037-R6 (d) says "the dispatcher enforces a hard stop for ... disk or spend ceilings", and AD-037-R11 sets that spend
ceiling. SEL-158 and SEL-170 (2026-12-06 and 2026-12-07) took the ceiling out of the code on the operator's words and
left one spend stop, off until it is set. Neither task amended the two rulings, the README or `stop_gate`'s docstring.
So for two weeks the register, which a session is told to trust, promised a stop that did not exist. A reader who
counted on it would have believed that a runaway session is bounded.

The decision itself is not reopened here. It is the operator's, and it is recorded in:

- `cc_tasks/2026-12-06_SEL-158_a_session_that_passes_its_spend_estimate_is_recorded_and_looked_at_and_is_not_stopped_only_a_runaway_is_ADDENDUM_02_monitoring_only_no_session_is_stopped_for_spend_at_any_point.md`
  (his words of 2026-12-06: "Right now we are in a monitoring standpoint. We are only monitoring.");
- `cc_tasks/2026-12-06_SEL-170_the_last_spend_stop_the_band_becomes_a_record_and_the_deviation_points_are_stored_as_parameters_as_sel158s_two_addenda_said_ADDENDUM_01_one_kill_point_at_ten_times_the_estimate_as_a_parameter_and_a_kill_launches_an_investigation.md`
  (his words of 2026-12-07: one parameter, a placeholder "that we can tighten down later").

## 2. Prior art

### Internal

- SEL-158 ADDENDUM 02 and SEL-170 ADDENDUM 01, above. *Followed:* this note states what they decided and adds nothing.
- AD-033 (the decision register): a decision is changed by a record that names it, never by the code moving on alone.
  *Followed:* the two amendments below are register records.
- factory F-079, as SEL-158 cites it: passing an estimate is a measurement, and a point to look.
- saved receipt: 5b226b2007e346e0
- saved receipt: 5f7114355e0e9ab2

  factory's and squiddy's registers were found by the query's words. seldon's own notes did not come up in it, which is
  the gap this note closes: no design note here said what the two SEL tasks decided.

### External

The task's Network line is `none`; nothing was fetched. The external ground is the one SEL-158 and SEL-170 took.

- saved receipt: de6db8c9206215ff

  The graph rows are mostly unrelated text found by the query's words. The rows printed from WHO TRS 1033 annex 4, on
  presenting data as a chart and reading a process's capability against its control limits, are on the subject.
- **Statistical process control** (Shewhart, *Economic Control of Quality of Manufactured Product*, 1931; named, not
  held, requires verification): a limit is computed from the process's own record before anyone acts on a point beyond
  it. *Followed by the decision:* every session's estimate and tokens are recorded first, and the stop's value is to be
  tightened from that record.

## 3. The rulings, as amended

<a id="AD-037-R6-SEL-273"></a>Amendment 18.1, of AD-037-R6 (d): The dispatcher enforces a hard stop for FC-32's toxic class and for the disk ceiling. Spend is recorded and stops no session, except past `dispatch.stations.spend_kill_multiple` times the larger of the task's estimate and the measured floor. That one spend stop is off until it is set, and only the operator sets it. The rest of (d) stands.

<a id="AD-037-R11-SEL-273"></a>Amendment 18.2, of AD-037-R11: `max(estimate, floor) x spend_ceiling_factor` is the look point, not a ceiling. The first time a session passes it, one `spend_estimate_passed` record is written with the binding term and the floor, and the session runs on. The floor is measured as before. The same `max(estimate, floor)` is the base of the kill point of Amendment 18.1 when that is set, and a stop written there (`spend_kill`) records the floor and which term bound.

R11's statement as amended: The point at which a dispatched session's spend is looked at shall be the larger of the
task's estimate and the measured floor, multiplied by `spend_ceiling_factor`, where the floor is the median token
reading at the first inspection over the repository's last `floor_launches` finished launches; passing it shall write
one record naming the binding term and the floor and shall stop nothing.

## 4. What bounds a session's spend today

With the kill multiple unset, no token count does. What still ends a session: its own end, an andon (its own, the
operator's or a station's), a failed Part check, the disk ceiling, the machine's stop file, and the account's usage
limit. The records that show a session running past its estimate are `spend_estimate_passed` and `spend_point_passed`
(`seldon qc spend-points`). Setting the stop is one line under `dispatch.stations:` in the project's `seldon.yaml`; the
SEL-170 RESULT gives it. Whether to set it, and its value, are the operator's.

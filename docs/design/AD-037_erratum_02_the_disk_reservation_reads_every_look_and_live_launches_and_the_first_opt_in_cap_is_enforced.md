# AD-037 erratum 02: the disk reservation applies in every look and reads live launches only; the first opt-in's cap and baseline are enforced

**Date:** 2026-12-01. **Corrects:** AD-037 ADDENDUM 10's implementation and its §4 line "c12 has no `reserved_bytes`
key at `max_parallel: 1`"
(`docs/design/AD-037_ADDENDUM_10_the_demand_condition_is_withdrawn_an_opt_in_states_its_baseline_and_the_disk_preflight_reserves_running_sessions.md`).
The addendum is not edited; AD-037-R9 as amended is unchanged. This erratum carries the change.
**Found by:** REVIEW-006 F-04, F-05, F-06, F-09. **Fixed by:** SEL-083
(`cc_tasks/2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk.md`).

## What was wrong, and what is now so

- **F-04: the lane's look reserved nothing.** `evaluate_queue` added the reservation only when the caller passed
  `running_ids`; the lane's look (`dispatch_lane.launch_beside`) passes none and launches beside a running exclusive task,
  so its c12 admitted a lane launch against free space that the build may still write. The reservation now applies in
  every evaluation with a launch running. So §4's line is corrected: at `max_parallel: 1`, c12 carries `reserved_bytes`
  whenever a launch is running (the lane's look beside a build; a serial view with a claim in flight, which c6 refuses
  anyway). With nothing running and nothing stale it carries none, and the recorded serial transcript still holds
  (`tests/test_dispatch_serial_transcript.py` passes).
- **F-05: a launch the store alone called running reserved forever.** `disk_reserved` counted a launch as running while
  its newest `dispatch_launched` had no later `dispatch_finished`; one that ended without a finish (a dispatcher killed
  after the launch event, a task walked by hand) reserved its allowance on every later pass. It now reads the store
  against the launches the pass sees live (`commands.dispatch.live_launches`: a dispatcher claim in flight, a live
  worktree lease, the caller's `running_ids`); the rest are `stale`, reserve nothing and are shown in c12 as
  `reserved_stale`. The Kubernetes scheduler releases a bound pod's request once the pod is gone in the same way (cited
  from memory, as ADDENDUM 10 cites it).
- **F-06: the first opt-in's `max_parallel: 2` and the record's baseline were prose.** `PARALLEL_FIRST_MAX` was read
  only by a status line, and any record anchored at AD-037-R9 opted a project in. Now:
  - the record's statement carries the baseline line as `seldon dispatch status` prints it
    (`qc.baseline_words`, read back by `qc.parse_baseline_words`); a record without it opts nothing in
    (`qc.parallel_opt_ins`) and is a finding (`qc.parallel_findings`) whatever the project's `max_parallel`;
  - `max_parallel` above `PARALLEL_FIRST_MAX` needs a comparison: a second baseline-stating record dated at least
    `PARALLEL_BASELINE_DAYS` after the first (`qc.parallel_cap`). The portfolio test finds it, and the dispatcher's
    `qc.parallel_opted_in` refuses the pass (`parallel_not_opted_in`, `held_by: first_max` in `parallel_hold`);
  - the return rule (back to 1 if the comparison's merge-blocked share is above the baseline's) stays the project's to
    apply by its own record, as R9 says; nothing reads it.
- **F-09: the store is read again for the reservation.** Measured on 2026-12-01 by
  `scripts/sel083_measure_read_events.py` over seldon's live store (22,110,707 bytes, 16,644 events): one
  `read_events` takes 0.32 s median (0.40 s max, 10 reads), `disk_reserved` over it 0.009 s. `seldon dispatch status`
  read the store 8 times, 2.65 s of a 19.4 s view (counted by wrapping `read_events`). The reservation adds one read
  per evaluation and one per recheck between launches: about 0.3 s against a 300 s poll, 0.1 percent. Not material, so
  the events are not threaded through the pass. Reading once per pass would also be wrong for the recheck, which must
  see the `dispatch_launched` the pass itself wrote a moment before.

# SEL-094: each gate run keeps every test's duration, the machine's load and a run boundary, and the dispatcher's locks record their waits and holds

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** factory FAC-159 (dispatched session), from factory DN-013
(`/Users/brock/GitHub/factory/docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md`,
section 5 and section 8 task 1). A report from projects in use (F-030 item 4): five repositories' merges were blocked
by time limits that no recorded duration could check.
**Why:** factory FAC-153 found that no gate in any of the five repositories keeps per-test durations, so no test's
time limit can be set from data. A test's 90 s wait failed SEL-076's merge, and SEL-079 had to instrument a copy by
hand to learn that the test settles at 74 s median under load. DN-013 decides that limits are computed from recorded
durations. This task records them; it computes and changes no limit.
**Governing:** AD-034 (the gate), AD-038-R1 (the event store), seldon's own `gate_run` event. No new ruling is
assumed; if one is needed, write it as an AD-034 addendum with prior art (AD-036).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: a record-only change to the gate runner and the dispatcher's lock calls with tests; between SEL-079 (0.8M estimate, about 0.32M used) and SEL-075 (0.8M).
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/, seldon/commands/, tests/, docs/design/
**Parts:** A 0.6, B 0.4.
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch

Glob and read every sibling `*each_gate_run_keeps_every_tests_duration*ADDENDUM*.md`. Read first: factory DN-013
sections 4 and 5; factory `docs/evidence/fac159/correction_sel076_round_two.md`; SEL-079's RESULT.

## Part A: the gate keeps per-test durations, load and a run boundary

0. First, confirm factory DN-013 is on factory's main: `test -f /Users/brock/GitHub/factory/docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md`. If it is not, stop here and report it (`seldon dispatch stop`); it is factory FAC-159's, merged by factory's dispatcher.
1. Every gate run (every call site and tier that runs a project's `gate_command`) writes pytest's JUnit XML for that
   run (`--junitxml=<path>`, appended by the runner, not by each project's `gate_command`), to a file per run beside
   the gate log. The `gate_run` event names the file and its sha256. A project whose `gate_command` is not pytest is
   recorded as `per_test: unavailable` with the reason, never silently skipped.
2. `gate_run`, each Stop-gate `stop_gate` check row and `dispatch_finished` carry `load1` at the start and at the end
   (`os.getloadavg()`), and the host's CPU count.
3. Each gate run's log has a boundary a reader can key on: one file per run, or a run id line at each run's start
   that `gate_run` names. Factory's `durations.py` counted SEL-076's first red twice because both runs share one file
   (DN-013 section 1).
4. Tests: a gate run in a scratch project writes the XML with one row per test and the `gate_run` event names it;
   two runs of one task's gate are told apart; load is present on each event. Write each test red first.

Acceptance:
- `check: python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -k "junit or per_test or load1 or run_boundary"` passes.

## Part B: the dispatcher's locks record their waits and holds

1. The merge lock, the pass lease and the worktree lease each record, in the event store or in the dispatcher's
   journal, when they were requested, acquired and released, and by whom. This is enough to compute a wait and a
   hold per lock.
2. Nothing about any timeout changes: `merge_lock_timeout_s`, the lease timeouts and `check_timeout_s` stay as they
   are. DN-013's computation is a later task.
3. Tests: one merge round in a scratch project records each lock's three times in order.

Acceptance:
- `check: python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -k "lock_wait or lease_hold"` passes.

## What not to do

- Change no time limit and no test's wait. Build no look and no computed limit (that is the next task, DN-013
  section 8 task 2).
- Do not ask each project to change its `gate_command`; the runner adds the XML argument.
- Do not commit the XML files themselves to any repository; they are logs, kept where the gate logs are kept.

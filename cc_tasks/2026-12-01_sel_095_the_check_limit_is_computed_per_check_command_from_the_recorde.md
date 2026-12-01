# SEL-095: the check limit is computed per check command from the recorded check durations, with a look before a stop, and a check that wraps a longer ceiling is never cut below it

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** factory FAC-159 (dispatched session), from factory DN-013
(`/Users/brock/GitHub/factory/docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md`,
sections 4 and 8 task 2). A report from projects in use (F-030 item 4): squiddy's REVIEW-006-F1 was stopped three
times on 2026-12-01 by `check_timeout_s`.
**Why:** `check_timeout_s` (1,800 s, `core/stations.py:126`) is an assumption ("the longest single check ... is a full
seldon suite, about 15 minutes; twice that"). The check it stopped is squiddy's kit pass. In squiddy's ledger, 64 of
68 passing kit passes ran longer than 1,800 s (median 3,887 s, longest 10,834 s), and the kit pass has its own ceiling
of 10,800 s. So any task whose check is a kit pass cannot pass, however healthy its work (factory FAC-153, finding
4). DN-013 decides the rule; this task applies it to the one limit that blocks work now.
**Governing:** factory DN-013 (the rule, adopted from RFC 6298 and Berndt et al. 2024, with its prior art); AD-034
(the Stop gate and the merge re-gate); LOOP-001's no-progress rule. If the change needs a ruling, write it as an
AD-034 addendum citing DN-013 (AD-036).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.2M tokens. Basis: a computed limit with a look, its rows, the nesting check and tests, in the
Stop gate's runner; above SEL-094's 0.8M for a record-only change, and comparable to SEL-092's 1.2M for a ruling
with a plan.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/, seldon/commands/, tests/, docs/design/, seldon.yaml
**Parts:** A 0.5, B 0.5.
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch

Glob and read every sibling `*the_check_limit_is_computed_per_check_command*ADDENDUM*.md`. Read first, in full:
factory DN-013 (sections 2, 4 and 6), factory `docs/evidence/fac159/worked_stops.md`, `core/stations.py` around
`check_timeout_s`, `stop_gate_timeout_s` and LOOP-001's no-progress rule, and squiddy's
`kit/ledger/passes.jsonl` (read only).

## Part A: the computed point to look and point to stop

0. First, confirm factory DN-013 is on factory's main: `test -f /Users/brock/GitHub/factory/docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md`. If it is not, stop here and report it (`seldon dispatch stop`); it is factory FAC-159's, merged by factory's dispatcher.
1. A check's category is its repository and its command with paths, ids and hashes masked (DN-013 section 4.1). No
   catch-all class is a category.
2. Its samples are the recorded passing durations of that category, in time order, from the Stop-gate and re-gate
   records of the project's event store. A run that was killed or retried is not a sample (RFC 6298 §3, Karn). For a
   squiddy kit pass, squiddy's ledger's passing passes are also samples (read only).
3. The point to look is RFC 6298's timer over the samples: `SRTT <- R`, `RTTVAR <- R/2` on the first,
   `RTTVAR <- 3/4 RTTVAR + 1/4 |SRTT - R'|`, `SRTT <- 7/8 SRTT + 1/8 R'` on each later one, look at
   `SRTT + 4 RTTVAR`, floor 1 s. With no samples, the look is the configured `check_timeout_s`.
4. The point to stop is `2 x the longest passing sample` (Berndt et al. 2024, eq. 4) when there are at least 20
   samples (`min_samples`, in config with DN-013 section 4.5 as its basis). Below 20 it is
   `max(check_timeout_s, 2 x the longest sample)`: data may loosen the hand limit, never tighten it.
5. Nesting: a check whose command runs work with its own declared ceiling (a squiddy kit pass: `kit.yaml`
   `wall_clock_ceiling_seconds`) is never stopped below that ceiling. `stop_gate_timeout_s` is never below the sum of
   the stops of the checks it runs; where it would be, the Stop hook's limit is raised to that sum and the reason is
   recorded.
6. The constants (4, 1/8, 1/4, 2, 20, the 1 s floor) are named config with DN-013 as their basis, not literals.
7. Tests, red first: a category with 25 recorded passes gets the computed look and stop; a category with 3 gets
   `max(hand, 2 x max)`; a killed run is not a sample; a kit pass check is never stopped below its ceiling.

Acceptance:
- `check: python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -k "check_limit or computed_stop or nesting"` passes.

## Part B: a look before a stop, and its rows

1. At the point to look, the check runner reads the check's signs of life: its process alive, and the age of its
   last output line or checkpoint row. Alive and moving: keep waiting, next look after twice the previous wait
   (RFC 6298 §5.5), until the point to stop. Alive and not moving for longer than the category's gap stop (DN-013
   section 4.4; until per-test durations exist, the gap stop is the point to stop): stop it, as a hang. Dead: stop.
2. Each look appends a `limit_look` event with the fields of DN-013 section 4.3, and the check's end appends its
   outcome (`passed`, `failed`, `stopped`) with its total duration.
3. A stop by this rule is reported as `check_failed` with the reason `limit_stop` or `limit_hang`, and the look rows
   name it, so a reader can tell a hang from a slow pass.
4. Tests: a check that sleeps past its look while printing is kept and passes; one that prints nothing past its gap
   stop is stopped as a hang; each writes its rows.

Acceptance:
- `check: python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -k "limit_look"` passes.

## What not to do

- Change no other limit: gate limits, test waits, lock timeouts and session limits wait for SEL-094's records and
  their own tasks (DN-013 section 4.6).
- Do not write to squiddy; read its ledger only.
- Do not page or ask the operator at a look: a look is a row (DN-013 section 3, SRE).

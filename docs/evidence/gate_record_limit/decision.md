# The merge round's gate_record pass: the computed limit and the stall bound (SEL-144, AD-034-R55)

**Date:** 2026-12-05. **Task:** SEL-144 (`156f9f96`), answering factory filing `16479e62`
(`cc_tasks/2026-12-02_filing_from_factory_the_merge_rounds_own_pass_runs_under_a_fixed_timeout_not_the_computed_limit.md`).
**Rule:** AD-034-R55, in `docs/design/AD-034_ADDENDUM_31_the_merge_rounds_gate_record_pass_runs_under_the_computed_limit_and_stops_on_a_stall.md`.
**Code:** `seldon/core/gate_record.py` (`pass_limit`, `run`, `GATE_RECORD_DEFAULTS`), `seldon/core/stations.py`
(`_run_watched`: the hang stop's own wake and `progress`), `seldon/commands/dispatch_worktree.py` (`record_pass`).
**Tests:** `tests/test_gate_record_computed_limit.py`.

## 1. What was true

`gate_record.run` called `Q.run_check(decl["command"], wt, decl["timeout_s"], ...)`: the merge round's own pass was
bounded by the hand number in `seldon.yaml` alone. The Stop gate's checks run under a limit computed from their
recorded runs (`check_limits.limit_for`, SEL-095); the merge round did not read it. squiddy, the one repository that
declares `dispatch.gate_record` (read from every sibling `seldon.yaml` on 2026-12-05; seldon's own is `none`),
re-derived `timeout_s` six times (DN-057 to DN-062 ADDENDUM 01, then SQ-172: 13,709 s), and nothing stopped a pass
that made no progress short of that number: about 3.8 hours holding squiddy's merge round.

## 2. The limit: the Stop gate's computation, read, not changed

The round calls `gate_record.pass_limit`, which is `check_limits.limit_for` for the declared command with:

- **the same history**: `check_limits.store_history` over the project's event store (the Stop-gate `stop_gate` and
  re-gate `dispatch_regated` passing rows of the same masked command, in the same repository, and the category's
  `limit_outcome` stops for Karn's back-off), and, for a nested command, its own ledger read only (for squiddy's
  `python -m squiddy.kitpass record-pass`, `kit/ledger/passes.jsonl` and the `kit.yaml` ceiling, SEL-095's default
  `nested_ceilings` entry);
- **the same config**: the project's `dispatch.stations.check_limit`;
- **`timeout_s` as the hand value**: with no history the stop is `timeout_s` exactly as before (`basis: hand`); under
  `min_samples` runs the data may loosen it and never tighten it (DN-013 4.5); at 20 or more the computed stop
  replaces it.

`limit_for` itself is unchanged (the task's "What NOT to do"); `pass_limit` only names the hand value
(`hand_name: dispatch.gate_record.timeout_s`) and sets the gap stop to the stall interval. The round's looks and
outcome are `limit_look` / `limit_outcome` rows with `call_site: gate_record`, so a stall stop of the category backs
the next stop off as a Stop-gate stop does (RFC 6298 section 5.5, Karn).

**Not adopted: the round's own `gate_recorded` runs as samples.** The task asks for "the same computation and history
the Stop gate uses"; adding `gate_recorded` to `store_history` would change the Stop gate's limits too, which the task
forbids. For squiddy the kit ledger already holds every pass the round records (183 runs at SQ-172), so nothing is
lost there.

## 3. The stall bound

A pass is stopped and recorded `stalled` when it makes no progress for `dispatch.gate_record.stall_s` seconds
(default 600). Progress is:

1. **a new output line**, except a line equal to the line before it once the stations' `no_progress_volatile`
   patterns (durations, timestamps, addresses, temp names) are masked. squiddy's kit pass prints a heartbeat every 60 s
   (`kit.yaml` `progress_interval_seconds: 60`, doctrine section 15.3) whether or not a test finished: `97/3659
   tests, 0 failed so far, 182s elapsed` then `97/3659 tests, 0 failed so far, 242s elapsed` (SQ REVIEW-011-F1R's
   gate log, 2026-12-05). A hung test under a live heartbeat would never go quiet; with the mask the repeat says
   nothing moved.
2. **a change to the ledger or a declared `progress_paths` file** (size or modification time), read whenever the
   runner wakes for the stall check, counted from when it is seen.

The runner wakes when the time since the last progress reaches the interval (`_run_watched`), not only at its RFC 6298
looks: squiddy's look comes at `SRTT + 4 RTTVAR`, thousands of seconds in, which would leave a hang unchecked until
then. With no `progress` and `gap_stop_s == stop_s` (every Stop-gate check) that wake is never before the point to
stop, so the Stop gate's behaviour is unchanged.

### The default's basis (measured)

DN-013 4.4 (factory, read 2026-12-05, line 147): "`S_gap = 2 × the longest recorded gap between progress marks` in the
category. For a gate, that is the longest recorded single test". The record that holds such gaps for this command is
squiddy's merge-round gate logs, `logs/dispatch/*.gate.log`, 2026-11-26 to 2026-12-05 (13 logs; 12 sections end
`EXIT=0`). Measured read only, by the scripts beside this file (run from the seldon checkout root with
`PYTHONPATH=. python docs/evidence/gate_record_limit/<script>`; they read `~/GitHub/squiddy`):

| Measure over the 12 passing passes | Longest | Script |
| --- | --- | --- |
| Gap between consecutive progress lines (612 gaps, each the difference of the lines' own `Ns elapsed`) | 88 s | `measure_line_gaps.py` |
| Time outside the runs' progress lines (gate_recorded `seconds` minus the run's own duration; matched by start time) | 68.6 s | `measure_outside_runs.py` |
| Span over which the progress line did not change once durations are masked (the progress the stall bound reads) | **261 s** (SQ-175, 2026-12-02) | `measure_unchanged_span.py` |

`2 × 261 s = 522 s`, rounded up to the next ten minutes, **600 s**, because 12 runs is below `min_samples` (20):
DN-013 4.5 lets so few runs loosen a limit, not tighten it, and no hand value exists to loosen. It is
`GATE_RECORD_DEFAULTS["stall_s"]`, overridable per project as `dispatch.gate_record.stall_s`. Against the hang in the
filing it stops a stalled squiddy pass about 10 minutes after its last progress instead of at 13,709 s.

**Not adopted: computing the stall interval from recorded gaps each run** (as the stop is). The round now records
`max_progress_gap_s` on its `limit_outcome` rows, which starts that record; until a category holds 20 such rows a
computed gap stop would be the same "may only loosen" rule over no hand value. A later task can read them.

## 4. Prior art, and what was verified

- **seldon SEL-095** (`seldon/core/check_limits.py`, AD-034 ADDENDUM 23): the computed limit, read here as is.
  Verified: the code read in this session (`limit_for`, `limits_for`, `nested_for`; the Stop gate reaches them at
  `stations.py` `task_check_stops` and the Stop gate's `limits_for` call).
- **seldon SEL-104** (AD-036 ADDENDUM 23, R38's `stalled_after_s`): the other stall interval seldon holds, 86,400 s
  "no measured basis". Read (its RESULT); this one departs from it by having a measured basis.
- **factory DN-013** sections 4.4 and 4.5: the gap stop and the `min_samples` rule. Verified by reading the note in
  factory's tree on 2026-12-05 (lines 145 to 156).
- **Berndt, Baltes and Bach 2024, eq. 4** and **RFC 6298**: as cited in `check_limits.CHECK_LIMIT_DEFAULTS`; not
  re-read here.
- **The watchdog / progress-timeout pattern**: Jenkins' `timeout` step with `activity: true` (the timer resets on
  build-log activity) and the Build Timeout plugin's "No Activity" strategy; GitLab CI's job `timeout` (a wall clock;
  whether GitLab has a no-output timeout of its own was the task's question).
  **Verdict: not verified against their documentation.** Each fetch (`www.jenkins.io`
  workflow-basic-steps `timeout`, `plugins.jenkins.io/build-timeout`, `docs.gitlab.com` job timeout settings) was
  refused at the tool gate: "this task's Network header says `none`". The library arm holds none of them: `seldon
  prior-art search --library "watchdog timer no output activity timeout hung job continuous integration"` on
  2026-12-05 (graph `seldon-biblio`, release `seldon_biblio_graph_20261111_sel037_2026-11-11.json` sha256
  `076422bb8382...`; shared `library`, release `library_graph_20261203_sq178_relocate_2026-12-03.json` sha256
  `c290ca440795...`): no row is Jenkins' or GitLab's (the nearest, `lesson:2026-03-17_arXiv_2602_12670`, names an
  agent "wall-clock/idle" timeout). The descriptions above are stated from memory, as the task's were. What is built
  does not rest on them: it rests on DN-013 4.4, which states the same rule (stop on no progress for an interval, not
  on the wall clock) and is verified. Where a repeated heartbeat is not activity, this departs from Jenkins'
  activity timer as remembered (any log output resets it), for the reason in section 3 item 1.

## 5. What it does not do

- It changes no project's `seldon.yaml` (squiddy's side follows the return), the Stop gate's own limits, or
  `limit_for`'s computation.
- A `stalled` pass is handled as a failed one by the round (no line covers the tip: `pass_unrecorded`); whatever the
  killed command appended to the ledger is committed as a failed run's would be, unchanged.
- A caller that passes no limit to `gate_record.run` gets the pre-SEL-144 pass (none in seldon does).

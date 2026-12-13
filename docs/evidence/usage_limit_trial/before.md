# SEL-237 Part A step 2: measured before any change

Written 2026-12-13 by the SEL-237 session, read-only over every repository. Times UTC.

## 1. The cost of a refused launch (the hypothesis's first claim)

| reading | SEL-155's fixture (SEL-147, 2026-12-05) | OODA-382 (factory `d0733a11`, 2026-12-12) |
|---|---|---|
| source | `tests/fixtures/usage_limit_stop/sel147_refused_launch.jsonl` | factory `logs/dispatch/2026-12-12_OODA-382_..._judgment.log` (27 lines) |
| the stop | `rate_limit_event` `rejected`, `seven_day` | `rate_limit_event` `rejected`, `seven_day`, `resetsAt` 1797645600, written 08:40:24.712Z |
| model turns | one assistant record, `model: <synthetic>` | one assistant record, `model: <synthetic>`, `num_turns: 1` |
| tokens billed | `usage`: input 0, output 0; `modelUsage: {}`; `total_cost_usd: 0` | `usage`: input 0, cache creation 0, cache read 0, output 0; `total_cost_usd: 0`; `duration_api_ms: 0` |
| the finish's spend | `dispatch_finished` af9df3d0 (SEL-155's RESULT) | `dispatch_finished` 302d9c0a: `spend.actual: 0` against an estimate of 150,000 |
| CLI seconds | 3.2 s (SEL-155) | 4.801 s (`wall_clock_s`); `result.duration_ms` 390 |
| claim to finish | (not recorded here) | 21.1 s: `artifact_state_changed -> accepted` 08:40:14.868Z to `worktree_kept` 08:40:35.992Z |
| records written | (not recorded here) | 10 in factory's store (`ooda382_records.json`): claim (3: accepted, updated, in_progress), `dispatch_launched`, `session_identity`, `dispatch_worktree_named`, `dispatch_finished` `usage_limit`, `artifact_updated`, `-> blocked`, `worktree_kept` |
| on disk | | one kept worktree and its branch, with no commit beyond its base |

**Reading.** A refused launch bills no token and makes no model turn: the CLI's only assistant record is its own
synthetic one, and the result's cost and API time are zero in both cases. It costs about 5 s of the CLI, about 21 s
of the pass, ten records in the store of the repository that made it, and one kept worktree with no commit. The
hypothesis's first claim holds on both records. At the starting interval (3600 s) that is at most 24 refused
launches a day on the machine, 240 records and 24 empty kept trees (each swept, once the task is redriven and
relaunched, by the pass's sweep of redriven tasks' kept trees with no commit beyond main, DISP-002).

## 2. The provider's readings on 2026-12-12 (to date his reset)

`tools/readings.py` read every `rate_limit_event` in the `logs/` of every repository under `~/GitHub` with a
`seldon.yaml` (5,178 log files modified since 2025-12-10), written between 2026-12-12T06:00Z and 2026-12-13T04:00Z:
195 events (`readings_2026-12-12.json`): 137 `allowed`, 55 `allowed_warning`, 3 `rejected`.

| written | repository | status | `seven_day` utilization | `resetsAt` |
|---|---|---|---|---|
| 07:30:42Z | squiddy | allowed | 0.59 | 2026-12-19T02:00Z |
| 07:48:20Z | squiddy | allowed_warning (the first) | 0.75 | same |
| 08:14:45Z | seldon | allowed_warning | 0.99 | same |
| **08:15:52Z** | factory (OODA-381) | **rejected** | 1 | same |
| 08:18:26Z | squiddy (SQ-214) | rejected | 1 | same |
| **08:40:24Z** | factory (OODA-382, the record) | **rejected** | 1 | same |
| *(no reading)* | | | | |
| **22:15:06Z** | seldon (DIAG-010) | **allowed** (the first not rejected) | **0.04** | **2026-12-19T02:00Z, unchanged** |
| 22:20:14Z | factory | allowed | 0.05 | same |

**There is no reading between 08:40:24Z and 22:15:06Z.** Nothing launched under the hold, so no stream was
written: the first reading that is not `rejected` is the first session after he renamed the record (22:10Z). So the
readings cannot date his reset; the notes bound it. Factory's
`docs/design/2026-12-12_FCT-23_what_this_thread_did_and_what_it_leaves.md` line 10: "He applied a reset to the plan
during the morning. At 12:15 EST the plan read 4% used." So the reset was at or before **17:15Z**, and after 08:40Z.
"During the morning" EST is 13:00Z to 17:00Z; the replay takes **17:15Z** as the latest the limit could first serve
(the bound that is on record) and says what an earlier reset changes.

Two facts the readings add, which the design rests on:

1. **The provider's `resetsAt` did not move when the plan was reset.** Before (08:40:24Z) and after (22:15:06Z) it
   names 2026-12-19T02:00:00Z; only `status` and `utilization` changed. A rule that re-read the reset time, had
   there been any reading, would still have held to 2026-12-19. Only a request tells whether the limit serves.
2. **The utilization at 22:15Z was 0.04,** the 4% of FCT-23's 17:15Z reading: the limit served nothing between them,
   which is consistent with every dispatcher holding (there was no other use) and with his reset before 17:15Z.

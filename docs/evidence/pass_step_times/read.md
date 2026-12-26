# SEL-314 step 1: a pass's steps, a finish's steps, and the record that carries their times

Read on 2026-12-26 at main `9e1a4c1e`, with SEL-313 merged.

## The record: the lock journal

`<repository>/.seldon/lock_journal.jsonl` (SEL-094). Every pass and every supervisor already appends to it when it asks for, takes and gives back a lock.
A finished step is one more row there:

    {"lock": "pass_lease", "event": "step", "request_id": "<the hold's>", "at": "<when it ended>", "step": "premise_review", "seconds": 12.3, "task": "<id>"}

- The rows of one `request_id`, up to its `released` row, add up to that row's `held_s`.
- `seconds` is the step's own time. A push inside a launch counts as `push`, not twice.
- What no step names is on the row `pass` (or `supervisor`). It is written last.
- `raised` names what a failing step raised. A step under half a millisecond writes no row.

| Record that exists | Why not that one |
|---|---|
| `dispatch_launched`, `dispatch_finished` | A pass that launches nothing writes neither. Both are written before the pass or finish is over, so the push and the release are missing |
| The lease's body | The next pass overwrites it. Each step would rewrite a file that other projects read without a lock |
| The last-pass record | The next pass overwrites it |
| One `steps` field on the `released` row | A killed pass writes no `released` row, and its finished steps would be lost |

**What it costs.** Size and rows per pass are in `first_reading.md`. The journal is not rotated, before or after this.

## The steps of a pass, from the lease to the release

Names are the functions' own, except where the second column says otherwise. The lease is taken in `dispatch._dispatch_once`.

| Order | Steps |
|---|---|
| Entry | `release_step`; `filing_lock_wait` (in `_filing_guard`); `held_to_one_lane` |
| What is in flight | `claims_in_flight`, `reap_stale`, `reap_dead_inplace` |
| Housekeeping | `sweep`, `main_run_take_in`, `sweep_stale_kept`, `sweep_scratch`, `auto_redrive`, `reconcile`, `commit_shared`, `ooda_fire`, `cadence`, `tree_state`, `unreconciled` |
| The queue | `evaluate_queue`, and inside it `tasks`, `premise_holds`, `launch_holds`, `cross_waits`, `ooda_waits`, `disk_reservation`; then `pass_alarms` |
| Work left by others | `land_kept_work`, `main_red_regate`, `record_pending`, `verdict_work`, `main_run_start`, `project_imports` |
| Before a claim | `usage_limit`, `launch_gates`, `premise_review` (one row a task, with its id) |
| The launch | `claim`; `launch`, and inside it `context_for_launch` and `worktree_wait` (up to the CLI naming its tree) |
| Anywhere | `record`, `seal`, `push`, `emit` (an event written), `store_lock_wait`, `record_outcome` |

"Lease taken to task claimed" is every row up to and including the first `claim`.

A serial pass runs the session and its finish under the same lease, so its rows go on with `session` and the finish's steps.

## The steps of a finish

A supervisor holds its worktree's lease for its whole life, so its rows are under `worktree_lease`.

| Step | What it is |
|---|---|
| `session` | The session. One row: what the holder does at each inspection is inside it |
| `finish_session` | Reading what the session left |
| `merge` | The merge round's own checks |
| `kept_hold_wait`, `merge_lock_wait` | Waiting for a kept branch's holder; waiting for the pass lease |
| `rebase`, `gate`, `gate_record`, `red_alone`, `fast_forward` | As named |
| `register_findings`, `number_merged_register` | The decision register |
| `finish_merged`, with `parts_reading`, `return`, `completion` | After the fast-forward |
| `finish_unmerged` | A finish that blocks its task |
| `emit`, `notify`, `record`, `seal`, `push`, `push_named_repos` | The record and the pushes |
| `removals`, with `sweep` and `sweep_scratch` | After the release (SEL-313), so after the `released` row |

`seldon dispatch regate` and the pass that can only promote a release (AD-037-R32) take the lease too and record no steps.

## What was measured before

- **SEL-239 and SEL-242** wrapped modules under tests on a quiet machine. A pass's entry checks cost about 0.25 s, nearly all of it the commit-gate check. That check runs
  before the lease is taken, so it is not in the 199 s. Neither left a standing record.
- **SEL-094** records the load at a launch and a finish. It says how busy the machine was, not where the time went.

## The two quoted passages, read in their place

From factory's held copy, `corpus/inbox/sre2016monitoring.html` (`factory_kg:sre2016monitoring`), with `docs/evidence/diag014/tools/held_chapter.py`.

- "White-box monitoring depends on the ability to inspect the innards of the system, such as logs or HTTP endpoints, with instrumentation." It goes on: "White-box
  monitoring therefore allows detection of imminent problems, failures masked by retries, and so forth."
- "Latency increases are often a leading indicator of saturation." It stands in the paragraph on saturation, after the advice to use indirect signals.

Both carry what the task rests on them: measure inside the pass, and expect the times to rise with the load. The same chapter says to keep the time of failed requests
apart from that of successful ones, which is why a step that raises says so on its row.

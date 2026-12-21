# SEL-271: does anything between the finish's state read and the fast-forward refuse a terminal task?

Written by Claude Code, SEL-271, 2026-12-21. Answers seldon filing `62d97b3a`
(`cc_tasks/2026-12-20_filing_from_factory_a_task_ended_while_its_merge_gate_runs_may_still_merge.md`, factory
DIAG-032 via OODA-487). Lines marked **base** are at `4aac846f` (this branch's fork, the same as the filing's
`e5ae1471` for these functions). Lines marked **now** are after this task's change.

## Answer: no. Before this task, nothing refused it, and the work landed on main

The filing's section 2 asked two things. Both are answered from the code, and the fixture shows the result
(`red.txt`: the task is withdrawn or superseded inside the round's own gate and the finish records `merged`).

### 1. Every step between the finish's read and the fast-forward

`seldon/commands/dispatch_worktree.py`, in the order the finish runs them:

| step | base line | reads the task's own state? | refuses a terminal task? |
|---|---|---|---|
| `finish_session`'s read, `graph_state = S._state_of(...)` | 1366 | yes, **once** | yes, but only for a state seen here: `finish_rule.classify_finish` step 3 (`seldon/core/finish_rule.py` 134) routes it to `session_failed`, `task_terminal: <state>` |
| `launch_hard_stops` / `launch_andon_stops` (the `task_terminal` hard stop SEL-034 writes) | 1501, 1522 | no; they read the store | only when the stop is in the store **at the finish**. `classify_finish` calls them once, before `_merge`. `stations.signal_terminal` (`seldon/core/stations.py` 1877) can write the stop later, but nothing reads it after the finish |
| the session's tool gate and Stop gate (SEL-034 Part A) | `stations.py` 1814-1897 | via the store | not here: the session has already exited, so it makes no more calls to refuse |
| `_merge` (decision 3) | 2416 | no | no |
| `_kept_hold` | 2802, its read at 2818 | **other** tasks' states only, `exclude=task_id` | no |
| the rebase, then `MR.regate_decision` and `_gate(call_site="regate")` | 2593-2623 | no | no: it runs the gate command and reads no state |
| `dedupe`, `union_bad`, the lane check, `_spec_modified` (2315), `foreign_spec_block` (2397) | 2624-2647 | no: `_spec_modified` reads the spec's registered hash, not its state | no |
| `_ensure_record` / `gate_evidence` / `_gate(call_site="merge_gate")` | 2648-2716 | no | no. This is the minutes-long window SEL-041 fell in |
| under the pass lease and the store's lock (AD-034-R43): journals, `_commit_shared`, the housekeeping rebase, `_register_findings`, `current_branch` | 2719-2762 | no | no |
| the pass lease itself (`_pass_lease` 1210, `_merge_phased` 1291) | | no | no: it holds out other passes and merges and reads no task |
| `git merge --ff-only` | **2763** | | the branch lands |

### 2. What `_finish_merged` does with a task that is already terminal

`_finish_merged` (base 3185) reads the state at 3189, **after** the fast-forward. For any state other than
`in_progress` it skips `walk_to_completed` (3205) and the Parts check (3193), then records `dispatch_finished` with
`outcome: merged` and `ok: true` (3242), notifies, sweeps the worktree (3255) and pushes (3256). So a superseded task's
work is on main and pushed. The task stays `superseded` in the graph. Nothing records that its state forbade the
landing. The fixture's red run shows this: `merged ... (attempt 1, regated=False)`, `sweep: removed
.claude/worktrees/a`.

So the filing's reading is confirmed, and step 2 of Part A does not apply. Step 3 was carried out.

## Prior art

This is a time-of-check to time-of-use race: MITRE CWE-367, "Time-of-check Time-of-use (TOCTOU) Race Condition". The
check (base 1366) and the use (base 2763) are minutes apart, with the merge gate between them. The remedy CWE-367
gives is to make the check part of the use: re-read the state at the moment of use, under the lock that serialises
the use. The fast-forward already runs under the pass lease and the store's lock (AD-034-R18, R43), so the read goes
there. Cited from the task's own Prior art line. No local copy of the CWE entry is held, so the quote **requires
verification** against cwe.mitre.org/data/definitions/367.html. Nothing here departs from that remedy.

## The change

`_terminal_before_fast_forward` (now 2421) is called at now 2795, under the pass lease and the store's lock. It runs
after every other refusal and the branch check, and immediately before `git merge --ff-only` (now 2807). It runs on
every attempt and in every caller of `_merge`: the supervisor's finish, R30's landing, the breaker's re-merge and the
regate.

- A state in `TERMINAL_TASK_STATES` (`withdrawn`, `superseded`, `rejected`, `verified`; `stations.py` 1818, the tuple
  the finish rule is given) does not merge. It goes to `_finish_unmerged` with outcome `session_failed` and
  `task_terminal: <state>`, the same route the finish rule takes for a terminal state. `graph_state_observed` is the
  state seen there, and `merge: {reason: task_terminal_before_fast_forward, task_state, attempt}` is set. The branch
  and worktree are kept (`worktree_kept`). The task is not moved: `_block` acts only on `in_progress`. The kept
  events are reconciled (or discarded on record for a terminal state), as at any kept finish.
- If the graph cannot be read there, the result is `database_unavailable` through `_finish_unreadable`, the same as
  when the finish's own read fails. It fails closed: work whose state cannot be read does not land. The automatic
  redrive answers that reason (AD-038-R2).
- `in_progress`, `blocked` and `completed` merge exactly as before.

`rejected` has no edge from `in_progress` in the ResearchTask machine (`seldon/domain/research.yaml`, `in_progress:
[completed, blocked, superseded, withdrawn]`), and `verified` comes only after `completed`. The fixture therefore
covers `withdrawn` and `superseded`, the two states that can happen here. The other two are refused by the same
tuple.

## Hypothesis, refutation and result (fixing-a-fault)

- **Predicted.** In the fixture, a task moved to `withdrawn` or `superseded` inside the round's merge gate: 2 of 2
  are not merged, the branch is not an ancestor of main, and the finish names the state. A task left `in_progress`:
  1 of 1 merges and completes. Cost: one extra graph read per merge attempt, under the lease.
- **Refuted if** either terminal case lands, or the `in_progress` control is refused.
- **Actual.** `red.txt` (pre-change code, this test file): 3 failed, 1 passed. Both terminal cases recorded
  `merged`, and the unreadable case merged too. `green.txt` (after): 24 passed. That run covers this file (4), the
  SEL-034 stop file (9) and the SEL-042 merge file (11).

## Monitoring

The one number: `dispatch_finished` records with `merge.reason == task_terminal_before_fast_forward`, in each project's
event store. Expected rate: DIAG-032 section 7 counts 4 cancels of running work in 52.6 days (2.28 per 30 days). One
of the four (SEL-041) fell in the merge window, so expect well under one a month. A row with `task_state: null` is
the fail-closed database case and is counted apart. A cancel in the merge window that still shows `outcome: merged`
with a terminal `graph_state_observed` would refute this fix.

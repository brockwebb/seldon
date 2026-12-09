# The dispatcher's architecture

**Decided by:** AD-041 (`docs/design/AD-041_the_dispatcher_is_layered_into_rules_ports_and_a_thin_pass_and_a_rule_is_tested_where_it_lives.md`),
2026-12-07. **Behaviour:** AD-034 (the dispatcher) and AD-037 (its stations); this document says where that behaviour
lives, not what it is. **State on 2026-12-07:** the target below is not yet built; section 4 says where each piece
sits today. Update section 4 as each seam lands (the plan: `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`).

## 1. The layers (dependencies point down only)

```
  command line   seldon dispatch once | status | ...        parse arguments, print; nothing else
       |
     pass        read state through the ports -> call the rules -> apply the decisions through the ports
     /   \
 rules    ports  queue | record | workspace | sessions       each: a real adapter + an in-memory stand-in,
   |        |                                                one contract test suite run against both
 records  records
```

- **Records:** plain data. A task row, the loaded configuration, the queue's state, the tree's facts, a decision
  (launch, refuse, hold, merge, block, sweep, promote), an event to append.
- **Rules:** functions from records (and the time, passed in) to decisions and the events to append. No git, file,
  database, child process or clock; no import of a port, an adapter, `subprocess`, `click` or Neo4j.
- **Ports:** four, named by purpose (AD-041-R3):
  - **queue**: tasks, claims, their states and edges (today: Neo4j through `seldon.core.artifacts` and the Cypher in
    `commands/dispatch.py`);
  - **record**: the event store and the pass's journals (today: `seldon.core.events`, the state files beside the lease);
  - **workspace**: the repository, its worktrees and the files in them, including the registers and configuration the
    pass reads (today: `git` calls in `core/dispatch.py`, `core/worktree.py`, `core/reconcile.py`, `qc.parallel_records`);
    **exists since SEL-192 (seam 3), as the pass's memory of two invariant facts:** `seldon/core/workspace_port.py`.
    Inside `pass_scope()`, which `dispatch once` opens around its whole pass, a path's git common directory
    (`worktree.primary_checkout`) and top level (`hooks.toplevel`) are asked of git once per path. Outside a pass every
    asking goes to git as before. Only questions whose answer is fixed while the path exists may be remembered. State
    questions (`status`, `rev-parse HEAD`) are not, because Part A saw their answers move with no git write in between
    (`docs/evidence/sel192/repeats.md`). There is no stand-in yet. Tests:
    `tests/test_sel192_a_pass_asks_a_paths_repository_once.py`.
  - **sessions**: start, watch, stop and probe child processes (today: `_run`, the gate runner, `controls.try_limits`).
    **Exists since SEL-184 (seam 1), one operation wide:** `seldon/core/sessions_port.py`, `Sessions.try_limits`.
    The real adapter is `controls.try_limits` (a child per plant); the stand-in runs the same plants through the
    same tool gate in process and falls back to a real child for any hook line that is not this interpreter's
    own `seldon dispatch tool-gate`. The pass receives it from `sessions_port.for_project(project_dir)`, which
    answers the real adapter unless a test named the project with `use_stand_in` (only the scaffold and
    `tests/test_dispatch_launch.py`'s fixture do; `make_project(real_probe=True)` keeps the real one). No
    environment variable selects it. Contract tests:
    `tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py`.
  The clock is not a port: the pass reads it once and passes it.
- **The pass:** `_pass`, `dispatch_once`, `_merge`, `finish_session`, each shrunk to read, decide, apply.
- **The command line:** the `click` group.

## 2. The stages of a pass and their rule modules

| stage | what it decides | rule today | seam |
|---|---|---|---|
| pass entry | refuse before anything (API key, disabled, STOP, lease) | `api_key_present` (pure); the rest inline in `dispatch_once` :1008-1080 | 11 |
| eligibility | the criteria c1-c18 and the static checks | `static_checks`, `parse_*`, most of `evaluate` (`core/dispatch.py`; `evaluate` reads git for c1, c11, c12) | 9 |
| launch planning | which candidates launch now, in what order, and why the rest wait | `plan_launches`, `touches_overlap`, `fifo`, `finished_first`, `optimistic.redrive_first` (pure) | 4 (first rule seam) |
| launch | the session's command line and environment | inline in `_run` :3209-3214 and `_launch_cmd` | 12 |
| finish classification | merged, blocked, kept, interrupted, hard-stopped | `core/finish_rule.py` (`classify_finish`, `is_green`; pure, the hard stops, andon and interruption reading asked as readers only when the cascade reaches them) beside `interruption.classify` (pure); `finish_session` gathers the facts and applies the outcome | 7 (landed, SEL-205) |
| gate plan and record | which tests run and what record a merge needs | `gate_plan`, `gate_budget` (mostly pure); `core/gate_record_rule.py` (`coverage_decision`, `must_run`, `without_running`, `after_running`); `_ensure_record` gathers and applies | 6 (landed, SEL-196) |
| merge decision | regate, union check, merge or block | `core/merge_rule.py` (`regate_decision`, `housekeeping_only`, `check_union_text`, `union_verdict`; pure); `_merge` gathers and applies | 5 (landed, SEL-195) |
| sweep and reconcile | which paths the pass commits, and when it may | `reconcile.classify` (reads file text and mtimes) and `_reconcile`'s preconditions | 10 |
| standing conditions and streaks | record a condition once; alarm once per streak | `advance_stuck`, `advance_held` (pure); `_stop_already_observed`, `_lease_acquisition_already_refused` (read the store) | 11 |
| controls and limits | does the launch line hold; refuse launches if not | `controls.refusal`, `spend_control` (pure); `_controls_gate`'s state decision inline; the probe reached through the sessions port (SEL-184) | 1 (landed: the probe through the sessions port) |
| release and promotion | which release runs | `release_view`, inline in `_promote_release` | later |
| check-in | the session's milestones and stops | `core/stations.py` (`inspect` and others) | later |

## 3. Where each kind of test lives (AD-041-R5)

| test | layer | runs in | example |
|---|---|---|---|
| a rule's claim | rules | one process, no fixture, under 0.5 s | `tests/test_dispatch_concurrency.py` (50 tests, 0.0 s); `docs/evidence/sel183/trial/test_sel183_trial.py` |
| an adapter's claim | ports | the real thing (git, Neo4j, a child) and the stand-in, same contract tests | the lease's flock (`test_a_second_pass_refuses_on_the_lease_and_exits_zero`) |
| a wiring claim | the pass | the scaffold, one or two per stage, real adapters or stand-ins where another test of the stage already holds the real one | `test_a_clean_task_is_claimed_launched_and_finished` |

## 4. Where each module sits today, and its seam

| module | lines | today | target |
|---|---:|---|---|
| `seldon/core/dispatch.py` | 3,604 | rules (eligibility, planning, streaks) mixed with workspace reads (`tree_state`, `is_tracked`, `disk_state`, `worktree_state`) and the lease | rules split by stage; git reads move behind the workspace port (seams 3, 9) |
| `seldon/commands/dispatch.py` | 4,042 | the command line, the pass (`_pass`, `dispatch_once`), launch (`_run`), controls gate, standing conditions, status | command line + thin pass; decisions to rule modules (seams 1, 11, 12) |
| `seldon/commands/dispatch_worktree.py` | 3,878 | the worktree pass, `finish_session`, `_merge`, supervisors | thin pass; finish and merge decisions to rules (seams 5, 7) |
| `seldon/core/reconcile.py` | 579 | `classify` (near-rule) + commits | rule + workspace (seam 10) |
| `seldon/core/controls.py` | 1,447 | guard rules (pure) + `try_limits` (children), reached by the pass through `core/sessions_port.py` (seam 1, landed) | rules + sessions port |
| `seldon/core/qc.py` | 499 | parallel opt-in rules + register reads | rules + workspace port (seam 8) |
| `seldon/core/interruption.py` | 353 | the interruption reading's rule (pure), read by `core/finish_rule.py` through `finish_session` | rules (seam 7, landed) |
| `seldon/core/gate_plan.py`, `gate_budget.py`, `gate_record.py` | 1,155 / 409 / 354 | gate rules, mostly pure | rules (seam 6) |
| `seldon/core/optimistic.py` | 389 | `KeptHold`, `redrive_first` (pure, clock injected) | rules (seam 4) |
| `seldon/core/worktree.py` | 426 | union check (pure) + git | rule + workspace (seam 5) |
| `seldon/core/events.py` | 881 | the store | record port's real adapter |
| `seldon/core/stations.py` | 2,813 | check-in rules + reads | later |
| `tests/dispatch_scaffold.py` | 390 | builds a git project with hooks and an origin | the whole-pass fixture, built once and copied (seam 2), given stand-ins per seam |

## 5. The two sensors (AD-041-R6)

Reported at the gate, never refusing: (a) the new tests in a merge that enter through the scaffold, each named; (b) any
rule module that imports an adapter or an effect module, by module and import. The plan builds (a) with seam 4 and (b)
with seam 5, the first seams that move tests to a rule module and create one.

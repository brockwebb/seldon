# AD-034 ADDENDUM 66: a merge gate runs under main's settings now

**Date:** 2026-12-27. **Status:** Accepted. Decided in the task that builds it, SEL-352
(`cc_tasks/2026-12-27_SEL-352_filing_b37cb90b_is_answered_a_merge_gate_runs_under_main_s_settings_at.md`), from factory's filing
`b37cb90b`. The operator may override it afterwards.
**Adds:** AD-034-R79.
**Reads, does not amend:** AD-034-R26 (nothing merges without a gate that passed); AD-034-R10 (kept work is re-gated in place);
AD-037-R26 (which code a supervisor runs for its whole life); AD-038-R11 (the dispatch block).
**Code:** `seldon/commands/dispatch_worktree.py` (`gate_settings_at`, `_merge`, `sweep_at_finish`); `seldon/core/gate_plan.py`
(`GATE_SETTINGS`, `with_gate_settings`, `record_payload`).
**Tests:** `tests/test_a_merge_gate_runs_under_mains_settings_now.py`.
**Evidence:** `docs/evidence/gate_settings_at_start/count.md`.

## 1. What was wrong

A supervisor loads the project's dispatch settings when it starts and keeps them. When its session ends, hours later, the branch is
moved onto the newest main and gated. So the tree was new and the settings were old.

On 2026-12-25 arnold put a wait inside its tests and raised `gate_timeout_s` from 1800 to 5400 in one commit. ARN-008 had been launched
26 seconds before. Its gate ran the new tests under the old limit and was ended at 1,800 seconds with no failed test.

## 2. Prior art

### Internal

- A merge queue tests the change as it will land, on the current main (AD-034 section "Prior art"; ADDENDUM 08 section 2, on the "not
  rocket science" rule). *Followed*: a gate's settings are tracked in the same commit as the tests they were written for, so they
  belong to the tree under test.
- `_config_at` (SEL-033) reads `seldon.yaml` from the tree a step acts on. *Followed*, for the gate.
- AD-037-R26 (SEL-114) fixes a supervisor's code for its whole life. *Not touched*: the settings are read again by the same code.
- saved receipt: 717429365ca87715

### External

The question was how a published merge queue chooses the configuration a queued change is tested under. The machine's held sources do not
answer it:

- The graph searches found one held work that describes merge queues, `juloori2025ci`: "GitHub's Merge Queue [3] and GitLab's Merge
  Train [4] both operate by sequentially testing each change before merging." The row says nothing of the configuration.
- A text search of factory's held readmes and pages for Zuul, bors, merge queues and `merge_group` found one line, a row in the Gas Town
  readme ("Merge queue processor").
- No outside search was made (`Network: none`). What Zuul or GitHub do here is not claimed: requires verification.
- saved receipt: 0d1938f61e387f0b
- saved receipt: 3d34b9061d075099

## 3. The ruling

**AD-034-R79.** A merge round's gate, its re-gate and its declared pass record run under the gate settings that `seldon.yaml` holds on the main the branch is rebased onto, read at each attempt and never from the branch. These are `gate_command`, `gate_timeout_s`, `dispatch.gate`, `dispatch.gate_record` and `stations.interpreter`. Every other dispatch setting stays as the process loaded it. When main's settings do not load, the gate runs under the copy the process loaded, and its own result decides. The gate's record names each setting that differs from that copy, with both values, or why main's did not load, and says nothing when none differs.

## 4. What follows from it

**Read again.**

| Setting | Why |
|---|---|
| `gate_command`, `dispatch.gate`, `dispatch.gate_record` | They say what runs. They are validated together, so they are taken together. |
| `gate_timeout_s` | It says for how long, and depends on what runs. |
| `stations.interpreter` | It says which python the command's words name. A commit that changes the command and the python would otherwise be gated under half of each. |

**Not read again.**

| Setting | Why it stays |
|---|---|
| `lease_file`, `lease_dir`, `log_dir`, `stop_file` | The process holds these files open or has told others where they are. Moved, two processes would hold two locks. |
| `max_parallel`, `one_at_a_time`, `resources`, `coordination_lane` | They were decided when the task was launched beside others. |
| The model, `permission_mode`, `allow`, `session_env_*` | The session has already run with them. |
| `branch`, `merge_attempts`, `merge_lock_timeout_s`, `kept_hold_s`, `union_unique_key`, `shared_paths`, `protected_paths` | They are the rules of the round, not of the gate. One round keeps one set of them. |
| `evidence_commands`, the stations' ceilings and `check_timeout_s` | They judge the session's own checks, which ran under them. |
| `worktree_links`, `red_shared_window_s` | The links were made at the launch. The window only names a red's class and passes nothing. |

- **A branch that changes `seldon.yaml`** is gated under main's settings, as before. Its own count from its merge on.
- **When main's settings do not load, the gate runs under the session's copy, not a block.** That copy did load, and it was main's when the
  session started. The gate still runs, so nothing passes by default. A block would hold finished work for a fault it did not cause, until
  a person came. Seldon meets this by its own merges: a supervisor runs one release for its whole life (AD-037-R26), and main's
  `seldon.yaml` can gain a key only newer code knows. The cost is that the gate may be older than the tree, which is what every such gate was before; the record says so.
- **The merge then finishes.** The sweep after it reads main's file again, and an error there kept the merge from being pushed. The sweep is
  now left to the next pass.
- **"The session started with"** is the copy of the process that merges. For a supervisor that is the session's launch. A pass that
  merges kept work loaded its own when it started.
- **A change that lands while a gate runs** does not reach that gate. If it moves main, the round makes another attempt under the new
  settings. That attempt gates again only where it did before: when main changed a file the branch changed.
- **Under `gate_record.at: merge`** there is no `gate_run`, so `gate_recorded` carries the difference.

## 5. What to watch

`gate_settings` on `gate_run` and `gate_recorded`: a row with `moved` is a gate this rule changed. Before the change, by
`docs/evidence/gate_settings_at_start/count.py`, 3 of 290 merge gates since 2026-12-11 met the gap, and one was ended by it. Expected
after the release: rows at about that rate, and none ended by a limit that main had already raised. A gate ended so refutes the rule.

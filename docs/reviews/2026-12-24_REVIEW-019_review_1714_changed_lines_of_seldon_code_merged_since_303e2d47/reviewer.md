# Adversarial review: `/tmp/seldon_span_k4/change.diff`

**Method and limits**
- Lines are cited as they stand in the worktree at `f4c092ea`.
- I did not run the suite, as instructed, so no pass or fail count is claimed. `ruff` is not on PATH and does not appear in `pyproject.toml`.
- Probes ran against scratch repositories in temporary directories, with pytest 9.0.2. Findings marked "Probed" were executed; the rest were read from the code.

## What the removed or changed guards protected

| Removed or changed | What it guarded | What guards it now |
|---|---|---|
| R32's "goes full" on an unmatched path, config, lock, `conftest.py` or stale table | An unjudged change could not merge on part of the suite | By ruling (AD-034 ADDENDUM 51) nothing before the merge. `owed` is set at `seldon/core/gate_plan.py:1224`, and main's run is brought forward by `owed_landings` and `scheduled_due`. |
| `unplanned` returning the full tier | Also covered `**Gate:** full` and R39's red-main closure when planning fails | **Nothing** (L1-1) |
| `_scheduled_hold_gate`, `launch_hold`, `scheduled_hold` | Emptied the lanes so main's run could start | No longer needed. Main's run is a child beside the queue (AD-034 ADDENDUM 53), and table age triggers nothing (ADDENDUM 54). |
| "budget needs coverage_map" and "coverage_map needs slices" refusals | Every file had a cost, and the table was read | `Costs` (`gate_budget.py`) supplies a cost without a table. The planner reads a table without slices. |
| Always-run status of files outside the table, `must_run`, and files not run within We | These ran whatever they cost | They run inside the budget only (`gate_budget.py:352`). What is left out goes into `owed`. See L2-2. |
| `table_from_checkpoint` refusing any bad row | A holed table never replaced a good one | Only the "no good row at all" refusal (`gate_reach.py:1508`). See L2-2. |
| `deferred_full_tier` for every deferral | A deferred gate had to be answered by a full pass | The header's request still needs a full pass. Other deferrals reject `stop_gate` and `kept_regate` evidence (`dispatch_worktree.py:2213`). |
| `latest_open`, `dated_wait_until`, `block_moves_itself` | Kept a return from queuing behind a task that cannot move | No longer needed: a return waits only on its producer and its section's `After`. |
| The ban on `After` in a consumer section | The writer owned the order | `section_refusal` parses it and `after_refusal` resolves local refs. Cross-project refs are left to registration. |
| `NOT_FAILING` widened with `EARLIER_RULE` | A receipt had to match today's search | One earlier-rule search must return every cited row. |
| Unconditional `blocked -> in_progress` and claim writes | Nothing | Tightened: compare-and-set in `commit_writes`. Incomplete, see L2-1. |

## Lens 1: Scope and invariants

**Where each main invariant is enforced**
- A merge needs a gate that ran: `gate_evidence` (`dispatch_worktree.py:2191`), and `_unbounded` when no test file is found.
- A task that has moved is not claimed, reopened or redriven: `commit_writes(expect=...)`, used at `dispatch.py:4346`, `dispatch_worktree.py:1050` and `redrive.py:177`.
- A filing has an address: `filing.py:216`, only partly (L2-3).
- Red main closes merges: `plan(closure=...)`, but not when planning fails (L1-1).

- **ID:** L1-1
- **Severity:** minor (the trigger is a git failure during planning, but the fallback fails open)
- **Location:** `seldon/commands/dispatch_worktree.py:2452`; `seldon/core/gate_plan.py:1443`
- **Evidence:**
```
except GP.GateConfigError as exc:
    plan = GP.unplanned(wt, base, str(exc), branch, gcfg=gcfg, events=events, primary=project_dir)
```
`text`, `full` and `closure` are all in scope and none is passed. Probed with a task headed `**Gate:** full` and a three-day-old red scheduled run naming `tests/test_07.py`:
```
header full, planned: full requested: **Gate:** full
unplanned: scoped bounded: plan_failed ... 14 red file run: False   main_red recorded: False
```
- **Why it matters:** The old fallback ran the whole suite, which satisfied both the header's request and R39. Now a failed plan drops both. Amendment 51.1 keeps the full tier for a header request, and 51.5 says files from main's red run always run. `closure_admits` accepts any `merge_gate` evidence, so nothing later catches it. `owes_full` catches the header case only when the Stop gate recorded a deferral that began `requested`.
- **Fix:** Pass `task_text`, `full` and `closure` to `unplanned`. Return the full tier when either request holds. Otherwise add the red run's failed files under `always.main_red` and record `main_red`, using one helper shared with `plan`.

## Lens 2: Correctness

- **ID:** L2-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:4380`; `seldon/commands/dispatch_worktree.py:3761-3775`; `seldon/core/artifacts.py:973-979`
- **Evidence:**
```
state = S._state_of(driver, database, task_id)
...
S._emit(project_dir, session_id, D.EVENT_FINISHED, record)
S._block(..., task_id, state, ...)      # transition_task(current_state="in_progress",
                                        #   new_state="blocked") with no compare=True
```
- **Why it matters:** The REVIEW-018 F-01 race remains on the finish path. The state is read, then `_emit` may wait up to `lock_wait_s` for the store lock, then `blocked` is written. A withdrawal landing in between is overwritten. `blocked` is also the state that redrive, regate and the re-merge paths act on, so withdrawn work can become eligible again.
  - The mirror race is also open. An operator's withdrawal that read `accepted` just before the claim is written over `in_progress`. `signal_terminal` is then skipped, because it tests the caller's stale `current_state`, and the session runs on.
- **Fix:** Pass `compare=True` in `_block` and, on `StateMoved`, print it and leave the state alone. In `transition_task`, use compare for operator transitions too, re-read and re-plan on `StateMoved`, and signal from the state actually replaced.

- **ID:** L2-2
- **Severity:** major
- **Location:** `seldon/core/gate_reach.py:1481-1483`, `1508`; `seldon/core/gate_budget.py:352`
- **Evidence:**
```
The planner runs every test file the table does not hold, so each costs one
test file's run per gate and hides nothing; that is why no limit is set on how many.
...
if not kept and len(bad) == len(ran):   # the only refusal
---
FIRST_IN_BUDGET = ((MUST_RUN,), ("not_in_table", "new"), ("not_run_within_we",))
```
- **Why it matters:** ADDENDUM 50 set no limit because a left-out file always ran. ADDENDUM 51 then put those files inside the budget, where a shuffled order may drop them. A whole recording in which most rows are refused (a database outage partway through, say) now replaces a good table with a nearly empty one. Code changes then select almost nothing by reach. ADDENDUM 50 rejected a limit because a stale table meant running the whole suite. That is no longer true, since a stale table still selects.
- **Fix:** On a whole drawing, keep the previous table when refused rows cost more than the budget can hold, and report `not_recorded` with the count. Alternatively, select by `held_reach` for refused files whose test and code are unchanged. Correct the docstring either way.

- **ID:** L2-3
- **Severity:** major
- **Location:** `seldon/core/filing.py:207-222`; `seldon/core/returns.py`, `_resolve_one`
- **Evidence:** Probed `repository_named`:
```
'the operator'                 -> 'the'
'a Claude thread in hazbrief'  -> 'a'
'unknown'                      -> 'unknown'
'N/A'                          -> 'N'
```
`_resolve_one` then refuses any correction: `if filed_by and to and to != filed_by: raise ValueError(...)`.
- **Why it matters:** The new gate accepts any first word. A prose value registers as `filed_by: the`, which resolves to no project. The registered header may not be edited, and `--to` and `**Return to:**` are both refused because they differ from `the`. An absent line now has a remedy, but a wrong one leaves the answer undeliverable. That is worse than the case R66 fixes.
- **Fix:** At registration, resolve the name with `cross_project.project_root` and refuse one that does not resolve, naming the value read. In `_resolve_one`, let `to` win when the recorded `filed_by` resolves to no project.

- **ID:** L2-4
- **Severity:** major
- **Location:** `seldon/core/gate_plan.py:132-172` (`derive_test_command`)
- **Evidence:** Probed:
```
pytest tests/ --cov=src --cov-fail-under=80 -q -> 'pytest {tests} --cov=src --cov-fail-under=80 -q'
pytest tests/ -q --ignore=tests/live           -> 'pytest {tests} -q --ignore=tests/live'

pytest tests/          --cov=src --cov-fail-under=90 -> exit 0 (100%)
pytest tests/test_a.py --cov=src --cov-fail-under=90 -> exit 1 (67%), 1 passed

pytest tests/ --ignore=tests/live              -> 1 passed
pytest tests/live/test_l.py --ignore=tests/live -> LIVE RAN, 1 failed
```
A default plan over a repository with the `--ignore` command did select `tests/live/test_live.py`.
- **Why it matters:** The docstring says anything that leaves a doubt is not derived, but suite-wide options are kept. With a coverage floor, a bounded gate can fail with every test passing, which blocks merges. With `--ignore`, pytest does not apply the option to a file named explicitly. The gate then runs tests the project excluded, which may be live, paid or destructive. Projects get this with nothing declared.
- **Fix:** Refuse derivation, with a reason recorded in `unbounded`, for `--cov-fail-under`, `--ignore`, `--ignore-glob`, `--deselect`, `--lf`, `--ff` and `--sw`. Or parse the `--ignore` forms and remove those paths from `test_globs` matches and from `_suite`.

## Lens 3: Security and egress

The changed code adds no network call, no secret handling and no new dependency. Selected test paths are shell-quoted in `_steps`, and derived roots are limited to a safe character set. The one exposure is L2-4: tests excluded by `--ignore` can run in a merge gate with the gate's environment.

## Lens 4: Tests

- **ID:** L4-1
- **Severity:** minor
- **Location:** `tests/test_no_merge_gate_falls_back_to_the_whole_suite.py:208`, `:370-385`
- **Evidence:** The `unplanned` test calls it with no closure and no header, and asserts only that the plan is scoped and smaller than the suite. The derivation cases use `-q`, `-n` and `-p` as options, plus commands that are refused. None carries a coverage floor or `--ignore`.
- **Why it matters:** The tests confirm the new fallback without asking what the old one also protected, so L1-1 and L2-4 pass unnoticed.
- **Fix:** Add the cases listed under "What the suite should add".

- **ID:** L4-2
- **Severity:** minor
- **Location:** `tests/test_review018_a_withdrawal_is_never_written_over.py:37-96`
- **Evidence:** The file covers the claim, the kept-work regate, the redrive, and `last_state`'s reading. It has no case for a withdrawal between the finish's state read and `_block`.
- **Why it matters:** The file name says a withdrawal is never written over, and the finish path still does it (L2-1).
- **Fix:** Add a finish case that withdraws the task during `_emit`, and a withdrawal case that races the claim and expects the `task_terminal` signal.

## Lens 5: Provenance and evidence

No separate finding. `owed`, `unbounded`, `refused_rows`, `segment_rule`, `graphs_refused` and `addenda_not_given` are each recorded on the event a reader would use. A failed addenda reading is recorded as null with its error, not as an empty list. The gap is in L1-1: a plan that failed while main was red leaves no `main_red` on its record.

## Lens 6: Adopter readiness

- **ID:** L6-1
- **Severity:** minor
- **Location:** `README.md`, "Current State", the standing dispatcher
- **Evidence:** "It runs the project's gate, merges on green and completes the task." The README never mentions a bounded gate, `owed`, or the scheduled whole run.
- **Why it matters:** An adopter who declares only `gate_command: pytest tests/` will read this as the whole suite passing before each merge. The default is 250 test-seconds of chosen files, with the rest found later on main.
- **Fix:** State the default, where the rest runs, how to ask for the whole suite (`**Gate:** full`), and that `seldon/core/gate_defaults.yaml` holds the values.

- **ID:** L6-2
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:1296`; also `seldon/core/dispatch.py:1593`, `seldon/core/gate_plan.py:82-83`, `:1039`, `:1152`, `seldon/core/gate_reach.py:97`, `:214`, `:266`
- **Evidence:**
```
click.echo("  full gate    : no schedule (no slices declared; every gate this project runs is full)")
```
- **Why it matters:** `no_schedule` now means the gate is unbounded, not that slices are missing, so `seldon dispatch status` gives the operator the wrong cause and remedy. The other lines still say a cause "makes the gate full" or that an unheld file "always runs".
- **Fix:** Print `gcfg["unbounded"]` in the status line and correct the listed comments in the same change.

## Lens 7: Brittleness

- **ID:** L7-1
- **Severity:** note
- **Location:** `seldon/core/artifacts.py:99`, `:958-973`
- **Evidence:** `compare: bool = False`. State safety is opt-in per call site, and REVIEW-017 and REVIEW-018 each fixed the sites then known.
- **Why it matters:** The root cause is that a transition carries an assumed `from_state` that the write does not check. Each review finds the next unguarded caller (L2-1). The known pattern is optimistic concurrency at the write boundary, for every writer.
- **Fix:** Make the comparison the default in `transition_task` and `walk_to_completed`. Make an exception explicit and give it a reason.

## Lens 8: Configuration keys

- **ID:** L8-1
- **Severity:** note
- **Location:** `seldon.yaml:493`; `seldon/core/gate_reach.py:53`, `:137`
- **Evidence:** `max_age_s: 172800`, with the comment "Read by no code since SEL-297". The loader validates it and nothing uses it.
- **Why it matters:** It looks like an active staleness limit, and the check it set is gone. The comment is honest and gives a rollback reason, but no removal date.
- **Fix:** File a task to delete the key and its loader branch once no release before SEL-297 can be rolled back to.

- **ID:** L8-2
- **Severity:** minor
- **Location:** `seldon/core/gate_budget.py`, `load_config`; `seldon/core/gate_plan.py`, `load_gate_config`
- **Evidence:** Probed `{"budget": {"seconds": 500}}`:
```
dispatch.gate.budget: unknown key(s) [], missing key(s) ['failure_window_s',
'execution_window_s', 'recent_window_s', 'min_points']
```
- **Why it matters:** Amendment 51.2 and the comment adoption writes both say every key has a default and a declared one wins. The merge is shallow, so changing the one value a project is likeliest to tune is refused until it copies four others. Those copies then stop following the defaults.
- **Fix:** Merge a declared budget mapping over `DEFAULTS["budget"]` before validation, and keep the unknown-key refusal.

I found no other declared key in `gate_defaults.yaml` that no code reads.

## Synthesis

**Executive summary**
1. The central change replaces whole-suite merge gates with bounded ones. It is ruled, recorded in `owed`, and backed by main's scheduled run.
2. I found no blocker. There are four major findings, all in edge paths of new or changed code.
3. The compare-and-set fix covers claim, reopen and redrive, but not the finish path's `_block`.
4. That gap can turn withdrawn work into `blocked`, which the machine may pick up again.
5. ADDENDUM 50's "no limit on refused rows" lost its justification when ADDENDUM 51 budgeted those files.
6. The filing-address gate accepts any word, and a wrong one cannot be corrected through the documented remedies.
7. Deriving a test command keeps options that are only valid for a whole-suite run. Both failure modes were reproduced.
8. When planning fails, the fallback drops the header's request for a full gate and R39's red-main files.
9. The launch hold and the old return-ordering code were removed cleanly, with later code covering their purpose.
10. The README and the status line still describe the old gate.

**Fix first**
1. L2-1: compare-and-set on `_block`, and the signal on a raced withdrawal.
2. L2-4: refuse or handle suite-wide pytest options in `derive_test_command`.
3. L2-3: resolve `**Filed by:**` at registration, and allow a correction when it does not resolve.

**What the suite should add**
- A withdrawal between the finish's state read and `_block`, and one racing the claim.
- `derive_test_command` with `--cov-fail-under`, `--ignore` and `--deselect`.
- A failed plan with `**Gate:** full`, and one under a red main older than `failure_window_s`.
- A whole recording with all but one row refused over a good previous table.
- A filing whose `**Filed by:**` value is prose, taken through to its return.
- A budget block that declares only `seconds`.

**Verdict:** The repository largely does what its notes claim for this span. Merges still need a gate that ran, unjudged changes are named and owed to main, and the new records are honest about what was not read. Two claims do not fully hold. "A pass's move of a task's state is a compare-and-set" is true only for moves towards work, so the README's guarantee of a consistent, re-dispatchable state has a gap at the finish. "A project gets the selection with nothing declared" is unsafe for gate commands that carry coverage floors or ignored paths. Both have small, well-defined fixes, and neither calls the design into question.

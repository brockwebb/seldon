# Review of /tmp/kv_delta_c/part1.diff (SEL-068 to SEL-070 delta), seldon worktree at 46a4727

**What I ran:**
- **Test suite:** not run, as the launching session told me; it runs the suite itself.
- **Lint:** `ruff` is not installed. `python -m pyflakes` over the nine changed modules reports:
  - two unused imports, `seldon/commands/dispatch.py:2958` and `:2960`;
  - `_parse_ts` defined twice, `seldon/core/stations.py:953` and `:1571`, and `seldon/core/dispatch.py:2039` and `:2603`. Both duplicates were there before this diff. In stations.py the second, None-returning definition replaces the raising one for every caller.
- **Probes:** read-only `python -I -c` calls against `evidential_check`, `controls.refusal`, `desktop_commit._deletable` and `reconcile.desktop_quiet_s`, plus scratch directories under `/tmp/kvprobe`.
- **Subagents:** none, as instructed. I ran the eight lenses in turn myself.

## Guard ledger: every removed or changed guard line in the diff

| Removed or changed line | What it guarded | What guards it in the snapshot |
|---|---|---|
| `dispatch.py` `_premise_wait(...); return review` (was unconditional) | A waiting launch premise never became an Issue. | Still guarded while the wait is young: `seldon/commands/dispatch.py:2790`. Once `premise_wait_timeout_s` passes it becomes `wait_expired`, which is the intended change. |
| `_terminate_orphaned_session`: `supervising`, `isinstance(pgid,int)`, `pgid != os.getpgrp()` | Which groups may receive SIGTERM. | Kept for each group: `seldon/commands/dispatch_worktree.py:516-518`. The second group, `session_pgid`, is never cleared after the session exits (L2-3). |
| `evidential_check`: `if not task_rel: return True` and the 3-word `test -f <RESULT>` rule | What counts as merge evidence. | Generalised at `dispatch_worktree.py:1025-1076`. It models a shell that the check runner does not use (L2-1). |
| `plan_launches`: `held + lane_held` in the lane-candidate overlap test | Two lane tasks overlapping on the lane's `writes`. | Nothing stops lane-vs-lane overlap now; only `slots` bounds it (`seldon/core/dispatch.py:684`). Lane against non-lane is still guarded at `:713`. This is deliberate (F-05); the cost is in L7-3. |
| `completion_gate`: `held = current_state == "blocked"` (unconditional) | R41 for any blocked task. | Now only for tasks that have a `dispatch_launched` (`seldon/core/completion_gate.py:71`). A task that was never launched has no branch to gate, so this is acceptable. Note that `read_events` skips malformed lines, so one corrupt launch line un-holds a task. |
| `guard`: `if by == "merge": return {}` | Nothing; any in-process caller passing `by: merge` got through. | Now requires any truthy `evidence.source` (`completion_gate.py:170-184`). The source is not checked against a record (L3-5). |
| `controls.command_paths` (the `start` flag rewritten as `simple_commands`) | Which word is a `cd` target. | Same behaviour at `seldon/core/controls.py:185-228`. The old `cd -P`/`cd --`/`pushd` gap carries over (L3-2). |
| `try_limits`: `failed = [... refused is False]` | Any plant that went through was a failure. | Now excludes `known_gap` rows (`controls.py:595`). Correct for the two listed gaps; it does not cover unlisted gaps (L3-1). |
| `desktop_commit` deletion path (was any tracked path under the roots) | Deleting governed files. | Much stronger now: `seldon/core/desktop_commit.py:487-509`, `:618`. |
| `is_wait_premise` (was any statement match) | Releasing c13's hold. | Now `outcome == "false"` only (`seldon/core/stations.py:1676`). |
| `_run_check` timeout (was `fail`, so `false`, so a wait) | Slow premises. | Now `unrunnable` (`stations.py:1597`), which files an Issue and holds the task (L7-4). |
| `stations_live()["worktree"]: False` | Parallel dispatch's R9 liveness. | Now an identity test on a module constant (`stations.py:1910`; L4-3). |
| `maybe_run` merged `except (ScheduledBusy, GateConfigError)` | Config errors printed to stderr only. | Split; a config error now feeds the stuck streak (`seldon/commands/dispatch_gate.py:206-208`). |
| `launch_andon_stops` branch-store read (was every line) | Which branch events count as stops. | Filtered by shape and time at `dispatch_worktree.py:1000`. The session controls every field it checks (L3-4). |

---

## Lens 1 — Scope and invariants

- **ID:** L1-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:1022-1076`, `seldon/core/stations.py:681-690`
- **Evidence:** `check_argv` runs `argv = shlex.split(command)` with no shell. `evidential_check` splits on `_LIST_OPERATORS = ("&&", "||", ";", "|", "&")` as if a shell ran the command.
- **Why it matters:** AD-034-R26 says nothing merges without evidence that could have failed. The classifier that enforces this reasons about shell semantics the runner never uses, so it does not enforce the invariant in either direction (see L2-1).
- **Fix:** Classify by the argv `check_argv` will execute. Either the first word is `sh`/`bash -c` and the inner string is parsed, or operators are literal argv. Better still, run checks under one declared shell (`bash -o pipefail -c`) and classify that same string.

- **ID:** L1-2
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:1934-1937`
- **Evidence:** `counted = sum(1 for c in checks if W.evidential_check(...))`. `outcome` is never consulted. Meanwhile `stations.stop_gate` says "A check that could not run (`unrunnable`) never blocks".
- **Why it matters:** A Stop gate whose only check was `unrunnable` (for example a named test file the branch lacks; `run_station_check` at `stations.py:933-944`) has verdict `pass` and `checks_evidential >= 1`. `gate_evidence` then merges on `stop_gate` evidence from a check that never ran. This predates the diff, but the diff rewrote this line and left the gap.
- **Fix:** Count only checks with `outcome == "pass"` and an evidential command.

- **ID:** L1-3
- **Severity:** note
- **Location:** `README.md:113-124`
- **Evidence:** "Phase A (active)… Phase D (future): Neo4j for production scale. Parallel agent dispatch."
- **Why it matters:** The scope statement contradicts the code: Neo4j is mandatory and parallel dispatch ships. Invariants cannot be checked against a scope note that describes a different system.
- **Fix:** Rewrite "Current State" from `seldon go` output and the live AD list.

## Lens 2 — Correctness

- **ID:** L2-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:1073-1076`
- **Evidence (probe, with seldon.yaml's patterns declared):**
  ```
  'true && pytest tests/'              True   # runs /usr/bin/true with args: always exits 0
  'echo ok && seldon verify'           True   # runs echo
  'bash -c "pytest tests | tail -1"'   True   # real shell; exit code is tail's
  'grep -q pytest cc_tasks/..._RESULT.md' True # pattern matched anywhere in the string
  'seldon gate plan' / 'pytest --version' / 'seldon verify --help'  True
  'true\npytest'                       False  # newline is a separator here, not handled
  ```
- **Why it matters:**
  - Every one of these is a check that cannot fail, yet it counts as merge evidence.
  - The declared patterns are `re.search` over the whole string, so any mention of `pytest` in a path or a grep needle qualifies. That contradicts the seldon.yaml comment that "a `grep -q`… is a reading for the session" (`seldon.yaml:232-234`).
- **Fix:**
  - Match the patterns against the resolved program and subcommand (`check_argv(command)[0:3]`), not the raw text.
  - Treat a first word in `_CONSTANT_PROGRAMS` as constant whatever follows (argv semantics).
  - Parse `sh -c`/`bash -c` payloads.
  - Exclude `--help`/`--version`/`plan`.

- **ID:** L2-2
- **Severity:** minor
- **Location:** `seldon/core/reconcile.py:96`
- **Evidence:** `if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:`. The probe returns `desktop_quiet_s({'reconcile': {'desktop_quiet_s': nan}}) -> nan`; `inf` and unknown keys in `reconcile:` are also accepted.
- **Why it matters:** With NaN, `age >= quiet_s` is always False, so every Desktop write is reported "inside its quiet period (… nan s)" forever. SEL-065 already fixed this exact NaN/inf bug in `load_stations_config` (`stations.py:185-190`), and the new validator repeats it.
- **Fix:** Add a `math.isfinite(value)` check and reject unknown keys in the `reconcile:` block, sharing the stations validator.

- **ID:** L2-3
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:738-741`, `:516-523`
- **Evidence:** `_lease_update(lease_path, {SESSION_PGID_FIELD: proc.pid})` is written at spawn and never removed. `finish_session` and the merge (including a full gate of about 30 to 60 minutes) run afterwards under the same lease.
- **Why it matters:** If a supervisor dies during its merge, `_reap_stale` sends `killpg` to the dead session's pid. By then that pid may have been reused by an unrelated process-group leader, such as any interactive shell job.
- **Fix:** Clear `session_pgid` in the lease as soon as `_run` returns, before `finish_session`.

- **ID:** L2-4
- **Severity:** minor
- **Location:** `seldon/core/reconcile.py:299`, `seldon/commands/dispatch.py:521`, `:554`
- **Evidence:** `classify` calls `desktop_quiet_s(config)` first, for every class. `_record_own_lines` calls `R.reconcile(..., classes=("event_store",))`.
- **Why it matters:** A malformed `reconcile.desktop_quiet_s` also stops event-store and journal commits in the merge round. That leaves a dirty journal, and git then refuses the fast-forward (HB-155's failure). A setting for one class takes down the others.
- **Fix:** Read `quiet_s` only when `desktop_write` is among the requested classes, or validate it once at config load.

- **ID:** L2-5
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:419-422`
- **Evidence:** `except RuntimeError: return []`. `ReconcileConfigError` is a RuntimeError.
- **Why it matters:** When the reconcile block is malformed, c7 still refuses the dirty tree but names no paths and gives no reasons. The dispatch.py comment promises that "a dirty tree stays on c7" with its reason.
- **Fix:** Catch `ReconcileConfigError` separately and return one row per dirty path giving the config error as the reason.

- **ID:** L2-6
- **Severity:** note
- **Location:** `seldon/core/completion_gate.py:170-184`, `seldon/commands/dispatch_worktree.py:1908-1919`
- **Evidence:** `merge_completion` raises `R41Refused` from inside `walk_to_completed`. That happens after the fast-forward and after `update_artifact(completed_at, merged)`.
- **Why it matters:** If it ever fires, the code is already on main, the task is `in_progress` with `completed_at` set, and the worktree, push and finish steps are skipped. Today every merge path sets `gate_evidence` (`:1527`), so this is latent.
- **Fix:** Assert the evidence before the fast-forward in the merge round, where a refusal can still unmerge.

## Lens 3 — Security and egress

- **ID:** L3-1
- **Severity:** major
- **Location:** `seldon/core/controls.py:95`, `:105`, `:283-327`
- **Evidence (probe; guarded `/tmp/kvprobe/parent/secrets`, cwd `/tmp/kvprobe`):**
  ```
  'cat parent/{secrets,x}/f'                  False   # brace expansion
  "cat parent/$'secrets'/f"                    False   # ANSI-C quoting
  'cat /tmp/kvprobe/parent/{secrets,}/f'       False
  'sh -c "cd parent && cat secrets/f"'         False
  'cat $(echo parent)/secrets/f'               False
  ```
  Only `shell_variable` and `interpreter_string` are listed in `KNOWN_GAP_SPELLINGS`.
- **Why it matters:** The controls claim to "say what the guard does not reach" (`controls.py:51-52`), and `limits_tried` reports `ok` with only the two known gaps. Brace expansion, which bash does in the Bash tool, is a one-character bypass that is neither refused nor reported.
- **Fix:** This is the root cause in L7-1. Until PL-018 lands, add `brace`, `ansi_c_quote`, `nested_shell` and `command_substitution` plants to `KNOWN_GAP_SPELLINGS`, so the controls report them.

- **ID:** L3-2
- **Severity:** minor (pre-existing, carried into the rewrite)
- **Location:** `seldon/core/controls.py:205-215`
- **Evidence:** `'cd -P parent && cat secrets/f' False`, `'cd -- parent && cat secrets/f' False`, `'pushd parent && cat secrets/f' False`. The word after `cd` is always taken as the target.
- **Why it matters:** A flag after `cd` or `pushd` defeats the `cd_relative` control that SEL-062 planted.
- **Fix:** Skip `-L`/`-P`/`-e`/`--` before the cd target, treat `pushd` as `cd`, and plant both forms.

- **ID:** L3-3
- **Severity:** minor
- **Location:** `seldon/core/controls.py:308-322`
- **Evidence:** `expanded = os.path.expandvars(os.path.expanduser(w))`
- **Why it matters:** This expands variables using the hook process's environment, not the session shell's. A variable set earlier in the same command line expands differently or not at all. The result is unpredictable both ways (false refusals and misses).
- **Fix:** Do not expand `$`. Treat a word containing `$` as the `shell_variable` known gap.

- **ID:** L3-4
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:997-1003`
- **Evidence:** `if p.get("station") != "operator" or not e.get("actor") or e.get("actor") != p.get("by") or not (since <= ts <= now): continue`. The `# KLUDGE: … teardown once no launch on record predates SEL-065's merge (2026-11-29)`.
- **Why it matters:** The session writes every field this filter checks, so the filter checks the event's shape, not who wrote it. The teardown date is today, so the kludge is due for removal now.
- **Fix:** Delete the branch-store read now that the date has passed. If any pre-SEL-065 launch is still open, assert that explicitly instead.

- **ID:** L3-5
- **Severity:** note
- **Location:** `seldon/core/completion_gate.py:178-184`
- **Evidence:** `if not isinstance(evidence, dict) or not evidence.get("source"): raise`. Any truthy source passes.
- **Why it matters:** Any in-process caller of `walk_to_completed` can complete a task, bypassing R41, by passing `{"by":"merge","evidence":{"source":"x"}}`. Today the only callers are internal.
- **Fix:** Validate `source` against the `gate_evidence` vocabulary and require the referenced record to exist.

## Lens 4 — Tests

- **ID:** L4-1
- **Severity:** major
- **Location:** `tests/test_sel070_part_a.py:229-251`
- **Evidence:** It asserts `"test -f …_RESULT.md && grep -q 'Recall used' …"` is evidence, and `"python -m pytest tests/ || true"` is not. These run only against the parser.
- **Why it matters:** The tests prove the classifier agrees with its own shell model. None runs a command through `stations.run_check`. Under argv execution, the first command fails outright (`test` with extra args) and the second runs pytest with `||` and `true` as file arguments. The suite hides the gap in L1-1 and L2-1.
- **Fix:** Add a property test that, for each parametrized command, runs `run_check` on a tree where the test fails. It should assert that "evidential" holds exactly when the exit code can be nonzero.

- **ID:** L4-2
- **Severity:** minor
- **Location:** `tests/` (no file)
- **Evidence:** No test covers NaN or inf `desktop_quiet_s`, brace or ANSI-C guard spellings, `cd -P`, `session_pgid` cleared after session exit, a malformed `reconcile:` blocking `_record_own_lines`, or unrunnable checks counted by `_gate_reading`.
- **Why it matters:** Every finding above in L2 and L3 passes the current suite.
- **Fix:** Add one red test per finding before its fix (the constitution's §5 rule).

- **ID:** L4-3
- **Severity:** minor
- **Location:** `seldon/core/stations.py:1910`
- **Evidence:** `"worktree": getattr(wt, "SUPERVISOR_INSPECTOR", None) is st.holder_inspector`
- **Why it matters:** R9's liveness signal is true whenever a module constant is bound. It says nothing about whether the supervisor's inspector ran or whether its errors are swallowed into `station_error`. `holder_inspector` catches every exception (`dispatch_stations.py:102`).
- **Fix:** Derive `worktree` liveness from evidence: a station tick recorded for a parallel launch within `poll_interval_s * k`. Alternatively, keep the binding check and add a dispatch status reading of the most recent supervisor tick.

## Lens 5 — Provenance and evidence

- **ID:** L5-1
- **Severity:** minor
- **Location:** `seldon/core/completion_gate.py:182-184`, `seldon/domain/research.yaml:255-260`
- **Evidence:** `ref = (evidence.get("event_id") or evidence.get("regate_id") or record.get("event_id") or gate.get("gate_run"))`. For `stop_gate` there is no reference. Nothing in `seldon/` reads `completion_gate`.
- **Why it matters:**
  - `completion_gate` now holds four kinds of id under one name.
  - A `stop_gate` completion records the source but not which `stop_gate` event, so the chain from task to gate is broken in exactly the weakest evidence case.
- **Fix:** Store `completion_gate_kind` beside the id. For `stop_gate`, carry the last `stop_gate` event id through `_gate_reading` into `gate_evidence`.

- **ID:** L5-2
- **Severity:** minor
- **Location:** `seldon/core/reconcile.py:480-495`
- **Evidence:** `DC.commit_governed(project_dir, [path], config)` is called with `register_tasks` left at its default (False). The docstring says a committed task file "is then registered by `seldon cc register`".
- **Why it matters:** A Desktop task file the reconciler commits becomes tracked but unregistered. Nothing registers it, and nothing reports it, so the task silently never becomes a candidate.
- **Fix:** Emit an event or a c7 row naming committed-but-unregistered task files, or register them under the same lease with actor `desktop`.

## Lens 6 — Adopter readiness

- **ID:** L6-1
- **Severity:** minor
- **Location:** `README.md:113-124`
- **Evidence:** The "Current State" section, as quoted in L1-3.
- **Why it matters:** A new user reads that Neo4j and parallel dispatch are future work, then finds Neo4j required by the install section ten lines earlier.
- **Fix:** Same as L1-3.

- **ID:** L6-2
- **Severity:** note
- **Location:** `seldon.yaml:483-488`
- **Evidence:** A new top-level `reconcile:` block. `desktop_commit.deletable` appears in no example.
- **Why it matters:** A consumer project (factory's `for_operator/` move) learns the `deletable` key only from a refusal message.
- **Fix:** Add a commented `deletable:` example under `desktop_commit:` in seldon.yaml.

## Lens 7 — Brittleness

- **ID:** L7-1
- **Severity:** major
- **Location:** `seldon/core/controls.py:283-327`, `:101-105`
- **Evidence:** `# KLUDGE: … Each review has found the next spelling`. The tables `_RECURSIVE_PROGRAMS`, `_RECURSIVE_FLAGS` and `_WRAPPERS` grow one review at a time (REVIEW-001 found five spellings, REVIEW-002 three more, and this review five more in L3-1).
- **Why it matters:** The root cause is a denylist parser of shell standing in for complete mediation. It cannot converge. `busybox grep -r`, `git grep`, brace expansion and nested shells are all outside the model.
- **Fix:** PL-018: an OS-enforced read deny (sandbox `denyRead`/Seatbelt profile or a separate uid). Give the pilot a date, and freeze the parser, adding no further spellings.

- **ID:** L7-2
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:1015-1076`
- **Evidence:** `_CONSTANT_PROGRAMS`, `_RESULT_READERS` and `_LIST_OPERATORS` hard-code what a check is, after SEL-062 hard-coded one `test -f` form.
- **Why it matters:** "Can this check fail?" is undecidable from text. Every list will be beaten by the next spelling (L2-1).
- **Fix:** Use mutation-style evidence instead (the pattern of mutation testing and planted controls already used in `controls.py`). Run each evidential check once against the merge base or a planted-red tree. A check that passes on both trees is not evidence.

- **ID:** L7-3
- **Severity:** minor
- **Location:** `seldon/core/dispatch.py:678-684`
- **Evidence:** Lane candidates are no longer checked against `lane_held`. Per the code comment, "two lane branches meet only at the rebase".
- **Why it matters:** The fix trades a deadlock (slots above 1 never used) for `rebase_conflict` unmerges whenever two lane tasks edit the same file in `writes`.
- **Fix:** Check lane tasks against each other's declared `concurrency.paths`, not the lane's whole `writes` allowance, so lane tasks on disjoint files run together.

- **ID:** L7-4
- **Severity:** minor
- **Location:** `seldon/core/stations.py:1597-1600`
- **Evidence:** A timed-out premise check is now always `unrunnable`, which files an Issue and has c13 hold the task.
- **Why it matters:** One slow pass under load (a network or premise check near `check_timeout_s`) now needs a person to resolve an Issue. Before, it waited.
- **Fix:** Count consecutive timeouts per premise episode and escalate to `unrunnable` only at N (configured).

## Lens 8 — Configuration keys

- **ID:** L8-1
- **Severity:** minor
- **Location:** `seldon.yaml:488`, `seldon/core/reconcile.py:84-99`
- **Evidence:** `reconcile:` accepts any other key silently. The probe `{'desktop_quiet_s': 600, 'typo_key': 1}` returns 600 with no error.
- **Why it matters:** A misspelt `desktop_quiet_seconds` falls back to the 600 s default with no message, which is the "check that was removed" this lens names.
- **Fix:** Reject unknown keys, as `load_stations_config` does (`stations.py:181-182`).

The three new keys are all read: `dispatch.evidential_checks` (`seldon.yaml:236`, read at `seldon/core/dispatch.py:1063`), `dispatch.stations.premise_wait_timeout_s` (`seldon.yaml:417`, read at `seldon/commands/dispatch.py:2849`) and `reconcile.desktop_quiet_s` (`seldon.yaml:488`, read at `seldon/core/reconcile.py:299`).

---

## Synthesis

**Executive summary**
1. This delta fixes nine REVIEW-002 findings, mostly well:
   - Desktop deletions now refuse governed records, gated notes and registered sources, and fail closed when the graph is down.
   - Premise waits time out.
   - Premise Issues are deduplicated per episode.
   - Scheduled-gate configuration errors now ring.
2. The F-10 fix, what counts as merge evidence, is the weak point. It parses commands as shell lists, but checks run as argv with no shell. `true && pytest`, `echo ok && seldon verify` and `bash -c "pytest | tail"` all count as evidence.
3. The declared `evidential_checks` patterns match the raw string, so `grep -q pytest <RESULT>` and `seldon gate plan` count.
4. Unrunnable checks, which pass the Stop gate by design, are counted as evidence. This predates the diff but sits on the line it rewrote.
5. The path guard's new reach handling is real, but brace expansion, `$'…'`, nested `sh -c`, `cd -P` and `pushd` still get through, and the controls report none of them as known gaps.
6. `reconcile.desktop_quiet_s` accepts NaN and inf. That is the same bug SEL-065 fixed in stations.
7. A malformed `reconcile:` block also stops event-store commits in the merge round.
8. `session_pgid` is never cleared, which leaves a pid-reuse SIGTERM window during merges.
9. The branch-store stop kludge reaches its teardown date today.
10. The new tests check the parser against itself, never against the runner.

**Fix first**
1. L1-1 / L2-1 / L1-2: evidence classification. Classify the argv that is actually executed, and count only passing checks. These decide what reaches main without a gate.
2. L3-1 / L7-1: report the unlisted guard bypasses as known gaps now, and date the PL-018 pilot.
3. L2-2 / L2-4 / L8-1: one validator for `reconcile:` (finite values, unknown keys rejected), read only for the `desktop_write` class.

**What the suite should add**
- Evidential checks executed through `run_check` on a red tree.
- Guard plants for brace, ANSI-C, `sh -c`, `cd -P` and `pushd`.
- `desktop_quiet_s` set to NaN or inf, and unknown keys in `reconcile:`.
- A malformed `reconcile:` during `_record_journals`.
- `session_pgid` cleared after `_run` returns.
- A `_gate_reading` case with only unrunnable checks.

**Verdict.** The README's Current State does not describe this system (Phase A "active"), so the only usable scope is the AD record and seldon.yaml. Against that, the delta mostly does what it says: the deletion gate, premise timeouts, Issue deduplication and lane slots each close the finding they name, with guards I could locate. It does not do what F-10 claims. "A check counts as merge evidence only when it can fail" is not enforced, because the classifier models a shell the runner does not use, matches patterns against free text, and counts checks that never ran. The read guard remains a denylist that each review defeats with a new spelling. Until evidence is judged by running the check (or against the executed argv) and PL-018 replaces the parser, the merge-evidence and session-confinement claims are not met.

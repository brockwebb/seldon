# Review: part 3 of the span, `/tmp/seldon_dec_span/part_3.diff`

- **Suite and lint:** not run here. The session that started this review runs them, so no outcome is recorded.
- **Method:** I read the diff in full, read the snapshot code around it, and ran small read-only probes in `/tmp`. The probes were throwaway repositories, patched functions and planted records. "Probed" marks a finding that a probe reproduced.
- **Not read:** `cc_tasks/`, `handoffs/`, `docs/evidence/`, and `../seldon/docs/design/AD-020*` through its sibling path.
- **Lenses:** I ran them in turn myself, with no subagents.

## What each removed or loosened guard guarded, and what guards it now

| Removed or changed | What it guarded | What guards it now |
|---|---|---|
| `inspect`: hard stop `spend_ceiling` past estimate × 1.2 | A session's token spend | `seldon/core/stations.py:2495-2506` (`spend_kill_multiple`). Its default is `None` and `seldon.yaml` does not set it, so **nothing stops spend today** (L1-1) |
| `stop_gate`: verdict `ceiling` (`over`) | Let a failing session end once it was over its ceiling | Nothing. `seldon/core/stations.py:2241` gives only `pass` or `block`; the no-progress rule is the only exit (L1-1) |
| `inspect`: `cpi_huddle_below` huddle | A low CPI opened a huddle | Nothing, by decision (AD-037-R36). The loader refuses the key at `seldon/core/stations.py:275` |
| `run_scheduled`: `gate_command` required | No scheduled run without a full tier | `seldon/commands/dispatch_gate.py:419` (`RR.full_tier`) |
| `run_scheduled`: inline `flock` | One full gate on main at a time | `seldon/commands/dispatch_gate.py:319` (`_main_lock`), now shared with the release trial |
| `parts_registration_refusal`: shell check | A `check:` that needs a shell | `seldon/core/dispatch.py:2136`, now in every project |
| `_holds`: every `pass` phase held consumers | A consumer reading a producer mid-write | `seldon/core/stations.py:2612`. Only the `release` stretch is let through, and only for a pinned consumer; an unknown stretch still holds |
| `branch_on_main`: any `+` from `git cherry` meant not on main | False completion on an unmerged branch | `seldon/core/completion_gate.py:199` narrows it to reconciled store lines, but it can raise (L2-1) |
| `gate_record.run`: `timeout_s` as the only bound | A hung record command | The computed limit plus `stall_s`, read at `seldon/core/gate_record.py:318` |
| `commit_journal_append`: `tree_state()["branch"]` | Journal commits only on the configured branch | `seldon/core/dispatch.py:2570` (`current_branch`), same answer |
| `Register._verify_pending`: its own chain read | A duplicate create of a decision id | Same check over one shared read (`_read_chain`) |
| `bind`: excluded `catch` only | Observations never bind a task | `seldon/core/decisions.py:1787` (`NON_BINDING_KINDS`), widened to `lesson` |

## Lens 1: Scope and invariants

**L1-1**
- Severity: major
- Location: `seldon/core/stations.py:2495`
- Evidence:
```
multiple = scfg.get("spend_kill_multiple")
if multiple is not None and used is not None and ...
```
`STATIONS_DEFAULTS["spend_kill_multiple"]` is `None`, and `seldon.yaml:623` says "absent here, so off". These accepted statements still say otherwise:
  - `docs/design/AD-037_in_process_quality_control_for_dispatched_sessions.md:232`: "The dispatcher enforces a hard stop for FC-32's toxic class and for disk or spend ceilings."
  - `docs/design/AD-037_ADDENDUM_01_spend_floor_tool_boundary_liveness.md:21` (R11) defines that ceiling.
  - A grep of `docs/design` for `SEL-170` or `spend_kill` finds only passing mentions in two unrelated addenda.
- Why it matters: The only per-session spend stops were removed, and the replacement ships switched off. The governing decision was not amended, although `~/GitHub/CLAUDE.md` section 3 says decisions are never silently overridden. A failing session whose check output differs each round now has no seldon-side spend bound.
- Fix: Write an AD-037 addendum that amends R6 (d) and R11 and states that spend stops nothing until the kill multiple is set. Then set `spend_kill_multiple` once the release that reads it is promoted. The code comments name 10 as the operator's placeholder.

**L1-2**
- Severity: minor
- Location: `seldon/commands/dispatch_gate.py:419`
- Evidence: The code cites "AD-034-R38, R39 as amended" for `gate_record.at: scheduled`. A grep for `SEL-266` or `at: scheduled` across `docs/design` and `docs/decisions` returns nothing.
- Why it matters: This changes what counts as main's full gate and what opens the merge closure. Its only stated authority is a docstring.
- Fix: Add an AD-034 addendum for `at: scheduled` that covers `full_tier`, `gate_step` and `scheduled_reading`, and register it.

Other invariants checked:
- "Every pass reads the kill switch" is enforced at `seldon/core/dispatch.py:1810`, except as L3-1 describes.
- "One trial on the machine per interval" is enforced under a lock at `seldon/core/usage_limit.py:351`.
- "A lesson binds nothing" is enforced at `seldon/core/decisions.py:1787`.

## Lens 2: Correctness

**L2-1**
- Severity: major
- Location: `seldon/core/completion_gate.py:223`
- Evidence: `shown = subprocess.run([... "log", "-p" ...], capture_output=True, text=True)` decodes patches as strict UTF-8. The same applies at lines 188 and 254. Probed with a kept branch whose one commit adds `b"caf\xe9\n"` to a file:
```
RAISES UnicodeDecodeError 'utf-8' codec can't decode byte 0xe9 in position 164
```
- Why it matters: `branch_on_main` used to answer from `git cherry` alone. It now reads the full patch of every unmerged commit whenever the store is in the tree. One non-UTF-8 text file raises a traceback where the docstring promises "fail closed" with a reason.
- Fix: Run the three patch reads with `encoding="utf-8", errors="surrogateescape"`, on input as well as output. Limit the first read to commits that touch `store_rel`. Add the Latin-1 case as a test.

**L2-2**
- Severity: major
- Location: `seldon/commands/dispatch_gate.py:559`
- Evidence: The generic `except Exception` branch of `maybe_run` appends one `gate_scheduled_error` and returns. It never calls `_refused_streak`, as the `GateConfigError` branch does. `launch_hold` clears only on a scheduled `gate_run`. Probed with `run_scheduled` raising `OSError("disk full")` and a table past `max_age_s`, over three calls:
```
['gate_scheduled_error', 'gate_scheduled_error', 'gate_scheduled_error']  HOLD: {'why': 'table_age_held: ...'}
```
- Why it matters: Every new launch is held for as long as the error lasts. Nothing rings, and the tracked store grows by one event per pass. `seldon/commands/dispatch.py:4812` documents "No alarm ... the hold ends by itself when the run is made", which is false when the run cannot be made.
- Fix: Route the generic branch through `_refused_streak`, which already writes one record per episode and rings at the threshold.

**L2-3**
- Severity: major
- Location: `seldon/core/usage_limit.py:371`
- Evidence: `hold(..., claim=True)` writes `last_trial_at` before the pass knows it will launch. The callers check launch gates and premises afterwards (`seldon/commands/dispatch.py:2633` then `:2638`; `seldon/commands/dispatch_worktree.py:369` then `:376`; `seldon/commands/dispatch_lane.py:107` then `:111`). Probed: project A claims and launches nothing; project B, 300 s later, reads `trial: False` with `next_trial_at` one hour after A's claim.
- Why it matters: A repository with an eligible task and a standing refusal (a false project premise, a failed control, L2-2's hold) can take the machine's one trial each interval and never launch. A stale usage-limit hold then outlives the bound AD-038-R56 states, for every repository.
- Fix: Read the hold with `claim=False` at the gate. Claim and bind in one locked step at the launch, and hold the pass if the claim is lost. Test a claiming project whose launch gates refuse.

**L2-4**
- Severity: minor
- Location: `seldon/core/gate_record_rule.py:98`
- Evidence: Probed: `scheduled_reading("unrunnable", [], c)` returns `{'outcome': 'fail', ..., 'reason': 'gate_unrunnable'}`. The module it serves says an unrunnable gate is "an inspection-equipment failure, which yields no reading" (`seldon/core/gate_record.py:61`).
- Why it matters: A tool missing from the dispatcher's PATH opens R39's closure and files a high-importance `main_red` Issue against code nobody judged.
- Fix: Give the scheduled run an `unrunnable` outcome that neither opens nor lifts the closure, and raise it through `_refused_streak` with the missing tool named.

**L2-5**
- Severity: minor
- Location: `seldon/core/gate_record_rule.py:100`
- Evidence: Only `stalled` maps to `timeout`. A stop at the computed limit arrives as `outcome="fail", timed_out=True` (`seldon/core/stations.py:1599`). With no line it reads `fail`/`no_line`, and `run_record` then records `timed_out: False`. Also probed: `scheduled_reading("fail", [(c, True)], c)` returns `pass`, so a command that wrote a pass line and then exited non-zero, or was stopped, reads green.
- Why it matters: Timeouts are recorded as ordinary failures. A contradictory run (failing exit, passing line) lifts a red closure.
- Fix: Pass the row's `timed_out` into the rule and map it to `timeout`. Treat a pass line from a run that did not exit cleanly as `fail` with its own reason. Add both cases to the rule tests.

**L2-6**
- Severity: minor
- Location: `seldon/core/dispatch.py:2294`
- Evidence: `commit_paths` now calls `F.settings(...)`, which raises on a malformed `filings:` block. Probed: `FilingError filings.index_lock_wait_s must be a number of seconds`, with the ledger left ` M`. Both callers copy their file onto the primary first (`seldon/commands/dispatch_gate.py:208` and `:288`), and their cleanup handles only a returned failure.
- Why it matters: `commit_paths` documents that it reports "what happened as values". Here the primary is left dirty, which the callers' own comments say would hold every launch.
- Fix: Return the settings error as `{"committed": False, "reason": ...}`. Restore the file in a `finally` in both callers.

**L2-7**
- Severity: minor
- Location: `seldon/core/dispatch.py:2702`
- Evidence: `bool((block or {}).get("gate_record"))`. On an unloaded block, `gate_record: none` is the string `"none"`, which is true. `seldon/core/adopt.py:106` and `:141` read the raw block and use this test at lines 120 and 167. Probed: `no_merge_gate_line({'gate_record': 'none'})` returns `None`.
- Why it matters: At adoption, a project that says it keeps no ledger is treated as having a merge gate, so it is never asked for a `gate_command`. That is the state SEL-232 was built to surface.
- Fix: Compare through `gate_record.parse`, or treat `NONE` as absent. Test adoption with `gate_record: none`.

## Lens 3: Security and egress

**L3-1**
- Severity: major
- Location: `seldon/core/dispatch.py:1800`
- Evidence:
```
try:
    return UL.stop_path()
except UL.UsageLimitError:
    return None
```
Probed: with `load_registry` raising, `machine_stop_path()` returns `None` and prints nothing. `present_stop` then reports no machine stop.
- Why it matters: The machine-wide stop file fails open and silently when the model registry does not load. An operator who placed `DISPATCH_STOP` would see dispatch continue past the stop check with no line saying the stop could not be read. A model launch may still fail later on the same registry, but merges, scheduled gates and release steps do not depend on that.
- Fix: Keep the stop's location independent of a registry parse, or treat an unreadable location as stopped with a printed reason and a standing streak. Test the unreadable-registry case.

The rest of this lens found nothing further in this part. The new `.env` withholding fails closed on an unreadable file and logs names only, and `seldon/core/usage_limit.py` makes no network call.

## Lens 4: Tests

**L4-1**
- Severity: major
- Location: `tests/test_sel062_part_b.py:190`
- Evidence: The test patches `run_scheduled` to raise and asserts exactly one `gate_scheduled_error` after **one** call. It asserts nothing about the launch hold, a second pass or a notification.
- Why it matters: It appears to prove that a broken scheduled run is handled. It passes with L2-2 present.
- Fix: Call `maybe_run` over several passes with a stale table. Assert one record per episode, a streak that rings, and the state of `launch_hold`.

**L4-2**
- Severity: minor
- Location: `tests/test_sel266_a_gate_record_project_runs_the_scoped_gate_at_merge.py:152`
- Evidence: The rule test covers `("fail", [(head, False)])`. It has no case for a failing exit with a passing line, or for a limit stop with no line. It asserts only the `reason` of an unrunnable run, not that its outcome is red.
- Why it matters: The three behaviours in L2-4 and L2-5 are unstated by the suite.
- Fix: Add those rows with the intended outcome written out.

## Lens 5: Provenance and evidence

**L5-1**
- Severity: minor
- Location: `seldon/commands/dispatch_gate.py:261`
- Evidence: For an unrunnable record command the run stores `reason: "gate_unrunnable: nothing recorded"` under `gate_record`, while the same `gate_run` payload carries `outcome: fail`, which `main_red` reads.
- Why it matters: The one record asserts both that main failed and that nothing was judged. A reader of `outcome` alone cannot tell them apart.
- Fix: Resolved by L2-4's separate outcome.

Reach-table and ledger commits name their source commit and are linked from the `gate_run` event. I found no other gap in this part.

## Lens 6: Adopter readiness

**L6-1**
- Severity: minor
- Location: `README.md:127`
- Evidence: "It also runs the stations: spend ceilings, Part checks, the stop gate and the session guard."
- Why it matters: A new user reads that spend is capped. By default no session is stopped for spend (L1-1).
- Fix: Say that spend is recorded against the estimate and that the one stop, `dispatch.stations.spend_kill_multiple`, is off until set.

**L6-2**
- Severity: note
- Location: `seldon/core/stations.py:2117`
- Evidence: `stop_gate`'s docstring says "under the same ceiling and no-progress rules" at lines 2117, 2120, 2134 and 2139, while line 2097 says the gate "has no token ceiling".
- Why it matters: The function's own contract contradicts itself about when a session may end.
- Fix: Delete "ceiling and" in the four places.

## Lens 7: Brittleness

**L7-1**
- Severity: major
- Location: `seldon/commands/dispatch.py:4799`
- Evidence: Each launch hold carries its own episode, alarm and expiry logic:
  - `_scheduled_hold_gate` has no alarm.
  - `_project_premise_gate` has a state file plus a streak.
  - `_controls_gate` has a streak.
  - `_usage_limit_gate` has a separate machine record and trial.
- Why it matters: L2-2 and L2-3 are both interactions between holds that were each built for one incident. The root cause is that a hold has no common contract for who ends it, when it rings and what it consumes.
- Fix: Define one hold interface (reason, identity, remedy, alarm threshold, side-effect-free evaluation) and pass every launch hold through `_standing_streak`. Evaluate all holds first, then take any claim. The known patterns are level-triggered reconciliation with uniform conditions, and check-then-reserve at the point of use.

**L7-2**
- Severity: note
- Location: `seldon/core/completion_gate.py:199`
- Evidence: About 60 lines rewrite unified-diff hunks and recompute patch ids to work around store lines that `kept_events_reconciled` appended to main.
- Why it matters: The cause is that the event store travels inside code commits, so any copy of its lines changes a commit's identity. `seldon.yaml` already uses `placement: common_dir`, under which this code does nothing.
- Fix: Finish moving consumers to `common_dir`, then remove the patch rewriting.

## Lens 8: Configuration keys

- Every key in `STATIONS_DEFAULTS`, `PARALLEL_DEFAULTS` and the new `gate_record` keys (`stall_s`, `progress_paths`, `at`) has a reader outside its declaration.
- `refresh.usage_limit_trial_every_s` (`models/registry.yaml:283`) is read by `trial_every_s`.

**L8-1**
- Severity: note
- Location: `seldon/core/interruption.py:243`
- Evidence: `elif gate.get("verdict") in ("no_progress", "ceiling"):`. `stop_gate` no longer writes `ceiling`.
- Why it matters: The branch is reachable only for old records, and nothing says so.
- Fix: Add a comment that `ceiling` is historical, or drop it.

## Synthesis

**Executive summary**
1. The largest change in this part is a removal: no session is stopped for spend by default any more.
2. The accepted decision that says otherwise (AD-037-R6 d, R11) was not amended, and the README still advertises spend ceilings.
3. `branch_on_main` now crashes on a kept branch that holds any non-UTF-8 text file (probed).
4. A scheduled run that fails with an ordinary exception holds every launch with no alarm and writes one event per pass (probed).
5. The machine-wide usage-limit trial is spent before the pass knows it can launch, so one refused repository can hold the others (probed).
6. The machine-wide stop file is ignored, silently, when the model registry does not load (probed).
7. Under `gate_record.at: scheduled`, a gate that could not run is recorded as a red main, and a failing run with a passing line is recorded as green.
8. `at: scheduled` itself has no design record.
9. The rule modules, the lease stretch, the shell-syntax reader and the shared main lock read as sound; I found no defect in them.
10. Counts: 0 blockers, 7 major, 8 minor, 3 notes.

**Fix first**
1. **L2-2, with L4-1:** the silent launch hold after a failed scheduled run.
2. **L3-1:** the machine stop file that fails open.
3. **L1-1:** the missing spend stop and its unamended decision.

L2-1 is a small change and can go in alongside them.

**What the suite should add**
- `maybe_run` raising over several passes with a stale table: one record, one ring, and a visible hold.
- A project that claims the usage-limit trial and is then refused by its launch gates.
- `present_stop` with an unreadable model registry.
- `branch_on_main` over a commit with a Latin-1 file.
- `scheduled_reading` for a failing exit with a passing line, a limit stop, and an unrunnable run's outcome.
- `commit_paths` with a malformed `filings:` block, asserting the primary is left clean.
- Adoption of a project that declares `gate_record: none`.

**Verdict.** On the evidence of this part, the repository mostly does what its scope note claims. State changes are recorded as events with their source, and most of the guards the diff removed have a named successor. The claims are weakest at failure edges. Three paths that promise to fail closed or to end by themselves do not: the stop file, the scheduled-run hold, and the kept-branch check. "Auditability" is also overstated where behaviour changed without its decision changing, namely the spend stop and `at: scheduled`. None of this corrupts stored state. Several of these faults would stop work, or let it continue against an operator's stop, without telling anyone.

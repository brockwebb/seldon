# Review: dispatcher span (`part_1.diff`), snapshot `quiet-toasting-pixel`

**Suite and lint:** I did not run the suite, as instructed. `pyflakes` on the eight changed modules gave two messages, both on lines marked `# noqa` (`seldon/commands/dispatch.py:4524`, `:4526`). Findings marked "probe" were run against the snapshot. The rest come from reading the code.

## Deletion audit

| Removed or changed guard | What it guarded | What guards it now |
|---|---|---|
| Finish cascade inlined in `finish_session` | Failed, stopped or substituted sessions never merge | `seldon/core/finish_rule.py:97`. Order kept, except the transport is now read before the breaker |
| Inline overlap, housekeeping and union checks in `_merge` | Re-gate on overlap; append-only integrity | `seldon/core/merge_rule.py:38`, `:58`, `:69`, `:117` |
| `if gr:` coverage re-read after the in-lease rebase | A pass record covers the tip | `seldon/commands/dispatch_worktree.py:2776`, now only for `at: merge`. Under `at: scheduled` nothing re-reads it; only housekeeping paths can have arrived (`:2765`) |
| `stop.exists()` | Kill switch | `D.present_stop`, which adds the machine-wide stop file |
| Breaker text found anywhere in the log | Classifier abort | `seldon/core/stations.py:109`, CLI records only |
| `tree_state()["branch"]` checks | No writes on the wrong branch | `D.current_branch` at the same sites |
| `OwnCodeMerged(Exception)` | A pass ends after merging its own code | Now a `BaseException`, caught at `seldon/commands/dispatch.py:1405` and `:1958` |
| A dead in-place claim held the queue shut | No second session beside a possibly live one | **Nothing** (L1-2) |
| Stop gate token ceiling | A running session's spend | **Nothing by default** (L1-4) |
| Lane write allow-list, on the new R42 path | AD-038-R41 | **Nothing** (L1-1) |

## Lens 1: Scope and invariants

**L1-1**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:4490` (skipped guard at `:2656`)
- Evidence:
```python
# regate_main_red
extra = {"stem": wt.name, "branch": fin["branch"], "source_file": fin["source_file"],
         "worktree": fin["worktree"], "linked": fin.get("linked") or []}
# _merge
if extra.get("lane") and cfg.get("coordination_lane"):
    ... outside = LN.outside_writes(...)
```
- Why it matters: `extra` never carries `lane`, so a lane branch re-gated under R42 merges without the AD-038-R41 write check. The re-gate at `:2637` runs before the lane check, so a lane branch blocked `regate_red` there was never checked at all. AD-034 ADDENDUM 38 section 4 says the re-merge applies "dirt, rebase, union, lane, spec".
- Fix: Build `extra` in one helper that reads `lane` from the task's `dispatch_launched` record (written at `:1102`). Use it here and at `:922`, `:4262` and `:4429`, which have the same omission.

**L1-2**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:2178` is not involved; the path is `reap_dead_inplace` `:684` → `_end_dead_holder` `:713` → `_terminate_orphaned_session` `:978`
- Evidence:
```python
body = {"holder": c.get("claimed_by"), **{k: rec[k] for k in ("child_session_id", "worktree", "branch")}}
...
if not body.get("supervising"):
    return False
```
  Probe: `_terminate_orphaned_session` on that body returns `False`. The in-place launch (`seldon/commands/dispatch.py:2848`) passes no `on_spawn`, so no process group is recorded. `_run` starts inspected sessions with `start_new_session=True`.
- Why it matters: If the holder alone is killed, its CLI session survives. The next pass blocks the task and can launch another build beside the orphan, which keeps writing and spending. Previously the dead claim kept the queue shut.
- Fix: Pass `on_spawn` in `_launch_inplace` to record the session's process group durably, keyed by child session id. In `reap_dead_inplace`, check that the group still belongs to that session, end it, and leave the claim in flight if that cannot be confirmed.

**L1-3**
- Severity: minor
- Location: `seldon/commands/dispatch_worktree.py:2355`
- Evidence: `if data is None: return False`. Probe: `_spec_changed_from("a"*64, "spec", None)` returns `False`.
- Why it matters: A branch that deletes or renames another registered task's file passes the new `foreign_spec_modified` check. An edit is refused, but the more destructive change merges.
- Fix: In `foreign_spec_modified`, charge a registered file that is present on `base` and absent at the tip. Add a deletion and a rename test.

**L1-4**
- Severity: minor
- Location: `seldon/commands/dispatch_stations.py:638`; `seldon.yaml:622`
- Evidence: the code says "the gate has no spend ceiling"; the configuration says "The one spend stop is the code's `spend_kill_multiple`, absent here, so off."
- Why it matters: The estimate and the band now only write records, so no token limit ends a running session in this repository. This is a recorded decision (SEL-170), but the admission checks (c4 and the grant premise) are now the only spend gates.
- Fix: Set `dispatch.stations.spend_kill_multiple`, or state in the governing note that running sessions have no token stop.

Invariants with an enforcing line:
- Task ended before the fast-forward: `seldon/commands/dispatch_worktree.py:2795`
- Hard-stopped or andon-stopped sessions never merge: `seldon/core/finish_rule.py:97`
- Evidence required before merge: `seldon/commands/dispatch_worktree.py:2712`
- Protected paths: `seldon/commands/dispatch_worktree.py:2613`

## Lens 2: Correctness

**L2-1**
- Severity: major
- Location: `seldon/commands/dispatch.py:2541`, `:2570`; `seldon/commands/dispatch_worktree.py:2696`, `:2718`
- Evidence:
```python
_breaker_and_stale(...)          # 2541: runs regate_main_red, filing lock held
...
_release_filing(filing)          # 2570
# _merge
if finish.get(GP.R42_FINISH_KEY) and not regated:
    evidence = None              # always forces _gate(...) below
```
- Why it matters: An R42 re-merge always runs a gate, and it runs while the pass holds the filing lock. `run_record=False` defers only the declared record command, not `gate_command`. Here the gate may take 7,200 s and a filer waits 120 s (`filings.lock_wait_s`), so filings time out. The older re-merge paths can also gate here; R42 makes it certain.
- Fix: Run `regate_main_red` after `_release_filing`, beside `_record_pending`, in both the serial and the parallel pass.

**L2-2**
- Severity: minor
- Location: `seldon/commands/dispatch.py:2633` before `:2638`; `seldon/commands/dispatch_worktree.py:369` before `:376`; `seldon/core/usage_limit.py:371`
- Evidence: `hold(claim=True)` writes `last_trial_at` before the launch gates and premise review run. `void_trial` handles only a trial already bound to a session.
- Why it matters: A repository whose launch gates refuse uses up the machine's one trial without launching. If its pass regularly fires first, a stale hold is never tested until its stated reset.
- Fix: Claim the trial after the gates and premise review, just before the task claim, or release an unbound claim on every no-launch exit.

**L2-3**
- Severity: minor
- Location: `seldon/commands/dispatch.py:1501`
- Evidence: `state_path` is `None` when `release_view` fails, so `prior` is `{}` and the record is always due. Probe: three passes with `dispatch.lease_file` missing emitted three `dispatch_config_unreadable` events.
- Why it matters: The docstring promises one record per condition. At a 300 s poll this appends 288 events a day.
- Fix: When there is no view, keep the state file at a fixed path under `.seldon/`, or compare with the newest such event in the store.

**L2-4**
- Severity: minor
- Location: `seldon/commands/dispatch.py:401`, `:411`
- Evidence: `REL.launch_release(...)` and `read_events(Path(rel["source"]))` sit outside the `try` that catches `ReleaseError` (`:425`). Probe: a raised `ReleaseError` escapes `release_holds_change`.
- Why it matters: One task with a `**Needs seldon:**` header plus an unreadable release or seldon store aborts `evaluate_queue`. That stops the whole pass and the status views, not just that task.
- Fix: Catch `ReleaseError` and the store's read errors around both calls, and set a failing c20 with the reason on the rows that carry the header.

**L2-5**
- Severity: note
- Location: `seldon/commands/dispatch.py:3008`
- Evidence: the huddle opens on `parts_declared_no_check_run`, but its text lists `idle`, which is `parts_with_no_check_run`.
- Why it matters: When another check is unrunnable, Parts that declared no check are reported as if theirs failed to run.
- Fix: Print the declared subset in the message.

## Lens 3: Security and egress

- Withholding `.env` names from sessions fails closed: `env_keep` defaults to empty (`seldon/commands/dispatch.py:3858`), and only names are logged.
- The diff adds no direct network call.
- L1-1 and L1-3 are this span's authority gaps. Otherwise this lens found nothing.

## Lens 4: Tests

**L4-1**
- Severity: major
- Location: `tests/test_a_red_shared_with_main_is_mains_and_regates_by_code.py:276`
- Evidence: a search for "lane" in this file returns nothing. The R42 re-merge tests never use a lane task.
- Why it matters: The suite appears to prove that R42 re-merges go through every merge rule, but L1-1 passes it.
- Fix: Add a lane branch that wrote outside `coordination_lane.writes`, blocked `regate_red`, then main turning green. Assert it is blocked for its outside write.

**L4-2**
- Severity: minor
- Location: `tests/test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone.py:99`
- Evidence: holder death is simulated by a replacement `_run` that raises, so no child process exists.
- Why it matters: The tests cannot observe the surviving session in L1-2.
- Fix: Start a real stub session in its own group, kill only the holder, and assert the session is ended before anything else launches.

**L4-3**
- Severity: minor
- Location: `tests/test_sel176_an_unreadable_config_value_does_not_stop_promotion.py:185`
- Evidence: this is the test for "recorded once". I found no test name in the file that covers a failed `release_view`, and the probe in L2-3 shows that case records every time.
- Fix: Parametrize it with each `RELEASE_VIEW_KEYS` entry missing.

## Lens 5: Provenance and evidence

**L5-1**
- Severity: minor
- Location: `seldon/commands/dispatch.py:1722`, `:1729`, `:1731`
- Evidence:
```python
out = UL.retire(path, by=actor, reason=reason.strip())
...
project_dir = Path.cwd()
append_event(project_dir, make_event(event_type=UL.EVENT_LIFTED, ...))
```
- Why it matters: The record is renamed before the working directory is known to be a seldon project. If the append fails, the machine's hold is gone with no event. In a plain directory the default placement would start a stray `seldon_events.jsonl`.
- Fix: Load the project configuration and resolve the store before `retire`, and refuse outside a project.

**L5-2**
- Severity: minor
- Location: `docs/design/` (AD-034 ADDENDUM 35; AD-036 ADDENDUM 24 and 25); cited at `seldon/commands/dispatch.py:320` and `:4825`
- Evidence: two different files each carry the number AD-034 ADDENDUM 35. Line 320 means fix-first ordering; line 4825 prints the same citation for the scheduled-run hold.
- Why it matters: A citation in an operator-facing refusal resolves to two decisions.
- Fix: Renumber the later file of each pair, update its citations, and have `seldon verify` refuse a duplicate (note, addendum number).

## Lens 6: Adopter readiness

**L6-1**
- Severity: major
- Location: `seldon/core/sessions_port.py:74`; `pyproject.toml:10`
- Evidence: `CliRunner(mix_stderr=False)` with the dependency `"click>=8.0"`. This environment has Click 8.1.7, which accepts the argument. Click 8.2 removed it (from my knowledge; not run here).
- Why it matters: A fresh install following the README resolves a newer Click, and the test scaffold that installs this stand-in then hits a `TypeError`. `tests/test_sel052_status_json_stdout.py:31` and `tests/test_sel064_release_sealed.py:63` use the same argument.
- Fix: Build the runner in one helper that passes `mix_stderr` only when the signature has it, or cap Click below 8.2.

**L6-2**
- Severity: minor
- Location: `README.md:127`
- Evidence: "It also runs the stations: spend ceilings, Part checks, the stop gate and the session guard."
- Why it matters: Spend points no longer stop a session (L1-4), so an adopter would rely on a limit that is off.
- Fix: Say that spend is recorded, and that a stop exists only when `spend_kill_multiple` is set.

## Lens 7: Brittleness

**L7-1**
- Severity: minor
- Location: `seldon/commands/dispatch_worktree.py:922`, `:4262`, `:4429`, `:4490`
- Evidence: four hand-built `extra` dictionaries feed `_merge`, and each omits `lane`.
- Why it matters: Every new re-merge path must remember each fact a merge guard reads, and a missing key silently turns the guard off. L1-1 is the result.
- Fix: Replace them with one typed merge request built from the launch record, with required fields ("parse, don't validate").

**L7-2**
- Severity: minor
- Location: `seldon/commands/dispatch.py:832`
- Evidence: `_breaker_and_stale` now chains `remerge`, `regate`, `main_red_regate` and `supervisor_lost`, each with its own store scan, eligibility test and walk back to `in_progress`.
- Why it matters: The root cause is that "kept work that may land now" has no single model, so each incident adds another path with its own lock and evidence behaviour (L2-1).
- Fix: One landing queue: a pure rule that returns the kept branches due and why, and one consumer that runs outside the filing lock.

## Lens 8: Configuration keys

- I searched `seldon/` and `scripts/` for every key name in `seldon.yaml`. The only names with no match are test-file paths used as map keys under `coverage_map.source_readers` and `budget.must_run`, which are data. This is a name match, so a common word could hide an unread key.
- `review.enabled`, `since`, `branch`, `code` and `exclude` (`seldon.yaml:668`) are not read by seldon. The file says so and names factory as the reader, so this is not a finding.

## Synthesis

**Executive summary**
1. The extraction of the finish and merge rules into pure modules preserves the guards it moved.
2. The serious defects are in the new recovery paths, not in the refactor.
3. An R42 re-merge skips the coordination lane's write allow-list (L1-1).
4. Reaping a dead in-place holder can leave its session running beside a new one (L1-2).
5. An R42 re-merge runs a full gate while holding the filing lock (L2-1).
6. A fresh install is likely to break the test scaffold on Click 8.2 or later (L6-1).
7. The usage-limit trial can be used up by a repository that never launches (L2-2).
8. Two condition handlers fail outside their stated bounds (L2-3, L2-4).
9. No token limit stops a running session here, while the README says one does (L1-4, L6-2).
10. Three addendum numbers each name two different decisions (L5-2).

**Fix first**
1. L1-1, with the shared builder from L7-1.
2. L1-2.
3. L2-1.

**What the suite should add**
- A lane branch through every re-merge path.
- A real surviving child after the holder is killed.
- An assertion that no gate command runs while the filing lock is held.
- Deletion and rename of another task's registered file.
- An unreadable release view across several passes.
- A trial claimed by a pass whose launch gates then refuse.
- One run on the newest Click that `pyproject.toml` allows.

**Verdict:** On the main path the snapshot largely does what its notes claim. A finished session is classified by a tested rule, merges only on recorded evidence, and its task state is re-read under the lease just before the fast-forward. The claim fails on the recovery paths. The R42 re-merge does not apply every merge rule, although its own addendum says it does. "One session at a time" no longer holds when a holder dies alone. The README's Resilience and Auditability guarantees are therefore only partly met until L1-1, L1-2 and L5-1 are fixed. This verdict covers only the files in this diff, and the suite result is not part of it.

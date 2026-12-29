# Independent multi-lens review: seldon, span 44dd12de to 938c4a82

## What was read and run

**Read:**
- The diff, `CLAUDE.md`, the top-level `~/GitHub/CLAUDE.md`, `README.md` and AD-034 ADDENDUM 66.
- The code around each change, and seven of the test files the span changes.
- AD-020 is present, but I did not open it.

**Not run:** the suite and lint, as instructed. All Neo4j paths (`governed.sync`, `task close`, `verify`) were reviewed by reading.

**Run in the review sandbox.** A passing case shows only that case.

| Code | Case | Result |
|---|---|---|
| Imports, each alone in a fresh process | 18 changed modules | All import. |
| `seldon.mcp_server` | Import | Did not finish: it opens `.env`, which the sandbox forbids. Reviewed by reading. |
| `unless_held`, `commit_writes(guard=)` | Planted hold | Refused with `StateMoved` and nothing written. With `over=` the same reason, the guard passes and the event is appended. |
| `redrive` | Stubbed driver, person's hold in the store | Without `stop`, the guard refuses. With the lift's `stop`, no guard is passed (L2-3). |
| `auto_redrive` | Three tasks, the second refused | Raises. The third task and the lift step are never reached (L2-4). |
| `events.fold` in a scope | Two reads, then an append | Reader ran once, then again after the append. Changing the answer did not leak. |
| `parsed_yaml` | Date and list, then bad YAML | Each caller got its own copy. Bad YAML raised. |
| `_ancestry` | Held, not held, gone commit, gone tip, short id | True, False, False, `AncestryUnread`, True. |
| `gate_settings_at` | 13 versions of main's `seldon.yaml` | 11 behaved as documented. Two raised (L2-1). |
| `regate` | Kept tree with a non-UTF-8 dirty path, plus a second candidate | Raised `UnicodeEncodeError`, with no record for either (L2-2). |
| `_worktree_env` and the shell limit | 300, 601, `True`, absent | `300000`, refused, refused, unset. |
| `signal_refusal` | 15 shell spellings | All 13 carrying `pkill` or `killall` refused. `kill 5` and a script file allowed. |
| `cut_over_commit` | No cut-over, cut-over, shallow clone | None, found, refused with the `--unshallow` advice. |
| `dropped_documents`, `validate_transition` | Gone, kept and retired documents | Split correctly. `Document` leaves `retired`; `Section` and `Ruling` cannot. |

## Guards the change removed or moved

| Removed or changed | What it guarded | What guards it now |
|---|---|---|
| `now_held != held` check in `regate` | A hold set while checks ran | `unless_held` under the store lock, `seldon/commands/dispatch_worktree.py:1075`, passed at `:5351` |
| Hold filter in `lost_candidates` for explicit calls | Landing over a hold | Kept for passes at `:1131`. A named `regate` lifts it through `held=`, by design. |
| `is_ancestor` returning False on any git error | Nothing: an error was read as "no" | `_ancestry`, which raises at `:5384`. The caller skips that task. |
| `_newest_finish` | Which finish a redrive answers | `redriven_finish` in `seldon/core/interruption.py` |
| `append_event` for a merge redrive | Nothing beyond the append | `commit_writes(guard=)` in `seldon/core/redrive.py` |
| Strict UTF-8 decoding in `WT.git` | Kept undecodable text out of everything downstream | **Nothing at the event-store boundary** (L2-2) |
| `declined: []` and the other `Document` transitions | Terminal states | Widened on purpose. The children stay terminal (L5-1). |
| Session-long gate settings | One set of settings per round | `gate_settings_at`, once per attempt. Incomplete (L2-1). |

## Lens 1: Scope and invariants

The invariants this span touches, and where each is enforced:

- **A person's hold is lifted only by a person.** Enforced at `seldon/commands/dispatch_worktree.py:1075` and `seldon/core/redrive.py:340`. The wait-lifting path is exempt (L2-3).
- **AD-034-R79: when main's settings do not load, the gate runs under the session's copy.** Enforced at `seldon/commands/dispatch_worktree.py:2462`, for three exception types only (L2-1).
- **A branch cannot loosen its own gate.** Enforced: `gate_settings_at` reads the commit on main, never the worktree.
- **One unreadable candidate stops only itself (SEL-349).** Enforced inside the `try` in `regate`, but not at the write after it (L2-2).
- **An empty ledger retires nothing.** Enforced in `governed.sync` by the `view.events == 0 and live_docs` refusal.

## Lens 2: Correctness

- **ID:** L2-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:2462`, `seldon/commands/dispatch_worktree.py:3856`, `seldon/core/dispatch.py:1486`
- **Evidence:**
  ```
  except (D.DispatchConfigError, yaml.YAMLError, UnicodeDecodeError) as exc:   # :2462
  block["cadence"] = C.validate_cadence(block.get("cadence"))                  # dispatch.py:1486
  class CadenceConfigError(ValueError):                                        # cadence.py:92

  run: cadence: 5  -> RAISED CadenceConfigError: dispatch.cadence must be a list of entries, got int
  run: dispatch: 5 -> RAISED TypeError: argument of type 'int' is not iterable
  ```
- **Why it matters:** `load_dispatch_config` wraps its sibling loaders' errors as `DispatchConfigError`, but not the cadence loader's. A malformed `cadence` entry on main therefore raises out of `_merge`, whose caller catches only `LeaseHeld`. The finished session's outcome is not recorded, which is the case AD-034-R79 says cannot happen. `sweep_at_finish` has the same gap, after the merge and before the push.
- **Fix:** In `load_dispatch_config`, catch `C.CadenceConfigError` and raise `DispatchConfigError`, as the neighbouring blocks do. Also refuse a `dispatch` value that is not a mapping before the key loop.

---

- **ID:** L2-2
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:5309`, `seldon/commands/dispatch_worktree.py:5337`, `seldon/core/events.py:677`
- **Evidence:**
  ```
  record.update(outcome="fail", reason="uncommitted_changes", files=dirt[:20], ...)   # :5309, inside the try
  S._emit(project_dir, session_id, EVENT_REGATED, record)                             # :5337, outside it
  data = text.encode("utf-8")                                                         # events.py:677

  run: dirty: ["'caf\udce9.txt'", ...]
  run: regate: RAISED UnicodeEncodeError ... surrogates not allowed
  run: regated events written: []
  ```
- **Why it matters:** `WT.git` now carries undecodable bytes as surrogates, and `dirty_paths` (which uses `-z`, so paths are unquoted) hands them to a strict UTF-8 store. One kept tree with such a path aborts the whole regate step, so later candidates are not read. That is the failure SEL-349 set out to end, moved from the read to the write. `_merge` passes the same `dirt` list into its finish record at `:2912`, so by reading it has the same fault. I produced it on macOS with a committed Latin-1 path that is absent from disk.
- **Fix:** Spell undecodable bytes out once, where paths become record data. Give `worktree` one helper with `_error_text`'s encoding rule and use it for every path list placed in an event. Add a regate test with a non-UTF-8 path, not only non-UTF-8 content.

---

- **ID:** L2-3
- **Severity:** minor
- **Location:** `seldon/core/redrive.py:340`, `seldon/core/redrive.py:642`
- **Evidence:**
  ```
  guard = unless_held(project_dir, task_id) if actor == DISPATCHER and stop is None else None

  run: with the lift's stop: no guard | without: t is held by a person (operator: hold, do not run)
  ```
- **Why it matters:** `lift_satisfied_waits` reads each task's block reason, then queries other projects' graphs, then lifts the block. If a person replaces the reason with a hold in that time, the lift overrides it. This is the race REVIEW-026 F-01 closed on the other paths.
- **Fix:** Have `lift_satisfied_waits` pass the reason it judged, and build the guard as `unless_held(project_dir, task_id, over=<that reason>)`. `over` already means "this hold may be lifted, a newer one may not".

---

- **ID:** L2-4
- **Severity:** minor
- **Location:** `seldon/core/redrive.py:428`, `seldon/commands/dispatch.py:1076`
- **Evidence:**
  ```
  done.append(redrive(project_dir, driver, database, domain_config, b["id"], "dispatcher", ...))
  except (RD.RedriveRefused, ValueError) as exc:
      click.echo(f"redrive: automatic redrive NOT done: {exc}", err=True)
      return []

  run: RAISED RedriveRefused ... tried ['a', 'b']   (c and the lift step never reached)
  ```
- **Why it matters:** The new guard makes a refusal an expected answer for one task, but here it ends the batch. The message says the redrive was not done, although the tasks before the refusal were redriven. The next pass recovers. `merge_redriven` has the same unguarded call.
- **Fix:** Catch `RedriveRefused` per task in `auto_redrive`, `lift_satisfied_waits` and `merge_redriven`, say it, and continue. `_finish_launch_failed` already does this.

---

- **ID:** L2-5
- **Severity:** note
- **Location:** `seldon/mcp_server.py:551`
- **Evidence:** `closing_note=note if state == "completed" else None`, followed by an output line that prints `note: {note}` whenever `note` is truthy.
- **Why it matters:** A note of only spaces is dropped by the planner but reported as if stored. `seldon_task_close` and the CLI both test `note.strip()`.
- **Fix:** Use the same `note.strip()` test in `seldon_task_update`.

## Lens 3: Security and egress

- No finding. The span adds no network call, dependency or Dockerfile.
- The `pickle` in `workspace_port.parsed_yaml` only loads bytes the same process wrote.
- The signal guard refused every one-dash and two-dash bash spelling I tried.

## Lens 4: Tests

- **ID:** L4-1
- **Severity:** minor
- **Location:** `tests/test_a_merge_gate_runs_under_mains_settings_now.py`, `test_every_way_mains_file_can_fail_to_load_keeps_the_copy_that_did`
- **Evidence:** The parameters are `not_yaml`, `not_a_mapping`, `no_dispatch_block` and `no_file`.
- **Why it matters:** The name claims every way to fail, but no case has a sub-loader raise its own type. That is why L2-1 passes the suite.
- **Fix:** Add a malformed value for each sub-loader that `load_dispatch_config` calls, starting with `cadence: 5`, plus `dispatch: 5`.

---

- **ID:** L4-2
- **Severity:** minor
- **Location:** `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py:271`
- **Evidence:**
  ```
  try:
      RD.auto_redrive(w.p, ..., probe=probe, leave={w.ids["a"]})
  except RD.RedriveRefused as exc:
      assert HOLD in str(exc)
  ```
- **Why it matters:** The test passes whether or not the refusal escapes, and it excludes the other task. It cannot see that a refusal drops the rest of the batch (L2-4). It also stubs out `lift_satisfied_waits`, the one path with no guard (L2-3).
- **Fix:** Put a second redrivable task after the held one and assert it is redriven. Add a test that sets a hold while `unsatisfied_waits` runs.

---

- **ID:** L4-3
- **Severity:** note
- **Location:** `tests/test_a_session_is_given_its_default_shell_limit.py`, `test_every_launcher_builds_its_environment_where_the_limit_is_laid`
- **Evidence:** `assert "_worktree_env(project_dir, spec, cfg)" in inspect.getsource(module)`
- **Why it matters:** It matches text anywhere in a module, so it does not show the value reaches a session from each launcher. The test's own docstring says why it was done this way.
- **Fix:** Have the existing stub-CLI dispatcher tests record `BASH_DEFAULT_TIMEOUT_MS` and assert it once per launcher.

## Lens 5: Provenance and evidence

- **ID:** L5-1
- **Severity:** major
- **Location:** `seldon/commands/governed.py:73`, `seldon/core/governed.py:881`, `seldon/core/governed.py:1034`, `seldon/domain/research.yaml:1482`
- **Evidence:**
  ```
  "To govern them again: `make -C governed catalog && make -C governed sweep`, then sync."   # governed.py:73
  Document: retired: [cataloged, held, admitted, declined]                                  # research.yaml:1482
  Section, Ruling: retired: []

  run: Section retired admitted RAISED InvalidStateTransition: ... terminal state
  ```
  The change's own test asserts that after a restore `governed_docs().symbol == "pass"` while the document's ruling is still `retired`.
- **Why it matters:** The new comment calls a sync from a branch without the file "an ordinary event" and makes the document recoverable. The same sync retires its sections and rulings for good, when the ledger dropped those too. The document returns as `admitted` and `verify` passes, but its content is missing from the live graph. For a document kept because its file is still there, the printed remedy cannot bring those children back. Retiring children is older behaviour. The recoverable parent, the green check and the remedy text are new.
- **Fix:** Give `Section`, `Ruling` and `Passage` a way back from `retired`, used only when their document is restored or the ledger holds the same id with the same content hash. Until then, make `verify` report live documents whose ledger children are retired, and correct the remedy text.

---

- The gate record now names each setting that moved, with both values. That closes a real gap for `gate_run` and `gate_recorded`.

## Lens 6: Adopter readiness

- No finding from this span. The README's install and test commands agree with `CLAUDE.md`. I did not run them.

## Lens 7: Brittleness

- **ID:** L7-1
- **Severity:** minor
- **Location:** `seldon/core/redrive.py:264`, `seldon/core/artifacts.py` (`commit_writes`)
- **Evidence:** Each path out of `blocked` must remember to pass a guard. `_reopen` does, `redrive` does unless `stop` is given, and `complete_returned` (`seldon/commands/dispatch_worktree.py:4048`) passes only `compare=True`.
- **Why it matters:** REVIEW-018, 019, 025 and 026 each patched one more caller for the same race. The root cause is that the rule "a person's hold outranks the dispatcher" lives in the callers and not in the transition.
- **Fix:** Enforce it once, in `transition_task` and `commit_writes`: a dispatcher write that takes a task out of `blocked` checks the hold by default, and a caller must name the hold it lifts. This is a guarded state transition with the authority check inside the transition.

---

- **ID:** L7-2
- **Severity:** note
- **Location:** `seldon/core/dispatch.py`, `static_check_codes`
- **Evidence:** A hand-kept tuple of 18 codes repeats what `static_checks` writes. A test parses the source to keep the two equal.
- **Why it matters:** Two lists plus a source-reading test stand in for one definition.
- **Fix:** Declare the codes once as an enum, and have `static_checks` build its failures from it.

## Lens 8: Configuration keys

- **ID:** L8-1
- **Severity:** note (predates this span)
- **Location:** `seldon.yaml:497`, `seldon/core/gate_reach.py:137`
- **Evidence:** `max_age_s: 172800`, under the comment "Read by no code since SEL-297". `gate_reach.py` validates and copies it, and nothing acts on it.
- **Why it matters:** It looks like a live staleness limit on the reach table and limits nothing. The file says it stays for rollback to an older release.
- **Fix:** Remove the key once no release before SEL-297 can be rolled back to, and record that condition as a task.

---

- The new key `session_shell_timeout_s` is read and validated (`seldon/core/dispatch.py:1226`) and applied (`seldon/commands/dispatch.py:3253`).
- I searched the package for every `dispatch` key down to three levels. Each name appears somewhere in the Python source, which does not prove each one has an effect.

## Synthesis

**Executive summary**

1. No blockers. Three major findings, two of them reproduced by running the code.
2. A malformed `cadence` on main crashes the merge round, against AD-034-R79 (L2-1).
3. A non-UTF-8 path in one kept tree still aborts regating for all of them (L2-2).
4. A restored governed document passes `verify` while its sections and rulings stay retired (L5-1).
5. The hold guard is sound where it is applied, but the wait-lifting path skips it (L2-3).
6. One refused task ends the automatic redrive batch for that pass (L2-4).
7. Reading gate settings from main's commit is correct, and a branch cannot loosen its own gate.
8. The ancestry, shallow-clone and signal-guard repairs held in every case I tried.
9. The per-pass `fold` and YAML caches kept callers' copies separate and noticed a new append.
10. Two new tests are worded more broadly than what they check (L4-1, L4-2).

**Fix first**

1. **L2-1:** wrap the cadence error in `load_dispatch_config`. It is a small change that restores a stated ruling.
2. **L2-2:** make path lists storable before they enter an event.
3. **L5-1:** give a restored document its children back, or make `verify` say they are missing.

**What the suite should add**

- One malformed value for each sub-loader, run through `gate_settings_at` and `sweep_at_finish`.
- `regate` and `_merge` with a dirty path that is not UTF-8.
- A hold set during `lift_satisfied_waits`.
- A redrive batch in which a middle task is refused.
- A document restored after retirement, asserting what `verify` says of its children.

**Verdict**

For the code in this span, the repository mostly does what its notes claim. The merge gate reads main's settings, holds are judged under the store lock on most paths, and git errors are no longer read as answers. Three claims are stronger than the code. "When main's settings do not load, the gate runs under the session's copy" fails for two shapes of bad configuration. "One unreadable candidate stops only itself" fails when the unreadable part is a path. A governed document reported as restored is restored without its content. The Neo4j paths were judged by reading only, so this verdict does not cover how they behave when run.

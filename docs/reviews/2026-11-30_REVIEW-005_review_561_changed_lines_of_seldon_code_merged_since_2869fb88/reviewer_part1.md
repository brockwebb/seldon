# Review: change /tmp/chg_r5a (SEL-070/073/077/078 remediation snapshot)

**Suite:** not run. The dispatching session runs it, as instructed.
**Lint:** `ruff` is not installed (`command not found`, `No module named ruff`), and `pyproject.toml` has no ruff config. `python -m pyflakes` (3.2.0) over the 16 changed source files reports 4 hits, and none of them are in lines this diff touches:
- `seldon/commands/dispatch.py:3051` and `:3053`: `# noqa: F401` re-exports.
- `seldon/commands/paper.py:782`: `datetime` and `timezone` imported but unused.

Two lines added by this diff are past the file's 120-column convention: `seldon/core/lane.py:182` (140 columns) and `seldon/core/reference_class.py:66` (124 columns).

## Deletion and condition accounting (every removed or changed guard line)

| Removed or changed line (diff) | What it guarded | What guards it now |
|---|---|---|
| `controls._resolve`: `os.path.expandvars(os.path.expanduser(value))` | Resolution of every path the guard checks: file-tool `_PATH_KEYS`, Bash words and cd targets. A literal `$` (for example `cc_tasks/$x.md`) or an env-var spelling resolved to a path and was checked. | `controls.py:191` now returns None for any word containing `$`, so `_hit(None)` passes. For Bash this is the declared `shell_variable` gap (`controls.py:108`). **For file tools (Read, Edit, Write, Grep path) nothing guards it.** See L3-1. |
| `_command_reach` glob: `os.path.expandvars(...)` | Glob words that hold a variable | Nothing. `continue` at about `controls.py:356`, a declared gap. |
| `if not cur and w == "cd"` changed to `w in _CD_PROGRAMS` (`controls.py:223,247`) | Which words move the parser's working directory | `pushd` now moves it, but `pushd -n`, `popd` and `pushd +N` are not modelled. **Three spellings refused before are now passed.** See L3-2. |
| `review_premises`: `if r.get("timed_out"): outcome = "unrunnable"` | A timed-out task premise is not read as `false` | `stations.py:1604` (`check_outcome`), called at `:1625`. Still guarded. |
| `lane.review_project_premises` old outcome mapping | Project-premise outcome | `lane.py:200` → `check_outcome`. The refusal still covers every non-`true` row (`lane.py:203`). Still guarded. |
| `premise_timeout_streaks`: reset of every count on any `premise_false` | The timeout escalation episode | `stations.py:1723-1729`: only the named rows are popped, and all are reset when the refusal has no rows. Guarded, with the behaviour change noted in L2-3. |
| Three deleted `_parse_ts` (dispatch ×2, interruption, stations) | None on empty or unparseable input | `timestamps.py:17-32`. Same guard, and it now also normalises to UTC. |
| `events.append_events` / `kept_events.append_raw`: direct `open("a")`, write, fsync | Single write plus fsync | `events.py:129-150`: still one fsync, now under `flock`. A partial `os.write` is looped. |
| `reconcile.desktop_quiet_s`: `value < 0` condition | Quiet-period validity | Widened at `reconcile.py:103` (unknown keys) and in the `isfinite` check. Still guarded. |
| `classify`: unconditional `desktop_quiet_s(config)` | Malformed `reconcile:` block refused on every call | `reconcile.py:322`. Now only when `desktop_write` is asked. Full passes still refuse through `dispatch.py:386-391`, and journal-only calls no longer do (intended, F-07). |
| `_commit_desktop_write` docstring: "The graph is not touched from the reconciler" | Reconciler independence from Neo4j | Removed. The reconciler now opens the graph under the lease (`reconcile.py:535-543`), and a broad `except Exception` at `:541` turns failures into `unregistered` rows. |
| `paper.py`: retired-ref note printed inside `elif status == "updated"` | (output only) | Widened to every status. |
| `_merge`: `with lease_cm():` changed to `with lease_cm(), EV.store_lock(...)` | Fast-forward window | Lock added (`dispatch_worktree.py:1624`), released at `:1474` and `:1668`. |

## Lens 1: Scope and invariants

**L1-1**
- **Severity:** major
- **Location:** `seldon/core/controls.py:191`, `seldon/core/controls.py:399`
- **Evidence:** AD-038-R44's guard checks a file tool's path argument through `_resolve`, and `_expand` now returns None for any `$`. Probe (scratch copy of the pre-change module compared with this snapshot; root is `<wt>/cc_tasks`):
  ```
  old: Edit file_path=<wt>/cc_tasks/$/../x.md -> GUARD ... | new -> None
  old: Read file_path=<wt>/cc_tasks/$x.md     -> GUARD ... | new -> None
  ```
- **Why it matters:** The invariant "a file tool's path argument naming a guarded root is refused" no longer holds for any literal path containing `$`. File tools do no shell expansion, so the F-10 rationale (the session shell's values differ) does not apply to them. No plant or known-gap entry covers file tools, so `limits_tried` reports `ok` over a gap nobody has recorded.
- **Fix:** Apply `_expand`'s `$`→None rule only to Bash words (`simple_commands`, `command_paths`, `_command_reach`). File-tool `_PATH_KEYS` values should be resolved literally (`expanduser` only; no `$` handling). Add a planted Read/Edit control with a `$` path component.

**L1-2**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:1624`, `seldon/core/events.py:52-53`
- **Evidence:** The merge locks `project_dir / S._store_rel(config)` (from `event_store.path`), but every appender locks `_events_path` = `project_dir / EVENTS_FILENAME`.
- **Why it matters:** AD-034-R43 says every append and the merge window take one lock. That is true only while `event_store.path` equals the hardcoded filename. A project that sets another path gets two different locks and the race comes back.
- **Fix:** Pick one source of truth. Either the writers resolve the store path from config, or `event_store.path` is refused at load when it differs from `EVENTS_FILENAME`.

## Lens 2: Correctness

**L2-1**
- **Severity:** major
- **Location:** `seldon/core/controls.py:223`, `seldon/core/controls.py:247`
- **Evidence (old → new, cwd = worktree):**
  ```
  pushd -n /tmp && cat cc_tasks/x.md            GUARD -> None
  pushd /tmp && popd && cat cc_tasks/x.md       GUARD -> None
  pushd /tmp && pushd +1 && cat cc_tasks/x.md   GUARD -> None
  ```
- **Why it matters:** Following `pushd`'s target without modelling `-n` (no directory change), `popd`, or the `+N` and `-N` rotations moves the parser's `here` somewhere the shell is not. Three spellings that were refused before this change are now passed. Bash itself still runs from the guarded parent.
- **Fix:** In `simple_commands`, treat `pushd -n` as not changing the directory. Treat `popd`, `pushd +N/-N`, and `cd -` as making the directory unknown: set `here` to None so later relative words are unresolvable and refused, or report them as a known gap and plant them. Do not leave `here` at the last pushed path.

**L2-2**
- **Severity:** minor
- **Location:** `seldon/core/events.py:110-120`
- **Evidence:** `fcntl.flock(fd, fcntl.LOCK_EX)` has no timeout and no diagnostic. The window it covers (`dispatch_worktree.py:1624-1668`) runs hooked `git commit`s, `WT.rebase`, `dedupe()`, and a full register `verify()`.
- **Why it matters:** Every MCP tool call, Claude Code hook and supervisor append blocks silently for the whole window. A subprocess started inside the window that appends synchronously deadlocks forever: parent waits on git, git on the hook, the hook on the flock. `tests/test_sel078_store_lock.py:136-147` only passes because its hook gives up after `HOOK_TICKS`.
- **Fix:** Take the lock with `LOCK_EX|LOCK_NB` in a polling loop up to a configured ceiling (for example `dispatch.store_lock_wait_s`). On expiry, raise a named error that includes the holder's pid, which the holder writes to a sidecar file. Document in AD-034-R43 that no step inside the window may start a process that appends.

**L2-3**
- **Severity:** note
- **Location:** `seldon/core/stations.py:1723-1729`
- **Evidence:** A `premise_false` refusal now pops only the named rows, so premise B's count of 2 survives while c13 holds the task on A's Issue.
- **Why it matters:** After the Issue is resolved, possibly days later, B's first slow pass reaches the limit. That is the "one slow pass needs a person" case AD-038 ADDENDUM 21 set out to remove.
- **Fix:** End every count on a `dispatch_launched` or on the first pass after a hold ends, not only on a launch. Or record that the count spans holds as an explicit ruling.

**L2-4**
- **Severity:** note
- **Location:** `seldon/core/reconcile.py:535-543`
- **Evidence:** The broad `except` returns `[]` registered and all base files as unregistered.
- **Why it matters:** A multi-file call that registered file 1 and then raised on file 2 would report file 1 as "NOT registered". Today only one path per call reaches it (`_commit_desktop_write`), so this is latent.
- **Fix:** Let `register_committed_tasks` return partial results on a mid-loop failure, rather than wrapping it from outside.

## Lens 3: Security and egress

**L3-1**
- **Severity:** major
- **Location:** `seldon/core/controls.py:191`, `seldon/core/controls.py:399`
- **Evidence:** Same as L1-1. Read, Edit, Write and Grep paths containing `$` bypass the R44 guard after this change.
- **Why it matters:** The session guard keeps dispatched sessions out of `deny_paths` and `secrets_dir`. If Claude Code normalises `..` lexically (Node `path.resolve`), `<root>/cc_tasks/$/../x.md` reaches the file. That part is plausible but was not demonstrated against the CLI.
- **Fix:** As in L1-1.

**L3-2**
- **Severity:** major
- **Location:** `seldon/core/controls.py:247`
- **Evidence:** Same as L2-1.
- **Why it matters:** These are new misses that the change's own controls do not plant.
- **Fix:** As in L2-1. Add `pushd_no_change`, `popd`, and `cd_dash` either to `PLANTED_SPELLINGS` or to `KNOWN_GAP_SPELLINGS` with their plants.

**L3-3**
- **Severity:** note
- **Location:** `seldon/core/events.py:129-150`
- **Evidence:** An MCP server or Desktop process started before this change runs the old unlocked `append_events` until it restarts ("MCP schema fixed at server start").
- **Why it matters:** AD-034-R43's "every append takes this lock" is false until every long-lived process restarts.
- **Fix:** State the restart requirement in the merge's release notes or in `seldon go`. Optionally the merge can refuse when a store writer older than the lock code is running (pid plus code-hash file).

## Lens 4: Tests

**L4-1**
- **Severity:** major
- **Location:** `tests/test_sel073_part_a.py:116-142`
- **Evidence:** The `$` tests cover Bash words only (`test_part_a_a_variable_is_not_resolved_with_the_hooks_environment`, `..._glob_word_holding_a_variable...`). No test calls `refusal` with a file tool and a `$` in `file_path` or `path`.
- **Why it matters:** L1-1 passes the suite.
- **Fix:** Add a parametrised test where a Read, Edit or Grep path containing `$` under a guarded root is refused.

**L4-2**
- **Severity:** major
- **Location:** `tests/test_sel073_part_a.py:92-110`
- **Evidence:** The cd and pushd tests cover `cd -P`, `cd --` and `pushd dir`. None covers `pushd -n`, `popd`, `pushd +N` or `cd -`.
- **Why it matters:** L2-1's three regressions pass the suite.
- **Fix:** Add those spellings and assert refusal, or assert that the controls report them as `known_gap`.

**L4-3**
- **Severity:** minor
- **Location:** `tests/test_sel078_store_lock.py:136-147`
- **Evidence:** The post-commit hook stops waiting after `HOOK_TICKS`. The test therefore proves the append lands after the fast-forward, and it also hides the deadlock that a hook waiting without a limit would cause.
- **Why it matters:** The suite shows the lock works but not that the window is safe from appending subprocesses (L2-2).
- **Fix:** Once L2-2's ceiling exists, add a test with an appender that waits without limit, asserting that the named lock-timeout error fires rather than a hang.

**L4-4**
- **Severity:** note
- **Location:** `pyproject.toml:31-33`
- **Evidence:** pyflakes is wired in only as an F811 test (`tests/test_sel077_part_b.py`). F401 hits exist (`paper.py:782`), and ruff is not installed.
- **Why it matters:** The suite has a lint check for one rule. There is no lint gate.
- **Fix:** Add `ruff` to the dev extras with a `[tool.ruff]` select list (F at least) and put it in `dispatch.gate_command`.

## Lens 5: Provenance and evidence

**L5-1**
- **Severity:** minor
- **Location:** `seldon/core/reconcile.py:532`, `seldon/core/reconcile.py:540`
- **Evidence:** `DC.register_committed_tasks(project_dir, config, list(paths), "desktop")` runs inside the dispatcher's reconcile pass. The registration events carry actor `desktop` and the dispatcher's process session id.
- **Why it matters:** The record says Desktop registered a task that the reconciler registered on Desktop's behalf. The writer and the registrar are conflated.
- **Fix:** Register with actor `dispatcher`, with a `written_by: desktop` (or `on_behalf_of`) field in the payload. This matches how the reconcile commit message already names its writers.

**L5-2**
- **Severity:** note
- **Location:** `seldon/core/reconcile.py:65-66`, `seldon/commands/dispatch.py:458-462`
- **Evidence:** `desktop_write` is the last class reconciled, so registration events written after the `event_store` class commit leave the store dirty. `_written_after` then names it, and c7 refuses that pass.
- **Why it matters:** Every Desktop-written task file costs one refused pass before it can launch.
- **Fix:** After `desktop_write` registers anything, re-run the `event_store` class commit within the same reconcile.

## Lens 6: Adopter readiness

**L6-1**
- **Severity:** minor
- **Location:** `README.md:23-25`
- **Evidence:** "The `dev` extras carry ... pytest, pytest-asyncio, pytest-xdist ... and pytest-randomly." `pyproject.toml:33` now adds `pyflakes>=3.2`, which the suite needs.
- **Why it matters:** The README's list of dev dependencies is stale.
- **Fix:** Add pyflakes, and the F811 test that needs it, to that sentence.

## Lens 7: Brittleness

**L7-1**
- **Severity:** major
- **Location:** `seldon/core/controls.py:95-110`, `seldon/core/controls.py:240-262`
- **Evidence:** Each review adds spellings (REVIEW-001: 3, REVIEW-002: 3, REVIEW-003: 3 followed and 4 gaps), and this round's additions introduced L2-1. The module is marked `# KLUDGE:` naming PL-018.
- **Why it matters:** A denylist parser of shell cannot converge (the module says so itself), and every patch can open a new hole, as `pushd` did here.
- **Fix:** The root cause is userspace mediation. The known pattern is complete mediation by the OS: Claude Code sandbox `denyRead` or a macOS `sandbox-exec` profile on the dispatched session, which is PL-018. Schedule the sandboxed pilot dispatch and freeze the parser instead of extending it.

**L7-2**
- **Severity:** minor
- **Location:** `seldon/core/events.py:86-150`, `seldon/commands/dispatch_worktree.py:1624-1668`
- **Evidence:** This is the third mechanism around one race: R19's commit-journals-first, R20's named `ff_refused` files, and now R43's flock.
- **Why it matters:** The root cause is that the append-only event log is a git-tracked working-tree file shared by unsynchronised writers and by git's checkout, which replaces its inode.
- **Fix:** The known patterns are per-writer segment files merged by union (log-structured, as Kafka partitions or git-annex journals work) or a single-writer append daemon. Record the choice as an AD and stop patching the ff window.

**L7-3**
- **Severity:** minor
- **Location:** `seldon/core/reconcile.py:72`, `seldon/core/reconcile.py:103`
- **Evidence:** Unknown-key refusal is hand-coded per block. Here `CONFIG_KEYS` is a one-element tuple, following "as SEL-065's `stations.load_stations_config` refuses them".
- **Why it matters:** Each block gets strictness only after a review finds the gap. Blocks that have not been reviewed still ignore typos.
- **Fix:** Validate all of `seldon.yaml` against one schema at load (JSON Schema with `additionalProperties: false`; a `schemas/` directory already exists).

## Lens 8: Configuration keys

**L8-1**
- **Severity:** minor
- **Location:** `seldon.yaml:1-2` (`event_store.path`)
- **Evidence:** The key is read by `_store_rel` (`dispatch.py:336`), `reconcile.py:235`, `hooks.py:545` and others. It is ignored by every writer (`events.py:52-53`, which hardcodes `EVENTS_FILENAME`) and by every reader (`read_events`).
- **Why it matters:** The key is half-honoured. After this change the store lock depends on it (L1-2).
- **Fix:** Either make `_events_path` read it, or remove the key and refuse it at load.

Lens 8 found nothing else in the touched keys. `reconcile.desktop_quiet_s` (`seldon.yaml:505`), `dispatch.stations.premise_timeouts_before_unrunnable` (`seldon.yaml:425`) and `stuck_after_passes` (`seldon.yaml:357`) are each read, and the `desktop_commit.deletable` example is commented out.

## Synthesis

**Executive summary**
1. The change is mostly sound remediation: one timestamp parser, one premise-outcome rule, per-premise timeout streaks, reconcile config strictness, and a store lock for the ff race.
2. Every removed timeout, outcome and quiet-period guard has a named successor line, except two in the session guard.
3. Removing `expandvars` from `_resolve` stopped the R44 guard checking file-tool paths that contain `$`. This was confirmed against the pre-change module.
4. Following `pushd` without modelling `-n`, `popd` or `+N` opened three Bash spellings that were refused before. This was also confirmed against the pre-change module.
5. Neither regression is planted or tested, so the controls and the suite both stay green over them.
6. The store lock is correct for the inode-replacement case and re-entrant in-process. It waits without limit and without a diagnostic, and it shares a deadlock shape with any appending subprocess started in the window.
7. The lock's path comes from `event_store.path`, while the writers' path is hardcoded. They agree only by default.
8. The reconciler now touches Neo4j to register Desktop task files, records them under the wrong actor, and costs a refused pass each.
9. No lint gate exists: ruff is absent, and pyflakes runs only as an F811 test.
10. The guard parser keeps growing per review, and PL-018 (OS-enforced deny) is the root-cause fix.

**Fix first**
1. L1-1 / L3-1: limit `$`→None to Bash words, resolve file-tool paths literally, and add a plant and a test.
2. L2-1 / L3-2: model `pushd -n`, `popd`, `pushd ±N` and `cd -` as no-change or unknown-directory, and plant them.
3. L2-2: a bounded store-lock wait with a holder diagnostic, plus a ruling that nothing in the window may start an appending process.

**What the suite should add**
- File-tool `$`-path refusals.
- The pushd, popd and `cd -` spellings.
- An appender that waits without limit inside the merge window, asserting the named timeout fires.
- A test that `event_store.path` set to a non-default value is either honoured or refused.
- A ruff F-rule gate.

**Verdict:** For the defects it targets, the snapshot does what its scope notes claim. Timeouts are unrunnable on both premise paths, the ff race is closed for current-code writers, malformed `reconcile:` blocks are named, and Desktop task files are registered. It also weakens the guarantee AD-038-R44 makes about the session guard. Two classes of request that the guard refused before this change now pass, and neither its planted controls nor its tests can see them. Until L1-1 and L2-1 are fixed, the claim that `limits_tried` "never says ok over a gap it knows of" is true only because these gaps are unknown to it, so the change should not merge as is.

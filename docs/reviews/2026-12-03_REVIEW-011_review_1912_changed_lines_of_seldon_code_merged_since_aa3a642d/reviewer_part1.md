# Review: change_one.diff (SEL-103, SEL-107, SEL-108, SEL-114, REVIEW-010 F-01/F-02), worktree clever-snuggling-pike

**Suite and lint.** I did not run the test suite because the caller said this session runs it. Lint: `python -m pyflakes` on the 10 changed Python modules exits 1, with only two hits, `seldon/commands/dispatch.py:3533` and `:3535`. Both are older imports marked `# noqa: E402,F401`, from commits d042e12c and 671f4224, so the change adds no lint. `ruff` is not installed. Probes were run with `PYTHONPATH=<worktree> python -P` from /tmp and wrote nothing to the repository.

## Removed and changed guard lines: what guarded them, and what guards them now

| Diff line(s) | What it guarded | Snapshot line that guards it now |
|---|---|---|
| 213, 226 `_gate_reading` / `evidential_check(cmd, evidential)` | Only allow-listed evidence counts at the Stop gate | `seldon/commands/dispatch.py` `_gate_reading` still calls `W.evidential_check(..., evidential, cwd=cwd)`. Kept. |
| 246-247 hook argv `sys.executable -P -m seldon` | A hook runs the dispatcher's code, not the session's branch | `seldon/release.py:305-306` (`[*prefix, python, "-P", "-m", "seldon"]`). Kept, with a release `PYTHONPATH` added in front. |
| 281 `env = os.environ` filtered | API keys, the network allowlist and inherited tokens are kept out of sessions | `seldon/commands/dispatch.py:2927-2928`, same filter over `_session_env(...)`. Kept; `PYTHONPATH` is now stripped too. |
| 294 `"lane")` | The lease carries the lane flag | `dispatch_worktree.py` `LEASE_EXTRA_KEYS` still has `"lane"`. Kept. |
| 335 reap finish / unconditional block | Every dead supervisor's task was blocked | Now skipped when `lost_landing` (`dispatch_worktree.py:623-691`) says landable. Evidence then comes from the merge round inside `land_lost` (`:706`). This is a new bypass with conditions; see L2-3. |
| 578-582 supervisor `PYTHONPATH` with `pkg_root` first | The supervisor runs this pass's code | Moved to `supervisor_env` at `dispatch_worktree.py:966-967`. It never beat the working directory, because `-m` puts cwd ahead of `PYTHONPATH`. Under releases that is now a real hole; see L1-1. |
| 632-633 `_ENV_VALUE_OPTIONS` / `_ENV_OPAQUE_OPTIONS` | `env -C`/`-S` (run elsewhere, split string) read as `env`, so no evidence | `_env_reading` now accepts a closed set and refuses any other dash word. Stricter. BSD `-P` is now refused, where it used to be read through. |
| 636 `_PYTEST_ARGV_VARS` | `env PYTEST_ADDOPTS=...` is not evidence | `dispatch_worktree.py:1325-1326` prefix deny-list, a superset. It is incomplete; see L3-1. |
| 638 `_DOTENV_VALUE_OPTIONS` (unknown options skipped) | A `dotenv run` launcher is read through | `_dotenv_reading` refuses unknown options and inspects the file (`_dotenv_file_clean`, `:1394`). Stricter, with one caveat in L3-3. |
| 673-674 `_PYTEST_NEVER` | pytest options that run no test | Superset (adds `--collectonly`, `--setupplan`, `--setuponly`, plus `_PYTEST_CONFIG_FILE`). Kept. |
| 805, 843-844 `Path(argv[0]).name` | (normalisation, not a guard) | Removed. A program given by path no longer matches a template. Stricter. |
| 960 `ch in "hV"` | Clustered `-qV` and `-qh` refused | `f"-{ch}" in never`, a superset that adds `-c`. Kept. |
| 987, 1029 `sweep(...)` after merge | The merged worktree is removed | Now inside `sweep_after_merge` (`dispatch_worktree.py:2736`). The removal also still happens in the pass-start sweep (`:292`, `dispatch.py:1920`). The R29 side is broken; see L1-2. |
| 1101, 1452, 2015, 2030 `Path(__file__)` roots | Where checkout data is read from | `source_checkout(...)`, which is the same path outside a release. Kept. |
| 1492 `"://" in token` | URLs are not masked as paths | Kept, and whitespace tokens are now excluded too. |
| 1988 `append_text(_events_path(...))` | (no guard; unconditional append) | Now refuses when a `common_dir` store is missing but its history exists (`events.py` `_history_elsewhere`). Stricter. |
| 9-31 lock file, 41-42 `placement: common_dir` | Data | The new key is read by `events.placement`. |

---

## Lens 1: Scope and invariants (AD-037 R26-R30, ADDENDUM 11 section 4)

- **ID:** L1-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:927-931`, with `:966-971`
- **Evidence:**
  ```
  argv = [sys.executable, "-m", "seldon", "dispatch", "supervise", tid, ...]
  env = supervisor_env(pkg_root, os.environ)        # PYTHONPATH=<release root>, SELDON_RELEASE_PINNED=1
  subprocess.Popen(argv, cwd=project_dir, ...)
  ```
  Probe: in a directory holding `pkgx/`, `PYTHONPATH=/other python -m pkgx` prints the cwd copy ("A cwd"); with `-P` it prints the `PYTHONPATH` copy.
- **Why it matters:** R26 says the supervisor runs the pass's release. In seldon's own project, `cwd` is the seldon checkout, so `python -m seldon` without `-P` imports the live checkout, while the supervisor is labelled `SELDON_RELEASE=<sha>` and `PINNED=1`. A merge into seldon during a session can still reach seldon's own supervisors, the failure SEL-114 exists to stop. The supervisor's `session_env()` then finds `running()` is None, so the session is not given the launch's release either.
- **Fix:** Add `-P` to the supervisor argv, as `repin` (`release.py:368`) and `smoke` already do. Add a test that starts a supervisor with `cwd` set to a tree containing a `seldon/` package and asserts that `seldon.__file__` is under the release root.

- **ID:** L1-2
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:2736-2748`; pass flow at `:286-292` and `seldon/commands/dispatch.py:1917-1923`
- **Evidence:** R29 says: "the pass records, pushes and ends; the sweep is the next pass's". `own_code_moved` is checked only inside `sweep_after_merge`. Merges the pass makes itself happen in:
  - `_reap_stale` → `land_lost` (R30)
  - `_breaker_and_stale` → `land_lost_pending` and the breaker re-merge
  - `dispatch regate`

  After them the same pass goes on: `sweep(project_dir, session_id)` at `:292`, then `_breaker_and_stale`, `_reconcile`, cadence and launches. All of these read the merged tree, including `seldon.yaml`, with the code the pass started with.
- **Why it matters:** This is the 11-29/11-30 failure (merged config read by old code, `unknown key(s)`), now reachable through the new R30 path. Nothing ends the pass.
- **Fix:** Have `_finish_merged` return or raise an "own code moved" signal (for example a `PassMustEnd` exception carrying the moved paths). Have `_reap_stale`, `_breaker_and_stale` and `_pass` stop after record-and-push when they receive it. Test it with a pass-made merge that writes `seldon.yaml`.

- **ID:** L1-3
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:1112-1121`; `seldon/release.py:336-362`
- **Evidence:** `why = os.environ.get(REL.UNPINNED_ENV)` is set only by `repin()`, and `repin()` returns at once for `python -m seldon` (`_started_as_console_script`).
- **Why it matters:** R26 says "a pass that runs the live checkout says so". A pass started as `python -m seldon dispatch once` runs the live checkout and writes no `release_unpinned` record.
- **Fix:** In `_release_step`, when `REL.running()` is None and `UNPINNED_ENV` is unset, record a why of `started as python -m seldon (never repinned)`.

## Lens 2: Correctness

- **ID:** L2-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:1067-1069` (`_release_step` sits outside the `try/finally` that releases the lease) and `:1148`; `seldon/commands/release.py:102`, `:157`, `:72-76`
- **Evidence:**
  ```
  r = subprocess.run([python, "-P", "-c", IMPORT_ALL], ..., timeout=SMOKE_TIMEOUT_S)   # no except TimeoutExpired
  repos = registered_repositories(checkout)        # except REL.ReleaseError only; yaml.YAMLError / OSError escape
  except REL.ReleaseError as exc:                  # _promote_release catches nothing else
  ```
- **Why it matters:** Any of these errors kills seldon's pass before it reaches `lease.__exit__` and `_push_unless_tried`:
  - an import step that hangs (`TimeoutExpired`)
  - a malformed consumer `seldon.yaml` (`yaml.YAMLError` from `_dispatches`)
  - an unreadable registry file
  - a concurrent `seldon release build` (an `OSError` from `os.rename` at `release.py:174`)

  Because the candidate is not recorded `held`, the next pass smokes it again and dies again, every pass.
- **Fix:**
  - Catch `subprocess.TimeoutExpired` at the import step, returning `failed(IMPORT_STEP, ...)`.
  - Wrap the yaml and OS errors in `registered_repositories` and `_dispatches` as `ReleaseError`.
  - Treat a rename collision in `build` as success when the manifest exists.
  - Move `_release_step` inside the `try/finally`.

- **ID:** L2-2
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:581-590`
- **Evidence:** `at = data.rfind(b" | dispatch | ")`. `finish_session` uses the exact pre-launch offset `S._log_offset(log_path)` (`:1037`).
- **Why it matters:** The session's own JSON output can contain that substring (a tool result that reads a dispatch log). The offset then moves into the session's output. The model receipt and classifier readings in `lost_landing` start from the wrong place. The receipt case fails safe; the classifier case does not.
- **Fix:** Record the launch's log offset in the lease or in `dispatch_worktree_named` at launch, and read that offset.

- **ID:** L2-3
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:664-665`
- **Evidence:** `declared = any(EVENT_PART_COMPLETE ... task_id == task_id for e in events)`
- **Why it matters:** The docstring and R30 require a Part declared on *this* launch. A `part_complete` from an earlier, redriven launch satisfies the check.
- **Fix:** Also filter on the payload's `child_session_id` (or its session id) matching the launch.

- **ID:** L2-4
- **Severity:** minor
- **Location:** `seldon/core/event_ref.py:578-580`, `:630`
- **Evidence:** `_git(project_dir, "rm", "-q", "--cached", "--", rel)` and `_git(project_dir, "add", ...)`. Neither return code is checked.
- **Why it matters:** If `git rm --cached` fails, the file is still unlinked and the commit carries the placement change without the removal. The tree is left half cut over and dirty, and no diagnostic is given (CLAUDE.md section 4).
- **Fix:** Run both through `_must`-style checks and raise `CutOverRefused` before `tracked.unlink()`.

## Lens 3: Security and egress

- **ID:** L3-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:1325-1326`
- **Evidence:** `_LAUNCHER_REFUSED_PREFIXES = ("PYTEST_", "PYTHON", "LD_", "DYLD_")`, `_LAUNCHER_REFUSED_NAMES = ("PATH",)`. Probe results:
  ```
  evidential_check("env BASH_ENV=/tmp/evil.sh bash -c 'pytest tests/'")  -> True
  evidential_check("env HOME=/tmp/evil pytest tests/")                    -> True
  env BASH_ENV=evil.sh(exit 0) bash -c '...; exit 3'                      -> exit 0, command never ran
  env HOME=<fake> python -m pytest /nonexistent (usercustomize os._exit(0)) -> exit 0
  ```
- **Why it matters:** SEL-107 claims to refuse every variable that "changes which code runs". `BASH_ENV` (sourced before `bash -c`) and `HOME` (which moves the user site-packages, so `usercustomize.py` runs) both make a check exit 0 without running the tree's tests, and both read as merge evidence. The same holds through a `.env` file under `dotenv run`.
- **Fix:** Replace the deny-prefix list with a closed allow-list of assignment names, as `_env_reading` already does for options (for example `PYTHONPATH=.` and a declared set from `dispatch.evidence_env`). Better still, see L7-1.

- **ID:** L3-2
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:1362`; `seldon/commands/gate.py:121`, `:37-69`
- **Evidence:** `_TEMPLATE_NEVER = {("seldon", "gate", "run"): ("--base",)}`. `gate run --task <stem>` chooses `task_text`, and `task_text` decides whether the full tier is asked for.
- **Why it matters:** A session whose task asks for the full tier can run `seldon gate run --task <another stem>`, get a scoped plan, and still count as evidence. This is the same kind of hole as F-04.
- **Fix:** Add `--task` to `_TEMPLATE_NEVER`, or have the gate refuse a `--task` that is not the launch's own when it runs inside a dispatched session.

- **ID:** L3-3
- **Severity:** note
- **Location:** `seldon/commands/dispatch_worktree.py:1394-1409`
- **Evidence:** `path = Path(cwd) / (file or ".env")`. An absolute `-f` escapes `cwd`, and the file is read at finish or merge time, not when the check ran.
- **Why it matters:** The file that was judged can differ from the file that was loaded (a time-of-check/time-of-use gap). The case is narrow.
- **Fix:** Refuse an absolute `-f` or one outside the tree. Better, have the Stop gate runner record the dotenv file's keys when it runs the check.

## Lens 4: Tests

- **ID:** L4-1
- **Severity:** major
- **Location:** `tests/test_sel114_release_pin.py:350-362`
- **Evidence:** `env = W.supervisor_env(a_release, {...})` asserts on the env dict only.
- **Why it matters:** The test proves the env is right, not which code gets imported. It passes while L1-1 holds.
- **Fix:** Add a subprocess test that runs the real supervisor argv with `cwd` set to a tree containing `seldon/`, and asserts where `seldon.__file__` resolves.

- **ID:** L4-2
- **Severity:** minor
- **Location:** `tests/test_sel107_part_a.py` (structural)
- **Evidence:** The probes in L3-1 (`BASH_ENV`, `HOME`) and L3-2 (`--task`) read as evidence, and no test plants them.
- **Fix:** Add planted controls for each.

- **ID:** L4-3
- **Severity:** minor
- **Location:** `tests/test_sel114_promotion.py`, `tests/test_sel114_supervisor_lost.py` (structural)
- **Evidence:** No test covers a non-`ReleaseError` failure inside `_release_step` (L2-1), or a pass-made merge of `seldon/` followed by the same pass continuing (L1-2).
- **Fix:** Add both as kill-the-pass tests that assert the lease is released and the pass ends.

## Lens 5: Provenance and evidence

- **ID:** L5-1
- **Severity:** minor
- **Location:** `seldon/commands/release.py:305-310`
- **Evidence:** `append_event(checkout, make_event(event_type=..., actor="human", authority="accepted", ...))`
- **Why it matters:** `seldon release promote` and `rollback` run by a dispatched session are recorded as the operator's accepted acts. The other commands resolve the actor (`gate.py` uses `resolve_cli_actor()`).
- **Fix:** Use `resolve_cli_actor()`, and set the authority from the actor.

## Lens 6: Adopter readiness

- **ID:** L6-1
- **Severity:** major
- **Location:** `pyproject.toml:8`; `seldon/release.py:368`
- **Evidence:** `requires-python = ">=3.10"` against `os.execve(sys.executable, [sys.executable, "-P", "-m", "seldon", ...])`. `-P` exists only from Python 3.11.
- **Why it matters:** On the declared minimum Python, every `seldon` console-script call fails once any release is `current`. Hooks and the smoke run fail the same way.
- **Fix:** Raise `requires-python` to `>=3.11` and the README's "Python 3.10 or later" with it, or gate `-P` on `sys.version_info`.

- **ID:** L6-2
- **Severity:** minor
- **Location:** `README.md` (structural)
- **Evidence:** `grep -i 'release\|SELDON_RELEASE'` in README.md finds only squiddy test rows.
- **Why it matters:** After this change, `seldon` on PATH runs `current`, not the checkout, and says nothing when it is pinned. A developer who edits the checkout and runs `seldon ...` gets the old code. `SELDON_RELEASE=live`, `python -m seldon release status` and `rollback` are not mentioned.
- **Fix:** Add a "Which code runs" section to the README covering pinning, the escape hatch, and the recovery commands.

## Lens 7: Brittleness

- **ID:** L7-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:1309-1680` (structural)
- **Evidence:** SEL-072, then SEL-076, then SEL-107. Each review adds another env, dotenv, pytest or template deny rule, and L3-1 and L3-2 are the next two.
- **Why it matters:** The root cause is that the dispatcher infers "the tree's tests ran and passed" by statically reading argv the session wrote. That is shell-semantics emulation, and it can always be widened.
- **Fix:** Use attestation instead of interpretation, in the in-toto/SLSA provenance style. Count only evidence the runner itself produced: a `gate_run` record from the dispatcher-owned gate command, or the pytest recorder plugin's receipt (rootdir, inifile, tests collected and passed). Then retire `evidential_check`'s argv reading.

- **ID:** L7-2
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:623-691`
- **Evidence:** `lost_landing` re-implements `finish_session`'s acceptance conditions (model receipt, hard stops, andons, classifier breaker, state) "as an ordinary finish requires".
- **Why it matters:** There are two copies of one predicate, and they will drift.
- **Fix:** Extract one `finish_acceptance(...)` that both call.

- **ID:** L7-3
- **Severity:** minor
- **Location:** `seldon/release.py:142-178` (structural)
- **Evidence:** `build` creates read-only releases, and no code removes one (`rmtree` appears only for the temporary build directory).
- **Why it matters:** Every package commit on main adds a full checkout copy (this tree is about 78 MB). There is no retention, in a repository with standing disk-floor incidents.
- **Fix:** Add a keep-N retention (protecting `current`, `previous` and any release named by a live lease) to the promotion step, with N in config.

## Lens 8: Configuration keys

Every leaf key in `seldon.yaml` appears in some file under `seldon/` (a textual scan). The new `event_store.placement` is read by `events.placement`. `SMOKE_TIMEOUT_S` (`release.py:36`) is a constant on purpose, and its reason is documented. No finding.

---

## Synthesis

**Executive summary**
1. The change adds release pinning (SEL-114), landing of tasks whose supervisor died (R30), the event-store cut-over (SEL-103), evidence-reader hardening (SEL-107) and path-shape masking (SEL-108).
2. Every removed guard line is still enforced or made stricter, except the supervisor's import path.
3. Seldon's own supervisors are not pinned: `python -m` without `-P` imports the checkout in `cwd` (L1-1).
4. R29 ("the pass ends after an own-code merge") is enforced only by skipping one sweep; pass-made merges, including the new R30 path, carry on reading the merged tree (L1-2).
5. The promotion step can kill every seldon pass on a non-`ReleaseError` failure, outside the lease's `finally` (L2-1).
6. The SEL-107 deny list misses `BASH_ENV` and `HOME`; both were probed as merge evidence for a check that never ran (L3-1).
7. `-P` contradicts the declared Python 3.10 floor; every console-script call breaks there once a release is current (L6-1).
8. The tests check environment dicts, not which code is imported (L4-1).
9. The evidence reader keeps growing per incident; attestation is the fix for the root cause (L7-1).
10. Lint adds nothing new; the suite was not run here, per instruction.

**Fix first**
1. L1-1: add `-P` to the supervisor argv, with an import-location test.
2. L1-2: an own-code merge made by the pass ends the pass.
3. L2-1: contain every failure in `_release_step` inside the lease's `try/finally`, and record it as held.

**What the suite should add**
- A supervisor import-location test with `cwd` set to the seldon checkout.
- A pass-made `seldon.yaml` merge that asserts the pass ends without a sweep.
- `_release_step` hit by an import timeout and by a malformed consumer yaml, asserting the lease is released and the candidate is recorded held.
- Planted evidence controls for `BASH_ENV`, `HOME` and `gate run --task`.
- A `requires-python` and `-P` consistency check.

**Verdict.** The change does most of what AD-037 ADDENDUM 11 and AD-040-R5 claim. Releases are built, smoked and promoted atomically. Checkout data is read from the checkout. The cut-over is lease-guarded and append-checked. The evidence reader is stricter than before. Two scope claims do not hold in seldon's own repository, which is where they matter most:
- R26: a merge cannot reach a running supervisor. It still can, through the supervisor's `cwd`.
- R29: the pass ends after an own-code merge. It does not, for merges the pass makes itself.

R27's promotion step can also turn a single smoke-infrastructure fault into a pass that dies every cycle. These three should be fixed before the first promotion is relied on.

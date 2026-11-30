# Adversarial review: keen-tickling-magpie snapshot (SEL-071 and SEL-072 diff)

**Scope.** I read `/tmp/kt_magpie_chg/change.diff` (22 files, 1,609 lines), `CLAUDE.md`, `~/GitHub/CLAUDE.md`, `README.md`, the AD-034 ADDENDUM 18 note, the addendum file list, and the code the diff touches or calls.

**Suite and lint.** As instructed, I did not run the suite: the dispatching session runs it. The repository has no ruff config and ruff is not installed. I ran `python -m pyflakes` on the 18 changed `.py` files instead (read-only):
- Unused imports or empty f-strings in `dispatch.py:3026,3028`, `issue.py:185,461`, `paper.py:780`, `result.py:12,24,382,570` and `verify.py:26,31`. All were there before this diff.
- **`seldon/core/dispatch.py:2605: redefinition of unused '_parse_ts' from line 2041`.** This is the same defect class REVIEW-003 F-21 fixed in `stations.py`, and it was not fixed here (L7-3).

**Probes.** I ran a read-only probe of `executed_command` and `evidential_check` against seldon's declared patterns. Output excerpt:
```
'pytest --version'            ['pytest','--version']      True
'pytest --co -q'              ['pytest','--co','-q']      True
'bash x.sh -c pytest'         ['bash','x.sh','-c','pytest'] True
'sh -c "cd .. && pytest"'     ['sh','-c','cd .. && pytest'] True
'grep -e x cc_tasks/x_RESULT.md' (undeclared)               True
'env' (undeclared)                                          True
```

## Deleted or changed guards: what each guarded, and what guards it now

| Removed or changed line (diff) | What it guarded | Guard in the snapshot |
|---|---|---|
| `seldon.yaml` `evidential_checks: '\bpytest\b'`, `'\bseldon\s+(?:gate\|verify)\b'` (re.search over raw text) | Which Stop gate checks count as merge evidence | `seldon.yaml:241-242` (`pytest\b`, `seldon (?:gate run\|verify)\b`), applied with `re.match` at `dispatch_worktree.py:1135`. Narrower. `seldon gate plan` and `seldon gate main` are now excluded. Vacuous `pytest` forms still count (L2-1). |
| `_gate_reading` counted every check without reading its outcome | Checks that never ran counting as evidence | `dispatch.py:1957`: `outcome == "pass"` is required. Stronger. |
| `launch_andon_stops` reading the branch's committed store, plus its filter (`station == operator`, `actor == by`, `since <= ts <= now`) | An andon written into a worktree store by a pre-SEL-065 `seldon`, bounded to the stop command's shape | **Nothing.** The read and its filter are both gone (`dispatch_worktree.py:994`). This is intended by AD-037 ADDENDUM 09. The premise that no unfinished pre-SEL-065 launch exists in six repositories cannot be checked from this tree, and no code asserts it. |
| `evidential_check`: `\|\| <constant>` rule | `pytest \|\| true` counting as evidence | `dispatch_worktree.py:1166`: inside `sh -c`, any list operator other than `&&` returns False. Outside `sh -c`, operators are argv words. Stronger. |
| `evidential_check`: a command that does not parse returned True | Its exit was the reading | `dispatch_worktree.py:1123` and `:1161` now return False. Stronger (fail-safe). |
| `evidential_check`: "not all segments vacuous" | `&&` chains | `dispatch_worktree.py:1172-1175`: any segment evidential. Same for `&&`; `cd` segments are not modelled (L2-2). |
| `merge_completion`: refused only when the source was missing | `by: merge` without evidence | `completion_gate.py:188` (`evidence_refusal`: the source must be in the vocabulary and name its record), asked before the fast-forward at `dispatch_worktree.py:1576-1578` and after a green gate at `:1591`. Stronger. |
| `merge_completion` fallback reading `record.get("event_id")` for `gate_record` | Recording the pass record | `completion_gate.py:183` reads `record.coverage.recorded`. Under `branch_line: discard`, that is the commit of a line nobody committed, yet it is labelled `ledger_commit` (L5-2). |
| `desktop_commit.settings`: program word made absolute against `project_dir` | The scan interpreter under a worktree | `hive.py:60-71` and `:74` (`resolve_argv`), now against `WT.anchor`. Same rule for the program word; `{python}`, `~` and `./`/`../` arguments are added. |
| `hive.resolve_command`: every argument with `/` (not starting with `-`) resolved, using `.resolve()` | Arguments relative to the checkout | `hive.py:71`: only `./x` and `../x` arguments. **A bare `dir/file` argument is no longer resolved by anything** (L7-4). `.resolve()` became `normpath`, which is correct for venv symlinks. |
| `reference_class.settings`: program word only | The same | `resolve_argv`, as above. |
| `result verify`: `(project_dir / evidence).is_file()` | That the evidence exists | `result.py:398-414`: containment plus `is_file` plus sha256. Stronger. The file is not required to be tracked (L5-1). |
| `ooda.rereferenced`: `ln.replace(old_stem, new_stem)` | Renaming a task's references to itself | `ooda.py` `_own_stem_re`. Narrower on purpose. |
| Second `stations._parse_ts` (returned None on bad input) | It had silently replaced the raising definition for every caller | One definition, `stations.py:979`. Callers at `:565`, `:576`, `:589`, `:653`, `:766`, `:797` and `:1469` handle None. |
| `inspect`: a hard stop's age computed from its timestamp | Waiting `wait_s` before a reap | `stations.py:1469`: an unparseable time counts as due now. That is a choice, not a missing guard. |
| `del view` and the `view=` parameter | Nothing (the label was never read) | n/a |

---

## Lens 1: Scope and invariants

**L1-1**
- **Severity:** major
- **Location:** `seldon/commands/verify.py:957`
- **Evidence:** `"MATCH (r:Artifact:Result) WHERE r[$key] IS NOT NULL "`. There is no state filter. The summary's remedy is "re-verify the Result on its current evidence".
- **Why it matters:** A Result that is later superseded or withdrawn keeps its receipt. If its evidence file is then edited or removed, `seldon verify` fails permanently. The stated remedy cannot run, because `result verify` only moves `proposed → verified`. That breaks the invariant that every verify failure has a remedy, and `seldon verify` is one of seldon's declared evidential checks.
- **Fix:** Scope the check to `r.state = 'verified'`. Report receipts on retired Results as `note` at most.

**L1-2**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:994`
- **Evidence:** The docstring says "on 2026-11-29 no launch on record in seldon, factory, … predated SEL-065's merge and was still unfinished".
- **Why it matters:** The teardown rests on a cross-repository survey with no executable check. A stray old-format stop is now silently ignored rather than refused.
- **Fix:** At finish, when the branch's store holds a `session_stop` of kind `andon` for this launch, emit a warning event, without counting it as a stop. The removal then announces itself if the premise was wrong.

## Lens 2: Correctness

**L2-1**
- **Severity:** major
- **Location:** `seldon.yaml:241`, `seldon/commands/dispatch_worktree.py:1135`
- **Evidence:** The probe gives `pytest --version → True` and `pytest --co -q → True`. `pytest\b` also matches `pytest-watch`.
- **Why it matters:** ADDENDUM 18 says a pattern "names the program and subcommand that prove the project's work". `pytest --version` and `--collect-only` exit 0 without running any test, yet they count as merge evidence and skip the project's gate.
- **Fix:** Have `_argv_evidential` treat pytest's non-running flags as vacuous: `--version`, `-V`, `--help`, `-h`, `--co`, `--collect-only`, `--fixtures`, `--markers`. Tighten the pattern to `pytest(\s|$)`.

**L2-2**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:1172-1175`
- **Evidence:** `sh -c "cd .. && pytest"` → True.
- **Why it matters:** An `&&` segment that changes directory makes the evidential segment run a different tree. That is the same class as `seldon gate main`, which the change excludes because it "gates main, not the branch".
- **Fix:** In `_shell_list_evidential`, return False when any segment's program is `cd`, `pushd` or `exec`, or when pytest is given `--rootdir` or an absolute path outside the checkout.

**L2-3**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:1094`
- **Evidence:** `if not argv or argv[0] not in _SHELLS or "-c" not in argv:`. The probe gives `bash x.sh -c pytest → True`.
- **Why it matters:** `-c` after a script operand is an argument to the script, not a command string. Under declared patterns, the script runs and "pytest" is what gets judged.
- **Fix:** Accept `-c` only when every argv word before it is an option (starts with `-` or is an `-o` value), per POSIX `sh` synopsis.

**L2-4**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:1144`
- **Evidence:** `if any(w in ("-e", "-f") ...): return True`. The probe gives `grep -e x cc_tasks/x_RESULT.md → True` (undeclared).
- **Why it matters:** With `-e`, the pattern is the option's value and every remaining operand is a file. Here the only file is the RESULT, so the check is vacuous but counts.
- **Fix:** With `-e` or `--regexp`, drop the option's value and keep all operands. With `-f`, treat the pattern file as an operand too.

**L2-5**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:105`
- **Evidence:** `out = inspector()` then `if not done: ... "error": (out or {}).get("error")`. `inspect_in_flight` returns `{"skipped": "another inspector holds the stations lock"}` without inspecting.
- **Why it matters:** When the first call is skipped, `supervisor_inspected` is recorded with no error, and `seldon dispatch status` reports an inspection that never ran. That is what F-14 set out to prevent. Only the first call is recorded, so a later error is never shown.
- **Fix:** Record on the first call whose result has no `skipped`. Include `skipped` in the payload when it does.

**L2-6**
- **Severity:** minor
- **Location:** `seldon/core/stations.py:1708-1720`, `seldon/commands/dispatch.py:2868-2880`
- **Evidence:** `premise_timeout_streaks` resets on any `dispatch_refused` with reason `premise_false` for the task.
- **Why it matters:** In a pass where premise A is false and premise B timed out, B's count is emitted and then wiped by A's refusal in the same pass. B's streak restarts every time a new A episode files its Issue.
- **Fix:** Reset only the keys named in that refusal's `false` rows: `premise_key` over `payload.false`.

**L2-7**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:782`
- **Evidence:** `_lease_update(lease_path, {}, drop=(SESSION_PGID_FIELD,))` runs after `S._run(...)` with no `try/finally`.
- **Why it matters:** If `_run` raises after reaping the child, the stale pgid stays in the lease. The pid-reuse window F-05 closed is then open again on the exception path.
- **Fix:** Wrap `_run` in `try/finally` that drops the field only if the child was reaped (have `_run` report it), so a live child is not orphaned either.

## Lens 3: Security and egress

**L3-1**
- **Severity:** note
- **Location:** `seldon.yaml:449`
- **Evidence:** `check: "{python} ../factory/scripts/cost_manager.py ..."`. Previously this was `/opt/anaconda3/bin/python`.
- **Why it matters:** The project premise now runs factory's script under seldon's interpreter. If that environment lacks factory's dependencies, the ImportError exits 1, which reads as `false`: every launch is refused `project_premise_false`. The hive's `mint_command` already relies on the same assumption.
- **Fix:** None needed if the dispatcher's interpreter is factory-capable. Otherwise have `{python}` resolve to the declared `dispatch.stations.interpreter`.

Nothing else: the branch-store trust root was removed, and evidence paths are now contained to the project.

## Lens 4: Tests

**L4-1**
- **Severity:** major
- **Location:** `tests/test_sel072_part_a.py`
- **Evidence:** It covers `executed_command`. Nothing tests `pytest --version`, `bash x.sh -c`, `cd … &&` or `grep -e` (grep over `tests/` finds no `pytest --version`).
- **Why it matters:** The suite proves the classifier against the forms its author thought of, which is the failure ADDENDUM 18 itself names ("SEL-070's tests checked the classifier only against its own model").
- **Fix:** Add one parametrized test per L2-1 to L2-4 form, run through the real `run_check` on a planted failing tree: classified-evidential must imply it fails there.

**L4-2**
- **Severity:** minor
- **Location:** `tests/test_sel072_part_b.py:190`
- **Evidence:** Covers "records its first inspection once". There is no case where the first call returns `skipped`.
- **Fix:** Add it (L2-5).

**L4-3**
- **Severity:** minor
- **Location:** `tests/test_sel071_part_a.py:285-290`
- **Evidence:** Receipt drift is tested on a verified Result only.
- **Fix:** Add a superseded Result with a removed file (L1-1) and an untracked evidence file read from a second checkout (L5-1).

**L4-4**
- **Severity:** note
- **Location:** `tests/test_review003_session_pgid.py`
- **Evidence:** Only the normal return path of `_run` is tested.
- **Fix:** Add a `_run` that raises after `on_spawn` (L2-7).

## Lens 5: Provenance and evidence

**L5-1**
- **Severity:** major
- **Location:** `seldon/commands/result.py:398-414`
- **Evidence:** The function checks `target.relative_to(root)` and `target.is_file()`. Nothing checks that the file is tracked in git.
- **Why it matters:** The receipt goes into the shared graph, but the file may be untracked, gitignored or only on an unmerged branch. Every other checkout's `seldon verify` (`verify.py:966-967`) then fails "missing", including the dispatched worktrees whose Stop gates run `seldon verify`. The receipt names a file "no reader of the graph can retrieve", which is the failure F-15 set out to close.
- **Fix:** Require `git ls-files --error-unmatch` for the evidence and record its blob id (`git hash-object`) alongside or instead of the raw sha256. git's content address is the prior art the docstring already cites.

**L5-2**
- **Severity:** minor
- **Location:** `seldon/core/completion_gate.py:183`
- **Evidence:** `"gate_record": ("ledger_commit", ... coverage.recorded)`. Under `branch_line: discard`, `coverage` is computed over lines read from `gate_recorded` events (`dispatch_worktree.py:1675-1686`), which were never committed.
- **Why it matters:** `completion_gate_kind: ledger_commit` then names a commit no ledger holds.
- **Fix:** Have `coverage` report whether the deciding line came from the ledger or from `read`. Use kind `gate_recorded` with that event's id for the latter.

**L5-3**
- **Severity:** minor
- **Location:** `seldon/commands/paper.py:230-231`, `seldon/paper/sync.py:582`
- **Evidence:** The REGISTERED branch computes `refs_retired` but never prints it. UNCHANGED sections never compute it.
- **Why it matters:** A section that cites a Result superseded after its last edit gets linked to the retired artifact with no note. The retirement is reported only on a sync that also changed the file.
- **Fix:** Print `refs_retired` for every status, or move it into a `seldon verify` check over CITES edges to retired artifacts.

## Lens 6: Adopter readiness

**L6-1**
- **Severity:** note
- **Location:** `seldon.yaml:449`
- **Evidence:** `../factory/scripts/cost_manager.py`
- **Why it matters:** A user who clones only seldon gets every launch refused `project_premise_false`, because the factory checkout is missing. The diff made the path portable, but it did not make the premise optional.
- **Fix:** Document the sibling-checkout requirement in the README install section, or have `load_premises` refuse at config load with a message naming the missing sibling.

## Lens 7: Brittleness

**L7-1**
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:1100-1176`
- **Evidence:** Three successive reviews (REVIEW-001 F-08, REVIEW-002 F-10, REVIEW-003 F-01) each added syntactic exclusions: RESULT readers, constant programs, pattern readers, shells, `env`/`dotenv` unwrapping. L2-1 to L2-4 are the next four.
- **Why it matters:** The root cause is judging "does this check prove the branch works" by parsing free-form commands. That cannot be finished: every new launcher or flag reopens it.
- **Fix:** Make merge evidence a run of a declared command, not a classified one. A Stop gate check counts only when its argv equals one of the project's declared evidence commands (an allow-list of exact argv templates, e.g. `dispatch.gate_command` or a scoped `seldon gate run`). Everything else needs the gate. This is allow-listing over deny-listing (Saltzer and Schroeder's fail-safe defaults, already cited).

**L7-2**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:2854-2880`, `seldon/core/lane.py:189`
- **Evidence:** Task premises now tolerate 3 timeouts. Project premises (`review_project_premises`) still read a timed-out check (`outcome == "fail"`) as `false`.
- **Why it matters:** Two premise paths now have two timeout policies. The per-incident fix covered only the path REVIEW-003 named.
- **Fix:** Route both through one premise-outcome function that applies `premise_timeouts_before_unrunnable`.

**L7-3**
- **Severity:** minor
- **Location:** `seldon/core/dispatch.py:2041`, `:2605`
- **Evidence:** pyflakes reports `redefinition of unused '_parse_ts' from line 2041`.
- **Why it matters:** This is the F-21 defect class, still present in a sibling module. The two definitions are compatible today, so it is latent. `stations._parse_ts` (`:979`) also does not normalise naive timestamps to UTC as `dispatch._parse_ts` does, so `now - written` at `stations.py:1469` raises `TypeError` on a naive stamp.
- **Fix:** Use one shared `parse_ts` (in `events` or a `timeutil` module) with the UTC-normalising contract, and delete both local copies. Add pyflakes F811 to the gate.

**L7-4**
- **Severity:** minor
- **Location:** `seldon/core/hive.py:71`
- **Evidence:** `return word.startswith("./") or word.startswith("../")`
- **Why it matters:** This silently changes every consumer's `mint_command` and `notices_hook`: `{python} scripts/hive.py` was resolved before and is not now. No config check flags a bare relative argument.
- **Fix:** At `load_hive` and `load_premises`, warn or refuse on a bare relative argument that exists under `base`, so the migration is visible.

## Lens 8: Configuration keys

Nothing unread. `dispatch.stations.premise_timeouts_before_unrunnable` (`seldon.yaml` stations block) is read at `dispatch.py:2874` via `load_stations_config`, which validates it (`stations.py:1367`). `evidential_checks` is read through `load_evidential_checks`. `registration.reference_class.command` and `desktop_commit.scan.command` are read through `resolve_argv`.

---

## Synthesis

**Executive summary**
1. The diff mostly tightens guards: unparseable checks, unrunnable checks and non-`&&` lists no longer count, and the completion's refusal now comes before the fast-forward.
2. One deletion has no replacement: the branch-store andon read, which is intended and documented but not checked by code (L1-2).
3. The evidence classifier is still deny-list parsing. `pytest --version`, `bash x.sh -c pytest` and `cd .. && pytest` count as evidence (L2-1 to L2-3).
4. That is the fourth review round on the same mechanism. The root cause is classifying free text rather than allow-listing declared commands (L7-1).
5. Evidence receipts are sealed by hash but not tied to a tracked file, so verify fails in every other checkout (L5-1).
6. The receipt check also fails, with no remedy, on superseded Results (L1-1).
7. The premise-timeout streak is reset by unrelated premises' refusals (L2-6), and project premises keep the old timeout policy (L7-2).
8. The supervisor-inspection record can report a skipped inspection as one that ran (L2-5).
9. The pgid drop is skipped on `_run`'s exception path (L2-7).
10. The F-21 duplicate `_parse_ts` pattern survives in `core/dispatch.py` (L7-3).

**Fix first**
1. **L7-1 / L2-1:** replace pattern classification with an exact-argv allow-list of declared evidence commands.
2. **L5-1 / L1-1:** require tracked evidence with a git blob id, and scope the receipt check to `state = verified`.
3. **L2-5:** record a supervisor inspection only when one actually ran.

**What the suite should add**
- A mutation-style table test: every command the classifier accepts as evidence must fail when run through `run_check` on a planted red tree. Include the L2-1 to L2-4 forms.
- A `result verify` with untracked evidence, then `check_evidence_receipts` from a second checkout.
- A superseded Result with a drifted receipt.
- A `recorded_inspector` whose first call is `skipped`.
- A `_supervise` whose `_run` raises after spawn.
- A same-pass mix of a false premise and a timed-out premise.
- pyflakes F811 (redefinition) as a gate check.

**Verdict.** For the code this diff changes, the repository mostly does what its scope claims: auditability and recoverability. Merge completions now name the record they rest on, and they are refused before main moves. Mutated cache reads, the duplicate timestamp parser and an unbounded pid window were each fixed with tests. Two claims are still stronger than the code. "Merge evidence proves the branch" holds only as far as a deny-list of command shapes reaches, and that list has been extended three times and is still incomplete. "A verification's evidence is retrievable by any reader of the graph" fails whenever the evidence is not tracked. Neither defect is a regression from the previous snapshot, but both are in the areas this change set out to close.

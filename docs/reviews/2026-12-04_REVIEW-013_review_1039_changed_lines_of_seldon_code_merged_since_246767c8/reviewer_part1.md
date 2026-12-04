# Review: seldon worktree `hashed-gliding-cook`, change `/tmp/kestrel_0412/change.diff`

**How this ran.** The dispatching session's instructions took precedence over the embedded prompt, so I did not run the suite (the dispatching session runs it) and I spawned no subagents. I ran the eight lenses in turn myself. Lint: `python3 -m pyflakes` over the 15 changed `.py` files exits 1 with three messages: `seldon/commands/cc.py:1044` and `seldon/commands/dispatch.py:3584,3586`. All three lines carry `# noqa: E402,F401`, which the project's gate honours, so under the project's rule lint is clean. I confirmed behaviour with short read-only import probes, quoted below. I read nothing outside the worktree except `~/GitHub/CLAUDE.md` and the diff.

## Deletion and guard audit (every removed or changed guarding line)

| # | Removed or changed line | What it guarded | What guards it in the snapshot |
|---|---|---|---|
| 1 | `_release_step(...)` called before the `try` in `dispatch once` | Any release-step failure ended the pass before anything launched (it also left the lease to process exit) | The lease is now released by the `finally` at `seldon/commands/dispatch.py:1104-1108`. **Nothing stops the pass any more.** The failure is printed only (`dispatch.py:1081`): no event, no notification. See L5-2. |
| 2 | `_LAUNCHER_REFUSED_PREFIXES` / `_LAUNCHER_REFUSED_NAMES` (deny-list) | `env NAME=` and dotenv variables that change which code runs | Replaced by a stricter allow-list: `_launcher_name_allowed` (`seldon/commands/dispatch_worktree.py:1386`), plus a refused set checked at load (`seldon/core/dispatch.py:1099-1100`, `:1109`). That set contains the old one. |
| 3 | `_env_name_read_through`: `not _launcher_name_refused(name)` | Same as 2 | `_launcher_name_allowed`. Tighter than before. |
| 4 | `_dotenv_file_clean`: `not any(refused)` | Same as 2 | `all(allowed)` (`dispatch_worktree.py:1401`). Tighter. An empty file is still "clean", as before. |
| 5 | `env -u NAME`, previously read through unconditionally | `-u PYTHONPATH` changes which code runs | Now checked against the allow-list (`dispatch_worktree.py:1428-1430`). **`-i`, which drops the same variable and more, is still read through (`dispatch_worktree.py:1323`).** See L3-1. |
| 6 | `_TEMPLATE_NEVER` (`--base` only) | `seldon gate run` options that let a check choose what it measures | Extended with `--task`. `--task=x` is caught by `partition("=")` (`dispatch_worktree.py:1628`). |
| 7 | `except REL.ReleaseError` around build, registered-list read and smoke (three places) | Only a release error counted as a held candidate; anything else ended the pass | Now `except Exception` (`seldon/commands/release.py:166ff`). Each catch is recorded as `release_held` and the operator is notified. Programming errors become held candidates, which is acceptable because they are recorded. |
| 8 | Bare `os.rename(work, final)` in `build` | A failed rename was a failed build | It is now tolerated only when `final/RELEASE.json` already exists (`seldon/release.py:~176-183`). The manifest is inside an atomically renamed tree, so its presence means the build completed. Still guarded. |
| 9 | `blocked_completion`: the only route was `GP.completion_evidence` (a passing full gate of the dispatch branch's **current** tip) plus `branch_on_main` | Completion of a held task required a full gate of the tree as it stands now | A new route runs first, `merged_finish` (`seldon/core/completion_gate.py:142`). It checks: full gate at the time of the merge (`gate_plan.py:363`), the gate_run record cross-checked (`completion_gate.py:178-186`), and the commit being an ancestor of the branch (`:187`). **Not guarded: a revert after the merge, and the summaries of evidence kinds other than gate_run.** See L5-1. |
| 10 | `_merged_on_full_pass` body | R39's full-pass test | Moved unchanged into `full_pass_evidence` (`gate_plan.py:363`). Equivalent. |
| 11 | ooda `_SHELL_SYNTAX_RE.search(cmd) and not cmd.startswith("sh -c ")` | Wrap only shell-syntax premises that are not already under `sh -c` | Now `_needs_shell` (`seldon/core/ooda.py:349`), which calls `stations.shell_syntax`. The `sh -c` exemption is now `_is_shell_script_word` (`stations.py:481`). Equivalent or tighter, except for the gaps in L2-2. |
| 12 | `repair`: `changes = []` | R18 rewrote premises only when a premise ran false | `wrap_shell_premises` (`ooda.py:458`) now rewrites every shell premise. Still bounded by R18's single retry. |
| 13 | `write_return`: inline body and owned-header refusals | A return written from a bad `For <consumer>` section | Moved to `section_refusal` (`seldon/core/returns.py:468`) with identical conditions. |
| 14 | `DEFAULT_HEADERS` had no `Exclusive` line, so under `declared` concurrency a return ran exclusive (AD-034-R1) | A return ran alone | **Nothing.** `"Exclusive": "no"` (`returns.py:77`) with a generated Touches of `docs/evidence/<token>/`. Touches is an audit only (`dispatch_worktree.py:2657-2666`). See L1-1. |
| 15 | `parts_registration_refusal`: `return parts_section_refusal(text)` | Parts with no runnable checks | Now also runs the shell check when `registration` is true. Tighter, but only under the Parts gate. See L1-3. |
| 16 | `verify_note`: `problems = []` | No receipt could be replaced | `apply_corrections` (`seldon/core/prior_art.py:2115`). Each correction must be in an erratum (`:2133`), name a family member whose sha256 still matches, name an existing receipt line, and be the only correction of that line. Still guarded. |
| 17 | Supervisor argv `-m seldon` | (none; this was the defect) | `-P` was added (`dispatch_worktree.py:930`). See L6-1. |

## Lens 1: scope and invariants

**L1-1**
- Severity: major
- Location: `seldon/core/returns.py:77`, `seldon/core/returns.py:90`
- Evidence:
  ```
  "Exclusive": "no",
  ...
  def default_touches(token): return f"docs/evidence/{...}/"
  ```
  The undeclared-writes check `_undeclared` (`dispatch_worktree.py:2657`) is "an audit ... recorded on the finish and not a refusal".
- Why it matters: A return applies a landed change in the consumer's repository, and its code writes are not known when it is written. Declaring a write set of only its evidence directory makes the scheduler treat every return as non-overlapping. Fail-safe exclusivity (AD-034-R1) used to stop that. Now two tasks writing the same file run at once, and the conflict appears only later as a blocked merge.
- Fix: Do not write `Exclusive: no` by default. Either derive Touches from the RESULT's `For <consumer>` section and refuse the return when it names none, or keep the default exclusive and let a `returns.headers` entry opt a consumer out.

**L1-2**
- Severity: major (conditional)
- Location: `seldon/commands/release.py:219-235`
- Evidence:
  ```
  def leased_releases(repos):
      for name, repo in sorted(repos.items()):
          if not repo.is_dir() or not _dispatches(repo): continue
  ...
  leased = leased_releases(repos)   # repos = registered_repositories(checkout)
  ```
- Why it matters: The releases protected by leases come only from factory's `portfolio.repositories`. Seldon's own checkout is not added unconditionally. If seldon is missing from that list, or the list is wrong, a seldon supervisor running an older release has that release deleted under it once five newer releases exist (about 18 are built a day). I could not confirm the list's contents without reading outside the worktree.
- Fix: In `retain`, compute the protected set as `leased_releases({**repos, "seldon": Path(checkout)})`. Add a test where the source checkout holds the lease and is absent from the portfolio list.

**L1-3**
- Severity: minor
- Location: `seldon/core/stations.py:2476`, `:2489`
- Evidence:
  ```
  if not ((config or {}).get("qc") or {}).get("parts_baseline"): return None
  ...
  return parts_section_refusal(text) or (check_shell_refusal(file_checks(text)) if registration else None)
  ```
- Why it matters: `check_needs_shell` (SEL-110, AD-037-R26) only fires in projects that opted into the Parts baseline, and only for files with a declared, parseable Parts header that are not in the baseline. Any other project's checks still carry shell syntax that no station can run. Premises are checked independently (`stations.py:2552`); checks are not.
- Fix: Call `check_shell_refusal(file_checks(text))` as its own static check in `static_checks`, gated only by `registration`, not by the Parts gate.

## Lens 2: correctness

**L2-1**
- Severity: minor
- Location: `seldon/core/ooda.py:340`
- Evidence: `MECHANICAL_CODES = (NUMBER_TAKEN, PREMISE_FALSE, CHECK_NEEDS_SHELL)`, while `repair` rewrites only premises (`wrap_shell_premises`).
- Why it matters: A `check_needs_shell` refusal caused by a Part or Acceptance check is classed as mechanical, but R18 has no rule for checks. If the file also holds a taken number, R18 renumbers it, retries, and is refused again. That records a `refused_again` retry for a cause it could never fix.
- Fix: Make the Parts-check refusal use its own code (for example `check_needs_shell_check`) that is not in `MECHANICAL_CODES`, or give R18 a rule for checks.

**L2-2**
- Severity: minor
- Location: `seldon/core/stations.py:497`
- Evidence (probe):
  ```
  'test -f ~/x' []     'pytest tests/ # slow' []     'FOO=1 pytest' []
  ```
- Why it matters: The docstring says the reader follows POSIX §2.3, but it skips tilde expansion (§2.6.1), comments (§2.3 rule 9) and leading assignments (§2.9.1). Each of these makes a check mean something different under exec, so the "one reader" lets them through.
- Fix: In `shell_syntax`, name an unquoted word-initial `~`, an unquoted word-initial `#`, and a first word of a command that matches `NAME=`. Add these three cases to the SEL-110 test table.

**L2-3**
- Severity: note
- Location: `seldon/commands/dispatch.py:1093-1103`
- Evidence: the `except OwnCodeMerged` branch skips the `else: _database_back(...)` at `:1102`.
- Why it matters: On a pass that merged its own code, a database-unavailable standing condition is not cleared until the next pass. This is harmless but inconsistent.
- Fix: Call `_database_back` in the `OwnCodeMerged` branch too.

## Lens 3: security and egress

**L3-1**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:1323`, `tests/test_sel076_part_a.py:218`
- Evidence:
  ```
  _ENV_READ_FLAGS = ("-i",)
  probe: 'env -u PYTHONPATH pytest tests/' -> False    'env -i pytest tests/' -> True
  test:  ("env -i NEO4J_URI=x pytest tests/", True),
  ```
- Why it matters: The change's own reasoning (the comment at `:1315-1317`) is that removing `PYTHONPATH` makes a test's subprocesses and git hooks import the installed seldon instead of the tree's. `env -i` removes `PYTHONPATH` (and `HOME` and `PATH`), yet it still counts as merge evidence, and a test pins that result.
- Fix: Drop `-i` from `_ENV_READ_FLAGS`, so that `env -i …` reads as `env`, which is no evidence. Flip the expectation in `test_sel076_part_a.py:218`.

**L3-2**
- Severity: minor
- Location: `seldon/core/completion_gate.py:137`
- Evidence: `["git", "-C", str(primary), "merge-base", "--is-ancestor", commit, branch]`, where `commit` comes from an event payload.
- Why it matters: A payload value beginning with `-` would be parsed by git as an option. The value comes from the machine-written store, so the risk is low, but this is an authority test.
- Fix: Check `commit` against `^[0-9a-f]{40}$` before the call, or pass it as `f"{commit}^{{commit}}"`.

## Lens 4: tests

**L4-1**
- Severity: major
- Location: `tests/test_sel127_release_pass.py:247`
- Evidence: Only the R30 `land_lost` route through `OwnCodeMerged` is tested. `grep -rl "OwnCodeMerged\|pass_made" tests/` finds nothing. `remerge_breaker_green` (`dispatch_worktree.py:3611`), `regate` (`:3779`) and the catch in `dispatch regate` (`dispatch.py:1398`) are never exercised.
- Why it matters: The signal reaches `dispatch once` only because `_breaker_and_stale` re-raises it ahead of its broad `except` (`dispatch.py:571`), and nothing tests that ordering.
- Fix: Parametrise the existing test over the remerge and regate routes, and add a CLI test of `dispatch regate` merging `seldon.yaml`.

**L4-2**
- Severity: minor
- Location: `tests/test_sel127_release_pass.py:352`
- Evidence: The leased repository is always inside the registered list.
- Why it matters: L1-2's gap, where the source checkout is not in the portfolio, is not tested.
- Fix: Add the test named in L1-2.

**L4-3**
- Severity: note
- Location: `seldon/core/ooda.py:458`
- Evidence: `grep -rl wrap_shell_premises tests/` finds nothing.
- Why it matters: The R18 rewrite of premises that were not false is reached only indirectly.
- Fix: Add a unit test: a file with one true shell premise and one non-shell premise, where only the first is wrapped.

## Lens 5: provenance and evidence

**L5-1**
- Severity: minor
- Location: `seldon/core/completion_gate.py:175-187`
- Evidence:
  ```
  if kind == "gate_run":  # cross-checked against the record
  ...
  if not commit_on_branch(primary, branch, commit): ...
  ```
- Why it matters: Only gate_run evidence is checked against the record it names. For `merge_gate`, `regate` and `gate_record`, the summary carried on the finish is trusted. In addition, an ancestor check still passes after the merge has been reverted on main. R41's old requirement, a full gate of the tip as it stands now, is no longer applied on this route.
- Fix: Resolve each evidence kind to its record (the `dispatch_regated` event, the gate_record ledger line) and check `tier`, `ok` and `scoped` there. Record the main tip SHA at completion alongside `completion_merge`.

**L5-2**
- Severity: minor
- Location: `seldon/commands/dispatch.py:1081`, `seldon/commands/release.py:245`
- Evidence:
  ```
  click.echo(f"release: step NOT done: ...", err=True)
  return {"skipped": _said(exc)}
  ```
  `release_removed` is written only when something was removed.
- Why it matters: A release step that keeps failing, or a retention that stays skipped (an unreadable lease blocks every removal, per the planted control), shows up only on a launchd job's stderr. The disk growth SEL-127 was written to stop comes back with no record. This conflicts with the Auditability guarantee and with CLAUDE.md §4 (silent failures are bugs).
- Fix: Write a standing-condition event the first time each distinct reason appears (`release_step_failed`, `release_retention_skipped`), following the pattern `_release_step` already uses for `release_unpinned`.

**L5-3**
- Severity: note
- Location: `seldon/core/prior_art.py:1912`
- Evidence: `cm = _CORRECTION_START_RE.match(line)` runs on every line outside fences, not only inside `## Prior art`.
- Why it matters: Prose in a non-erratum family member that starts with `- receipt correction:` fails the whole family (`:2133`).
- Fix: Match corrections only in errata, and only outside prose. Simplest: test for `ERRATUM_MARKERS` in the file name before matching.

## Lens 6: adopter readiness

**L6-1**
- Severity: major
- Location: `pyproject.toml:8`, `README.md:17`, `seldon/commands/dispatch_worktree.py:930`
- Evidence:
  ```
  requires-python = ">=3.10"
  Python 3.10 or later and a running Neo4j 5.
  argv = [sys.executable, "-P", "-m", "seldon", "dispatch", "supervise", ...]
  ```
- Why it matters: `-P` exists only from Python 3.11. On the 3.10 that the README promises, every supervisor launch now exits with "Unknown option: -P". Before this change, the same failure applied to repin (`release.py:420`), the MCP server (`mcp_server.py:74`) and the smoke step.
- Fix: Set `requires-python = ">=3.11"` and update README line 17. Nothing in the code guards against 3.10.

## Lens 7: brittleness

**L7-1**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:1323-1520`
- Evidence: Each of SEL-076, SEL-107 and SEL-128 extends a hand-written reader of `env`, `dotenv`, `python -m` and `sh -c` launchers, and this change adds another flag case (`-u`) while leaving `-i` open (L3-1).
- Why it matters: The root cause is that merge evidence is inferred by parsing free-form command strings written by the session being judged. Every launcher form not yet modelled is a new hole. This is the confused-deputy problem.
- Fix: Use a capability pattern. The runner runs only named evidence commands from `dispatch.evidence_commands`, building their argv and env itself; a Stop gate check then refers to one by name instead of writing a command line. Keep the parser only as a fallback that never counts as evidence.

**L7-2**
- Severity: minor
- Location: `seldon/commands/dispatch.py:571`, `:1112`
- Evidence:
  ```
  except OwnCodeMerged: raise
  except Exception as exc: ...
  ```
- Why it matters: `OwnCodeMerged` is an `Exception` used as control flow through layers that contain failures with broad catches. Any future `except Exception` between `_merge` and `dispatch once` swallows it, and the pass then keeps running on stale code, which is the 11-29 failure.
- Fix: Derive `OwnCodeMerged` from `BaseException`, as `SystemExit` and `GeneratorExit` are, so that `except Exception` cannot catch it. Or have `_merge` return a status that `_pass` checks.

**L7-3**
- Severity: note
- Location: `seldon/commands/verify.py:491`, `:500`, `:538`, `:663`
- Evidence: `subprocess.run([sys.executable, "-m", "seldon", ...])`
- Why it matters: This is the same cwd-shadowing class of defect that F-01 fixed for supervisors. In seldon's own checkout these calls import the live tree ahead of the pinned release.
- Fix: Add `-P` at each site, or route all of them through a single `seldon_argv()` helper (`release.py:358` already builds one).

## Lens 8: configuration keys

There are 207 keys in `seldon.yaml`. Every leaf key name appears in `seldon/`, except the five path keys under `desktop_commit.roots`, which are read as a map. The new key `release.keep` (`seldon.yaml:772-773`) is read by `retention_keep` (`seldon/commands/release.py`). `dispatch.evidence_env_names` is not declared. The default, the Neo4j names, covers every key in seldon's `.env` (checked by key name only: `NEO4J_USERNAME`, `NEO4J_PASSWORD`). No declared key went unread. One note: two keys point at the same portfolio list (`prior_art.internal_roots_from` for releases, `recall.audit.repositories_from` for the audit), so "the ONE list" is configured twice.

## Synthesis

**Executive summary**
1. The change gathers nine tasks (SEL-110, 118, 123-128): release retention, own-code merge handling, the evidence env allow-list, `check_needs_shell`, merged-finish R41, Stop-gate checking of the answers section, and receipt corrections.
2. Most removed guards are replaced by stricter ones (env allow-list, `--task`, `-u`, smoke and rename containment).
3. One guard is removed with nothing in its place: returns are no longer exclusive, and their declared write set is made up (L1-1).
4. The evidence allow-list closes `-u PYTHONPATH` but leaves `env -i`, which removes the same variable, counting as evidence, and a test pins that (L3-1).
5. Release pruning protects leased releases only in the repositories on factory's list. Seldon's own checkout is not added unconditionally (L1-2).
6. R41 can now complete a held task on a merge-time gate without re-reading the current tip, trusting the summaries of evidence kinds other than gate_run (L5-1).
7. The supervisor launch now needs Python 3.11 while the package declares 3.10 (L6-1).
8. `OwnCodeMerged` is tested on one of its three routes, and its delivery depends on a re-raise ordered ahead of a broad catch (L4-1, L7-2).
9. Release-step and retention failures are printed but never recorded (L5-2).
10. Lint is clean under the project's noqa rule. I did not run the suite, per instruction.

**Fix first**
1. L3-1: remove `-i` from `_ENV_READ_FLAGS` and flip the test.
2. L1-1: restore fail-safe exclusivity for returns, or derive Touches from the section.
3. L1-2: always add the source checkout's leases to the protected set.

**What the suite should add**
- `OwnCodeMerged` raised through the remerge and regate routes, and through the `dispatch regate` command.
- Prune with a lease held in the source checkout when it is absent from the portfolio list.
- `env -i` read as no evidence.
- `shell_syntax` cases for `~`, `#` and a leading `NAME=`.
- `wrap_shell_premises` on a premise that is true.
- A `merged_finish` refusal when the evidence is `regate` or `gate_record` but the named record is missing or not full.
- A `merged_finish` case where the merge was reverted.

**Verdict**

Mostly yes. The change does what its comments claim for most of its parts. Containment of the release step and the smoke, the env-name allow-list, the shell-syntax refusal, receipt corrections and the Stop-gate answers check are each implemented where the comments say, under fail-closed rules, and mostly with tests. It falls short of seldon's stated guarantees (Auditability, Resilience) and of AD-034-R26's fail-safe evidence rule in four places:
- An evidence form that drops the tree's `PYTHONPATH` still counts (`env -i`).
- A class of tasks lost exclusivity in exchange for an invented write set.
- Release retention's safety rests on another repository's list.
- Two failure modes are printed instead of recorded.

None of these corrupts the graph. Each lets the machine believe something it has not checked, which is the failure the gates exist to stop.

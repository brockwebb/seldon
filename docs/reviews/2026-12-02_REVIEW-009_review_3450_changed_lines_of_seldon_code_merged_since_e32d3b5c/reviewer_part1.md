# Review: change e32d → e06a (seldon worktree `cuddly-pondering-pebble`)

**Scope of the change** (`/tmp/chg_e32d_e06a/one.diff`, 8 files):
- `models/models.lock.yaml`: refreshed from CLI 2.1.332 to 2.1.334.
- `scripts/sel089/verify_all.py`: adds `{root}` substitution in `verify_argv`.
- New scripts: `scripts/sel093_write_sets.py` (1,164 lines) with its `.toml`, and `scripts/sel095/{families.py, render_reverify.py, reverify.yaml}`.
- `seldon.yaml`: `dispatch.evidential_checks` (regular expressions) is replaced by `dispatch.evidence_commands` (command templates).

**Suite and lint.** The suite was not run; the dispatching session owns it. `ruff` is not installed. `python -m pyflakes` on all five changed Python files printed nothing.

## Removed and changed guards

| Removed or changed line | What it guarded | What guards it now |
|---|---|---|
| `seldon.yaml` (old 243–245) `evidential_checks: ['pytest\b', 'seldon (?:gate run\|verify)\b']` | Which passing Stop gate checks count as merge evidence (AD-034-R26). | `seldon.yaml:254-256` `evidence_commands: [pytest, seldon gate run]`, loaded and validated at `seldon/core/dispatch.py:1029-1066`, matched word for word at `seldon/commands/dispatch_worktree.py:1162-1186` and `:1199-1205`. The retired key is refused at load at `seldon/core/dispatch.py:1240-1244`. The change only narrows: `seldon verify` is no longer evidence. I probed this live: `seldon verify` → False, `pytest --co` → False, `seldon gate run ../other` → False, `python -m pytest tests/ -q` → True. |
| `scripts/sel089/verify_all.py:139` (old `argv = ...`) | No guard. It only built the argv. | Not applicable. The new line adds `{root}`. The note-changed check at `:162-165` is unchanged (see L2-1 for what it misses). |
| `models/models.lock.yaml` `resolved_*`, `cli.*`, `evidence` | Data, not a guard. | The named evidence file `docs/evidence/model001/refresh_2026-12-02.json` exists. Existence was checked; the contents were not read. |

No condition, lock, limit, allow-list, authority test or path check was deleted without a replacement.

---

## Lens 1: Scope and invariants

**L1-1**
- **Severity:** major
- **Location:** `scripts/sel095/reverify.yaml:4-5`; `scripts/sel089/verify_all.py:64`; `scripts/sel089/verify_all.py:162-165`
- **Evidence:**
  - `# Unit: one family root ..., keyed (repository, root path, sha256 of the root's bytes)`
  - `return f"{u['repo']}\x1f{u['note']}\x1f{u['sha256']}"`
  - `if out.get("sha256") != u["sha256"]:  # The note changed ... recorded as an error`
- **Why it matters:** Under AD-036-R40 a family verdict is judged over the bytes of every member: the root plus its addenda and errata. Verify reports each addendum's sha256 (`seldon/core/prior_art.py:2057`). But the unit key and the staleness check hash only the root. If an addendum is edited, the key does not change, the run resumes by skipping that family, and the stale verdict is reused silently. This breaks CLAUDE.md §15.2: "a changed prompt ... changes the key, so stale results are never reused silently".
- **Fix:** Key a family unit on a digest over the root's sha256 plus the sorted `(path, sha256)` of its members, computed the way `prior_art` resolves the family. Compare that digest against the verify's returned `sha256` and `addenda[*].sha256` before accepting a verdict.

## Lens 2: Correctness

**L2-1**
- **Severity:** major
- **Location:** `scripts/sel095/render_reverify.py:28-38`
- **Evidence:**
  - `verdict[(r["repo"], r["note"])] = r            # newest wins`
  - `cleared = [m for m in members if verdict[(m["repo"], m["family"])]["verdict"] == "pass"]`
  - The report text says cleared means "their family passes for its current bytes".
- **Why it matters:** The renderer never compares the verdict's `sha256` with the root's current bytes or with the members' bytes. A pass recorded for older bytes is printed as **cleared** for the current ones.
- **Fix:** Before counting a note as cleared, hash the family root and its members on disk now and require them to equal the verdict row's `sha256` and `addenda` hashes. Refuse (exit non-zero) on a mismatch, as the missing-verdict branch at `:34-37` already does.

**L2-2**
- **Severity:** minor
- **Location:** `scripts/sel095/families.py:29-35`
- **Evidence:**
  - `newest[r["key"]] = r` (the key is repo, note and sha256)
  - `return [r for r in newest.values() if r["verdict"] == "fail" ...]`
- **Why it matters:** The "newest" verdict is chosen per unit key, and the key includes the sha256. A note verified at two byte versions therefore contributes two rows: a stale FAIL is kept even if a later version passed, and `members` holds duplicates. The count that `render_reverify.py:53-56` prints as "its own checkpoint ... holds N" is then inflated.
- **Fix:** Take the newest verdict per `(repo, note)`, ordered by row position or `finished`, then filter for structural FAILs.

**L2-3**
- **Severity:** minor
- **Location:** `scripts/sel093_write_sets.py:198`
- **Evidence:** `_DIFF_CACHE[key] = r.stdout.split() if r.returncode == 0 else None`
- **Why it matters:** `split()` breaks paths that contain spaces into several "paths". Git's default `core.quotePath` also emits non-ASCII paths as quoted octal strings. Either case corrupts every write set, every own/shared count and every hunk verdict.
- **Fix:** Run `git diff --name-only -z --no-renames` and split on `\0`.

**L2-4**
- **Severity:** minor
- **Location:** `scripts/sel093_write_sets.py:498` and `scripts/sel093_write_sets.py:851-852`, `:910-911`, `:946`
- **Evidence:**
  - `"shared_paths": shared[:20]`
  - `for s in p["shared_paths"]: ov_paths[...] += 1`
- **Why it matters:** A display truncation feeds aggregate counts. Directory tallies and the "cold" and "top" analyses silently drop every shared path after the 20th.
- **Fix:** Keep the full `shared` list for computation and truncate only when rendering. The limit belongs in `[report]` in the TOML, not as a literal.

**L2-5**
- **Severity:** note
- **Location:** `scripts/sel093_write_sets.py:53`
- **Evidence:** `root = pa.family_root(note).relative_to(repo_dir).as_posix()`
- **Why it matters:** If a base resolves outside the checkout, the script raises an uncaught `ValueError` with a traceback rather than a named refusal like the one at `:49-51`.
- **Fix:** Catch it and refuse with the note and the resolved path, exit 2.

## Lens 3: Security and egress

**L3-1**
- **Severity:** note (pre-existing; plausible, not demonstrated)
- **Location:** `seldon/commands/dispatch_worktree.py:1128-1140`, as reached through the new `seldon.yaml:254-256`
- **Evidence:** Probe output:
  - `'env PYTHONPATH=/Users/x/main seldon gate run'` → `['seldon','gate','run']` → True
  - `'env PYTHONPATH=/Users/x/main pytest tests/'` → True
  - By contrast, `env PYTEST_ADDOPTS=...` is refused.
- **Why it matters:** `env NAME=VALUE` is read through for every variable except the ones explicitly modelled. `PYTHONPATH` can make the `seldon` entry point import another checkout's package. Pytest's rootdir insertion (`tests/__init__.py` exists) probably keeps the pytest case on the tree, so the risk is mainly the `seldon gate run` template.
- **Fix:** In `_launch_reading`, treat any `env` assignment to `PYTHONPATH`, `PYTHONHOME`, `PYTHONSTARTUP` or `PYTHONSAFEPATH` that names a path outside the tree the same way as `PYTEST_ADDOPTS`: return `env` unread, which makes the check no evidence. Pin this with a planted-red test.

There is no new network egress. The new scripts run read-only git and file reads outside the repository, as their docstrings state.

## Lens 4: Tests

**L4-1**
- **Severity:** major
- **Location:** `scripts/sel093_write_sets.py` (structural); `scripts/sel095/families.py`; `scripts/sel095/render_reverify.py`; `scripts/sel089/verify_all.py:140`
- **Evidence:** `grep -rln -e sel093_write_sets -e sel095/families -e render_reverify tests` finds nothing. `{root}` appears in no test. The only `verify_all` test (`tests/test_sel089_verify_all_resumes.py`) uses a stub argv without placeholders.
- **Why it matters:** 1,164 lines of measurement code feed numbers into a design addendum (hunk-overlap conflict logic, reflog parsing, gitattributes union matching, holdout split), and none of it is tested. L2-1 to L2-4 are exactly the bugs such tests would catch. This violates GitHub/CLAUDE.md §5.
- **Fix:** Add fixture-repository tests:
  1. `hunk_verdicts` and `touching` on synthetic two-branch histories: adjacent, separated and identical changes, and add/add.
  2. `read_reflog` and `measured_writes` on a scratch repository with a `merge x: Fast-forward` reflog line.
  3. `is_union` on anchored and basename patterns.
  4. A path containing a space.
  5. `families.structural` with two byte versions of one note.
  6. `render_reverify` refusing a verdict whose sha256 differs from the bytes on disk.
  7. `run_one` substituting `{root}`.

## Lens 5: Provenance and evidence

**L5-1**
- **Severity:** major
- **Location:** `scripts/sel093_write_sets.py:25`, with the TOML's `[window] end` comment
- **Evidence:**
  - `a rerun with the recorded \`end\` reproduces the output.`
  - The script also does all of the following:
    - `removed.add(...)` (`:154`) counts link removals filed after `end`.
    - `git(repo, "rev-parse", f"refs/heads/{...}")` (`:295`) reads the branch tip as it is now.
    - `rev-parse --verify ... refs/heads/{branch}` decides between `kept_branch_diff` and `blocked_files_only` by whether the branch exists now.
    - `mentioned_globs` (`:368`) reads task files and addenda filed later, and `(repo / t).is_dir()` against the current tree.
- **Why it matters:** The report claims reproducibility that the code does not give. Branch deletion, later addenda and later edge removals all change a pinned-window rerun. The evidence cited in the design addendum cannot be regenerated as claimed.
- **Fix:** Filter `link_removed` by `ts <= end`. Resolve branch tips through the branch reflog at `end` (`git rev-parse <branch>@{<end>}`), not from current refs. Read task files at main's commit as of `end` (`git show <rev>:cc_tasks/...`). Alternatively, drop the reproducibility claim and record what is time-dependent.

**L5-2**
- **Severity:** minor
- **Location:** `scripts/sel093_write_sets.py:1148`
- **Evidence:** `shown = [...] + (["--config", args.config] if argv else [])`
- **Why it matters:** From the shell, `argv` is `None`, so a `--config` passed on the command line is left out of the "Command:" line written into the report. The recorded command then does not reproduce the run.
- **Fix:** Use `if Path(args.config).resolve() != DEFAULT_CONFIG.resolve()`.

**L5-3**
- **Severity:** minor
- **Location:** `scripts/sel089/verify_all.py:170-175`; `scripts/sel095/render_reverify.py:49`
- **Evidence:**
  - The row keeps `"addenda": [a.get("path") ...]` and `"commit": out.get("commit")`.
  - The report says "with this branch's code".
- **Why it matters:** The run deliberately executes the branch's verify through `PYTHONPATH={root}`, which is not main's. But no row records the seldon commit or the `tool` version that produced the verdict. The ledger verdicts in consumer repositories cannot be traced back to the code that made them.
- **Fix:** Record `git -C ROOT rev-parse HEAD` and its dirty state once per run, and `out["tool"]` and the addenda sha256 values per row.

**L5-4**
- **Severity:** minor
- **Location:** `scripts/sel095/render_reverify.py:53-56`
- **Evidence:** `f"**Count.** SEL-089's RESULT says 42 structural FAILs; ... squiddy has {...}, not 2 (DN-034, DN-041 and DN-035's two addenda miss only the subsections)."`
- **Why it matters:** Generated evidence contains literal numbers and note names that are not computed from the inputs. If the inputs change, the rendered claim becomes false.
- **Fix:** Compute these from `members`, or move the sentence into the hand-written RESULT.

## Lens 6: Adopter readiness

Nothing new. The change adds internal measurement scripts and does not touch the README or install path. The models lock records an absolute user path (`models/models.lock.yaml:9`), which predates this change in form.

## Lens 7: Brittleness

**L7-1**
- **Severity:** minor
- **Location:** `scripts/sel093_write_sets.toml` `[repos] store = "seldon_events.jsonl"`; `scripts/sel093_write_sets.py:130`
- **Evidence:** `with open(repo / store, ...)`. The TOML comment reads: "AD-040 moves it; until SEL-096 lands it is this file".
- **Why it matters:** It bypasses the single store accessor (`seldon/core/events.py:109` `store_relpath`, and the placement switch of SEL-096/AD-040). This is the per-reader path copying that SEL-101 removed. Once a repository's placement moves to the git common directory, a leftover file is read silently as current.
- **Fix:** Load each repository's `seldon.yaml` and read through the events module's placement-aware reader.

**L7-2**
- **Severity:** note
- **Location:** `scripts/sel093_write_sets.py:730`, `:1086`, `:498`
- **Evidence:** `len(e["reason"]) < 120`, `[:25]`, `[:20]`
- **Why it matters:** These are magic thresholds and limits beside configured `top_files`/`top_dirs`, which breaks GitHub/CLAUDE.md §2.
- **Fix:** Move them to `[report]`.

## Lens 8: Configuration keys

**L8-1**
- **Severity:** minor
- **Location:** `scripts/sel095/reverify.yaml:17`, and likewise `scripts/sel089/verify_all.yaml:16`
- **Evidence:**
  - `model_call_ceiling: 0 # ... (recorded, not enforced)`
  - Nothing reads it. `verify_all.py:211` and `:273` print the literal `model calls 0`.
- **Why it matters:** The key is neither enforced nor recorded, despite its comment. A §15.5 ceiling whose setting nothing reads amounts to a removed check.
- **Fix:** Have `load_config` read the key. Count model calls from verify's JSON if it reports any (otherwise assert zero), print the configured value, and abort once the count exceeds it.

Every `sel093_write_sets.toml` key is read. All 18 were checked, including `[writers]` iterated as classes. `evidence_commands` is read at `seldon/core/dispatch.py:1245`.

---

## Synthesis

**Executive summary**
1. The `seldon.yaml` change is correct and only narrows what counts as evidence. Every removed regex is replaced by the template allow-list, and the retired key is refused at load. This was probed live.
2. No guard, lock or limit was deleted without a replacement.
3. The `{root}` substitution works but is untested, and the run it enables records no code revision.
4. The SEL-095 family re-verify keys and checks staleness on the root's bytes only, while the verdict covers every member.
5. `render_reverify` labels notes "cleared" without checking that the verdict is for the current bytes.
6. `families.py` can count one note twice across byte versions.
7. `sel093_write_sets.py` claims a reproducible rerun that its use of current refs and files does not give.
8. That script parses `git diff` output on whitespace and aggregates over a truncated list.
9. None of the new scripts (about 1,330 lines) has a test.
10. Lint is clean (pyflakes); ruff is unavailable; the suite was not run here.

**Fix first:** L1-1 (family key excludes member bytes), L2-1 (unchecked "cleared"), L5-1 (false reproducibility claim on design evidence).

**What the suite should add:**
- Fixture-repository tests for `sel093_write_sets` (hunk verdicts, reflog fast-forward parsing, union patterns, paths with spaces).
- A `verify_all` resume test where an addendum changes, so the family must re-run.
- A `render_reverify` refusal on a sha256 mismatch.
- A `families.structural` duplicate-version test.
- A `{root}` substitution test.

**Verdict.** On the one runtime surface it touches, the dispatcher's merge evidence, the change does what the scope note (README "Auditability") and AD-034-R26 require, and it tightens the rule. The rest of the change is evidence tooling, and there it falls short of the repository's own provenance bar. The family re-verify can reuse or report verdicts for bytes other than the current ones. The write-set measurement claims a reproducibility it does not have. Neither is tested. The numbers these scripts produced should be treated as unverified until L1-1, L2-1 and L5-1 are fixed and covered by tests.

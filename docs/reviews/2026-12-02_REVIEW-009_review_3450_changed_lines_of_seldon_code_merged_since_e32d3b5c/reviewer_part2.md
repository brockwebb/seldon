# Review: change /tmp/chg_e32d_e06a/two.diff against worktree `cuddly-pondering-pebble` (HEAD 7c67f693)

## Verdict

The suite was not run, as the brief directed (the dispatching session runs it). Lint: `ruff` is not installed. `python -m pyflakes` over the 16 changed modules reports two F401 messages at `seldon/commands/dispatch.py:3338` and `:3340`. Both lines carry `# noqa: E402,F401`, which this repository's lint gate (`tests/test_sel081_store_lock_and_reconcile.py:322`) accepts, so lint is clean by the project's own rule.

The diff replaces the regex deny-list for merge evidence with a word-for-word allow-list (SEL-076). It also adds computed check limits (SEL-095), a per-test gate recorder and a lock journal (SEL-094), git-tracked evidence receipts, and verdicts judged per family of base note and addenda (AD-036-R40). The allow-list is the right pattern, but its argv reading accepts several forms that pass on a red tree, so the "fail-safe" claim in amended R26 does not hold:
- one of these is a regression from the previous version (absolute-path program);
- two break R26's own wording ("no option that runs no test": `--collectonly`, `-c <ini>`);
- one is in seldon's own allow-list: `seldon gate run --base HEAD` runs nothing and passes.

The computed check limit puts commands of very different scope into one category. On seldon's live event store, a full `pytest tests/ -q` check would now be stopped at about 111 s. The limit's back-off also has no ceiling. Every probe below was run read-only against this snapshot.

## Fix first

1. **L2-1 (major):** the check-limit category hides command scope. Live categories `pytest <path> -q` (n=35, longest 55 s) and `sh -c <path>` (48 different shell strings) are each treated as one category.
2. **L3-1 / L3-2 (major):** evidence accepts `/tmp/evil/pytest`, `pytest --collectonly`, `pytest -c fake.ini` (with `addopts=--co`), and `env --unset pytest echo hi`.
3. **L1-2 (major):** `seldon gate run --base HEAD` counts as evidence, yet it is a scoped plan that selects nothing and passes at once. The repo's own `gate_plan.py:958` says such a gate is not evidence.

## What the suite should add

- Feed every form in L3-1, L3-2 and L1-2 through the planted-red harness `tests/test_sel076_part_a.py` and assert `evidential_check` is False for each.
- A `limit_for` test where 20 or more single-file samples share a masked category with a whole-directory command; assert the directory command is not cut below `check_timeout_s`.
- A `mask_command` test on `sh -c '<string with a slash>'`.
- A back-off ceiling test.
- A `ledger_samples` test with a non-object JSON line.
- A test that runs a consumer-shaped `gate_command` that assigns `PYTHONPATH` (not seldon's own only).
- A verify test proving `verified_evidence_blob` is read and that its blob exists in a commit.

## Audit of removed or changed guard lines

| Removed / changed guard | What it guarded | Guard in snapshot |
|---|---|---|
| `_gate_reading` LAUNCHED lookup → `task_rel` (diff l.86-87) | excluding readers of the task's own RESULT | allow-list `_argv_evidential` `dispatch_worktree.py:1198`; readers refused at load `seldon/core/dispatch.py` `NO_EVIDENCE_PROGRAMS`. Holds. |
| `_CONSTANT_PROGRAMS`, `_RESULT_READERS`, `_PATTERN_READERS` (diff l.241-250) | vacuous commands | allow-list `dispatch_worktree.py:1198`. Holds for those forms; new holes listed under L3-1 and L3-2. |
| `_LIST_OPERATORS` | `;`, `\|\|` inside `sh -c` | `_shell_chain_evidential` (operator test) and `_arguments_run_the_tree` operator words. Holds. |
| `_ENV_VALUE_OPTIONS` lost `-C` | env changing directory | `_ENV_OPAQUE_OPTIONS` / `startswith(("-C","-S"))` at `dispatch_worktree.py:1105` region. Clustered `-iC/tmp` and `-iu` are not guarded (L3-2). |
| `re.match(p, " ".join(argv))` with the program word unchanged | the program had to match as written | Nothing. `_launch_reading` now returns `Path(argv[0]).name` (`dispatch_worktree.py:1125`), so `/tmp/evil/pytest` matches `pytest`. **Regression** (L3-1). |
| `_shell_string` `-c` anywhere | `sh -c` detection | stricter (options only before `-c`). Holds. |
| "one `&&` segment evidential suffices" | chains | stricter (every segment). Holds. |
| `load_evidential_checks` validation | malformed config | `load_evidence_commands` plus refusal of the retired key. Holds; template refusal is itself a deny-list (L7-2). |
| `run_check(... timeout_s)` hand limit when a limit is given | upper bound on a check | `_run_watched` `stop_s`. It is unbounded through back-off (`check_limits.py:428`, L2-2) and can fall below the hand limit at n≥20 (`:417`, L2-1). |
| `_stop_gate_plan` inline timeout | scoped gate stays inside the hook | `stations.scoped_gate_timeout` `stations.py:1357`. Same expression. Holds. |
| `check_evidence_receipts` checked every Result with evidence | evidence drift fails verify | now only `LIVE_RESULT_STATES` (`verify.py:966-970`). `stale`/`rejected` drift is a note on a passing check. Intended (R: F-03); a Result whose state is None is also silently a note. |
| `verify_missing` filter `have[note][sha] is None` | re-verify only missing verdicts | `pa.judge_path(...)["recorded"]` in `governing_commit.py`. Equivalent for a base note; reads the family for a member. Holds. |
| `held_notes` pass test | verdict work only for unpassed notes | `judge_path(...)["ok"]`. Holds. |
| `EVIDENCE_SOURCES` kind constant | completion kind | callable `evidence_kind` `completion_gate.py:209`; every reader of `[0]` goes through it (grep). Holds. |
| `acquire_waiting` new Lease per poll | file handles | `_take` closes the handle on `BlockingIOError` (`seldon/core/dispatch.py:2555-2558`). No leak. |

## Lens 1: Scope and invariants

**L1-1**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:1076`
- Evidence: amended R26 (`docs/design/AD-034_ADDENDUM_21_*.md:58`) says "under a pytest template, no option that runs no test". `_PYTEST_NEVER` omits `--collectonly`, and the code comment claims "pytest refuses abbreviated long options, so these exact spellings are the whole set". Probe on a red tree with pytest 9.0.2: `python -m pytest --collectonly` gives exit=0, and `evidential_check("pytest --collectonly")` returns True. Likewise `pytest -c fake.ini`, with `fake.ini` holding `addopts = --co`, gives exit=0 and evidence True.
- Why it matters: R26's stated invariant is violated by an option pytest accepts.
- Fix: give the pytest reading positive confirmation that tests ran. Either read the Stop-gate check's pytest output, or, better, require the recorder (`gate_recorder_plugin`) meta `tests_recorded > 0` with a JUnit file. Until then, add `--collectonly`, `-c`, `--config-file` and `--inifile` to the refused set.

**L1-2**
- Severity: major
- Location: `seldon.yaml:254-256`; `seldon/core/gate_plan.py:499-506` and `:608-611`
- Evidence: `evidence_commands: ['pytest', 'seldon gate run']`. `evidential_check('seldon gate run --base HEAD', templates)` returns True. With `--base HEAD`, `merge-base HEAD HEAD` is HEAD, the change set is empty and no reason is recorded, so the plan is scoped with `declared_none` and "passes at once". `gate_plan.py:958` says: "R26 says a gate that ran nothing is not evidence".
- Why it matters: seldon's own allow-list accepts a check that runs no test.
- Fix: in `_arguments_run_the_tree`, refuse `--base` for the `seldon gate run` template, or make `seldon gate run` exit non-zero (or record "ran nothing") when the plan selects nothing. Count only a `gate_run` whose `files_selected > 0` or whose tier is full.

**L1-3**
- Severity: minor
- Location: `seldon/core/check_limits.py:189-192`
- Evidence: R50 says the category is "the command with paths, ids, hashes and dates masked". `_is_path` returns True for any token containing `/`, so a whole `sh -c '...'` string becomes `<path>`. The live store has category `seldon|check|sh -c <path>` with n=48.
- Why it matters: the category no longer names "the thing bounded", which is the premise R50 states.
- Fix: in `mask_command`, re-split a `sh -c` string and mask its words, instead of treating the string as one token.

Other invariants checked:
- R52 (Stop-hook limit is at least the sum of stops) is enforced at `dispatch.py:2617` and `dispatch_worktree.py:784`.
- AD-036-R40 is enforced by `prior_art.py:2350` (`judge_path`) and `judge_family`.
- R53's look/stop logic is in `stations._run_watched`.

## Lens 2: Correctness

**L2-1**
- Severity: major
- Location: `seldon/core/check_limits.py:417` (with `:189-192`)
- Evidence, synthetic probe: 22 passes of `python -m pytest tests/test_sel0NN.py -q` at 5 s, then `limit_for('python -m pytest tests/ -q')` gives `{'category': 'seldon|check|python -m pytest <path> -q', 'n': 22, 'stop_s': 10.0, 'basis': 'computed'}`. Live store: `pytest <path> -q` n=35, longest 55.43 s, so the stop is about 111 s for any `pytest <dir> -q`.
- Why it matters: a legitimate wide-scope check is killed (`limit_stop`), and the Stop gate blocks. It recovers only after k stops (2^k back-off), and each stop is a failed round.
- Fix: keep path arity and scope in the key (mask a path to `<file>` or `<dir>`, keep the path count). Better: make the computed stop at n≥20 still never fall below `check_timeout_s` until the category's samples are homogeneous. At minimum, apply DN-013's "loosen only" rule to categories whose sample spread exceeds a configured ratio.

**L2-2**
- Severity: minor
- Location: `seldon/core/check_limits.py:428`
- Evidence: `stop *= cfg["backoff"] ** len(backed)`. Probe: 9 stops give 5120 s, from 10 s. There is no maximum. RFC 6298 §2.5 allows a maximum RTO, and CLAUDE.md §15.5 requires ceilings from config.
- Why it matters: a category that keeps being stopped grows the check's stop, and the Stop-hook timeout summed from it (R52), without limit.
- Fix: add `max_stop_s` to `CHECK_LIMIT_DEFAULTS` (validated), clamp after back-off, and record `clamped`.

**L2-3**
- Severity: minor
- Location: `seldon/core/check_limits.py:337`
- Evidence: `row = json.loads(line)` followed by `row.get("type")`. A JSON line that is not an object raises AttributeError. A non-string timestamp reaches `parse_ts`. Neither is caught: `limit_for` catches only `CheckLimitConfigError` and `OSError`.
- Why it matters: one malformed row in a consumer's ledger crashes the Stop hook and the re-gate.
- Fix: `if not isinstance(row, dict): continue`, coerce timestamp values with `str`, and record skipped rows on the limit.

**L2-4**
- Severity: minor
- Location: `seldon/commands/dispatch_worktree.py:784` vs `seldon/core/stations.py:1364`
- Evidence: the launch computes the hook limit from the store at launch, without `tree`. `stop_gate` recomputes the per-check stops from the store at Stop, with `tree=cwd`. A limit stop recorded in between doubles a check's stop above what the hook timeout was sized for.
- Why it matters: the hook can be killed by Claude Code before the check's own stop, with nothing recorded. This is the failure R52 exists to prevent.
- Fix: put the computed limits in the launch record and have `stop_gate` read them, or bound in-hook stops by the recorded hook budget.

## Lens 3: Security and egress (evidence integrity)

**L3-1**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:1125`
- Evidence: `return [Path(argv[0]).name, *argv[1:]]`. Probe: `evidential_check("/tmp/evil/pytest tests/")` and `evidential_check("./pytest")` both return True. `check_argv` (`stations.py:712-721`) executes the literal path.
- Why it matters: any executable named `pytest` counts as evidence. The previous `re.match("pytest", "/tmp/evil/pytest …")` refused it, so this is a regression. It also breaks R26's "begins word for word".
- Fix: return `argv[0]` unchanged, and match a template's program only when the word is the bare name (resolved on PATH) or the module form that `check_argv` builds.

**L3-2**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:1063`, `:1105`, `:1109`
- Evidence from probes (each returns True):
  - `env --unset pytest echo hi` is read as `['pytest','echo','hi']`; env actually runs `echo`.
  - `env -iu pytest true` runs `true`.
  - `env -iC/tmp pytest` runs pytest in another directory.
  - `python -m dotenv -f evil.env run pytest`, where the env file can set `PYTEST_ADDOPTS=--co`. The file's path, including an absolute one, is never checked.
- Why it matters: these are the same "launcher this reading cannot follow" class the addendum says is read as the launcher itself.
- Fix: treat any env option outside a closed known set (`-i`, `-u X`, `--`, and `NAME=VALUE` other than `PYTEST_*`) as opaque, including clustered short options and `--unset`. Treat `dotenv -f/--file` as opaque, or read the file and refuse `PYTEST_*` keys.

**L3-3**
- Severity: note
- Location: `seldon/core/dispatch.py` `load_evidence_commands`
- Evidence: templates `python -c`, `python script.py`, `uv run`, `poetry run`, `make` and `npx` all load. Only `NO_EVIDENCE_PROGRAMS` and a bare interpreter are refused.
- Why it matters: a project can declare a template that allows anything. This is the deny-list problem, moved to config load.
- Fix: refuse any template whose next word after an interpreter or runner is not a module or program name, or require each template to pass the planted-red harness when it is declared.

## Lens 4: Tests

**L4-1**
- Severity: major
- Location: `tests/test_sel076_part_a.py`
- Evidence: grep finds no case for `--collectonly`, `-c <ini>`, `--config-file`, an absolute program path, `env --unset`, `env -iu`, or `dotenv -f` with addopts. The red-tree harness only proves what it was given.
- Why it matters: the claim that "every command this accepts" is red-tested covers only listed commands, not the grammar.
- Fix: add the forms above, plus a property test that runs every word of `pytest --help` as a single option through the planted-red tree.

**L4-2**
- Severity: minor
- Location: `tests/test_gate_commands_load_the_recorder.py:1-58`
- Evidence: it parametrizes over seldon's own `seldon.yaml` only. The runner injects `-p seldon_gate_recorder` into every consumer's gate, and a consumer command that sets `PYTHONPATH=.` fails at start-up. This is the SEL-094 failure the file's own docstring describes.
- Why it matters: the coupling is tested for one of five consumers.
- Fix: run consumer `gate_command`s through the harness where the sibling checkout exists (skip by name otherwise, as `test_parts_gate_in_projects.py` does), or make the injected plugin's absence an `unavailable` record rather than a pytest usage error.

**L4-3**
- Severity: minor
- Location: `tests/test_sel095_check_limit.py:113-115`
- Evidence: the masking tests cover ids and paths but not `sh -c` strings, and there is no mixed-scope category test.
- Why it matters: both live defects (L1-3, L2-1) pass the suite.
- Fix: add the tests described under L1-3 and L2-1.

## Lens 5: Provenance and evidence

**L5-1**
- Severity: minor
- Location: `seldon/commands/result.py:438-445`; `seldon/commands/verify.py:942-990`
- Evidence: `verified_evidence_blob` is written but never read (grep finds only `result.py` and `research.yaml`). The check only compares the working copy to the index (`ls-files -s`), and `result_verify` does not commit the evidence file. Its help says "commit it with the verification".
- Why it matters: the receipt says "a blob any clone resolves", but nothing checks that the blob reached any commit or still matches.
- Fix: in `check_evidence_receipts`, run `git cat-file -e <blob>` and require `git log --find-object=<blob>` to be non-empty for live Results. Or have `result_verify` refuse unless the blob is in `HEAD:<path>`.

**L5-2**
- Severity: note
- Location: `seldon/core/gate_plan.py` `record_prefix` and `_per_test_rel`
- Evidence: the per-test JUnit, order and meta files live in `dispatch.log_dir`, which is ignored runtime state. The `gate_run` record holds their sha256 and paths.
- Why it matters: the receipt names files that exist only in one checkout (the same defect F-02 fixed for Result evidence).
- Fix: store the order rows (small) in the event payload or a tracked receipt, and keep only the large XML out of git.

## Lens 6: Adopter readiness

**L6-1**
- Severity: minor
- Location: `seldon/core/dispatch.py` (retired key refusal)
- Evidence: any consumer `seldon.yaml` still declaring `dispatch.evidential_checks` now fails `load_dispatch_config` loudly, so the dispatcher stops for that project. Not checked across consumers (outside the review scope).
- Why it matters: the failure is correct but lands at runtime on every consumer that has not migrated.
- Fix: have `seldon verify`, or a one-shot migration in `seldon project` tooling, report the retired key before the dispatcher hits it.

Otherwise the README install and suite instructions are accurate for this change.

## Lens 7: Brittleness

**L7-1**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:1076-1260` (whole evidence reader)
- Evidence: four review rounds extended a deny-list (the docstring says so). This round replaced it with an allow-list, but the allow-list's argument reader is again a hand-written deny-list of pytest and env options. L1-1, L3-1 and L3-2 are its first misses.
- Why it matters: the root cause is judging evidence from command text, while the effective behaviour comes from files and environment the session controls (`pytest.ini`, `conftest.py`, `.env`).
- Fix: the known pattern is outcome attestation, not intent parsing. Count a check as evidence only when the runner observes that tests ran and passed, using the SEL-094 recorder already built: a JUnit report from the recorder, `tests_recorded > 0`, zero failures, run in the check's tree. The text allow-list then only selects which checks to instrument.

**L7-2**
- Severity: minor
- Location: `seldon/core/dispatch.py` `NO_EVIDENCE_PROGRAMS`
- Evidence: the allow-list's load-time validation is a hard-coded deny-list of 31 programs.
- Why it matters: this is the same deny-list pattern at config time (see L3-3).
- Fix: as L7-1; with attestation, this list becomes unnecessary.

**L7-3**
- Severity: note
- Location: `seldon/core/dispatch.py:2471` (`LOCK_JOURNAL_FILE`)
- Evidence: one fsynced row per request, acquire and release for every pass, with no rotation or size bound.
- Why it matters: the file grows without limit in `.seldon/`.
- Fix: rotate by size or age from config (a log-rotation pattern).

## Lens 8: Configuration keys

- New key `dispatch.stations.check_limit` (`stations.py` `STATIONS_DEFAULTS`) is read by `check_limits.load_config` via `limits_for`, and every sub-key is consumed in `limit_for` and `_run_watched`.
- `evidence_commands` (`seldon.yaml:254`) is read by `load_evidence_commands`.
- `check_timeout_s` is still read as the hand limit (`limits_for`), but once a category has n≥`min_samples` samples it no longer bounds the check (L2-1). This follows R50 as written, not a dead key.
- No declared-but-unread configuration key was found. The one write-only field, `verified_evidence_blob`, is data, not configuration (L5-1).

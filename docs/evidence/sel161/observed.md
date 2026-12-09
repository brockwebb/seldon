# SEL-161 step 1: how a release is cut, promoted and rolled back, what each consumer imports, and the roll-backs

Read 2026-12-09 on main at `03fa52ad`, before any change of this task. Line numbers are of that commit.

## 1. Cut, promote, roll back (SEL-114, SEL-127, SEL-176)

| step | where | what it does |
|---|---|---|
| cut | `seldon/release.py:144` `build` | `git clone --shared --no-checkout` of seldon's checkout, detached at one commit, `RELEASE.json`, bytecode compiled, read-only, renamed to `~/.seldon/releases/<sha>` last |
| when | `seldon/commands/dispatch.py:1118` → `:1180` `_release_step` → `_promote_release` | every pass of **seldon's own** dispatcher (the project is the checkout the running code came from), under the pass lease, before any launch |
| what | `seldon/commands/release.py:140` `promote_if_due` | the newest commit on `main` touching `seldon/` or `pyproject.toml`; nothing if `current` already names it |
| check | `seldon/commands/release.py:92` `smoke` | import every module under the candidate, then `seldon dispatch status` under it in every registered repository that has a `dispatch:` block (9 registered, 8 dispatch). Nobody's tests run. |
| promote | `seldon/release.py:239` `promote` | `current` → the candidate by `os.replace`; the one replaced becomes `previous` |
| hold | `seldon/commands/release.py:251` `_hold` | a failed smoke writes `release_held`, notifies once, and `current` stays |
| roll back | `seldon/release.py:254` `rollback`, by hand only: `seldon release rollback` (`seldon/commands/release.py:388`) | `current` ↔ `previous`; records `release_rolled_back` `by: command` |
| retention | `seldon/commands/release.py:235` `retain` | after a promotion, keep `current`, `previous`, every leased release and the newest `release.keep` (5) |

There is **one** pointer, `current`, for every repository on the machine. Moving it moves all of them.

## 2. What each consumer imports

| process | how it chooses its seldon | so it runs |
|---|---|---|
| a dispatcher pass (launchd → `scripts/jobs/seldon_dispatch.sh`, `cd "$REPO" && seldon dispatch once`) | the console script's `repin()` (`seldon/cli.py:83` → `seldon/release.py:388`): `SELDON_RELEASE` if set, else `current` (`resolve`, `:324`); `execve` with the release first on `PYTHONPATH` (`child_env`, `:343`) | `current` at the moment the pass started |
| a supervisor | `supervisor_env` (`seldon/commands/dispatch_worktree.py:1027`): the pass's release root first on `PYTHONPATH`, `SELDON_RELEASE`, pinned | the pass's release |
| the merge gate, the regate, the scheduled gate, the record step | `gate_plan.run` (`seldon/core/gate_plan.py:862`): `env = {**os.environ, ...}`, so the pass's or supervisor's `PYTHONPATH` | the pass's release, i.e. `current` at the pass's start |
| a session's own `seldon` calls | `session_env` (`seldon/release.py:361`) strips `PYTHONPATH`, sets `SELDON_RELEASE` = the pass's release; `repin()` honours it | the launch's release |
| a session's own `pytest` in a consumer | `PYTHONPATH` stripped (AD-037-R14), so the interpreter's editable install | **seldon's live checkout** (`/opt/anaconda3`, squiddy's venv and seldon's venv all resolve `import seldon` to `/Users/brock/GitHub/seldon/seldon/`: after-action `evidence/s6_machine_that_builds.out.txt` §1) |
| the hooks (Stop gate etc.) | `hook_argv` (`seldon/release.py:353`): `env PYTHONPATH=<release root>` on the line | the launch's release |

So the factory filing's reading ("factory's gate imports the editable install") was true for a session's in-session
`pytest`, but a merge gate run by the dispatcher imports the release the pass started on. Either way, factory's merge
gate imported the new seldon within one pass of its promotion, and nothing ran factory's tests on it before: at
SEL-146 (`74dae23e`, merged ~18:15Z 12-05), `current` moved at seldon's next pass (27 min before the first red,
s6 §6) and factory's next gate (18:50Z) failed `tests/test_fac279_parts_gate.py` on a branch that changed only
`cc_tasks/`.

Declared gates (`dispatch.gate_command`) of the registered repositories, and their test files that import seldon
(`grep -rlE "^\s*(from|import) seldon\b" tests/`):

| repository | gate_command | full gate, median / p90 / max (gate_run records) | test files importing seldon |
|---|---|---|---|
| factory | `/opt/anaconda3/bin/python -m pytest tests/ -q -p no:cacheprovider` | 489 / 896 / 2,443 s (256 runs) | 15 of 224 |
| critical-thinking-ai | `/Users/brock/GitHub/squiddy/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider` | 1,047 / 1,484 / 1,565 s (56) | 1 of 92 |
| hazbrief-mcp | `uv run pytest ... && uv run ruff ...` (timeout 7,200 s) | 3,561 / 4,410 / 7,200 s (52) | 1 of 201 |
| aacps-ai-policy | squiddy's venv `python -m pytest tests/ ...` | 2 s (1) | 0 of 7 |
| squiddy | **none** | no gate_run records | 13 of 295 |
| ai-readiness-kg | **none** | none | 26 of 154 |
| arnold | **none** (dispatch disabled) | none | 5 of 24 |
| seldon | its own (`python -m dotenv ... python -m pytest tests/ -n 6`) | — | — |
| icsp_notebook | no `dispatch:` block | — | — |

## 3. Promotions, before

`/tmp/sel161/rb.py` (reproduced in `tools/release_records.py`) over seldon's store at 2026-12-09 ~11:00Z:

- `release_promoted`: 54, all by the dispatcher, all to real seldon commits. By day: 12-03 11, 12-04 15, 12-05 9,
  12-06 7, 12-07 4, 12-08 4, 12-09 4 (to ~11:00Z). The after-action's window (12-03 06:13 to 12-06 ~14:00, 3.75 days)
  had 38, about **10 a day**; over the 6.2 days to now, 54 is about **8.7 a day**. Every one moved every consumer.

## 4. The roll-backs: what caused them

| cause | records | evidence |
|---|---|---|
| a test, `tests/test_sel114_promotion.py::test_status_build_promote_and_rollback_by_command`, runs `seldon release rollback` **without `--checkout`**, so `_where` falls back to `REL.source_checkout()` (the checkout running the tests, whose `refs/seldon/events` is seldon's real store) and `_record_by_hand` appends a `release_rolled_back` `by: command` record there each time the test runs | **114 of 114** (78 in the after-action window) | none of the 228 shas they name is a commit in seldon (`git cat-file -e` fails for all 228); the shas are the test's stand-in checkout's; actor `human`, `by: command`; spread across every day a suite ran, including 12-07 to 12-09; `current` was never moved by them (it lives in the test's `SELDON_RELEASES_HOME` under `tmp_path`) |
| an operator's roll-back by hand | 0 | — |

No real roll-back has happened. The 78 were the test suite writing into the store; the test is corrected in this task
(`--checkout` passed), and now asserts that its one roll-back record is in the stand-in checkout's store.

Tools (run from the worktree, `PYTHONPATH` at it): `tools/release_records.py <seldon checkout>` (sections 3 and 4),
`tools/gate_seconds.py <repo>...` and `tools/consumer_gates.py <seldon checkout>` (section 2's table),
`tools/consumer_seldon_imports.sh` (its last column).

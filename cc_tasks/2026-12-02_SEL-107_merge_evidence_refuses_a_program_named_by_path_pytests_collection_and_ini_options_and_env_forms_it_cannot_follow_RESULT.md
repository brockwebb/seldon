# RESULT: SEL-107, merge evidence refuses a program named by path, pytest's collection and ini options, env and dotenv forms it cannot follow, and a gate run that selects nothing

**Branch:** `worktree-sunny-doodling-hamster` (base `d26c2ca3`). Fix commit `63c0aedf`.
**Addenda:** none. A glob for `2026-12-02_SEL-107_..._ADDENDUM*.md` matched no file.

Recall used: none
Spend: 167,603 tokens at Part A's boundary (`seldon dispatch part-complete --part A`, wall 2,616 s), against the task's est. 500k.

## Red, then green

Each of REVIEW-009's forms, run through `evidential_check(form, (("pytest",), ("seldon", "gate", "run")))` with
`python -P` and the code first on `sys.path` (`/tmp/sel107/red_proof.py`). The pre-fix code is `git archive HEAD~1`
of this branch, which is `d26c2ca3`:

| Form | pre-fix | this branch |
|---|---|---|
| `/tmp/evil/pytest tests/` | True | False |
| `./pytest` | True | False |
| `pytest --collectonly` | True | False |
| `pytest -c fake.ini` | True | False |
| `pytest tests/ --config-file=x.ini` | True | False |
| `pytest --setuponly` (found by this task's declaration test) | True | False |
| `env --unset pytest echo hi` | True | False |
| `env -iu pytest true` | True | False |
| `env -iC/tmp pytest` | True | False |
| `env PYTHONPATH=/x seldon gate run` | True | False |
| `env -i PATH=/tmp/evil pytest` | True | False |
| `python -m dotenv -f evil.env run pytest` (file sets `PYTEST_ADDOPTS=--co`) | True | False |
| `seldon gate run --base HEAD` | True | False |

The new test file `tests/test_sel107_part_a.py` ran red first on the pre-fix code: 93 failed, 12 passed. Most of the
93 failed on the missing `cwd` keyword. The rest failed on the forms above. After the fix it passes: 104 passed, then
105 with the wiring test added.

## Part A

All of it is in `seldon/commands/dispatch_worktree.py` (the reader) and `seldon/commands/dispatch.py` (`_gate_reading`
takes the tree).

1. **F-01: a program is read as written.** `_launch_reading` no longer takes `Path(argv[0]).name`. A program word with a
   directory part is returned as written, so no template matches it. Templates are bare names. The one pathed
   program the reading still follows is the interpreter `stations.check_argv` builds for a module command
   (`interpreter or sys.executable`). That keeps `<sys.executable> -m pytest` and the bare-word `pytest` (which
   `check_argv` runs as `<sys.executable> -m pytest`). `/tmp/evil/python -m pytest` stays as written. Shells and
   launchers are matched only by their bare names, so `/bin/sh -c ...` and `/usr/bin/env ...` are no evidence.
2. **F-02: pytest's collection and ini options.** `_PYTEST_NEVER` now holds every spelling that pytest 9.0.2's own
   option declarations accept. I read the declarations, not `--help`. `--collectonly` was missing, and so were
   `--setuponly` and `--setupplan`. I did not know about the last two; the new test found them. It builds a
   `Parser` from the modules that declare the refused options (`_pytest/main.py`, `helpconfig.py`, `fixtures.py`,
   `cacheprovider.py`, `setuponly.py`, `setupplan.py`, `mark/__init__.py`) and fails if any spelling declared beside
   a refused one is not refused. A new constant, `_PYTEST_CONFIG_FILE` (`-c`, `--config-file`, `--inifile`), makes
   the check no evidence in every form: long, `=`-joined, short-joined (`-cx.ini`) and clustered (`-qc x.ini`). The
   short-cluster test now reads `-<ch> in never` instead of the literal `"hV"`. pytest 9 does not declare
   `--inifile`. It is refused anyway, in case another pytest version accepts it, and the declaration test allows
   for that one spelling.
3. **F-03: `env` and `dotenv`.**
   - `env` is read through only a closed set: `-i`, `-u NAME` (two words), `--`, and `NAME=VALUE`.
   - Every other option is read as `env` itself, which is no evidence. That covers `--unset`, `-C`, `-S`, `-P`,
     `-0` and `-`, and any clustered short option (`-iu`, `-iC/tmp`).
   - An assignment is refused when its name starts with `PYTEST_` or `PYTHON`, as the task names.
   - Going a step past the task, I also refuse `PATH` and names starting with `LD_` or `DYLD_`. `PATH=/tmp/evil`
     makes the bare word `pytest` run another program, which is F-01 by another road. `LD_PRELOAD` and
     `DYLD_INSERT_LIBRARIES` inject code (ld.so(8), dyld(1)). Before this change, the old test row
     `env -i PATH=/usr/bin pytest tests/` counted as evidence; it now does not.
   - **One deliberate narrowing of the task's wording:** `PYTHONPATH=.` exactly is still read through. `.` is the
     check's own tree, which `stations.tree_path` already puts first. Every check in seldon's task files uses
     `env PYTHONPATH=. python -m pytest ...`, so refusing it would have stopped every such check from counting. Any
     other `PYTHONPATH`, and every `PYTHONHOME` or `PYTHONSTARTUP`, is refused as the task says.
   - For `dotenv`, the reading checks the file `run` will load before following it. That is the file named by `-f`
     or `--file` in any of the forms click accepts, or else `.env` in the working directory (`enumerate_env` is
     python-dotenv's default even without `-f`, which the task did not name). The file is resolved against the tree
     the check ran in and parsed with python-dotenv's own `dotenv_values`. It reads through only when it exists and
     sets no refused variable. Any dotenv option other than `-f/--file/-q/--quote/-e/--export` is read as `dotenv`
     itself.
   - **The tree:** `evidential_check`, `executed_command` and `_gate_reading` take a new `cwd`. Both finish paths
     pass the launch's worktree (`_check_tree`: `project_dir / worktree` when that directory exists). With no tree,
     every dotenv check is no evidence (fail-safe). A test reads a stored `stop_gate` with a dotenv check: it counts
     with the tree and a clean `.env`, does not count with no tree, and does not count when `.env` sets
     `PYTEST_ADDOPTS`.
4. **F-04: I chose to refuse `--base` under the template, not to read the gate's record.** `_TEMPLATE_NEVER` maps
   `("seldon", "gate", "run")` to `("--base",)`. It applies under any declared template that holds those words in
   order, so `uv run seldon gate run` is covered too, and it refuses both `--base X` and `--base=X`. Why this choice:
   - Without `--base`, the gate measures the branch's own change set against `dispatch.branch`.
   - A `declared_none` plan of that real change set is a skip that R33/R34 already accept as evidence
     (`gate_evidence`'s `gate_run` path counts it on purpose). So declared_none is not a defect when the change set
     is the branch's own.
   - The defect was the check choosing its own base. Reading the gate's record would also mean linking a Stop gate
     check row to one `gate_run` event, and no such link exists today.
   - `completion_evidence`'s full-tier rule (REVIEW-001 F-03) is unchanged.
5. **F-05: not adopted. I did not write an AD-034 addendum, and F-01 to F-04's fixes stand alone.** Why:
   - The SEL-094 recorder is a pytest plugin loaded with `-p seldon_gate_recorder` (`gate_plan.py:693-700`). It runs
     in the same interpreter as the tree's `conftest.py`, which the session writes. A `pytest_runtest_logreport` or
     `pytest_sessionfinish` hook in `conftest.py` can rewrite or forge the outcome the recorder writes, and the
     session can write the recorder's output files too.
   - The prior art the task cites says an outcome only attests when the builder that records it is isolated from
     the tenant's steps. SLSA v1.0 Build L3 requires that "provenance is unforgeable" by user-defined build steps.
     in-toto needs a functionary key the attacker does not hold.
   - Inside a session's Stop gate there is no such separation. A recorded outcome would be the same text-level trust
     with more machinery around it.
   - The trusted builder already in R26 is the dispatcher's own gate run at the merge. Making the merge depend on it
     more often is a policy change about how much a Stop gate may count. That belongs in a ruling, not in this task.
   - What remains, and what the reader can see: a check's text, its env and dotenv inputs, and its ini override
     (`-c`). Those are channels that leave no trace in the commit, and this task closes them. A `conftest.py` or
     `pytest.ini` the session edits is committed, so it is in the diff a reviewer reads.
   - The one uncommitted input still read is the dotenv file. It is read at the finish, after the session has
     stopped, so it is the file the Stop gate saw unless something else wrote it in between.

The task forbids changing `evidence_commands`, the check-limit code and other repositories. None of them was touched.

## Tests changed because their expected verdicts changed

| Test row | was | now | Why |
|---|---|---|---|
| `test_sel076_part_a`: `python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- ...` | True | False | No shell, so `$...` is a literal path, and no tree is given; added `env PYTHONPATH=. python -m pytest ...`, True |
| `test_sel076_part_a`: `pytest ... -c pytest.ini` | True | False | F-02; the row without `-c` remains, True |
| `test_sel076_part_a`: `/usr/local/bin/pytest tests/` | True | False | F-01 |
| `test_sel076_part_a`: `env -i PATH=/usr/bin pytest tests/` | True | False | F-03 (`PATH`); added `env -i FOO=1 pytest tests/`, True |
| `test_sel072_part_a`: the same dotenv acceptance row | True | False | as above; added the `env PYTHONPATH=.` row, True |
| `test_sel072_part_a`: `executed_command(... dotenv -f .env run ...)` | read through | read through only with `cwd` holding a clean `.env`; `dotenv` without one | F-03 |

## Checks

- Acceptance, `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel107 or sel076"`:
  268 passed, 4648 deselected in 160 s.
- Every test file that reads the evidence reader (`test_sel107_part_a`, `test_sel072_part_a`, `test_sel072_part_b`,
  `test_sel042_stopped_session_never_merges`, `test_sel070_part_a`, `test_loop001_no_progress`, `test_sel062_part_c`)
  at `-n 6`: 251 passed in 74 s.
- Full suite, `... python -m pytest tests/ -q -p no:cacheprovider -n 6`: 4908 passed, 8 skipped in 1,382 s, exit 0, on `63c0aedf`.
- pyflakes is clean on the changed files. The two unused-import warnings in `seldon/commands/dispatch.py:3449,3451`
  were there before this change: `main` has the same lines.

## Not done, and follow-ups

- This task's own acceptance check (`python -m dotenv -f .env run -- env PYTHONPATH=. ...`) counts as merge evidence
  only when the worktree's `.env` sets no `PYTEST_*`, `PYTHON*`, `PATH`, `LD_*` or `DYLD_*` key. I checked this
  worktree: its `.env` has two keys and neither is refused, and `evidential_check(<that command>, None, cwd=.)` is
  True.
- F-05's real remedy is a ruling on whether a Stop gate check alone may ever be merge evidence when no isolated
  builder runs it. I did not file it: this task may only decide F-05, and a ruling needs the operator's AD process,
  not a Part.

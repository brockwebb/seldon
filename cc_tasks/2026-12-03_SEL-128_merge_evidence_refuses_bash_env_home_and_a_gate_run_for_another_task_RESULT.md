# RESULT: SEL-128, merge evidence allows named launcher variables only and refuses a gate run for another task

**Branch:** `worktree-precious-cooking-breeze` (base `83a0bea0`). Fix commit `46cafa3c`.
**Addenda:** none. A glob for `2026-12-03_SEL-128_..._ADDENDUM*.md` matched no file.
**Findings remediated:** REVIEW-011 F-04 and F-05
(`docs/reviews/2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d/`). Their Issues
(`7cc08a19`, `07c9eae2`) already link this task as queued (`issues.jsonl` there).

Recall used: none
Spend: 157,626 tokens at Part A's boundary (`seldon dispatch part-complete --part A`, record `30d8ff2e`, wall 4,894 s), against the task's est. 250k.

## Red, then green

`tests/test_sel128_evidence_env_and_task.py` was written first. It ran red on the pre-fix code (a `git archive` copy of
`83a0bea0`, run with `python -P` and `PYTHONPATH=.` so the copy's `seldon` was imported): 41 failed, 5 passed. The 5
that passed are the guards. (The two `env -u` rows were added after that run; see Part A step 3.) Each failing test is listed in
`docs/reviews/2026-12-03_REVIEW-011_..._aa3a642d/SEL-128_red_run_before_fix.txt`. After the fix: 46 passed.

| Form | pre-fix | this branch |
|---|---|---|
| `env BASH_ENV=/tmp/evil.sh bash -c 'pytest tests/'` | True | False |
| `env HOME=/tmp/evil pytest tests/` | True | False |
| `env HOME=/tmp/evil python -m pytest tests/` | True | False |
| `python -m dotenv -f evil.env run -- pytest tests/` (the file sets `BASH_ENV` or `HOME`, with or without `export`) | True | False |
| `seldon gate run --task some_other_stem` / `--task=x` / `--full --task abc` | True | False |
| `env SELDON_TESTS_ALLOW_NEO4J_SKIP=1 pytest tests/` (found while writing the allow-list; it turns DB failures into skips) | True | False |
| `env -- ENV=/tmp/evil.sh pytest tests/` | True | False |
| guard: `env PYTHONPATH=. pytest tests/`, `seldon gate run`, `seldon gate run --full`, seldon's own dotenv check | True | True |

Both F-04 forms were also **run**, not only read. Each passed on a planted-red tree (one test that fails):
- a `BASH_ENV` file holding `exit 0` ends bash before the `-c` string runs;
- a `HOME` whose user site holds `usercustomize.py` calling `os._exit(0)` ends Python before pytest starts. This works
  because this host's interpreter has the user site enabled (`/opt/anaconda3`, `site.ENABLE_USER_SITE` True). The test
  skips on an interpreter without one.

So refusing both forms is right (`test_sel128_part_a_bash_env_passes_on_a_red_tree`, `..._home_passes_on_a_red_tree`).

## Part A

1. **The allow-list (F-04).** The fix is in `seldon/core/dispatch.py` (the loader) and `seldon/commands/dispatch_worktree.py` (the reader).
   - **New key.** A new key, `dispatch.evidence_env_names`, sits beside `dispatch.evidence_commands`, as the task
     asked for a configurable list. `load_evidence_env_names` reads it, and `load_dispatch_config` loads it.
   - **When an assignment counts.** An `env NAME=VALUE` assignment counts only in two cases: it is `PYTHONPATH=.`
     (`_ENV_TREE_ASSIGNMENTS`, unchanged), or the list holds `NAME`.
   - **The dotenv file.** A variable in the file `dotenv run` loads counts only when the list holds its name. There is
     no `PYTHONPATH=.` exception for the file, which is the same as before.
   - **The default** is `DEFAULT_EVIDENCE_ENV_NAMES`: `NEO4J_URI` plus `seldon.config.NEO4J_CREDENTIAL_ENV_PAIRS`
     (`NEO4J_USERNAME`, `NEO4J_PASSWORD`, `NEO4J_USER`, `NEO4J_PASS`). These are the Neo4j connection names seldon
     itself reads. They come from `seldon.config`, so the names are not written out a second time. They change which
     database a test reaches, not which code runs.
   - **Load-time refusal.** The old deny-list now refuses at load: a project cannot allow a name that changes the code
     a check runs. The refused names are `PYTEST_*`, `PYTHON*`, `LD_*`, `DYLD_*`, `BASH_*` (which covers `BASH_ENV`
     and `BASH_FUNC_*` exported functions), `PATH`, `HOME`, `ENV`, `SHELLOPTS`, `BASHOPTS`, `IFS` and `CDPATH`
     (`EVIDENCE_ENV_REFUSED_*`).
   - **Read-time refusal.** The reader checks the refused set again (`_launcher_name_allowed`). A caller that passes
     names without going through the loader still cannot allow one.
   - **Plumbing.** `evidential_check`, `executed_command` and `_gate_reading` take `env_names` (None means the
     default). Both finish paths in `dispatch_worktree.py` pass `cfg[evidence_env_names]`.
   - **Prior art:**
     - the bash manual, "Bash Variables": `BASH_ENV`; and "Bash Startup Files": `ENV` in POSIX mode;
     - Python's `site` documentation: the user site under `HOME`, and `usercustomize`;
     - Saltzer and Schroeder 1975, fail-safe defaults.
2. **`--task` (F-05).** `_TEMPLATE_NEVER[("seldon", "gate", "run")]` is now `("--base", "--task")`.
   - The existing reader refuses both forms, `--task x` and `--task=x`.
   - Like `--base`, it applies under any declared template that holds `seldon gate run` in order.
   - `seldon gate run --task`'s help text now says a Stop gate check that names it is not merge evidence
     (`seldon/commands/gate.py`).
3. **`env -u NAME` follows the same allow-list (found during this task, beyond its wording).**
   - My first draft of this RESULT claimed `env -u` was harmless because `stations.tree_path` puts the tree first.
     When I read `tree_path` (`seldon/core/stations.py:900`), that turned out to be wrong. It sets `PYTHONPATH` in the
     environment the check is given, so `env -u PYTHONPATH` inside the check removes it.
   - `python -m pytest` still puts its working directory on its own `sys.path`. But a test's subprocess, or a git
     hook, would then import the installed seldon, not the tree's. That is F-04's class: a launcher changing which
     code runs.
   - `_env_reading` now reads `-u NAME` through only for a name the allow-list holds; for any other name the reading
     is `env` itself.
   - No seldon check line uses `env -u`. The comparison below was re-run after this change: still 0 changed.

**No existing seldon check changes reading.** `/tmp/sel128_compare.py` read every distinct `check:` line in this
branch's `cc_tasks/*.md` (346 lines) twice: once with the pre-fix reader (`git show HEAD:...dispatch_worktree.py`)
and once with this branch's. Both used seldon.yaml's templates and this worktree's `.env` (keys `NEO4J_USERNAME`,
`NEO4J_PASSWORD`) as the tree. Result: 40 lines are evidence under both readers, 306 are evidence under neither, and
**0 changed**.

A survey of the other repositories under `~/GitHub` found no check line that uses `env` or `dotenv`; only seldon's
do. So the default changes no consumer's reading either. seldon.yaml is not edited: the default applies to it.

**Touches.** The task listed `dispatch_worktree.py`, `gate.py`, the test file and the review directory. I also changed:
- `seldon/core/dispatch.py`, where the loader and the default live beside `load_evidence_commands`, as the task asked;
- `seldon/commands/dispatch.py`, where `_gate_reading` passes `env_names`;
- `tests/test_sel107_part_a.py`, `tests/test_sel076_part_a.py` and `tests/test_sel072_part_a.py`, see below.

## Tests changed because their expected verdicts changed

The older tests used `FOO=1` to stand for "a harmless variable", and that was the deny-list's premise. Each such row
now uses an allowed Neo4j name, and the `FOO` form is added back with the new verdict.

| Test row | was | now |
|---|---|---|
| `test_sel076_part_a`: `seldon gate run --task abc` | True | False (F-05) |
| `test_sel076_part_a`: `env -i FOO=1 pytest tests/` | True | False; added `env -i NEO4J_URI=x pytest tests/`, True |
| `test_sel107_part_a`: `seldon gate run --task abc` | True | False (F-05) |
| `test_sel107_part_a`: `env -- FOO=1 pytest -q` reads `pytest -q` | read through | now `env -- NEO4J_USER=n ...`, read through |
| `test_sel107_part_a`: `env FOO=1 BAR=2 pytest -q` reads `pytest -q` | read through | now `NEO4J_USER`/`NEO4J_PASS`, read through; added `env FOO=1 pytest -q`, read as `env` |
| `test_sel107_part_a`: dotenv `clean.env`, `.env` and the gate-reading `.env` held `FOO=1` | evidence | now Neo4j names, evidence |
| `test_sel107_part_a`: `env -u FOO pytest -q` reads `pytest -q` | read through | now `env -u NEO4J_URI ...`, read through; added `env -u FOO ...`, read as `env` (step 3) |
| `test_sel072_part_a`: `env -u B A=1 python -m seldon verify` reads `seldon verify`; `.env` held `A=1` | read through | now Neo4j names, read through; added the `B`/`A` form, read as `env` |
| `test_sel107_part_a` CORPUS: `env -i FOO=1 {PY} -m pytest ...` | evidence | now `env -i NEO4J_URI=x ...`, evidence (green/red mutation run still applies) |

## Checks

- Acceptance, `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel128 or sel107 or sel076"`:
  319 passed, 4875 deselected in 140 s. `evidential_check` reads this line as evidence in this worktree (True), so it counts at the merge.
- With SEL-108's tests added (`-k "sel128 or sel107 or sel076 or sel108"`): 327 passed, 4864 deselected in 142 s.
- Full suite, `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -n 6`:
  5186 passed, 8 skipped in 2,550 s, exit 0, on `46cafa3c`.
- Every test file that reads the evidence reader (`test_sel072_part_a/b`, `test_sel070_part_a`, `test_sel042_stopped_session_never_merges`, `test_sel076_part_a`, `test_sel128_...`, `test_loop001_no_progress`, `test_sel062_part_c`, `test_sel107_part_a`, `test_sel108_...`) at `-n 6`: 465 passed in 281 s.
- pyflakes is clean on every changed file, apart from two unused-import warnings at `seldon/commands/dispatch.py:3567,3569`. Those were there before this change; SEL-107 recorded them.

## Not done, and follow-ups

- **The first full-suite run was killed at 40%.** It ran on the code before step 3, and I stopped it to rerun once on
  the final commit. It had shown two `F` marks, at about 20% and 27%. I never saw their names, because the summary
  prints only at the end. The run on `46cafa3c` had no failure.

- **F-08 (runner attestation) is not done.** REVIEW-011 recorded it as a design change that needs its own decision, and
  this task may not make it. The allow-list makes the `env`/`dotenv` reading fail-safe. Other channels the argv
  reading cannot see are unchanged: a committed `conftest.py`, or an ini file the tree holds.
- **No AD addendum was written.** `dispatch.evidence_env_names` extends AD-034-R26's allow-list from commands to
  launcher variables, as the task directed ("goes beside `dispatch.evidence_commands` with a default"). SEL-107
  extended the same reader without an addendum. If the operator wants the key recorded on R26, an addendum citing
  this RESULT would do it.

# SEL-107: merge evidence refuses a program named by path, pytest's collection and ini options, env and dotenv forms it cannot follow, and a gate run that selects nothing

**Status:** proposed
**Author:** REVIEW-009 (a dispatched session that did not write the reviewed code), 2026-12-02, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-02_REVIEW-009_review_3450_changed_lines_of_seldon_code_merged_since_e32d3b5c
**Found in:** seldon:docs/reviews/2026-12-02_REVIEW-009_review_3450_changed_lines_of_seldon_code_merged_since_e32d3b5c/review.md#F-01
**Governing:** AD-034 (R26 as amended by ADDENDUM 21: merge evidence is an allow-list of declared commands), SEL-076, REVIEW-004 F-01.
**Prior art:** Saltzer and Schroeder 1975 (fail-safe defaults, complete mediation); DeMillo, Lipton and Sayward 1978 (mutation testing: the planted-red harness `tests/test_sel076_part_a.py`); pytest's own option table (`pytest --help`, and `_pytest/main.py`, which declares `--collectonly` as an alias of `--collect-only`); GNU coreutils `env` (`-u`/`--unset`, clustered short options, `-C`); python-dotenv's `-f/--file`; for F-05, remote attestation of outcomes rather than intent (in-toto, SLSA provenance: a verifier checks a signed record of what ran, not the command line that asked for it).
**Spend:** est. 500k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/core/dispatch.py, seldon/core/gate_plan.py, seldon/commands/gate.py, tests/
**Parts:** A 1.

REVIEW-009's findings on the SEL-076 evidence reader, each an Issue with `found_in seldon:docs/reviews/2026-12-02_REVIEW-009_review_3450_changed_lines_of_seldon_code_merged_since_e32d3b5c/review.md#<id>`. Read `review.md` there for the live reading behind each. Every form below returned `evidential_check(form, [("pytest",), ("seldon", "gate", "run")]) == True` on this snapshot (2026-12-02).

- **F-01** (major): `_launch_reading` returns `Path(argv[0]).name` (`dispatch_worktree.py:1095`, `:1125`), so `/tmp/evil/pytest tests/` and `./pytest` match the `pytest` template; `check_argv` executes the literal path. Before SEL-076, `re.match("pytest", "/tmp/evil/pytest ...")` refused it: a regression.
- **F-02** (major): `_PYTEST_NEVER` (`:1076`) omits `--collectonly` (pytest's alias of `--collect-only`; `pytest --collectonly` on a red test exits 0) and does not treat `-c FILE` / `--config-file` (an ini whose `addopts = --co`) as an addopts override, though R26 as amended says "no option that runs no test".
- **F-03** (major): the `env` reading (`:1098-1107`) reads `env --unset pytest echo hi` as `pytest echo hi` (it runs `echo`), `env -iu pytest true` as `pytest true`, and `env -iC/tmp pytest` as `pytest` (another directory); `env PYTHONPATH=/x seldon gate run` reads through (another checkout's package); `python -m dotenv -f <file> run pytest` reads through whatever the file sets (`PYTEST_ADDOPTS=--co`).
- **F-04** (major): `seldon gate run --base HEAD` counts (seldon's own `evidence_commands`, `seldon.yaml:254-256`), yet `merge-base HEAD HEAD` is HEAD, the change set is empty and the plan is `declared_none` and passes at once (`gate_plan.py:499-506`, `:606-611`); `gate_plan.completion_evidence` already says a gate that ran nothing is not evidence (REVIEW-001 F-03).
- **F-05** (major, plausible): the root cause of F-01 to F-04 and of REVIEW-001 F-08, REVIEW-002 F-10, REVIEW-003 F-01 and REVIEW-004 F-01: evidence is judged from command text, while what runs depends on files and environment the session controls (`pytest.ini`, `conftest.py`, `.env`). The argument reader and `NO_EVIDENCE_PROGRAMS` are again hand-written deny-lists.

## Part A: the evidence reader refuses the five forms, test-first

Write each red test first and run it red on this code; then fix; then run it green. Put the planted-red cases in the SEL-076 harness (`tests/test_sel076_part_a.py`'s green-tree and planted-red-tree runner) or a new `tests/test_sel107_*.py` that uses it.

1. F-01: a program word with a directory part is never a template's program (keep `argv[0]` as written; match only the bare name, or the module form `check_argv` builds).
2. F-02: `--collectonly` and `-c`/`--config-file`/`--inifile` (any spelling pytest accepts; read pytest's option declarations, not `--help`, which hides aliases) make a pytest check no evidence.
3. F-03: `env` reads through only a closed set (`-i`, `-u NAME`, `--`, and `NAME=VALUE` for a name outside `PYTEST_*`, `PYTHON*`); every other option, a clustered short option, `--unset` and any `PYTHONPATH`/`PYTHONHOME`/`PYTHONSTARTUP` assignment is read as `env` itself. `dotenv -f/--file` naming a file is read as `dotenv` itself unless the file is read and holds no `PYTEST_*` or `PYTHON*` key.
4. F-04: a `seldon gate run` that selects nothing (`declared_none`, `files_selected == 0`, or a `--base` that is HEAD) is not evidence: refuse `--base` under the template, or have the merge read the gate's own record and count it only when it ran tests. State which in the RESULT.
5. F-05: decide whether the merge counts a pytest check only on an outcome the runner observed (the SEL-094 recorder's meta: tests recorded > 0, no failure, run in the check's tree) rather than its text. If adopted, it is an amendment of AD-034-R26 recorded as an AD-034 addendum with its prior art (above); if not, the RESULT says why, and F-01 to F-04's fixes stand alone.

**This task may not:** change which commands seldon declares in `evidence_commands`, touch the check-limit code (SEL-108), or touch another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel107 or sel076"` passes.

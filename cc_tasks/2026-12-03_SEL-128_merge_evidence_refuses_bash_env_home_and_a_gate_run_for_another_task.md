# SEL-128: merge evidence refuses BASH_ENV, HOME and a gate run for another task

**Status:** proposed
**Author:** REVIEW-011 (a dispatched session that did not write the reviewed code), 2026-12-03, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d
**Found in:** seldon:docs/reviews/2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d/review.md#F-04
**Governing:** AD-034-R26 as amended (merge evidence is an allow-list of declared templates), SEL-076, SEL-107 (REVIEW-009 F-01 to F-04).
**Prior art:** the bash manual ("Bash Variables": `BASH_ENV` is read and executed before a non-interactive shell runs its command); the Python `site` module documentation (the user site directory sits under `HOME` on macOS and Linux, and `usercustomize` there is imported at startup); Saltzer and Schroeder 1975 (fail-safe defaults: name what is allowed, not what is refused).
**Spend:** est. 250k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/commands/gate.py, tests/test_sel128_evidence_env_and_task.py, docs/reviews/2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d/
**Parts:** A 1.

REVIEW-011 found two gaps. Both were CONFIRMED by probe on 2026-12-03, with `evidential_check(cmd, load_evidence_commands(["pytest", "seldon gate run"]), cwd=<worktree>)`:

- **F-04 (major).** `_LAUNCHER_REFUSED_PREFIXES`/`_NAMES` (`seldon/commands/dispatch_worktree.py:1325`) is a deny-list, and it misses variables that change which code runs.
  - `env BASH_ENV=/tmp/evil.sh bash -c 'pytest tests/'` -> True
  - `env HOME=/tmp/evil pytest tests/` -> True
  - `env HOME=/tmp/evil python -m pytest tests/` -> True

  `BASH_ENV` runs a file before the `-c` string. A file that exits 0 means the tests never run. `HOME` moves the user site directory, whose `usercustomize` runs first. The same names pass through a `dotenv run` file (`_dotenv_file_clean`, `:1394`).
- **F-05 (major, the reviewer's minor; raised because it is REVIEW-009 F-04's consequence by another option).** `_TEMPLATE_NEVER` (`:1362`) refuses `seldon gate run --base` only. `seldon gate run --task some_other_stem` -> True. `--task` picks the task text `gate_plan.plan` reads (`seldon/commands/gate.py:47-60`). So a session whose task asks for the full tier can name another task and get a scoped plan, and that plan counts as evidence.

## Part A: the evidence reader allows named launcher variables only and refuses another task's gate run

1. Write the red tests first in `tests/test_sel128_evidence_env_and_task.py` and run them red on this code:
   - the three `env` lines above;
   - the same `BASH_ENV` and `HOME` names in a `dotenv run -f <file>` file;
   - `seldon gate run --task <stem>`.

   Each must read as not evidence. Keep a guard test that `env PYTHONPATH=. pytest tests/` and plain `seldon gate run` still read as evidence.
2. Fix:
   - Replace the deny-prefix reading of an assignment's name with an allow-list. A launcher assignment counts only when it is `_ENV_TREE_ASSIGNMENTS` or a name the allow-list holds. If the allow-list is to be configurable, it goes beside `dispatch.evidence_commands` with a default, so no existing seldon task's check changes reading.
   - Add `--task` to `_TEMPLATE_NEVER` for `seldon gate run`.
   - Run the tests green.
3. Run the SEL-076, SEL-107 and SEL-108 tests and the full suite.

**This task may not:** replace the argv reading with runner attestation (REVIEW-011 F-08 records that as a design change needing its own decision), or touch another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel128 or sel107 or sel076"` passes.

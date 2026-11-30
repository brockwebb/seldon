# SEL-076: merge evidence is an allow-list of declared commands, and a verification's evidence is a tracked file

**Status:** proposed
**Author:** REVIEW-004 (a dispatched session that did not write the reviewed code), 2026-11-30, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1
**Found in:** seldon:docs/reviews/2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1/review.md#F-01
**Governing:** AD-034-R26 (nothing merges without evidence that could have failed) as amended by ADDENDUMs 17 and 18; SEL-071 (REVIEW-002 F-15, evidence receipts).
**Prior art:** fail-safe defaults by allow-list (Saltzer and Schroeder 1975), not a deny-list parser that each review extends (REVIEW-001 F-08, REVIEW-002 F-10, REVIEW-003 F-01, now REVIEW-004 F-01). Mutation testing (DeMillo, Lipton and Sayward 1978): a check that passes on a planted-red tree is not evidence. git's content address (`git hash-object`) for a receipt that any checkout can retrieve.
**Spend:** est. 700k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/commands/result.py, seldon/commands/verify.py, seldon/core/completion_gate.py, seldon.yaml, tests/
**Parts:** A 0.6, B 0.4.

REVIEW-004 found these in the code merged between 3b2d2be1 and 2869fb88. This task remediates F-01, F-02, F-03 and F-09, each an Issue. None is of a class the review could fix itself. Each fix names its finding's Issue and carries a test that fails first.

## Part A: merge evidence (F-01, F-09)

- F-01: `evidential_check` (`seldon/commands/dispatch_worktree.py:1100`) still counts commands that run no test. Run through it with seldon.yaml's declared patterns, these all return True: `pytest --version`, `pytest --co -q`, `pytest-watch`, `bash x.sh -c pytest` (`-c` after a script operand, `_shell_string` at `:1092`), `sh -c "cd .. && pytest"` (a segment that changes directory). Undeclared, `grep -e x cc_tasks/x_RESULT.md` returns True (`:1144`). This is the fourth review round on the same deny-list. Replace classification of free text with an allow-list: a Stop gate check counts only when its executed argv matches one of the project's declared evidence command templates (program, subcommand and any fixed arguments), and pytest's non-running flags (`--version`, `-V`, `--help`, `-h`, `--co`, `--collect-only`, `--fixtures`, `--markers`) are never evidence. Add a parametrized test that runs every command the classifier accepts through `stations.run_check` on a planted-red tree and asserts it fails there, including each form above.
- F-09: `EVIDENCE_SOURCES["gate_record"]` (`seldon/core/completion_gate.py:183`) labels `coverage.recorded` as `ledger_commit` even when the deciding line came from a `gate_recorded` event under `branch_line: discard` (`dispatch_worktree.py:1676`), which no ledger commit holds. Have `GR.coverage` say where the deciding line came from, and record that kind.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel076 and part_a"` passes.

## Part B: evidence receipts (F-02, F-03)

- F-02: `evidence_receipt` (`seldon/commands/result.py:398`) requires only that the file is inside the project. An untracked or gitignored file seals a receipt into the shared graph that every other checkout's `seldon verify` (`verify.py:966`) reports missing. Require the evidence to be tracked (`git ls-files --error-unmatch`) and record its git blob id with the sha256.
- F-03: `check_evidence_receipts` (`seldon/commands/verify.py:957`) checks every Result with a receipt, in any state. A `stale` Result whose evidence then changed fails `seldon verify` until someone re-verifies a Result nobody means to use. Decide the scope against the Result state machine (`seldon/domain/research.yaml:1311`: verified and published are live, stale is not), check only live Results, and report stale ones as a note.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel076 and part_b"` passes.

**This task may not:** touch another repository, or change what the project's own gate runs.

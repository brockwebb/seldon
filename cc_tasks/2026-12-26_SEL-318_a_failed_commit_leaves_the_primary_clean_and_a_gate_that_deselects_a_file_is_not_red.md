# SEL-318: a failed commit leaves the primary clean, and a gate that deselects a whole file is not red

**Status:** proposed
**Author:** REVIEW-021 (a dispatched session that did not write the reviewed code), 2026-12-26, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4
**Found in:** seldon:docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/review.md#F-06
**Failure class:** none (no class holds git_index_lock or kept_registrations; the three source files returned only a candidate group) | seen before: first | cause: two writers clean up only after a refusal they are handed, or by a git command that needs the lock whose hold caused it; and a derived command keeps an option that can empty a chosen file (record: docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml F-06 to F-08) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R37 as amended by ADDENDUM 55 (Amendment 55.1), AD-034-R72 (main's child and what a pass takes in), AD-038-R25 as amended by ADDENDUM 34 (Amendment 34.1).
**Prior art:** pytest's documented exit codes (5: no tests collected), as ADDENDUM 55 reads them for `--deselect`; all-or-nothing writes as REVIEW-020 F-02 and REVIEW-021 F-01 made the ledger's. No departure.
**Spend:** est. 350k tokens. Basis: three small findings with their red tests written, against SEL-303's 600k for five.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/gate_plan.py, seldon/commands/dispatch_gate.py, seldon/commands/dispatch_worktree.py, tests/test_sel318_a_failed_commit_leaves_the_primary_clean.py, docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml` (F-06, F-07 and F-08), `red_tests_queued.py` beside it, and `reviewer.md` (L2-1, L2-3, L2-4). The line numbers
are those of 2026-12-26; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: three failures that end in the wrong state

Move the tests named below from `docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/red_tests_queued.py` into `tests/test_sel318_a_failed_commit_leaves_the_primary_clean.py`, run them red, then fix.

1. F-06 (`gate_plan.derive_test_command`): a gate command with `-m` or `-k` is still derived. When every test of the chosen
   files is deselected, pytest exits 5 and the gate is red with nothing failing. First list which projects' gate commands
   carry either. Then choose, and say why in the RESULT: not deriving such a command (the test as written), or reading
   exit 5 as nothing to run for a derived command that carries one. The second keeps the gate bounded; change the test
   to run a real gate if you take it. `python -m pytest` must not be caught.
2. F-07 (`dispatch_worktree._bring_to_main`, `land_kept_registrations`): the files it wrote are removed only when the commit
   is refused, not when it raises, so an untracked task file can hold the whole queue. Remove them on an exception too.
   An exception on a later task also replaces the one record, so what landed or was withdrawn before it is not on
   record: catch it per task, name it in `not_landed`, and always write the record. Write that second test.
3. F-08 (`dispatch_gate.commit_table`): the table is put back with `git checkout`, which needs the index another writer
   holds, so a commit refused by a held index leaves the new table uncommitted in the primary and holds every launch.
   Put back the bytes, as `commit_ledger_lines` does since REVIEW-021 F-01, and do it when the commit raises as well.
4. Run the tests the changes touch.
5. Set the rows of F-06, F-07 and F-08 in `docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml` to `disposition: fixed` with their new `test:` (or `rejected` or
   `wont_fix` with `evidence:`), keep their `task:`, remove their tests from `red_tests_queued.py` (and the file when it
   is empty; SEL-317 holds the others), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel318_a_failed_commit_leaves_the_primary_clean.py -q -p no:cacheprovider` passes.

**This task may not:** make a gate pass that ran a failing test, bring a file of a kept branch that ADDENDUM 34 does not name, or edit a file in another repository.

# SEL-274: a gate counts only what ran, and a record accepts only what was read

**Status:** proposed
**Author:** REVIEW-016 (a dispatched session that did not write the reviewed code), 2026-12-22, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c
**Found in:** seldon:docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/review.md#F-13
**Failure class:** none (the lookups of seldon/core/gate_reach.py, seldon/core/gate_budget.py and seldon/core/controls.py returned only candidate groups) | seen before: first | cause: each reader takes a missing or unreadable measurement for a clean one (record: docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml F-13 to F-23) | change: removes the cause | sfv: unclassed
**Governing:** AD-034 ADDENDUM 32 (the reach table) and ADDENDUM 34 (the budget); AD-038-R44 as amended (the Network header at the tool gate); AD-036-R62 and R63 (saved and read-none receipts); AD-034 Amendment 30.1 (a lands edge goes first).
**Prior art:** Ekstazi's file-dependency record (Gligoric et al. 2015), which gate_reach already cites; Elbaum et al. 2014 for the execution window; fail-safe defaults (Saltzer and Schroeder 1975) for the tool gate. It departs from none.
**Spend:** est. 1.3M tokens. Basis: eleven findings, each one small change with a red test first, at about 120k each; F-18 is the largest.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/gate_reach.py, seldon/core/gate_budget.py, seldon/core/controls.py, seldon/core/filing.py, seldon/core/prior_art.py, seldon/commands/prior_art.py, seldon/core/sessions_port.py, seldon.yaml, pyproject.toml, README.md, tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py, tests/test_replay_says_what_it_lands.py, tests/test_sel052_status_json_stdout.py, tests/test_sel064_release_sealed.py, tests/test_sel274_a_gate_counts_only_what_ran.py, docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/
**Parts:** A 0.6, B 0.4.

Read first: `docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml` (the findings named below) and the reviewers' reports beside it, whose probes and
line numbers are at seldon `1d26a435`; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: selection and the budget

Write each red test in `tests/test_sel274_a_gate_counts_only_what_ran.py`, run it red, then fix.

1. F-13: decide comment or blank with `tokenize`, never by prefix; a line inside a string is code. Test: a changed `#` line and
   a changed blank line inside a multi-line string.
2. F-14: `load` reports a table made by another recorder as stale, and the scheduled run comes due for it. Say in the RESULT
   what that costs until the next re-record.
3. F-15: `table_from_checkpoint` refuses a unit with no reads log, no process or unreadable coverage data, naming it.
4. F-16: a gate counts as having run its files only when it did not time out and `tests_run` is a positive number.
5. F-17: `escapes` drops a charge when a later gate of the same branch, before its landing, was full or ran the file.
6. F-18: record `.py` files a test opens itself rather than through an import, so the recorder sees source readers. If that
   cannot be done here, declare the missing readers in `source_readers` and widen the completeness test to any test that
   reads `.py` under a code root. Test: an unused import in an arbitrary module selects `tests/test_sel081_store_lock_and_reconcile.py`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel274_a_gate_counts_only_what_ran.py -q -p no:cacheprovider` passes.

## Part B: the tool gate, the records and a clean install

1. F-19: refuse `ReadMcpResourceDirTool` under a held Network header, with a control plant; then decide, with the reason
   written, whether a tool the gate does not name is refused too.
2. F-20: read why SEL-142 let a named branch write the `lands` edge. A task that only quotes a branch must not get one; keep
   the form that needs no header only if a test can tell the two apart. Change the pinned test with its reason.
3. F-21: refuse a read-none reader that holds `<` or `>`, and print the template without the row count. Test: the printed line
   pasted unedited fails.
4. F-22: add `coverage>=7.10` to the dev extras and have `coverage_probe` check the version.
5. F-23: confirm from the installed or declared Click whether `mix_stderr` is gone in 8.2, without the network; either way
   build the runner in one helper that passes it only when the signature has it.
6. Run the tests the changes touch.

After the last change, set each finding's row in `docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml` to `disposition: fixed` with its `test:`
(or `rejected` or `wont_fix` with `evidence:`), keep its `task:`, and re-run `/opt/anaconda3/bin/python
/Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel274_a_gate_counts_only_what_ran.py -q -p no:cacheprovider` passes.

**This task may not:** change the budget's seconds or the table's age limit, or edit a file in another repository.

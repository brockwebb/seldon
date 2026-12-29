# SEL-373: a finish names every test that went, and the model that was refused

**Status:** proposed
**Author:** REVIEW-028 (a dispatched session that did not write the reviewed code), 2026-12-29, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82
**Found in:** seldon:docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/review.md#F-01
**Failure class:** none (no class holds seldon/core/removed_tests.py or model_unavailable) | seen before: first | cause: one added test is matched to many removed ones, and the refused model is named under one outcome only (record: docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/findings.yaml F-01, F-03, F-04) | change: removes the cause | sfv: unclassed
**Governing:** SEL-363 with its ADDENDUM 01 (a sensor that refuses nothing); AD-035-R6 as amended by Amendment 05.1 (the block, the kept record and the notification name the refused model).
**Prior art:** one-to-one assignment, as rename detection in git's diffcore pairs each deleted file with at most one added file, exact matches first; internal: `docs/evidence/deleted_tests/` (the count, the 0.7 threshold and its replay). No departure.
**Spend:** est. 300k tokens. Basis: judgment: SEL-368's 250k for three small findings with red tests written, and a replay.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/removed_tests.py, seldon/core/finish_rule.py, seldon/commands/dispatch_worktree.py, tests/test_sel372_a_finish_names_what_went.py, docs/evidence/deleted_tests/, docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/findings.yaml`, `red_tests_queued.py` beside it, and `reviewer.md`. The line numbers are those of 2026-12-29; read
each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: three places where a finish says less than it knows

Move the tests of F-01, F-03 and F-04 from `docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/red_tests_queued.py` into `tests/test_sel372_a_finish_names_what_went.py`, run them red, then fix.

1. F-01 (`removed_tests.compare`): each added test stands for at most one removed test. Exact bodies first, then the most alike. A test of the
   same name in another file or class is the same test only where the bodies are alike too; check that against the replay before
   keeping it, because a test may move and change in one branch.
2. F-04 (same function): where a removed test is paired with an added one, compare their skip words, and report `skipped` under the new id.
   Read an annotated `pytestmark`. Read `__test__ = False` as well, or add it to the module's list of what it does not see.
3. Replay with `docs/evidence/deleted_tests/replay.py`, before and after: the seven silent merges are still named, and each newly named merge is
   read by hand and said to be right or wrong. Report the longest comparison in seconds (8.5 before; F-06 rests on it).
4. F-03 (`dispatch_worktree._finish_unmerged`): a finish whose receipt has `refused` names the model in the block, the kept record and the
   notification under any outcome. Decide whether it is better a reading of its own in `finish_rule.classify_finish`, and say why. Search for
   what reads `stop_gate_unpassed` or `session_failed` before changing an outcome.
5. Run the tests the changes touch, with `tests/test_a_finish_names_the_tests_a_branch_removed.py` and
   `tests/test_a_launch_names_the_four_settings.py`.
6. Set the rows of F-01, F-03 and F-04 in `docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with
   `evidence:`), keep `task:`, remove this task's tests from `red_tests_queued.py` (the file itself when none is left), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-29_REVIEW-028_review_715_changed_lines_of_seldon_code_merged_since_938c4a82/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel372_a_finish_names_what_went.py -q -p no:cacheprovider` passes.

**This task may not:** make the sensor refuse a merge, let a launch fall back to another model, or edit a file in another repository.

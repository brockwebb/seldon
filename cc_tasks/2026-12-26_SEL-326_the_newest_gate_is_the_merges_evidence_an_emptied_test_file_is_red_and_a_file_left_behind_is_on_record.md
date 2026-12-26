# SEL-326: the newest gate is the merge's evidence, an emptied test file is red, and a file left behind is on record

**Status:** proposed
**Author:** REVIEW-022 (a dispatched session that did not write the reviewed code), 2026-12-26, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802
**Found in:** seldon:docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/review.md#F-01
**Failure class:** none (no class holds these files; gate_plan.py and dispatch_worktree.py returned only a candidate group) | seen before: first | cause: pytest's exit 5 is read as all deselected without asking whether anything was deselected; the round fills its evidence once and not again after a re-gate; one branch of the reconcile prints and records nothing (record: docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/findings.yaml F-01, F-02, F-04) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R26 (merge evidence), AD-034-R37 as amended by ADDENDUM 55 (the derived command), AD-034-R39 (the closure), AD-034-R78 (superseded ledger lines), AD-038-R25 as amended by ADDENDUM 34 (kept registrations).
**Prior art:** pytest's documented exit codes (5: no tests collected), as SEL-318 reads them; optimistic concurrency (Kung and Robinson 1981), as SEL-315 cites it: what is validated is the newest attempt. No departure.
**Spend:** est. 350k tokens. Basis: three small findings with their red tests written, the same shape and estimate as SEL-318.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/gate_plan.py, seldon/commands/dispatch_worktree.py, seldon/core/kept_events.py, tests/test_sel326_the_newest_gate_is_the_merges_evidence.py, docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/findings.yaml` (F-01, F-02 and F-04), `red_tests_queued.py` beside it, and `reviewer.md` (L1-1, L2-1, L4-1,
L4-2, L5-1). The line numbers are those of 2026-12-26; read each live line again before changing it. Follow the
fixing-a-fault skill.

## Part A: three places where the record says less than what happened

Move the tests named below from `docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/red_tests_queued.py` into `tests/test_sel326_the_newest_gate_is_the_merges_evidence.py`, run them red, then fix.

1. F-01 (`gate_plan._run_steps`, `_none_collected_passes`): for a derived command that carries `-m` or `-k`, exit 5 passes. SEL-318
   meant a file whose every test is deselected. A chosen file that holds no test at all exits 5 too, and passes; without
   `-m` the same file is red. Pass exit 5 only where tests were deselected and none of the chosen files is without tests.
   SEL-318's tests stay green unedited. Its choice (the gate stays bounded, a deselected file is not red) stands.
2. F-02 (`dispatch_worktree._merge`): `evidence` is kept across attempts and is not replaced when a later attempt re-gates. So the
   merge record names the gate of an older tree, and where main went red meanwhile the old evidence fails the closure and
   the same tip is gated a second time. When this attempt's re-gate passed, it is the evidence. Check the case where the
   Stop gate deferred a full gate (`owes_full`), and the one of AD-034-R78, where the older gate's ledger line is gone.
3. F-04 (`dispatch_worktree.land_kept_registrations`): when the parent is discarded and main holds the task's file, the addenda left
   behind are named on an output line only. Put them in the one `kept_registrations` record's `not_landed`, each with a
   reason of its own. The task stays open and nothing is brought: REVIEW-021's F-02 tests stay green unedited. `on_main`
   is also true for a file git does not track; do not write that main holds it in that case.
4. Run the tests the changes touch.
5. Set the rows of F-01, F-02 and F-04 in `docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/findings.yaml` to `disposition: fixed` with their new `test:` (or `rejected` or
   `wont_fix` with `evidence:`), keep their `task:`, remove their tests from `red_tests_queued.py` (and the file when it
   is empty; SEL-327 holds the others), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel326_the_newest_gate_is_the_merges_evidence.py -q -p no:cacheprovider` passes.

**This task may not:** make a gate pass that ran a failing test, merge on a gate of another tree, change AD-034-R39 or R42, or edit a file in another repository.

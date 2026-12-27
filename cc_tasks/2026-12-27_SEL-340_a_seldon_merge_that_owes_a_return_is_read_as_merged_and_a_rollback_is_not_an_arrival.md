# SEL-340: a seldon merge that owes a return is read as merged, and a rollback is not an arrival

**Status:** proposed
**Author:** REVIEW-024 (a dispatched session that did not write the reviewed code), 2026-12-27, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147
**Found in:** seldon:docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/review.md#F-01
**Failure class:** kind:stuck:release_lacks_change | seen before: 5 (squiddy:SQ-285, factory:FAC-678, squiddy:SQ-288, seldon:SEL-333, seldon:SEL-334) | cause: which finishes are merges is read from a second list that lacks two of the three landed outcomes, and a rollback is taken for an arrival without asking what the release holds (record: docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/findings.yaml F-01, F-03) | change: removes the cause | sfv: unclassed
**Governing:** AD-037-R37 as amended by ADDENDA 21 and 22 (what a release holds, and when the hold counts as stuck), AD-034-R41 as amended by ADDENDUM 25 (the finish outcomes that landed).
**Prior art:** single definition of a state, as SEL-135 applied it to `stations.LANDED_OUTCOMES` (REVIEW-012 F-01). No departure.
**Spend:** est. 250k tokens. Basis: two findings with their red tests written, against SEL-331's 350k for four.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, seldon/commands/release.py, tests/test_sel340_every_landed_finish_is_a_merge.py, docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/findings.yaml`, `red_tests_queued.py` beside it, and `reviewer.md`. The line numbers are those of
2026-12-27; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: a merge is a merge whatever its finish still owes, and a release that lacks a change did not bring it

Move the tests named below from `docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/red_tests_queued.py` into `tests/test_sel340_every_landed_finish_is_a_merge.py`, run them red, then fix.

1. F-01 (`merge_event_of`, `_MERGED_OUTCOMES` in `seldon/commands/dispatch.py`): ask `stations.finish_landed` and delete the
   private list. `breaker_tripped_merged` is a notification's word and no finish carries it. `parts_not_in_merge` is a landing by
   the one definition; if reading it as a merge proves wrong, exclude it by name with the reason, and do not let the message say
   the task is not merged. Of two landed finishes of a task the newest still decides. `tests/test_a_task_held_for_a_release_is_waiting.py`
   must stay green unedited.
2. Look for any other private copy of the landed outcomes in `seldon/` and say in the RESULT what you found; change only
   one that is the same fault.
3. F-03 (`release._arrived`): a promotion after the merge stays that merge's release without a containment test (AD-037
   ADDENDUM 22 section 4, so a fault in the test still rings). A by-hand rollback carries no such promise: ask `REL.holds`. Find out
   whether a promotion made by hand (`seldon release promote`) does, and treat it by what it promises. The header's two forms,
   a task and its commit, must then give the same answer.
4. Run the tests the changes touch.
5. Set the rows of F-01 and F-03 in `docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/findings.yaml` to
   `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with `evidence:`), keep `task:`, remove the moved
   tests from `red_tests_queued.py` (and the file when it is empty; SEL-341 holds the others), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel340_every_landed_finish_is_a_merge.py -q -p no:cacheprovider` passes.

**This task may not:** change when any other hold counts as stuck, move a release link, or edit a file in another repository.

# SEL-360: a dispatch block that is no mapping is refused in words, and an ontology source with no vocabularies names one file

**Status:** proposed
**Author:** REVIEW-026 (a dispatched session that did not write the reviewed code), 2026-12-28, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e
**Found in:** seldon:docs/reviews/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e/review.md#F-04
**Failure class:** none (no class holds seldon/config.py or tests/test_sel103_cut_over.py; seldon/core/event_ref.py returned only a candidate group) | seen before: first | cause: the loader looks for keys before it asks whether the block is a mapping, and the default vocabulary is applied by one of the two readers (record: docs/reviews/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e/findings.yaml F-04, F-05) | change: removes the cause | sfv: unclassed
**Governing:** AD-040-R5 as amended by ADDENDUM 03, section 4 (a block that does not load is refused with a reason); AD-017-R1 and R2 (ADDENDUM 01).
**Prior art:** validation at the boundary, as `~/GitHub/CLAUDE.md` section 4 states it; the internal precedents are the two rulings above. No departure.
**Spend:** est. 250k tokens. Basis: two small findings with their red tests written, the same as SEL-356's estimate.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/dispatch.py, seldon/config.py, seldon/commands/ontology.py, seldon/commands/paper.py, tests/test_sel360_two_settings_read_the_same_way_everywhere.py, docs/reviews/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e/findings.yaml`, `red_tests_queued.py` beside it, and `reviewer.md`
(L2-4 and L2-5). The line numbers are those of 2026-12-28; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: two settings that one reader takes and another does not

Move the tests from `docs/reviews/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e/red_tests_queued.py` into
`tests/test_sel360_two_settings_read_the_same_way_everywhere.py`, run them red, then fix.

1. F-04 (`dispatch.load_dispatch_config`): `dispatch: yes` or a number ends in a `TypeError`. Raise `DispatchConfigError`, saying the block
   must be a mapping and what it is, before any key is looked for. A word or a list gets the same reason: today it is told a key is
   missing. The cut-over then refuses it in one line with no change of its own.
2. F-05 (`config.get_shared_ontology_sources`): where a source is named with no `vocabularies`, use `paths.DEFAULT_VOCABULARIES`, as
   `ontology._resolve_vocabulary_paths` does, and let that reader take the list from the same place. The footer of `seldon paper
   glossary` indexes `shared["vocabularies"]`: it must use that list too, or it raises `KeyError`. Add a case that runs that command on such
   a project. A project that names no source is told what it is told now. Say in the RESULT which registered repositories name a
   source with no `vocabularies`, because `seldon verify` starts to check them.
3. Run the tests the changes touch, with `tests/test_an_ontology_path_means_one_place.py`, `tests/test_paths_ontology_root.py` and
   `tests/test_the_cut_over_says_why_it_cannot_run.py`.
4. Set the rows of F-04 and F-05 in `docs/reviews/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e/findings.yaml` to `disposition: fixed` with the new `test:` (or
   `rejected` or `wont_fix` with `evidence:`), keep `task:`, remove `red_tests_queued.py`, and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-28_REVIEW-026_review_519_changed_lines_of_seldon_code_merged_since_d74f8e5e/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel360_two_settings_read_the_same_way_everywhere.py -q -p no:cacheprovider` passes.

**This task may not:** run a cut-over on a real project, change what a missing source folder does (AD-017-R2), or edit a file in another repository.

# SEL-087: the session guard follows a bare cd and a wrapped cd, or lists them as known gaps

**Status:** proposed
**Author:** REVIEW-007 (a dispatched session that did not write the reviewed code), 2026-12-01, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-01_REVIEW-007_review_546_changed_lines_of_seldon_code_merged_since_6b9cfda7
**Found in:** seldon:docs/reviews/2026-12-01_REVIEW-007_review_546_changed_lines_of_seldon_code_merged_since_6b9cfda7/review.md#F-02
**Governing:** AD-038-R44 as amended (the guard is a denylist of spellings, not complete mediation), AD-038-R45 as amended by ADDENDUM 20 (planted spellings and `KNOWN_GAP_SPELLINGS`: `limits_tried` never says `ok` over a gap it knows of), SEL-080 (REVIEW-005 F-02, the directory-stack builtins).
**Prior art:** Saltzer and Schroeder 1975 (complete mediation; a parser of shell cannot converge, PL-018's OS-enforced deny is the root fix); the bash manual (`cd` with no operand changes to `$HOME`; `builtin` and `command` run the builtin named next).
**Spend:** est. 250k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/controls.py, tests/
**Parts:** A 1.

REVIEW-007 F-02 (an Issue, `found_in seldon:docs/reviews/2026-12-01_REVIEW-007_review_546_changed_lines_of_seldon_code_merged_since_6b9cfda7/review.md#F-02`): with this snapshot's `controls.refusal` and a guarded directory under `$HOME`, `cd ~ && cat <guarded>` is refused but `cd && cat <guarded>`, `builtin cd ~ && cat <guarded>` and `command cd ~; cat <guarded>` are not. `_stack_move` (`seldon/core/controls.py:285-314`) reads only `words[0]`, and a bare `cd` is left unfollowed by a choice its docstring states. None of the three is planted or in `KNOWN_GAP_SPELLINGS`, so `limits_tried` reports `ok` over them.

## Part A: a bare cd and a wrapped cd

- Write the red tests first: each of the three spellings against a guarded directory, and `limits_tried` over plants for them.
- Then either follow them (a bare `cd` follows `~`; strip `builtin`, `command` and the other `_WRAPPERS` before `_STACK_PROGRAMS` is tested, as `_program` does for other commands) and add them to `PLANTED_SPELLINGS` with requests in `planted_requests`; or, where following one is not sound, add it to `KNOWN_GAP_SPELLINGS` with its reason, so `limits_tried` reports `known_gap`, never `ok`. State in the RESULT which was chosen for each and why.

**This task may not:** widen the guard to any other spelling class, or change what a file tool's path is read as (REVIEW-007 F-09, declined).

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel087 or sel080"` passes.

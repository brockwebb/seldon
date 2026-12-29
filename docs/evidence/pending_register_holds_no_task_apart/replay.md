# Replay: squiddy's queue of 2026-12-28T01:30:48Z, planned with and without the rule (SEL-359 step 7)

| predicted (task file) | actual |
|---|---|
| SQ-298 launches beside the running SQ-297 | yes |
| REVIEW-021-F1 and SQ-299 wait as `max_parallel`, not `overlap` | yes, both |
| REVIEW-021-F2 still waits behind SQ-298 on `squiddy/text_routes.py` | yes, as `overlap` |
| two branches that each record a new decision end with two ids on main, neither merge refused | yes, on real worktrees: `test_two_branches_that_each_record_a_decision_both_merge_with_different_ids`. The second is refused at its write and takes the next id |
| not refuted by a one-lane repository planning differently | at one lane the two plans below are identical |

`python docs/evidence/pending_register_holds_no_task_apart/replay.py /Users/brock/GitHub/factory /Users/brock/GitHub/squiddy`, from this
checkout's root:

```
planner: seldon/core/dispatch.py | slots: 2 | pending: docs/decisions/register/pending/

before: launches nothing beside SQ-297
  SQ-298 waits (overlap) on SQ-297: docs/decisions/register/pending/** ~ docs/decisions/register/pending/
  REVIEW-021-F1 waits (overlap) on SQ-297, SQ-298: docs/decisions/register/pending/** ~ docs/decisions/register/pending/
  REVIEW-021-F2 waits (overlap) on SQ-298, REVIEW-021-F1: squiddy/text_routes.py ~ squiddy/text_routes.py; docs/EXTRACTION_DESIGN_SPEC.md ~ docs/EXTRACTION_DESIGN_SPEC.
  REVIEW-022-F1 waits (overlap) on SQ-298, REVIEW-021-F1, REVIEW-021-F2: squiddy/text_routes.py ~ squiddy/text_routes.py; squiddy/acquire.py ~ squiddy/acquire.py; docs/EXTRACTION_DESI
  REVIEW-022-F2 waits (overlap) on REVIEW-021-F1, REVIEW-021-F2, REVIEW-022-F1: docs/EXTRACTION_DESIGN_SPEC.md ~ docs/EXTRACTION_DESIGN_SPEC.md; docs/reviews/2026-12-28_REVIEW-022_review_704
  SQ-299 waits (overlap) on SQ-297, SQ-298, REVIEW-021-F1: docs/decisions/register/pending/** ~ docs/decisions/register/pending/

after: launches ['SQ-298'] beside SQ-297
  REVIEW-021-F1 waits (max_parallel) on SQ-297, SQ-298: 
  REVIEW-021-F2 waits (overlap) on SQ-298, REVIEW-021-F1: squiddy/text_routes.py ~ squiddy/text_routes.py; docs/EXTRACTION_DESIGN_SPEC.md ~ docs/EXTRACTION_DESIGN_SPEC.
  REVIEW-022-F1 waits (overlap) on SQ-298, REVIEW-021-F1, REVIEW-021-F2: squiddy/text_routes.py ~ squiddy/text_routes.py; squiddy/acquire.py ~ squiddy/acquire.py; docs/EXTRACTION_DESI
  REVIEW-022-F2 waits (overlap) on REVIEW-021-F1, REVIEW-021-F2, REVIEW-022-F1: docs/EXTRACTION_DESIGN_SPEC.md ~ docs/EXTRACTION_DESIGN_SPEC.md; docs/reviews/2026-12-28_REVIEW-022_review_704
  SQ-299 waits (max_parallel) on SQ-297, SQ-298: 

one lane, before: launches nothing beside SQ-297
  SQ-298 waits (overlap) on SQ-297: docs/decisions/register/pending/** ~ docs/decisions/register/pending/
  REVIEW-021-F1 waits (overlap) on SQ-297, SQ-298: docs/decisions/register/pending/** ~ docs/decisions/register/pending/
  REVIEW-021-F2 waits (overlap) on SQ-298, REVIEW-021-F1: squiddy/text_routes.py ~ squiddy/text_routes.py; docs/EXTRACTION_DESIGN_SPEC.md ~ docs/EXTRACTION_DESIGN_SPEC.
  REVIEW-022-F1 waits (overlap) on SQ-298, REVIEW-021-F1, REVIEW-021-F2: squiddy/text_routes.py ~ squiddy/text_routes.py; squiddy/acquire.py ~ squiddy/acquire.py; docs/EXTRACTION_DESI
  REVIEW-022-F2 waits (overlap) on REVIEW-021-F1, REVIEW-021-F2, REVIEW-022-F1: docs/EXTRACTION_DESIGN_SPEC.md ~ docs/EXTRACTION_DESIGN_SPEC.md; docs/reviews/2026-12-28_REVIEW-022_review_704
  SQ-299 waits (overlap) on SQ-297, SQ-298, REVIEW-021-F1: docs/decisions/register/pending/** ~ docs/decisions/register/pending/

one lane, after: launches nothing beside SQ-297
  SQ-298 waits (overlap) on SQ-297: docs/decisions/register/pending/** ~ docs/decisions/register/pending/
  REVIEW-021-F1 waits (overlap) on SQ-297, SQ-298: docs/decisions/register/pending/** ~ docs/decisions/register/pending/
  REVIEW-021-F2 waits (overlap) on SQ-298, REVIEW-021-F1: squiddy/text_routes.py ~ squiddy/text_routes.py; docs/EXTRACTION_DESIGN_SPEC.md ~ docs/EXTRACTION_DESIGN_SPEC.
  REVIEW-022-F1 waits (overlap) on SQ-298, REVIEW-021-F1, REVIEW-021-F2: squiddy/text_routes.py ~ squiddy/text_routes.py; squiddy/acquire.py ~ squiddy/acquire.py; docs/EXTRACTION_DESI
  REVIEW-022-F2 waits (overlap) on REVIEW-021-F1, REVIEW-021-F2, REVIEW-022-F1: docs/EXTRACTION_DESIGN_SPEC.md ~ docs/EXTRACTION_DESIGN_SPEC.md; docs/reviews/2026-12-28_REVIEW-022_review_704
  SQ-299 waits (overlap) on SQ-297, SQ-298, REVIEW-021-F1: docs/decisions/register/pending/** ~ docs/decisions/register/pending/
```

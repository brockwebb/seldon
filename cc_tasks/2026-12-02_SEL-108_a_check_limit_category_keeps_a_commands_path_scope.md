# SEL-108: a check-limit category keeps a command's path scope, so a whole-directory check is not stopped at twice a single file's longest pass

**Status:** proposed
**Author:** REVIEW-009 (a dispatched session that did not write the reviewed code), 2026-12-02, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-02_REVIEW-009_review_3450_changed_lines_of_seldon_code_merged_since_e32d3b5c
**Found in:** seldon:docs/reviews/2026-12-02_REVIEW-009_review_3450_changed_lines_of_seldon_code_merged_since_e32d3b5c/review.md#F-06
**Governing:** AD-034 (R50: the category is the command with paths, ids, hashes and dates masked; R51 to R53), AD-034 ADDENDUM 23, factory DN-013 (sections 4.1 to 4.5), SEL-095.
**Prior art:** RFC 6298 (the timer is per path: one estimator per destination, never pooled across paths of different length); Berndt, Baltes and Bach 2024 (eq. 4, the stop at twice the longest previous run of the same job); exchangeability, which the 1/(n + 1) argument for `min_samples` (`CHECK_LIMIT_DEFAULTS`) requires of the samples it pools.
**Spend:** est. 300k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/check_limits.py, tests/
**Parts:** A 1.

REVIEW-009's finding on the SEL-095 check limit, an Issue with `found_in seldon:docs/reviews/2026-12-02_REVIEW-009_review_3450_changed_lines_of_seldon_code_merged_since_e32d3b5c/review.md#F-06`. Read `review.md` there for the live reading.

- **F-06** (major): `_is_path` (`check_limits.py:189-192`) masks any token with a `/` to `<path>`, so `python -m pytest tests/ -q` and `python -m pytest tests/test_x.py -q` share the category `seldon|check|python -m pytest <path> -q`, and a whole `sh -c '<string>'` is one `<path>` token (category `sh -c <path>`). Run on this snapshot: 22 passes of a single-file check at 5 s give `limit_for("python -m pytest tests/ -q", ...)` a computed `stop_s` of 10.0 with `basis: computed`, far below the 1,800 s hand limit, so a whole-suite check would be stopped (`limit_stop`) and the Stop gate blocked. The samples pooled are not exchangeable, which the `min_samples` argument assumes.

## Part A: the category keeps scope

Write the red test first and run it red on this code; then fix; then run it green.

1. A test where 20 or more single-file passes share a category with a whole-directory command under the current masking, asserting the directory command is not stopped below `check_timeout_s` (red now).
2. A test that two `sh -c` strings running different commands are different categories (red now).
3. Fix in `mask_command`: keep the shape of a path (a file, a directory, a node id) and the count of path arguments in the category, and re-split a `sh -c` string and mask its words rather than the string. If R50's wording needs to change to say so, record it as an AD-034 erratum or amendment with this prior art; otherwise say in the RESULT that the fix is within R50.
4. State in the RESULT how many live categories the new masking splits (read the store once; no data is rewritten).

**This task may not:** change the stop rule, the back-off or the nested ceilings (REVIEW-009 F-07 is recorded, not worked), or touch the evidence reader (SEL-107).

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel108 or sel095"` passes.

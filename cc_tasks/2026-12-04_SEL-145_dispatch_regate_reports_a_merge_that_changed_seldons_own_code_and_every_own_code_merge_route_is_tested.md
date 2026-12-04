# SEL-145: `dispatch regate` reports a merge that changed seldon's own code, and every own-code merge route is tested

**Status:** proposed
**Author:** REVIEW-013 (a dispatched session that did not write the reviewed code), 2026-12-04, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-04_REVIEW-013_review_1039_changed_lines_of_seldon_code_merged_since_246767c8
**Found in:** seldon:docs/reviews/2026-12-04_REVIEW-013_review_1039_changed_lines_of_seldon_code_merged_since_246767c8/review.md#F-01
**Failure class:** paths:seldon:seldon/commands/dispatch_worktree.py | seen before: 14 (seldon:SEL-047, SEL-074, SEL-075, SEL-078, SEL-111, SEL-115, SEL-117, SEL-124, ...) | cause: SEL-127's `except OwnCodeMerged` in `dispatch regate` falls through to `(rec,) = out` with `out` never assigned (record: seldon/commands/dispatch.py:1398) | change: removes the cause | sfv: unclassed
**Governing:** AD-037-R29 (SEL-127: a merge the pass makes itself that changes seldon's own code ends the pass; `OwnCodeMerged`).
**Prior art:** Python's exception hierarchy (`BaseException` for signals that must pass through `except Exception`: `SystemExit`, `KeyboardInterrupt`, `GeneratorExit`; Python docs, "Built-in Exceptions"); Nygard, *Release It!* (2007), the bulkhead that contains failures but must not contain control signals.
**Spend:** est. 150k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, tests/test_sel145_own_code_merged_routes.py, docs/reviews/2026-12-04_REVIEW-013_review_1039_changed_lines_of_seldon_code_merged_since_246767c8/
**Parts:** A 1.

REVIEW-013 F-01 is major and was confirmed on reading. In `dispatch regate` (`seldon/commands/dispatch.py:1357`),
`out` is assigned only by `out = W.regate(...)`. `W.regate` merges with `pass_made=True`
(`dispatch_worktree.py:3780`), so when the merged branch changed `seldon/`, `pyproject.toml` or `seldon.yaml` in
seldon's own checkout, it raises `OwnCodeMerged` after the finish is recorded and pushed. The handler at `:1398`
prints "merged ...", then control reaches `(rec,) = out` and raises `UnboundLocalError`. The same happens when
`W.land_lost` raises it on the R30 route. Either way the operator sees a traceback and exit 1 after a merge that
succeeded, and `_record_and_push` for that call is skipped. The next pass commits those lines, so nothing is lost.

Only the R30 `land_lost` route through `dispatch once` is tested (`tests/test_sel127_release_pass.py:247`). Three
routes are untested: `remerge_breaker_green` (`dispatch_worktree.py:3612`), `regate` (`:3780`) and the
`dispatch regate` command. `OwnCodeMerged` subclasses `Exception` (`dispatch.py:1112`), so it reaches `dispatch once`
only because `_breaker_and_stale` re-raises it before its broad catch (`:571`). An `except Exception` added later in
between would swallow it.

## Part A: every own-code merge route ends where it should

1. Write the red tests first in `tests/test_sel145_own_code_merged_routes.py` and run them red on this code:
   - `dispatch regate <task>` (CliRunner) where `W.regate` raises `OwnCodeMerged`: exits 0, prints the merged line, and raises no `UnboundLocalError`. Do the same where `W.land_lost` raises it;
   - `dispatch once` ends the pass, with the lease released and the push run, when `OwnCodeMerged` comes from the remerge step and from the regate step of `_breaker_and_stale`, each parametrised;
   - a step that catches `Exception` does not catch `OwnCodeMerged`.
2. Fix:
   - In `dispatch regate`, return after the `OwnCodeMerged` message, and commit the store's lines first (`_record_and_push`).
   - Derive `OwnCodeMerged` from `BaseException`, with a comment naming this finding, so that no `except Exception` can contain it. Check every `except BaseException` and bare `except:` in `seldon/commands/` and `seldon/core/` on its path, and list them in the RESULT.
3. Run the tests green. Then run the SEL-127 tests and the full suite.

**This task may not:** change which merges raise `OwnCodeMerged` (AD-037-R29), change the release step, or touch another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel145 or sel127"` passes.

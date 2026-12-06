# RESULT: SEL-145, `dispatch regate` reports a merge that changed seldon's own code, and every own-code merge route is tested

**The finding held as written, and it is fixed.** `dispatch regate` caught `OwnCodeMerged`, printed "merged ...", and
then reached `(rec,) = out` with `out` never assigned. The red run shows `UnboundLocalError` at
`seldon/commands/dispatch.py:1437`, on both the `W.regate` route and R30's `W.land_lost` route. The command now
commits the store's lines under the pass lease and returns with exit 0. `OwnCodeMerged` now derives from
`BaseException`, so no `except Exception` can contain it.

**Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-04_SEL-145_…_tested.md`. There were no addenda.
**Recall used:** none. The eight hits are the failure class's "seen before" list. None of them concerns
`OwnCodeMerged` or `dispatch regate`, and none changed the approach.

**This is the task's second run.** The first run (kept branch `a88a4cd5`, 2026-12-05) built the same fix, but its merge
gate went red on SEL-149's bounded-lock timing test. SEL-154 removed that race (its RESULT: "the failure follows the
timing, not the branch"). This run rebuilt the work test-first on main `294bf041`. It read the first run's branch only
after its own fix was green. It carried three things forward, each stated below with its reason:
- the SEL-127 retention-test fix;
- the test node names that F-01's Issue already traces;
- the REVIEW-013 row text.

## Part A: every own-code merge route ends where it should

### Red first

`tests/test_sel145_own_code_merged_routes.py` holds 6 tests. In each one the merge is stubbed to raise
`OwnCodeMerged`. Which merges raise the signal is SEL-127's concern and is tested there. This file tests what each
caller does when one does.

| Test | On the base code (`294bf041`) | After the fix |
|---|---|---|
| `dispatch regate` where `W.regate` raises it: exit 0, the merged line, `_record_and_push` run once, lease released | **red**: `UnboundLocalError` | green |
| the same, where `W.land_lost` raises it (the R30 route) | **red**: `UnboundLocalError` | green |
| `dispatch once` where `remerge_breaker_green` raises it: the pass ended, no later step ran (`regate`, `land_lost_pending`, `sweep_stale_kept`, `_auto_redrive`, `_reconcile`, `_ooda_fire`, `_cadence`), `_push_unless_tried` ran, the lease was released, and no "NOT done" line was printed | green | green |
| the same, where the regate step of `_breaker_and_stale` raises it | green | green |
| `OwnCodeMerged` is a `BaseException` and not an `Exception`, and an `except Exception` does not catch it | **red** | green |
| `_record_pending`, a real step of the pass that reports any `Exception` and returns, passes the signal through | **red** with `OwnCodeMerged(Exception)` (it printed `gate record: NOT done` and swallowed the signal) | green |

The two `dispatch once` tests were green before the fix, as the task expected, because `_breaker_and_stale` already
re-raised the signal ahead of its broad catch. They supply the coverage the remerge and regate routes lacked.

**Mutation check:** with `OwnCodeMerged(Exception)` restored and `_breaker_and_stale`'s re-raise removed, both
`dispatch once` tests fail (2 failed). They detect a contained signal, so they are more than smoke tests. The file was
restored with `git checkout` afterwards.

The `_record_pending` test covers the latent case the finding warned of: a bulkhead that would contain the signal. It
cannot be reached today, because `W.record_pending` makes no `pass_made` merge.

### The fix (`seldon/commands/dispatch.py`)

- **`dispatch regate`.** A `try/except OwnCodeMerged` now sits *inside* `with W._pass_lease(...)`. On the signal, it
  runs `_record_and_push`, prints the merged line and returns. This commits the store's lines under the lease, as the
  normal path and the R30 path do. Catching the signal in the outer handler would have committed after the lease was
  released, which could race a pass. The outer `except OwnCodeMerged` was removed because nothing reaches it now.
- **`class OwnCodeMerged(BaseException)`.** The docstring names SEL-145 and REVIEW-013 F-01 and cites the prior art:
  - Python docs, "Built-in Exceptions": `SystemExit`, `KeyboardInterrupt` and `GeneratorExit` sit outside `Exception`
    so that they pass through `except Exception`.
  - Nygard, *Release It!*: the bulkhead contains failures but not control signals.

  `_breaker_and_stale`'s explicit `except OwnCodeMerged: raise` is now redundant. It is kept unchanged as the
  statement of intent at the step that merges.

### `except BaseException` and bare `except:` in `seldon/commands/` and `seldon/core/`

There are no bare `except:` handlers. There are four `except BaseException` handlers, and each one cleans up and
re-raises, so none of them can contain the signal:

| Where | What it does | On `OwnCodeMerged`'s path? |
|---|---|---|
| `seldon/core/events.py:597` (`_open_locked`) | closes the fd and re-raises | No. The merge round takes the store lock, but `_merge` raises the signal after `_finish_merged`, not inside a lock acquire. `store_lock` releases in a `finally`. |
| `seldon/core/stations.py:1222` (`Popen` in the watched runner) | closes the log and re-raises | No |
| `seldon/core/prior_art.py:1066` (`_release_index`) | cleans up the temporary directory and re-raises | No |
| `seldon/core/governing_commit.py:260` (`_bounded`'s thread) | stores the exception and re-raises it in the caller | No (registration verify) |

The opposite risk was also checked. An `except Exception: <cleanup>; raise` around a `pass_made` merge would now skip
its cleanup when the signal passes. There is no such handler:
- The three `pass_made=True` call sites (`land_lost` at `dispatch_worktree.py:805`, `remerge_breaker_green` at
  `:3690`, `regate` at `:3858`) have no handler between `_merge` and their callers. Those callers are `_reap_stale`,
  `land_lost_pending`, `_breaker_and_stale` and `dispatch regate`.
- The `except Exception` handlers in `dispatch_worktree.py` (`:2666`, `:2921`, `:2945`, `:3335`, `:3382`) wrap
  sub-steps of the finish, not the raise.
- `_merge` raises the signal as its last act, inside `with lease_cm(), store_cm`. Both of those release in a `finally`
  or an `__exit__`.
- On the `dispatch once` path, `_filing_guard`, `pass_scope` and `_pass_lease` also release in a `finally`.

### Carried from the first run

1. **The SEL-127 retention test** (`tests/test_sel127_release_pass.py`, commit `11cabcea`, applied from `a88a4cd5`).
   This file was not in Touches. It was changed because the task's acceptance check runs `-k sel127`, and this test
   made the first run's Stop gate red.
   - The cause, confirmed in the code: `release._now()` stamps `built_at` to the second, and `release.releases()`
     sorts on `(built_at, sha)`. Two stand-in builds in the same second therefore order by sha, and release 1 could
     sort as the newest and be kept.
   - The fix: the test's helper stamps each build one minute after the previous one.
   - The first run's measurement, with every build forced into one second: 5 of 10 runs failed before the fix, 0 of 10
     after.
   - In this run: the 14 promotion, lease and keep tests passed.
2. **The test node names.** F-01's Issue (`bd521f72-b2fe-4475-8689-26e452fe4ab6`) already had `disposition: fixed`, a
   `REMEDIATED_BY` link to SEL-145, and `VERIFIED_BY` links to three test node names. The first run wrote those to the
   graph, and they outlived its branch. The tests here were renamed to exactly those names (`f6cc9e0d`), so the
   recorded trace resolves. `seldon issue update … --verified-by` added the fourth test,
   `::test_a_pass_step_that_reports_every_exception_passes_own_code_merged_through`.
3. **The REVIEW-013 row.** The F-01 row of `review.md` now reads `fixed by SEL-145` and names the four tests
   (`0ed506d7`). `findings.yaml` is left as the reviewer wrote it, following SEL-135's precedent.

### Not done (per the task)

This task did not:
- change which merges raise `OwnCodeMerged` (AD-037-R29);
- change the release step;
- touch another repository.

No decision changed. AD-037-R29 already says the signal ends the pass. This change makes it impossible for a step to
contain the signal.

## Checks

- Red on the base: 3 failed, 2 passed (the two `dispatch once` routes). The `_record_pending` test, added later, was
  red with the base's `Exception` class.
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel145 or sel127"`:
  **20 passed, 5461 deselected in 164.14 s** at `0ed506d7`. `pyflakes` on the three changed Python files reports only
  the two pre-existing `noqa: E402,F401` registration imports at the end of `dispatch.py`.
- Full suite (`python -m dotenv -f .env run -- env PYTHONPATH=<worktree> python -m pytest tests/ -q -p no:cacheprovider -n 6`,
  started at `f713a069`, the fix commit; later commits change only tests and docs):
  **5472 passed, 8 skipped, 0 failed in 2465.85 s (41:05), EXIT 0**.

## Spend

**Spend:** 128,676 tokens at Part A's part_complete (`a5e1a91c`, wall 2,814.7 s, most of it the 41-minute suite),
against an estimate of 150k.

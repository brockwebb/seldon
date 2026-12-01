# SEL-081: the store lock is one lock with a bounded wait, a Desktop task file's registration is recorded as the reconciler's and committed in its pass, and the smaller REVIEW-005 findings

**Status:** proposed
**Author:** REVIEW-005 (a dispatched session that did not write the reviewed code), 2026-12-01, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-11-30_REVIEW-005_review_561_changed_lines_of_seldon_code_merged_since_2869fb88
**Found in:** seldon:docs/reviews/2026-11-30_REVIEW-005_review_561_changed_lines_of_seldon_code_merged_since_2869fb88/review.md#F-03
**Governing:** AD-034-R43 (`docs/design/AD-034_ADDENDUM_19_no_append_lands_in_the_store_between_the_rounds_journal_commit_and_its_fast_forward.md`), AD-038-R20 and R50 (Desktop writes reconciled and registered), SEL-077 (REVIEW-004 F-07, the pyflakes test).
**Prior art:** POSIX advisory locking with a bounded acquire (`flock(LOCK_EX|LOCK_NB)` polled to a deadline, as git's own `core.filesRefLockTimeout` bounds its ref lock); W3C PROV `prov:actedOnBehalfOf` for a record made by one agent for another (F-06).
**Spend:** est. 600k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/events.py, seldon/core/kept_events.py, seldon/commands/dispatch_worktree.py, seldon/commands/dispatch.py, seldon/core/reconcile.py, seldon.yaml, README.md, pyproject.toml, tests/
**Parts:** A 1.

REVIEW-005 found these in the code merged between 2869fb88 and 2cf974c1 (SEL-073, SEL-077, SEL-078). This task remediates F-03 through F-09, each an Issue. None is of a class the review could fix itself. Each fix names its finding's Issue and carries a test that fails first, except F-05 and F-08, whose fix is a statement.

## Part A: one store lock, bounded, and the reconciler's own record

- F-03: the merge window locks `project_dir / _store_rel(config)` (`seldon/commands/dispatch_worktree.py:1624`, from `event_store.path`), and every appender locks `_events_path` (`seldon/core/events.py:52`, the hardcoded `EVENTS_FILENAME`). They are one lock only while the key holds its default. Make the two one path: either the writers and readers resolve `event_store.path`, or a value other than `EVENTS_FILENAME` is refused at load. Test: with the key set to another path, the lock and the appends agree or the load refuses.
- F-04: `_open_locked` (`seldon/core/events.py:116`) takes `flock(LOCK_EX)` with no deadline and no diagnostic. Every MCP call, hook and supervisor append waits silently through the merge window, and an appending process that the window starts would wait forever (`tests/test_sel078_store_lock.py`'s hook stops at `HOOK_TICKS`). Take the lock with a bounded wait from configuration, raise a named error that includes the holder (pid written beside the lock) when the wait runs out, and record in AD-034 that no step inside the window may start an appending process. Test: an appender waiting on a held lock gets the named error at the deadline.
- F-05 (note): a long-lived process started before SEL-078 (an MCP server, Desktop's) appends without the lock until it restarts, so R43's "every append takes this lock" holds only after a restart. Say so where the operator reads it (`seldon go`, or the merge's report), with the command to restart.
- F-06: `_register_committed` (`seldon/core/reconcile.py:540`) registers a Desktop task file as actor `desktop` under the dispatcher's session id, so the record says Desktop registered what the reconciler registered for it. Record actor `dispatcher` with the writer named in the payload (`on_behalf_of: desktop`), as the reconcile commit message already names its writers.
- F-07: `desktop_write` is the last class (`seldon/core/reconcile.py:66`), so the events its registration appends land after this pass committed `event_store`, and c7 refuses the pass ("written after this pass reconciled"). Each Desktop task file then costs one refused pass. Commit the store again in the same reconcile after `desktop_write` registers anything. Test: one reconcile of a quiet Desktop task file leaves the tree clean.
- F-08: `README.md:23` lists the `dev` extras without `pyflakes`, which `pyproject.toml:33` added for the F811 test. Name it.
- F-09: the suite's only lint is pyflakes F811 (`tests/test_sel077_part_b.py`); pyflakes reports unused imports at `seldon/commands/paper.py:782`, and SEL-077 added lines past 120 columns (`seldon/core/lane.py:182`, `seldon/core/reference_class.py:66`). Extend the existing pyflakes test to every pyflakes message over `seldon/` (clearing the current hits) or record in the test why only F811 is gated.

Acceptance:
- `check: python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel081"` passes.

**This task may not:** replace the store's locking design (REVIEW-005 F-12 declined that as a new decision), or touch another repository.

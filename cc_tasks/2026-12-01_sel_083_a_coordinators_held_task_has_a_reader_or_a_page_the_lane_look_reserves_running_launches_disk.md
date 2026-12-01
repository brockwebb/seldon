# SEL-083: a coordinator's held task has a reader or a page, the lane look reserves running launches' disk, and the smaller REVIEW-006 dispatcher findings

**Status:** proposed
**Author:** REVIEW-006 (a dispatched session that did not write the reviewed code), 2026-12-01, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-01_REVIEW-006_review_617_changed_lines_of_seldon_code_merged_since_2cf974c1
**Found in:** seldon:docs/reviews/2026-12-01_REVIEW-006_review_617_changed_lines_of_seldon_code_merged_since_2cf974c1/review.md#F-03
**Governing:** AD-038-R36 as amended by AD-038 ADDENDUM 22 (a coordination-lane task's hold is the coordinator's), AD-037-R9 as amended by ADDENDUM 10 (SEL-075: the disk reservation; the first opt-in at `max_parallel: 2` with a stated baseline), SEL-052 (the held alarm).
**Prior art:** Alertmanager routing with an escalation receiver (a route whose receiver does not acknowledge escalates after `repeat_interval`; PagerDuty escalation policies); the Kubernetes scheduler's allocatable less the requests of bound pods, reconciled against live pods (a reservation whose pod is gone is released); structured error codes beside display text (RFC 7807 `type` vs `detail`).
**Spend:** est. 600k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, seldon/commands/dispatch_lane.py, seldon/commands/dispatch_worktree.py, seldon/core/dispatch.py, seldon/core/qc.py, seldon.yaml, tests/
**Parts:** A 1.

REVIEW-006 found these in the code merged between 2cf974c1 and 6b9cfda7 (SEL-074, SEL-075, SEL-079). This task remediates F-03 through F-07 and F-09, each an Issue. None is of a class the review could fix itself. Each fix carries a test that fails first, except F-09, whose fix may be a measured statement.

## Part A: the held ring, the reservation and the remedy

- F-03: `_held` (`seldon/commands/dispatch.py:2231-2240`) records a coordination-lane task's ring as `dispatch_held` with `owner: coordinator` and runs no notifier; the comment says the coordinator reads that event, but nothing in seldon or in factory's `scripts/` reads `dispatch_held` (grep at REVIEW-006). A blocked lane task therefore rings into nothing for as long as it is blocked. Escalate: after a configured number of rings (a `dispatch:` key, its default stated with its grounds) a coordinator-owned hold runs the operator's notifier, saying the coordinator did not clear it; or name and test the reader. Test: a lane task held past the threshold runs the notifier once.
- F-04: the lane look (`seldon/commands/dispatch_lane.py:101`) calls `evaluate_queue` with no `running_ids`, so its c12 admits a lane launch against free space with no reservation for the worktree, in-place and lane launches still running (`seldon/commands/dispatch.py:251-256`). Apply the reservation whenever any launch is running, not only when the caller passed `running_ids`. Test: the lane look refuses c12 when free space less a running launch's allowance is below the need.
- F-05: `disk_reserved` (`seldon/core/dispatch.py:2525`) counts a launch as running from the event store alone; a launch with no later `dispatch_finished` (a dispatcher killed after `dispatch_launched`, a task walked by hand) reserves its allowance on every later pass. Reserve only for launches also live in the pass's own set (claim in flight or live lease) and report the rest as stale. Test: a launched task with no finish and no live claim reserves nothing and is reported.
- F-06: `PARALLEL_FIRST_MAX` (`seldon/core/qc.py:240`) is read only by a status message; `parallel_findings` (`seldon/core/qc.py:332`) accepts any `max_parallel` once a repository has opted in, and nothing checks that the opt-in record states the baseline. Make `parallel_findings` refuse `max_parallel` above `PARALLEL_FIRST_MAX` until a comparison record exists, and refuse an opt-in record without its baseline fields. Test both.
- F-07: `held_remedy` (`seldon/core/dispatch.py:2108`) chooses its remedy by parsing free text, has no branch for `return_unfiled` (written at `seldon/commands/dispatch_worktree.py:2168` with a hardcoded `"dispatcher: "` prefix rather than `D.BLOCK_REASON_PREFIX`), so a merged task whose return is unfiled is told to `seldon dispatch redrive` when its fix is `seldon cc return`, then `seldon cc complete`. Use the prefix constant there and add the `return_unfiled` remedy; store the outcome as a structured property beside `block_reason` if the remedy needs it. Test: a `return_unfiled` block's ring names `seldon cc return`.
- F-09 (note): `read_events(project_dir)` now runs in `evaluate_queue`, `disk_recheck` and the status view each pass (`seldon/core/dispatch.py:2525` callers). Measure a pass's cost on the live store; if it is material, read the events once per pass and pass them down; record the measurement either way.

Acceptance:
- `check: python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel083"` passes.

**This task may not:** restore the operator's page for every coordination-lane ring (AD-038 ADDENDUM 22 removed it on the operator's words), or touch another repository.

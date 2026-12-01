# SEL-086: the serial launch keeps its disk reservation, and the R9 cap reads its window and dates

**Status:** proposed
**Author:** REVIEW-007 (a dispatched session that did not write the reviewed code), 2026-12-01, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-01_REVIEW-007_review_546_changed_lines_of_seldon_code_merged_since_6b9cfda7
**Found in:** seldon:docs/reviews/2026-12-01_REVIEW-007_review_546_changed_lines_of_seldon_code_merged_since_6b9cfda7/review.md#F-01
**Governing:** AD-037-R9 as amended by AD-037 ADDENDUM 10 (SEL-075: the disk reservation; the first opt-in at `max_parallel: 2` with a stated 7-day baseline), SEL-083 (REVIEW-006 F-05: reserve only for launches the pass sees live; F-06: the first-opt-in cap).
**Prior art:** the Kubernetes scheduler's allocatable less the requests of bound pods, reconciled against the pods the node reports running (a reservation is released only when its pod is observed gone, never because one source missed it); behaviour over implementation in tests (Meszaros 2007, *xUnit Test Patterns*: fragile tests coupled to source text).
**Spend:** est. 400k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, seldon/core/qc.py, scripts/sel083_measure_read_events.py, tests/
**Parts:** A 1.

REVIEW-007 found these in the code merged between 6b9cfda7 and 4d5691aa (SEL-080, SEL-083). This task remediates F-01 and F-03 to F-07, each an Issue (`found_in seldon:docs/reviews/2026-12-01_REVIEW-007_review_546_changed_lines_of_seldon_code_merged_since_6b9cfda7/review.md#F-0N`). None is of a class the review fixed itself. Each fix carries a test that fails first on this code.

## Part A: the serial launch's reservation and the R9 cap's readings

- F-01: `live_launches` (`seldon/commands/dispatch.py:223-231`) reads dispatcher claims in flight, live worktree leases' tasks and `running_ids`, but not the task the serial pass names in its pass lease (`lease.heartbeat(task=...)`, `seldon/commands/dispatch.py:1847`; a serial launch writes no per-worktree lease). A serially launched session whose task leaves `in_progress` while it still runs is then reported stale and reserves nothing. Add the pass lease's `task` while its holder is alive (the liveness test the status view uses for the pass lease). Test: a serial launch with no claim in flight, named by a live pass lease, still reserves its `need_bytes` and is not stale.
- F-03: above `PARALLEL_FIRST_MAX` with only a first opt-in record, `_pass` refuses every launch (`seldon/commands/dispatch.py:1649-1659`) while the `first_max` hold line (`:2767-2773`) says "opted in ... at max_parallel: 2" and never says nothing launches. Make the line say the pass launches nothing until `max_parallel` is at most `PARALLEL_FIRST_MAX` or a comparison record exists. Test: `_pass` at `max_parallel: 3` with a valid first opt-in launches nothing, records `parallel_not_opted_in`, and its stderr line says so.
- F-04: `parse_baseline_words` (`seldon/core/qc.py:362-376`) accepts any window; a reading whose `days` is not `PARALLEL_BASELINE_DAYS` opts nothing in and is named by `parallel_findings`. Test both.
- F-05: `parallel_readings` sorts on a date string with `""` for a missing date and `parallel_cap` returns `PARALLEL_FIRST_MAX` on a first date that does not parse (`seldon/core/qc.py:236-266`). Leave an undated or malformed reading out of `stated` and name it in `parallel_findings`. Test: an undated record beside a valid opt-in and a comparison 7 days later leaves the cap lifted and is named.
- F-06: replace `tests/test_sel083_held_reservation_remedy.py::test_sel083_the_unfiled_block_is_written_with_the_prefix_constant` (asserts on `inspect.getsource`) with a test that drives `_finish_merged_unreturned` and asserts the stored block reason starts with `D.BLOCK_REASON_PREFIX` followed by `RETURN_UNFILED`.
- F-07 (note): `scripts/sel083_measure_read_events.py:25` hardcodes `seldon_events.jsonl`; read the store's path the way `seldon.core.events` does (`EVENTS_FILENAME`, `event_store.path`).

**This task may not:** change the R9 rule itself (the 7-day window, the cap of 2, the comparison), add a stored property beside `block_reason` (REVIEW-007 F-11, declined), or touch another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel086 or sel083"` passes.

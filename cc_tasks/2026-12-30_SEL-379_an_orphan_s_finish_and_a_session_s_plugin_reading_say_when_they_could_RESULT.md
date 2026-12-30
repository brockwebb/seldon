# RESULT: SEL-379, a finish says when an orphan's processes or a session's plugins could not be read

**Date:** 2026-12-30. **Outcome:** done, Part A. No addendum. F-03, F-04 and F-05 of REVIEW-030 are fixed.

1. **An orphan that was signalled is recorded as ended,** also when the process table is lost during the stop (F-03).
2. **A start record that lacks a needed field is recorded as not read,** and the error names the field (F-04). Before, it read as clean.
3. **A list of processes that was never written, or is out of date, is said on the orphan's finish** in `left_running_error` (F-05).

Recall used: seldon:AD-034-R81, seldon:AD-034-R82, seldon:2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3_RESULT

**Failure class:** none (no class holds left_running_error or session_loads) | seen before: first | cause: a reading that failed or lacks its fields was returned as an empty one | change: removes the cause

## How it works now

- **F-03:** `Watch.stop` keeps what it signalled on the watch (`stopped`), so it is still there when the stop raises.
- **F-04:** `plugins` is asked for only when the project declares plugins, and `mcp_servers` only when it leaves the account's servers out.
  Each row needs its `source`. No outcome changes.
- **F-05, no list:** a lease that names a started session should have a list beside it. Without one, the finish says so.
- **F-05, an old list:** a supervisor that cannot write its list empties the old one, or removes it. An emptied list reads as not read.
- **A session that started nothing** has a list that says so: a look that finds nothing now writes an empty list. Its finish carries no error.

## Decided here

- **A plugin row without `source` is an error too.** Its bare name was compared with full ids, so one plugin read as both undeclared and missing.
- **The list itself is emptied, not flagged in the lease.** The reviewer suggested the lease. The list needs no second file to agree with
  it, and an existing file can be emptied in a folder that takes no new one.
- **A pass that looks twice at one orphan keeps the first look's answer.** It does so for work that can be landed, and the first look
  removes the list. Before, an error of the first look was lost.

## What it still misses

- On a file system that takes no change at all, an old list can be neither emptied nor removed. That is said once, in the supervisor's log only.
- A supervisor that dies between starting a session and its first look leaves no list. The finish then carries the error, even if nothing was missed.
- A supervisor on an older release still leaves an old list as it is.

## Evidence

| Check | Result |
|---|---|
| The new file on the old code (19 tests, 5 of them the review's) | 12 failed, 7 passed (controls) |
| The new file on the new code (20 tests; one was added after the red run) | 20 passed |
| 31 test files: the gate's plan of 18, and those that name the changed code or a supervisor that died | all pass |
| Start records in `logs/dispatch/` of the primary checkout, CLI 2.1.296 to 2.1.358 | 602 read; every one has all the fields, so none would become an error |
| `review_findings.py issues` | 3 Issues updated, 0 failed |

The whole suite was not run; the merge gate selects for this change. The plan says main was already red (scheduled run `41fd5fdd`) on
`test_sel290_…` and `test_sel356_…`; both files pass on this branch.

**The number to watch:** finishes with `session_loads_error`. Expected: 0 until a CLI release changes its start record.

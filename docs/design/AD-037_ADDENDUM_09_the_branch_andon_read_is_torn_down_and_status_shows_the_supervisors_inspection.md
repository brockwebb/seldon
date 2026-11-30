# AD-037 ADDENDUM 09: the branch-store andon read is torn down, and status shows the supervisor's inspection on record

**Date:** 2026-11-29. **Status:** Accepted. Implemented by SEL-072
(`cc_tasks/2026-11-29_SEL-072_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_stations_smaller_review_003_findings.md`),
from REVIEW-003's findings F-11 and F-14
(`docs/reviews/2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c/review.md`).
**Amends:** AD-037-R25 (where an andon is read). **Reads, does not amend:** AD-037-R9 (stations live).
**Code:** `seldon/commands/dispatch_worktree.py` (`launch_andon_stops`, `recorded_inspector`, `_supervise`);
`seldon/commands/dispatch.py` (`parallel_hold`); `seldon/core/stations.py` (`EVENT_SUPERVISOR_INSPECTED`).
**Tests:** `tests/test_sel072_part_b.py`; `tests/test_sel065_seven_filings.py` and `tests/test_sel070_part_b.py` now
assert that an andon only on the branch is not read.

## 1. Evidence

1. **F-11.** SEL-070 kept the branch's committed store as a second place to read an andon, marked `# KLUDGE:` with its
   teardown "once no launch on record predates SEL-065's merge (2026-11-29)". On 2026-11-29 no launch predating
   SEL-065's merge (`95ba802`, 2026-11-29T07:38Z) was unfinished in seldon, factory, squiddy, hazbrief-mcp,
   aacps-ai-policy or ai-readiness-kg (each store's `dispatch_launched` without a `dispatch_finished`, read by
   SEL-072). The filter it applied checked only fields the session itself writes.
2. **F-14.** `stations_live()['worktree']` is an identity test on a module binding: it says the supervisor's code path
   builds the holder's inspector, not that one ran, and `holder_inspector` records its own exceptions as
   `station_error` and goes on.

## 2. Prior art

This task's Network line is `none`, so none of these was fetched for it. They are cited from memory and unverified.

- **Single source of truth for a control signal** (the andon cord: one cord, one board): since SEL-065 `seldon
  dispatch stop` writes the primary's store from any worktree; a second trust root written by the stopped party is
  what the teardown removes.
- **Liveness from a heartbeat on record, not from configuration** (Kubernetes liveness probes; Nagios passive
  checks): R9's code-path reading stays as the precondition it names, and the run on record is shown beside it.

## 3. Rulings

- **Amends AD-037-R25: A launch on which an andon was pulled (`session_stop` of kind `andon`, by the session or the operator) is never merged or completed: its finish is `session_stopped`, the task is blocked with the stop's reason, and `seldon dispatch redrive` can run it again; the stop is read from the primary's store only; `seldon dispatch stop` run from a linked worktree writes to the primary's.**
  F-11. The branch-store read and its KLUDGE are removed.

R9 is not amended. Its first precondition reads the code path, as it says. SEL-072 adds the run on record: the
supervisor's inspector writes `supervisor_inspected` after its first inspection of each launch, and `seldon dispatch
status` (`parallel`) shows the newest, or says no supervisor inspection is on record.

## 4. What this does not change

- Station stops (`line`), the hard-stop reading, the Stop gate and the regate path of a kept branch.

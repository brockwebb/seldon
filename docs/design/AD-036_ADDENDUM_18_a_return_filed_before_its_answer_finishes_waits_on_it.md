# AD-036 ADDENDUM 18: a return filed before its answering task finishes also waits on that task

**Date:** 2026-11-29. **Status:** Accepted. Implemented by SEL-065
(`cc_tasks/2026-11-29_SEL-065_seven_open_filings_about_the_dispatchers_launches_merges_and_stations_are_answered.md`).
**Answers:** factory `294f6326` item 1 (a return filed before its answer merges launches at once).
**Extends:** AD-036-R16 (a task that answers a filing files its return) and AD-029's `After:` (the consumer's latest
open task). **New:** AD-036-R35.
**Code:** `seldon/core/returns.py` (`producer_state`, `_with_producer_wait`, `write_return`).
**Tests:** `tests/test_sel065_seven_filings.py`.

## 1. Evidence

SEL-060 (`4bf74fa6`) ran `seldon cc return` from its worktree before it merged. It filed four returns: aacps-ai-policy
AP-08, factory FAC-66, critical-thinking-ai CTAI-021 and hazbrief-mcp HB-244. Each return's `**After:**` named only the
consumer's own latest open task (`returns.latest_open`). Each return's step 0 depends on SEL-060's commit being on
seldon's main, and SEL-060 was still `in_progress` at 01:35Z. AP-08 launched at 01:15Z and found `def recall_step`
absent. The factory coordinator added `seldon task wait-on <task> seldon:4bf74fa6` by hand to FAC-66 and CTAI-021.

## 2. Prior art

### External

Cited from memory (this task's Network line is `none`).

- **systemd `After=`**, the header's own source (AD-029): an ordering dependency is stated where the scheduler reads
  it, not left to a step 0 in the unit's prose.
- **Make prerequisites and Airflow's `ExternalTaskSensor`**: a downstream job that consumes another pipeline's output
  names that job as its upstream, so it cannot run on a stale input.

### Internal

- AD-038-R8 (SEL-008): `<project>:<ref>` in `After:` is a cross-project wait, read from the other graph and released
  when its target is `completed` or `verified` (`cross_project.SATISFIED_STATES`). R35 writes one. It builds nothing new
  to wait with.

## 3. Rulings

- **AD-036-R35. A return written while its answering task is not in a satisfying state (`completed` or `verified`) in the producer's graph also carries `<producer>:<id8>` in its `**After:**`, beside the consumer's latest open task, so it does not launch before the work it applies is on the producer's main.**
  A nothing-to-build return (completed at filing) waits on nothing, as before. When the producer's state cannot be read,
  the return is written as before: a return is never refused for want of a wait it could have carried.

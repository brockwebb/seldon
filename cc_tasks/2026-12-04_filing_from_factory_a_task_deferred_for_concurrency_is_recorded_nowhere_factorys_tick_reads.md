# Filing from factory: a task deferred for concurrency is recorded nowhere factory's tick reads

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-04
**Reporter:** factory OODA-253 (the coordinator's check-in), on SEL-126 (`a1b71179`) finishing at 2026-12-04T05:24:20Z.
**Exclusive:** no
**Touches:** docs/evidence/deferral_unrecorded/
**Failure class:** deferred_unrecorded | seen before: first | cause: a c6 (concurrency) deferral is written only to `logs/seldon_dispatch.log` and the live `seldon dispatch status`, not to the last-pass record or the stuck streak (record: seldon:docs/evidence/sel126/finding_concurrency_deferral_unrecorded.md) | change: removes the cause

## What was experienced

- SEL-126's RESULT answered question 2 of filing `99960d24`: a task deferred because another task holds what it
  needs (criterion c6, concurrency) appears only in `logs/seldon_dispatch.log` (`dispatch_worktree.py:370-379`) and in
  a live `seldon dispatch status`. `_record_last_pass` (`dispatch.py:2335-2355`) goes through
  `first_refusal_reason` (`core/dispatch.py:3290-3328`), which has no c6 branch; `_stuck_refusals`
  (`dispatch.py:2609-2619`) uses the same reason; the portfolio brief (`portfolio.py:272-286`) reads only those two.
- Factory's tick and age watch read `.seldon/dispatch_last_pass.json` and `.seldon/dispatch_stuck.json` (FAC-172,
  F-063). So a queue held by a concurrency deferral looks healthy to them. FAC-206 held others in 203 log lines and
  waited in 28; the window before 2026-12-02T01:12Z cannot be counted from any record (SEL-126 RESULT, question 3).
- SEL-126 wrote the fix as a finding (`docs/evidence/sel126/finding_concurrency_deferral_unrecorded.md`) and did not
  build it. No seldon task holds it.

## What factory asks

The fix the finding records: a `deferred` list in the last-pass record (task, criterion, the task that holds it), a
`deferred_<reason>` stuck criterion whose threshold is in config, the portfolio brief's count, and the reason beside
the ready mark. Factory's age watch reads the new list once it lands; factory files that change on the return.

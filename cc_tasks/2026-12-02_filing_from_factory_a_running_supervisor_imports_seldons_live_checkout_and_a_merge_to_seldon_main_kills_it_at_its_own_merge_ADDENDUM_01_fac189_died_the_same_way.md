# Filing from factory, ADDENDUM 01: FAC-189 died at its merge the same way, as the filing expected

**Kind:** filing
**Filed by:** factory, OODA-202 (the coordinator's check-in), 2026-12-02. A report, not a fix: nothing in seldon was
changed.

## What is now true

- The filing said factory FAC-189 (`3798dddf`), whose supervisor started at 21:54Z before SEL-101 reached seldon's
  main at 22:04Z, was expected to die at its merge, and that this had not been observed. It was observed: FAC-189 was
  blocked `released_unfinished` (exit None) at 2026-12-02T22:29:08Z. Its session had ended `EXIT=0` at 22:23:26Z with
  its stop gate passed. Its supervisor log (factory
  `logs/dispatch/2026-12-02_FAC-189_*.supervisor.log`) ends in the same line as OODA-200's:
  `ImportError: cannot import name 'store_relpath' from 'seldon.core.events'`, raised at
  `seldon/core/reconcile.py` line 235 under `_merge` -> `_record_journals` -> `_record_own_lines`.
- Two of two supervisors that spanned the 22:04Z merge died at their own merge. Every finished session whose
  supervisor straddled a seldon merge was lost at the merge, after its work and its gate were done.

## What factory did in the meantime (no answer from seldon assumed)

- OODA-200: its two coordination-lane files were cherry-picked onto OODA-202's branch and OODA-200 was superseded by
  OODA-202 (`de33e2d3`).
- FAC-189: redriven with ADDENDUM 01, which replays kept branch `worktree-bright-plotting-tiger` (`10f22dff`) in a new
  session. A new supervisor imports one version of seldon, so the replay does not wait on this filing; it costs one
  session that the ruling asked for here would have saved.

## The ask is unchanged

A ruling that keeps each long-lived dispatcher process on one version of seldon from launch to merge, and a way to
land a task whose supervisor died after its gate passed without a new session.

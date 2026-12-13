# SEL-223 seed sources quoted from factory

A register record's source is a file of its home repository (`checked_source`, AD-033-R3), so the factory lines two
seed lessons rest on are quoted here verbatim, with where they were read. factory's file was read, not changed.

- File: `factory/scripts/lessons.yaml` at factory commit `9b4c1c856d026d3537f4904149a05a9b2d9d2537` (clean in the
  working tree when read, 2026-12-10), sha256 `90bb85fa7fa5ebddf8a1e3ad3c54ecc870cb10696af3aa13aebdd99688b1a7b4`.

## check_unrunnable:missing_file (factory lines 356 to 358)

  - kind: 'check_unrunnable:missing_file'
    type: rule
    ref: "seldon cc_tasks/2026-11-30_filing_from_factory_a_check_that_names_an_environment_variable_never_runs.md (ADDENDUM 02, a glob is never expanded; OODA-130). Cause: a check runs without a shell, so FAC-78's `ls ..._fac76_*.json` glob was never expanded. seldon SEL-110 (`8a7a6b79`, on seldon's main 2026-12-04T00:17:37Z; replayed by SEL-122, returned by SEL-129) answered this filing (task 8f17ed37, with its ADDENDA 01 and 02): registration refuses `check_needs_shell` for a check that names a `$NAME`, an operator or an unquoted glob, since a check runs by exec with no shell (seldon stations.check_argv). Registration only: a task registered before it is not re-read. Two causes this kind has shown SEL-110 does not refuse, so a recurrence from either is not SEL-110 failing: CTAI-033R/R2 named files only a predecessor's kept branch brings (a true absence after a stopped rebase), and SEL-045R ran with no .env in its worktree (2026-11-24, not recurred). Recounted from 2026-12-04, its first whole day (FAC-258)"

## session_failed:no_result (factory lines 360 to 362)

  - kind: 'session_failed:no_result'
    type: accepted
    ref: "FAC-01 and FAC-02 wrote their RESULT under a short name, answered by CLAUDE.md 'RESULT files: the full task stem' and seldon's FAC-03 filing (no factory recurrence since); hazbrief-mcp HB-165 and HB-253 exited 1 before writing a RESULT and were each redriven and completed. A third exit-1 in 30 days is filed to seldon asking that an exit-1 session_failed be redriven by code once, as interrupted already is. Count 4 (factory 2, hazbrief-mcp 2). Written by FAC-141"

# Filing from factory: filing does not look for an open task that already names the same kept branch or superseded task, so one piece of work is filed twice

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02. **Author:** factory OODA-186 (the coordinator's check-in), from FAC-174's anti-patterns page,
entry AP-08 (factory `scripts/anti_patterns.yaml`), which has no owner for this half.

## What factory saw

Each pair below was filed for one piece of work. Neither file names the other, and both sat in the queue:

| When | Pair | How |
|---|---|---|
| 2026-12-01 | seldon SEL-090 (`9b6db42b`, thread FCT-11) and SEL-091 (`e2843c57`, check-in OODA-150) | both replay SEL-076's kept branch `worktree-velvety-wondering-sunrise`; settled by hand with a `precedes` edge and SEL-091 ADDENDUM 01 |
| 2026-12-01 | hazbrief-mcp HB-261 and HB-262, both filed by seldon SEL-089 | the first carried a bad Parts header that registration did not refuse; the second superseded it |
| 2026-12-02 | factory FAC-180 and FAC-181, both filed by check-in OODA-175 | the same removal filed twice |

Factory's age watch now counts such pairs after they are filed (`duplicate_replay`, FAC-163; 15.3 h of waiting in its
first count). Nothing refuses them when they are filed.

## The other half is filed already

Numbers held twice (`sel_094` / `SEL-094`, factory's `fac_168` / `FAC-168`, `fac_170`, `fac_180`) are the subject of
`cc_tasks/2026-12-02_filing_from_factory_two_numbers_are_held_twice_because_cc_file_writes_a_lowercase_token.md`
(OODA-169). This filing does not repeat it.

## What factory asks seldon to look at

1. Whether `seldon cc file` (and registration) should refuse, or warn naming the other task, when an open task in the
   same repository already names the kept branch, or the superseded task id, that the new file names.
2. Whether a filing that supersedes a task filed by the same session in the same run (HB-261 to HB-262) should
   withdraw the first in the same step.
3. What the published practice on idempotent submission suggests: an idempotency key per piece of work, as Airflow
   and Spark task keys do. Factory's standards (CLAUDE.md section 15) already use one for paid calls.

Factory has changed nothing in seldon.

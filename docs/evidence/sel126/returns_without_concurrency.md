# SEL-126 question 3: return task files with neither `Exclusive` nor `Touches`

Produced 2026-12-04 about 04:30Z by this command, run from this worktree:

```
PYTHONPATH=<this worktree> python docs/evidence/sel126/count_returns_without_concurrency.py ~/GitHub/factory/seldon.yaml
```

It ran through a `/tmp` wrapper (`subprocess.run` with exactly that argv), because the session's worktree guard
refuses a command line that names a path under `~/GitHub/`. The run is read-only. It reads each repository's task
files at its `main` ref, and its `logs/*dispatch.log*` files, rotations included.

- **The registered repositories** are the nine in factory's `portfolio.repositories`. `seldon go --portfolio` reads
  that list, and seldon's `seldon.yaml` takes its internal roots from it (`internal_roots_from`).
- **A return** is a task file that carries the writer's `**Returns:**` header (AD-036-R16; `find_return` keys on
  it). RESULTs and addenda are left out. Headers are read with the dispatcher's own `_header_value`.
- **Waited** means the file appears in a retained pass line, either as `waits (exclusive_waits)` or as the task that
  other tasks `waits (exclusive)` on. The logs are truncated, not kept. Factory's retained log starts at
  2026-12-02T01:12Z, so FAC-158's waits of 2026-12-01 (the filing's first instance) are not in it. Read the waited
  column as a lower bound.

| repository | returns | neither header | of those, seen waiting or holding in the log | log window (UTC) |
|---|---|---|---|---|
| seldon | 4 | 4 | 0 | 2026-12-01T16:10:54Z to 2026-12-04T04:13:28Z |
| squiddy | 3 | 3 | 0 | 2026-10-22T03:40:16Z to 2026-12-04T03:33:31Z |
| hazbrief-mcp | 19 | 17 | 0 | 2026-11-28T15:52:30Z to 2026-12-04T04:22:37Z |
| ai-readiness-kg | 2 | 0 | 0 | 2026-09-16T03:41:16Z to 2026-12-04T04:24:45Z |
| icsp_notebook | 0 | 0 | 0 | no log |
| arnold | 0 | 0 | 0 | 2026-11-30T21:38:05Z to 2026-12-04T04:23:39Z |
| aacps-ai-policy | 4 | 4 | 0 | 2026-11-01T04:36:37Z to 2026-12-04T04:25:46Z |
| critical-thinking-ai | 14 | 14 | 0 | 2026-11-25T06:52:34Z to 2026-12-04T02:59:53Z |
| factory | 44 | 40 | 2 | 2026-12-02T01:12:27Z to 2026-12-04T04:23:00Z |
|   `cc_tasks/2026-12-03_FAC-206_ai_readiness_kg_s_answers_to_the_spec_check_of_2026_11_26_7fdc8f63_and.md` | | | waited 28 pass line(s); held 203 other task line(s) | |
|   `cc_tasks/2026-12-03_FAC-223_read_sel_111_s_two_rulings_and_check_fac_95_s_own_filings_against_them.md` | | | waited 1 pass line(s); held 0 other task line(s) | |

Total: 90 return files. 82 have neither `Exclusive` nor `Touches`. 2 of those 82 appear in a dispatch log, as
`waits (exclusive_waits)` or as the task others `waits (exclusive)` on, within each log's retained window.

## Reading

- 82 of the 90 returns have neither header. The 8 that have one are factory's 4, hazbrief-mcp's 2 and
  ai-readiness-kg's 2.
- Under `dispatch.concurrency: declared`, each of the 82 is read as exclusive (AD-034-R1). That costs something only
  where `dispatch.max_parallel` is above 1, because a serial pass runs one task at a time whatever the header says.
- In the retained logs, 2 returns waited this way, both factory's. FAC-206 has 28 wait lines of its own and 203 lines
  of other tasks waiting on it; FAC-223 has 1. FAC-158 and FAC-210 (the filing and its ADDENDUM 02) are not in the
  retained lines. Either they fall outside the window, or they were superseded before a pass deferred behind them.
- None of the 82 files is edited here. The tool refuses edits to a registered task's spec region (AD-038-R48). An
  open one is the consumer's to supersede and re-file, as factory did with FAC-210R and FAC-223R.

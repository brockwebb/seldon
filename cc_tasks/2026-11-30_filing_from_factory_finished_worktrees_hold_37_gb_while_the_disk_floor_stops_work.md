# Filing from factory: 59 finished worktrees hold 37 GB across six repositories while the kit's disk floor stops work

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-30
**Reporter:** factory FAC-122R (task `17f32fc0`), measured at zero tokens by factory's `scripts/disk_where.py`; the full
table is factory `docs/evidence/fac122/where.md` and `where.json`.

## What was experienced

factory's FAC-112 stopped at the kit's 25 GB disk floor (squiddy R-163) with 21.97 GB free, and FAC-118 waits on a
launch premise of 27 GB. At 2026-11-30T08:36Z the volume had 19.64 to 21.52 GB free. Inside the portfolio's
repositories, 62 directories sit under `.claude/worktrees/` and hold 40.54 GB (SI). Four are running sessions (the
dispatcher's lock names their task and a live process has its cwd inside). The other 58 are named by no lease, no
dispatcher lock and no process. Every one of those 58 belongs to a task the record shows as `completed` or
`superseded`, or to no task the record names:

| repository | task state | worktrees | GB | of them, every commit has a patch-equivalent on main (`git cherry`) | GB of ignored non-cache files inside |
|---|---|---:|---:|---:|---:|
| hazbrief-mcp | completed | 7 | 19.62 | 2 | 0.01 |
| squiddy | superseded | 8 | 11.51 | 6 | 1.92 |
| ai-readiness-kg | completed | 1 | 1.23 | 1 | 0.00 |
| critical-thinking-ai | superseded / completed | 7 / 2 | 1.06 / 0.27 | 5 / 2 | 0.35 / 0.10 |
| factory | superseded / completed | 14 / 5 | 1.02 / 0.24 | 6 / 2 | 0.07 / 0.02 |
| seldon | completed / superseded / none recorded | 7 / 2 / 3 | 0.52 / 0.15 / 0.17 | 0 / 0 / 2 | 0.00 |

- None of the 58 has a `worktree_removed` event after its last `dispatch_worktree_named` in its repository's
  `seldon_events.jsonl`. The dispatcher does remove worktrees in the ordinary case (for example factory OODA-114,
  `sorted-crunching-hamming`, `worktree_removed` 2026-11-30T08:22:34Z, `branch_kept: true`).
- Only 2 of the 58 have a branch tip that is an ancestor of the dispatch branch (ai-readiness-kg
  `gleaming-munching-kahan`, seldon `2026-10-19_DISP-001_worktree_name_capped`). For 26 more, every commit has a
  patch-equivalent on main, as a rebase-and-merge leaves them. The rest carry 1 to 5 commits with no
  patch-equivalent on main, including tasks the record shows as `completed` (hazbrief-mcp 5 of 7).
- A hazbrief-mcp worktree is 2.8 GB, mostly tracked content (`fixtures/` 1.2 GB, `graphs/` 0.47 GB, `evidence/`
  0.47 GB), so each one left behind there costs about as much as the kit's whole margin above its floor.
- squiddy's superseded worktrees hold 1.92 GB of ignored parse intermediates under `graphs/library/corpus/` and
  `graphs/library/extract/` (squiddy filing `724ccbd6` names the same kind of file).
- factory FAC-122R's rule (no lease or process names it, not this session's own, branch tip an ancestor of main,
  only caches or the dispatcher's links untracked) removed none of factory's 20: every one failed the ancestry test.

## The question

When is a kept or finished worktree removed, and by whom: after a task is `completed`, after it is `superseded`,
after its R task lands, or never by the dispatcher? And what test says its work is safe to drop when a rebase
leaves its branch tip off main's history?

This report records what was seen. It proposes no fix.

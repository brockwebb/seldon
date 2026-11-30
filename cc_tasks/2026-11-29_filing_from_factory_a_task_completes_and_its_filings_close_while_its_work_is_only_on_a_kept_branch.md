# Filing from factory: a task completes, and its filings close, while its work is only on a kept branch

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-29
**Reporter:** factory FAC-95 (b055b11a), the return task of hazbrief-mcp HB-246 (`771c9bfc`).

## What was experienced

hazbrief-mcp HB-246 ran three rounds. Round one (branch `worktree-steady-sprouting-toast`) did the work, recorded
`part_complete --part A`, ran `seldon cc return` (factory FAC-95 registered 2026-11-29 03:02 EST) and was
`merge_blocked` at 09:12Z. Round two (`worktree-replicated-frolicking-sparkle`, `697983fc`) replayed, gated green and was
`merge_blocked` again at 14:39Z. Round three (ADDENDUM 02) stopped its replay on a conflict, reset to main as told, and
committed only a RESULT saying so ("This tree holds none of the Parts' work"; it did not run `part-complete`). The
dispatcher merged that RESULT and moved the task to `completed` at 2026-11-30T00:10:42Z (hazbrief
`seldon_events.jsonl`, event `85143bfc`).

Two things let that pass:

1. **Completion read an earlier round's `part_complete`.** Round three's merge landed one file, its RESULT, and no
   Part's work; the task completed on the Part boundary round one recorded on a branch that never merged. The gate
   passed because nothing changed.
2. **The return was filed before the merge, and filing it closed the answered filings.** `seldon cc return` ran in
   round one's worktree. Its return closed factory's three filings in hazbrief (`a4bab545`, `06313f45`, `b7266d40`,
   AD-036-R17) through `kept_events_reconciled` at 09:12Z, while the work was on a kept branch. The return task
   then waited on `771c9bfc` (AD-036-R35) and launched when it read `completed`, so its premise ("the dispatcher
   merges to main") was false when it ran.

Net: one task, its three filings and its return all closed, and hazbrief-mcp's main has none of the work (`review:`
absent from `seldon.yaml`; `tests/held_originals.py` missing). Nothing flagged it; FAC-95 found it by reading main.

## What the factory wants to know back

- Whether completion should require that the merged range carries the Part's work, for example that a round's own
  `part_complete` is recorded on the branch being merged, not an earlier round's on a kept branch.
- Whether `seldon cc return` should file (or the answered filings close) only once the answering task's branch has
  merged, so a kept branch leaves the filings open.

## References

- hazbrief-mcp `cc_tasks/2026-11-29_HB-246_..._RESULT.md` on main (round three) and on `worktree-steady-sprouting-toast`.
- factory `cc_tasks/2026-11-29_FAC-95_hazbrief_mcp_s_tests_stop_failing_on_held_originals_icloud_evicted_it_RESULT.md`.
- The hazbrief side (land the kept branch) is filed to hazbrief-mcp by FAC-95.

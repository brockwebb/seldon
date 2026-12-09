# DIAG-005 ADDENDUM 01: the hand that ended CTAI-087's dirty tree wrote four exclude files in five seconds

**Date:** 2026-12-09. **Authored by:** factory coordinator, check-in OODA-345 (factory), from the record. Read-only, like the task.

The tick raised critical-thinking-ai's episode of 2026-12-08T17:59:19Z (CTAI-087 and CTAI-092 refused `dirty_tree`)
as "ended, and who ended it could not be read". seldon's DIAG-004 RESULT (kept branch `worktree-binary-baking-wozniak`,
`cc_tasks/2026-12-08_DIAG-004_why_the_failure_class_kind_refused_dirty_tree_recurs_diagnosed_read_only_RESULT.md`,
row E8) says the paths are now in `.git/info/exclude` and "who added the line is not on record". OODA-345 read
further. Take these as observations to confirm, not as the cause.

## Observed (OODA-345, 2026-12-09, by `stat`, `cat` and `grep` only)

- The dirty paths were `.DS_Store` and `docs/.DS_Store` in critical-thinking-ai's primary
  (`seldon_events.jsonl`, `dispatch_stuck` of 2026-12-08T17:59:19Z, criterion `dirty_tree`, failed `c2`, `c7`).
- Both files were last modified 2026-12-08 09:04 EST (14:04Z). Finder writes them when a folder is opened. They
  were not refused until 17:59Z because CTAI-091 held critical-thinking-ai's one slot until its finish at 17:54Z.
- critical-thinking-ai's tracked `.gitignore` has no `.DS_Store` line. hazbrief-mcp, squiddy and seldon's do.
  factory's tracked `.gitignore` has none either.
- `.git/info/exclude` was written at 13:26:03 EST (18:26:03Z) in critical-thinking-ai, 13:26:05 in seldon,
  13:26:06 in factory and 13:26:08 in squiddy. All four now end with a `.DS_Store` line. That is one actor sweeping
  four repositories in five seconds. No commit records it, because `.git/info/exclude` is not tracked. The next
  critical-thinking-ai pass launched CTAI-093 at 18:31:57Z with a clean tree. CTAI-093 had been registered at
  18:26:27Z, 24 seconds after the sweep, by actor `desktop` (session `920626f0`).
- A search of `~/.claude/projects/**/*.jsonl` modified after 2026-12-08 13:20 EST found no Claude Code transcript
  that names `info/exclude` before that time. The writer is therefore most likely a Desktop thread, through the
  Filesystem connector or a device shell. Desktop transcripts are not under `~/.claude/projects`.

## Added to Part A

1. Confirm or correct the writer of the four exclude lines from the Desktop record, the handoffs of 2026-12-08, or
   the session that registered CTAI-093 (critical-thinking-ai event `artifact_created` 543abab4 at 18:26:27Z).
2. Say whether a machine-local `.git/info/exclude` line removes the cause or only hides it. It does not survive a
   fresh clone or a new machine, and no record carries it. Name the durable form your RESULT recommends, for
   example a `.DS_Store` line in each registered repository's tracked `.gitignore`, or the dispatcher's reconciler
   ignoring OS debris, and the repository that owns it.

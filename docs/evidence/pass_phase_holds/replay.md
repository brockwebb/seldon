# SEL-218 Part A step 2: the pass lease's holds split by stretch, and the replay of hypothesis 2

Tools (read-only, no model call, no network):

- `tools/holds_split.py <seldon> <day>`: one day's holds from seldon's `.seldon/lock_journal.jsonl`, and each
  `pass_lease` hold split by the dispatcher's records inside it. Output: `holds_split_2026-12-09.md`.
- `tools/replay.py <consumer> <seldon> <day>`: each `dispatch_refused` record of reason `environment_in_flight` in the
  consumer's store that names seldon in phase `pass`, beside seldon's records from that hold's acquisition to its
  release, with the moment the consumer read the lease marked. Output: `replay_2026-12-09.txt`,
  `replay_2026-12-10.txt`.

## 1. What the pass lease was held for on 2026-12-09

115 `pass_lease` holds, 29,732 s in all (median 68 s, 64 over 60 s, 17 over 300 s: DIAG-007's figures, reproduced).

| Stretch | Seconds | Share | Writes under the primary (`reads_and_writes.md` (b)) |
|---|---|---|---|
| release step (acquisition to the last `release_*` record) | 2,559 | 9% | nothing |
| scheduled gate | 0 | 0% | nothing (already `gate`) |
| everything else the pass did | 27,173 | 91% | task files, `seldon.yaml`, OODA addenda, prior-art lines |

Eight holds ran a release step: 311, 237, 333, 804, 518, 147, 116 and 94 s of holds of 459, 440, 489, 932, 1,545,
349, 246 and 149 s. The release stretch is measured to its last record, so it is a lower bound: the 13:19:43Z hold's
smoke was held at 13:28:21Z and the hold ran to 13:45:28Z with nothing recorded for 15 minutes after the hold's
notification (the next record is a sweep's `worktree_removed` at 13:43:34Z). The journal does not record phases, and
the "everything else" row cannot be split further from records: its stretches write no record of their own.

No reach re-record ran on 2026-12-09 under the dispatcher; the one on record was by hand (22:10:56Z, 2,702.6 s,
DIAG-007).

## 2. The replay: factory's 16 refused passes of 2026-12-09

Factory recorded 14 `dispatch_refused` naming seldon in phase `pass` that day; the other 2 of the 16 refused passes
were second refusals on an acquisition already recorded (one record per acquisition, SEL-022), at 06:36:41Z and
13:26:24Z. Factory reads seldon's lease about 77 s after its fire (fire 06:30:02Z, read 06:31:19Z; fire 13:19:36Z,
read 13:20:54Z), after it seals and pushes its store.

| # | factory read | seldon's hold | seldon was | Stretch writes what a pinned consumer reads? |
|---|---|---|---|---|
| 1 | 02:11:51Z | 02:11:09Z, 440 s | release step (built 02:11:13Z, promoted 02:15:04Z) | no |
| 2 | 04:47:31Z | 04:47:13Z, 41 s | pass work, no record | yes (kept) |
| 3 | 04:53:43Z | 04:52:58Z, 55 s | pass work, no record | yes (kept) |
| 4 | 06:31:19Z | 06:26:58Z, 932 s | release step (built 06:27:11Z, promoted 06:40:18Z) | no |
| 4b | ~06:37:58Z (fire 06:36:41Z) | same hold | release step (before 06:40:18Z) | no |
| 5 | 06:48:40Z | 06:47:34Z, 308 s | sweep then OODA source | yes (kept) |
| 6 | 08:27:08Z | 08:19:32Z, 490 s | supervisor inspection, before a held line | yes (kept) |
| 7 | 11:02:33Z | 11:01:07Z, 113 s | a launch (claim and start) | yes (kept) |
| 8 | 11:08:55Z | 11:08:06Z, 49 s | after a supervisor inspection | yes (kept) |
| 9 | 13:20:54Z | 13:19:43Z, 1,545 s | release step (built 13:19:52Z, held 13:28:21Z) | no |
| 9b | ~13:27:41Z (fire 13:26:24Z) | same hold | release step (before 13:28:21Z) | no |
| 10 | 13:51:11Z | 13:50:34Z, 44 s | after a supervisor inspection | yes (kept) |
| 11 | 13:57:13Z | 13:56:24Z, 68 s | a launch | yes (kept) |
| 12 | 14:03:19Z | 14:02:36Z, 43 s | after a supervisor inspection | yes (kept) |
| 13 | 14:16:24Z | 14:15:58Z, 51 s | stale-holder finishes, then a launch | yes (kept) |
| 14 | 14:22:25Z | 14:22:02Z, 77 s | pass work, no record | yes (kept) |

**The count (hypothesis 2): 5 of the 16** fell in a stretch that writes nothing a pinned consumer reads, all five in
the release step. It was established from this replay before the ruling's code (the replay tool is in commit
`9c3f92be`, the stations change after it). The 11 others fell in stretches that commit tracked files or launch.

On 2026-12-09 factory was not yet pinned (its first link: `release_pinned` by `first`, 22:51:56Z), so on that day the
amended rule would have let through **0** of the 16: the five fell while factory was a follower the promotion moved.

## 3. The same replay on 2026-12-10 (factory pinned all day)

8 refusals naming seldon in phase `pass` by 08:13Z: 3 in the release step (01:23:31Z, 05:09:49Z, 08:12:31Z, each
between `release_built` and `release_promoted`), 5 in other pass work (`replay_2026-12-10.txt`). Factory was pinned
for all 8, so the amended rule lets the 3 through.

Both days together: 8 of 24 (33%) in the release stretch.

## 4. Predicted against actual (to be filled from factory's log after the release holding SEL-218 reaches factory)

| Quantity | Before (record) | Predicted after | Refuted if |
|---|---|---|---|
| factory passes refused naming seldon in phase `pass`, per day | 16 of 64 (12-09); 8 of 35 to 08:13Z (12-10) | about two thirds of the same day's count with seldon's release frequency (5 of 16 and 3 of 8 were the release step) | any refusal record in factory whose held lease shows `stretch: release` while factory has a consumer link |
| consumer passes refused for a 2,700 s re-record's recording | about 8 for factory alone (DIAG-007) | 0 | any refusal whose held lease shows phase `pass` while seldon's `.seldon/reach_record/<sha>/progress.log` is growing |

Read with `python docs/evidence/diag007/tools/refusals.py ../factory <since>` (per-day count) and this directory's
`tools/replay.py` (which stretch each refusal fell in).

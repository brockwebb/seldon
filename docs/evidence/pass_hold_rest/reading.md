# SEL-375: what the rest of a producer's pass changes for another repository

Read 2026-12-30 from seldon at `e047d892`, the three lock journals and factory's pass log. Nothing was run in, or written
to, factory or squiddy.

**In short.** Most of a pass only reads, or writes its own repository's records. Five kinds of step still have to hold
another repository's launch: a merge, a commit of files (reconcile, OODA, cadence, main's run), kept work that can merge,
the automatic redrive, and, for a consumer with no release of its own, the release step. Of factory's 206 passes refused
for a producer's pass on 2026-12-26 to 12-29, the rule as built would have let 135 through (66%). 42 of the 206 cannot be
placed and are counted as held.

## 1. The filing's three questions

1. **Was section 7's task filed?** No. This is it. FAC-397 looked at the timers on 2026-12-12 and filed nothing.
2. **Was seldon's pass changing anything factory's launch reads, in the five refusals?** No: seldon's main got no commit at any of
   the five moments (the nearest, the reach table, came 4 s before the 12:36 one). What seldon was doing when factory read the lease:

   | Factory's pass | Seldon was | Held now? |
   |---|---|---|
   | 12:11 | at the OODA step | yes: that step can commit addenda |
   | 12:23 | sweeping its ended worktrees | no |
   | 12:29 | looking for kept work to land | yes: that step can merge |
   | 12:36 | sweeping its scratch folders | no |
   | 12:42 | waiting for a session it had launched to start | no |

3. **The count, beside ADDENDUM 16's prediction.** It predicted about two thirds of 16 refusals a day, so about 11. By `refusals.py`:
   54, 34, 21 and 12 on 12-26 to 12-29, and 20 on 12-30 so far. Its rule held: no refusal fell in the release step. The number did
   not, because far more passes met seldon's pass. FAC-397 read 4 on 2026-12-12, when most of factory's passes ended at the
   usage limit before they read a lease.

The task says neither producer has evaluated on 2026-12-30. Both have since: 20 and 19 refusals.

## 2. What each stretch writes

Time is the share of the pass, 2026-12-26T14:13Z to 12-29, 412 seldon passes (median 56 s) and 441 of squiddy's (49 s).

| Stretch | Seldon | Squiddy | Writes | Does another repository's launch read it? |
|---|---:|---:|---|---|
| release step | 10% | 0% | the releases home and `current` | only a consumer with no link of its own (ADDENDUM 16) |
| opening: is a second lane open? | in the 24% | in the 30% | nothing | no |
| sweeps | in the 24% | in the 30% | removes its own ended worktrees, branches and scratch folders; event lines | no |
| redrive, returns, main's run, reconcile, OODA, cadence | 24% with the two above | 30% with the two above | event lines and commits: task files, addenda, `seldon.yaml`, the gate ledger, the reach table | yes: `seldon.yaml` among them |
| the queue's evaluation and the alarms | 16% | 16% | `.seldon/` state, event lines | no |
| kept work, re-gates, main's child, imports | 6% | 5% | can merge: code | yes |
| limits, gates, premises, launches, the push | 44% | 50% | `.seldon/` state, event lines, worktrees, the model lock | the model lock: see below |

The opening is a median of 9.5 s in seldon and 12.3 s in squiddy: it reads two decision registers.

**What lands whole.** Every commit, and `models/models.lock.yaml`, which is written beside itself and moved into place
(`models._write_lock`), so a reader has the lock before or after. Any repository's launch may refresh it, under no
lease of seldon's, so the hold never protected it. The files `seldon.yaml` (cadence) and an OODA addendum are written in place before
their commit, so those steps stay held.

**Event lines** are appended, and other hands append them outside any lease. The hold never protected a reader of them either.

**A re-merge or a re-gate** runs without marking the lease `merge` (only `finish_session` marks it). This is why
the whole kept-work stretch stays held, also when it finds nothing.

## 3. Squiddy

Squiddy has no releases, so a consumer reads its checkout live. Its code changes only when a branch merges. Its dispatcher runs seldon's code, so
its pass has the same stretches, and those that write no file in the checkout can be let through with no releases at all. The rule therefore
does not ask whether the consumer is pinned. 66 of the 81 refusals that name squiddy fell in such a stretch.

## 4. The replay

The number that would make Part B not worth building was committed first (`criterion.md`, `d70737e2`): under one third let through.

| | By the criterion's two stretches | By the four as built |
|---|---:|---:|
| 2026-12-26 to 12-29, of 206 | 75 (36%) | 135 (66%) |
| the 164 that can be placed | 75 (46%) | 135 (82%) |
| 2026-12-30 so far, of 40 | 23 (57%) | 35 (88%) |

- **The first run said 67 of 206 (32.5%), just under the bar.** 88 readings had no place. The tool took factory's read time only from
  its step rows, and factory's release wrote none before 2026-12-26T19:57Z. It now falls back on factory's refusal record, the time
  ADDENDUM 16's replay used. The bar did not move. That run is `replay_first_run.md`.
- **The 42 still unplaced** are passes before 2026-12-26T14:13Z, when the producers wrote no step rows.
- **`opening` and `sweep` were added after the count**, when it showed that the filing's own passes fell there. They were read in the code first.
- A let-through pass is one the lease would not have refused. Whether it would have launched is not counted.

Run it with `python docs/evidence/pass_hold_rest/tools/replay.py <consumer> <first day> <last day> <producer>...`; the outputs are the two
`replay_2026-12-*.md`.

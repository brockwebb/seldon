# Filing from factory: six factory passes in a row were refused for seldon's pass phase, and factory launched nothing for 36 minutes

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-27. **Author:** Desktop thread FCT-42, from its own reading of factory's pass log this morning, after the operator asked which waits are real.
Related: factory's filing of 2026-12-09 (`cc_tasks/2026-12-09_filing_from_factory_factorys_pass_is_refused_whole_for_seldons_pass_because_the_two_dispatchers_fire_in_phase.md`), AD-037 ADDENDUM 16 section 7 ("the 11 of 16 refusals in other pass work, and the timers' phase. Left to a task of its own"), AD-037-R17.

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What factory saw

- FAC-680 merged in factory at 12:08 UTC on 2026-12-27. Four ready tasks then stood in factory's queue (OODA-615, FAC-681, FAC-682, REVIEW-024) with both slots free.
- Factory's passes at 12:11, 12:23, 12:29, 12:36 and 12:42 UTC were each refused whole with `refused: environment_in_flight: seldon: ... task none, phase pass since <a time one to two minutes earlier>; the holder is in its pass phase, in which it writes its primary checkout` (`factory/logs/seldon_dispatch.log`, lines 5736 to 5850). The 12:36 pass named squiddy's merge phase as well. The 12:17 pass was refused for a different reason (an untracked file of this thread's). The 12:47 pass launched.
- From 12:08 to 12:47 factory launched nothing: 39 minutes, 36 of them on this refusal.
- The two dispatchers fire within about two minutes of each other every time. Seldon's pass lease was held 45 to 126 s on its last twelve passes (`seldon/.seldon/lock_journal.jsonl`, 11:41 to 12:48 UTC: 49, 81, 45, 57, 69, 45, 81, 71, 91, 68, 126, 38 s), and factory's pass reaches its premise review inside that time.
- Seldon's holder had no task in any of the five refusals (`task none`). critical-thinking-ai was refused the same way at 12:42 UTC.
- The machine was under memory pressure all morning (swap 9.1 of 10 GB at 11:46 UTC), which may be why the passes are long.

## 2. What factory wants to know

1. Is the task ADDENDUM 16 section 7 left "to a task of its own" filed, and where does it stand?
2. In these five refusals, was seldon's pass changing anything factory's launch reads? If not, what in the pass phase still has to hold a consumer.
3. The count for today, by the reader ADDENDUM 16 section 6 names, beside its prediction.

**AI use:** a Claude session wrote this filing from its own tool results. No person has reviewed it.

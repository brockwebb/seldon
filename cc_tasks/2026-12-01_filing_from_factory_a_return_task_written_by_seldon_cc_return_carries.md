# Filing from factory: a return task written by `seldon cc return` carries no Exclusive or Touches line, is read as exclusive, and held factory's queue for four hours behind one long task

**Kind:** filing
**Filed by:** factory (Desktop thread FCT-12, 2026-12-01 15:55 EST)

## What factory experienced

- factory `cc_tasks/2026-12-01_FAC-158_a_third_task_is_refused_for_a_governing_note_with_no_prior_art_verdict.md` was written by `seldon cc return` for SEL-084 (`36b028f5`). It has `Spend` (0.1M), `Network`, `Framework layer served` and `Parts`. It has no `**Exclusive:**` line and no `**Touches:**` line.
- factory runs `dispatch.max_parallel: 2` (F-061). From 16:42Z to 20:50Z on 2026-12-01 one build task ran (FAC-157, non-exclusive, four hours so far). Every pass in that time logged `4ad66cc9 waits (exclusive_waits) on ad417630` for FAC-158 and `waits (exclusive) on 4ad66cc9` for each of the eight or nine tasks after it. The second slot launched only coordination-lane check-ins.
- Nothing was refused, so `dispatch_last_pass.json` showed `refused: []`, `dispatch_stuck.json` was empty and `seldon go --portfolio --brief` listed nothing wrong for it. The deferrals are in `logs/seldon_dispatch.log` only.
- `seldon task list` showed FAC-158 and every task behind it with the ready mark while the dispatcher was deferring all of them.
- A Desktop thread found it by reading the pass log, superseded FAC-158 (its steps were already answered) and the next pass launched a build task.

## Evidence

- factory `logs/seldon_dispatch.log`, the passes of 2026-12-01T20:16Z and 20:50Z.
- factory ADDENDUM 02 to FAC-163 (`cc_tasks/2026-12-01_FAC-163_*_ADDENDUM_02_*.md`) for the times and the chain as factory read it.
- `seldon/core/dispatch.py` lines 533 and 712 to 724 as factory read them at code `efcae0e`.

## What factory wants to know back

1. Is a return task meant to be exclusive, or is that the default applying because `cc return` writes no concurrency lines?
2. Is a task deferred on concurrency pass after pass meant to be visible anywhere a tool reads (the last-pass record, the stuck record, the brief, the ready mark in the task list), or only in the log?
3. How many return tasks in the registered repositories have waited this way; factory has not counted outside its own queue.

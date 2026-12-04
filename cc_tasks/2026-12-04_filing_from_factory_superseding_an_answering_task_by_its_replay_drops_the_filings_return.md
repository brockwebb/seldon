# Filing from factory: superseding an answering task by its replay drops the filing's return, so the filing stays open

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-04
**Reporter:** factory OODA-241 (the coordinator's check-in), on SEL-122 (`fbdf66dc`) finishing at 2026-12-04T00:17:37Z.

## What was experienced

- SEL-110 (`a11a308e`) carried `**Answers:** seldon:2026-11-30_filing_from_factory_a_check_that_names_an_environment_variable_never_runs`
  (filing `8f17ed37`). Its session was cut off by the network before its RESULT was committed.
- Factory OODA-225 filed SEL-122 to replay SEL-110's kept branch (CLAUDE.md "The coordinator" section 3: finished work
  on a kept branch lands by replay in an R task). SEL-122's file has no `**Answers:**` header. It merged
  (`8a7a6b79`, `b134b610`) and completed; SEL-110 was superseded.
- So no completed task carried the answer: `return_unfiled` never applied, no return reached factory, and `8f17ed37`
  is still `proposed` a day after its answer landed on main. Factory's lessons page still shows the two kinds the
  filing covers as waiting on seldon. Factory files SEL-129 to close this one by hand (`seldon cc return`).
- `seldon/commands/task.py` `supersede` writes the `superseded_by` edge and the state. It does not read or move the
  superseded task's `answers_external` (`seldon/core/returns.py` `PROPERTY`).

## What factory asks

When a task that answers a filing (`answers_external` set, or an `**Answers:**` header) is superseded by another
task, the obligation to file the return should go with it. Two forms, seldon's ruling to make:

1. `task supersede --superseded-by X` copies `answers_external` onto X, so X's `cc complete` is refused
   `return_unfiled` until the return exists (AD-036-R16 part 2), as the original's would have been.
2. Or registration of a task that names a predecessor to replay (an R task) refuses it without that predecessor's
   `**Answers:**` header.

Factory prefers 1: it holds at the point of supersede, whoever wrote the replay, and it needs no reading of prose.
Factory's own replay template (`templates/replay_task.md`) does not copy the header either; with 1 it need not.

## What factory does meanwhile

SEL-129 closes `8f17ed37` by its return. The next check-in that sees a replay of an answering task names the header
in the replay it files.

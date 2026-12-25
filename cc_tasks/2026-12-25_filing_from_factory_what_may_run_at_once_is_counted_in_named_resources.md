# Filing from factory: what may run at once is counted in named resources

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-25
**Reporter:** Desktop thread FCT-40, from factory `docs/evaluations/2026-12-25_twenty-nine-agent-team-repositories.md`.
**Exclusive:** no
**Touches:** docs/evidence/named_resources/

## What was read

Seldon limits work by lanes per repository and by overlapping `Touches`. Neither knows that two sessions in different repositories both run a long test suite, or both load Neo4j. On 2026-12-25 load at launch had a median of 105 to 145 on 10 cores.

Read on 2026-12-25: coleam00/Archon declares named resources with a capacity (`concurrency.resources.build: 5`), a limit for the whole install, and a queue behind them. ruvnet/ruflo `services/available-memory.ts` notes that on macOS free memory as most libraries report it counts only free and speculative pages, so a healthy Mac looks full; it reads `vm_stat` and adds inactive pages. ruflo also keeps one launch ledger for the whole user, taken with an exclusive file lock before any session starts.

## What factory asks, and when

After SEL-309 and SQ-277 report their second-lane readings on 2027-01-01, and after FAC-644. Then: a task header naming what a task uses heavily (`Uses: suite, neo4j`), capacities in one machine-wide file, checked at launch across repositories. Refuse new starts; never stop running work.

One check asked now, small: what does seldon's own machine reading compute free memory from? If it is the free-pages figure alone, say so in a RESULT.

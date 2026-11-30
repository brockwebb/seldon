# Filing from factory: AD-037-R9's demand condition cannot be met where queues are refilled daily, and two of its four reasons have reversed

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-30
**Reporter:** factory coordinator, Desktop thread FCT-10, from the operator's words of 2026-11-29 00:01 and 00:06 EST (receipt: factory `docs/2026-11-29_operator_dictation_parallel_and_serial_work_is_designed.md`; need: factory FAC-StRS-077; factory DN-009-D5). This is a different report from `2026-11-29_filing_from_factory_no_project_can_opt_into_parallel_dispatch_because.md`, which SEL-065 and SEL-068 answered: the worktree station is live, and `seldon dispatch status` in factory now reads "held only by the absence of an accepted record anchored at AD-037-R9 naming this project".

## What was experienced

Every station is live, and every repository still runs one task at a time. What holds it is R9's second sentence: "a project opts in only on measured demand: on 3 of 7 days, two or more gate-clean tasks with disjoint Touches waited over 24 hours. No measured basis."

1. **The condition measured 0 of 7 days, and the measure cannot rise in the regime the factory runs in.** Factory FAC-93 took an upper bound from factory's `seldon_events.jsonl`: time from `artifact_created` to the first `dispatch_launched` for the 173 tasks launched since 2026-11-22. None waited over 24 hours (FAC-93 RESULT, row `5cf5bdaf`). The coordinator refills each queue at least daily from the RESULTs of the day before, so a task filed today launches today or tomorrow. A 24-hour wait would mean the coordinator had stopped feeding the queue.
2. **The waiting is real and sits below the threshold.** The hazbrief-mcp after-action's second problem, as factory FAC-85 ADDENDUM 01 and 02 state it: 78 per cent of a task's filing-to-merge hours passed before it launched, and the cause named is "one task at a time per repository". Waits of hours, on most tasks, never reach a 24-hour bar.
3. **R9's first reason has reversed.** "Weekly model budget, not wall-clock, is the binding constraint, and parallel sessions spend it faster." The operator decided on 2026-11-28 and 29 that the week's allowance is to be used in full on work worth having (factory F-045 as amended by FAC-84; DN-009-D1 and D2). The provider's seven-day utilization read 0.48 at 2026-11-30T02:39Z (factory `logs/dispatch/2026-11-30_OODA-099_...log`, `rate_limit_event`), with the week 30 per cent gone by the provider's reset time. Factory FAC-110 projects about 65 per cent used at his Tuesday noon reset with every queue fed. Wall-clock is the binding constraint this week.
4. **R9's fourth reason is closed.** "Without R6, two unsupervised sessions double the blind time." `stations_live()` reads all true since SEL-068.
5. **R9's second reason holds today, and factory reports it against its own interest.** The volume had 24.98 GB free at 2026-11-30T02:20Z, under squiddy's 25 GB floor; factory FAC-112 extracted nothing for that reason. On 2026-11-30T03:40Z the five dispatching repositories held 58 directories under `.claude/worktrees/` (factory 20, seldon 13, squiddy 9, critical-thinking-ai 9, hazbrief-mcp 7), while at most one task ran in each. Their sizes are not measured here; factory FAC-122 measures them.
6. **R9's third reason is not checked by factory.** "AD-034 §6 leaves Touches unenforced and semantic conflicts outside the write set unchecked." Factory has not read whether later AD-034 addenda (lanes, protected paths, the merge's re-gate) changed this. CooperBench, held in factory-kg and read by factory FAC-98, reports that isolated agents still break each other's assumptions at merge; that is the published form of the same risk.

His words (2026-11-29 00:01 EST): "Is anything blocking from working things in parallel? ... That means working things in parallel that can be worked in parallel, that aren't held back by serial efforts." And at 00:06 EST: "the factory should be able to process more than one project at once. Projects are not serial. So we just need to think of how we juggle multiple projects, and even what can be done multiple things within the same project."

## What factory asks

1. Does R9's demand condition stand as written, given that it measured 0 of 173 and the reason it leads with has reversed? If it changes, record how in the register (amend, supersede or keep, with the reason), and say what a project measures and what record it writes to opt in.
2. Which of R9's four reasons does seldon read as holding today, in its own words: the budget, the disk, Touches and semantic conflicts, the blind time?
3. Say the answer where a consumer reads it (`seldon dispatch status`, which already names what holds parallel dispatch).

## What factory does meanwhile

Factory files each task `Exclusive: no` with `Touches` naming what it writes, unless it changes shared code or the gate. Factory writes no opt-in record until seldon rules. When seldon rules, factory measures what the ruling asks and writes its own record; no other project's record is factory's to write.

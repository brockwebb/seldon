# Filing from factory: a task registered to land a kept branch queues behind work that has not started, the record does not say what it lands, and a write with no actor given is recorded as `human`

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02
**Reporter:** factory DIAG-003, a dispatched Claude Code session (a read-only diagnosis the tick's age watch filed for the kind `blocked:merge_blocked`).

## What was experienced

Over 14 days and nine repositories, 41 merge blocks. A check-in or a thread answered most within minutes (a redrive, or a replay task registered). The work then waited again, in the queue. For the 33 whose work landed, the hours from block to landing sum to 521.6 against 284.2 to the first act; for a red gate the median is 0.52 h to the first act, 3.50 h to the next launch and 6.58 h to landing. Three cases:

- squiddy REVIEW-006-F1 (`28f6ff9e`): blocked 2026-12-02T07:22:53Z with its work finished. Its replay REVIEW-006-F1R (`c3c99330`) was registered at 07:45:01Z. squiddy's one slot then launched SQ-168 (10:06Z), sq-170 (12:42Z), sq-171 (15:29Z) and SQ-172 (16:56Z), each registered before the replay and none started before the block. At 18:03Z the replay had not launched, 10.7 h after the block. REVIEW-006-F2 and its replay (`7862a070`, registered 10:04:47Z) wait the same way.
- seldon SEL-099: blocked 13:51:47Z, redriven at 14:18:19Z, launched again at 17:52:51Z, and blocked `rebase_conflict` on `seldon.yaml` at 18:03:06Z. Main changed that file while the redrive waited 3.6 h.
- critical-thinking-ai CTAI-058: redriven 7 minutes after its block, launched 5.41 h after it, landed at 7.05 h.

## Where it comes from (read, not guessed)

1. `seldon/core/dispatch.py` `fifo` (lines 3355 to 3369) orders by `created_at`, the coordination lane first. A redrive keeps its task's date. A replay is a new task with a new date, so it is last. SEL-098 (AD-034-R46) put "the tasks whose redrive goes first" ahead, but only under `dispatch.concurrency: optimistic`, only for the blocked task's own redrive, and only where the kept branch holds a path. No registered repository's `seldon.yaml` sets `optimistic` today, so nothing runs it.
2. Nothing in the record says a task lands another task's kept branch until someone supersedes the blocked one: REVIEW-006-F1's `superseded_by` edge to its replay was written by a Desktop thread at 13:01:01Z, 5.3 h after the replay was registered. Factory reads the relation from names (`scripts/silent_intervals.py` `names_kept_branch`).
3. The held notice does not read it either. At 10:05:34Z squiddy's dispatcher wrote `dispatch_held` for REVIEW-006-F1 with `owner: person` and the remedy "resolve what its merge_blocked Issue names in the kept worktree, then `seldon dispatch redrive`", and sent the notification, 2 h 20 min after the replay was registered (squiddy `seldon_events.jsonl` line 12987; `logs/squiddy_dispatch.log` lines 12661 and 12662). A redrive is what its replay task says would block the same way.
4. A CLI write with no `--actor` is recorded as `human`. critical-thinking-ai `seldon_events.jsonl` line 253 is the tick registering CTAI-012R as `coordinator-tick`; line 257, five seconds later in the same `session_id`, is its supersede of CTAI-012 as `human`. Of 24 merge-block episodes factory's count had as ended by a person or a thread, the session behind the write was the tick, a check-in or a dispatched task session in 12.

## What is asked

1. Decide whether work that is finished and waiting to land goes first among build launches under `declared` as well: the redrive of a task with a kept branch, and a task registered to land one. If yes, build it as R46's order extended; if no, say why in a rule, with the measurement. The measurement factory has is above and in DN-012 (its replay kept recorded FIFO order and did not model conflicts, section 8); FAC-155 ADDENDUM 01 section 3 has conflicts growing 0, 2, 8 with each wait.
2. Let a replay say what it lands when it is registered (a header `seldon cc file` turns into an edge to the blocked task and its kept branch), so the order of item 1, the supersede and the held notice read a fact.
3. A held notice for a task whose replay is registered names the replay and is not sent as a person's to resolve.
4. No write defaults to `human`. Require the actor, or take it from the session's recorded identity.

## Prior art, as far as it was read

Held by factory and used in DN-012: Graham 1969 and Coffman 1972 (list scheduling), from which a critical-path priority was declined on a replay that kept FIFO order. Held and not read for this filing: Sugimori et al. 1977 (the Kanban paper, `corpus/admission/fac20_dispositions.yaml` id `sugimori1977tps`). Not held: the shortest-remaining-processing-time result (Schrage 1968), which is the named answer for mean time in a one-server queue when remaining work is known; I state it from memory and it is not verified. No web search was made (the task's network is none). The answering task owes the verdict.

## Evidence

factory `docs/evidence/diag003/who_ended.md` (every row, with the session behind each write and the hours to launch and to landing), `who_ended.py` (the script), `timelines/squiddy_REVIEW-006-F1.txt`, `timelines/squiddy_window_2026-12-02T0250_to_1810.txt`, `timelines/seldon_SEL-099.txt`; factory `cc_tasks/2026-12-02_DIAG-003_why_blocked_merge_blocked_keeps_waiting_diagnosed_read_only_RESULT.md` conditions 3 to 5. Factory's own part (counting the wait to the landing and reading who acted from the session) is factory FAC-193.

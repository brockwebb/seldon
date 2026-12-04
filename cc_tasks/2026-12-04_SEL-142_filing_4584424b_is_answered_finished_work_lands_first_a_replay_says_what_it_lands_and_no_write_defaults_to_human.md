# SEL-142: filing 4584424b is answered: finished work waiting to land goes first, a replay says what it lands, its held notice names it, and no write defaults to `human`

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-276 (the coordinator's check-in), answering filing `4584424b`, which had waited 48.3 h with no answering task.
**Answers:** seldon:2026-12-02_filing_from_factory_a_task_registered_to_land_a_kept_branch_queues_behind_work_that_has_not_started
**Filing answered:** `4584424b`, `cc_tasks/2026-12-02_filing_from_factory_a_task_registered_to_land_a_kept_branch_queues_behind_work_that_has_not_started.md`. Four asks; none is in seldon's code at main on 2026-12-04 (read by OODA-276): `fifo` (`seldon/core/dispatch.py:3425`) puts `first` ahead only under `optimistic`; `seldon/commands/task.py:32` `CLI_ACTOR = "human"` and `--actor` defaults to `"human"` in `seldon/commands/artifact.py`, `events.py`, `link.py` and `dispatch.py:1192`, though `seldon/config.py` `resolve_cli_actor()` already tells a Claude Code session from a person; `HELD_OWNER_PERSON` (`dispatch.py:883`) is what a replay's blocked task is held as.
**After:** 2026-12-04_SEL-138_filing_2af9ceb5_is_answered_a_second_open_task_naming_the_same_kept_br
**Governing:** AD-034-R46 (SEL-098: redrive first under `optimistic`, the order this extends); DN-006 decision 9 (FIFO and nothing else, unless measured); AD-036-R16 and R17 (an answer files its own return); AD-038-R48 (a registered header is not edited in place).
**Prior art:** list scheduling (Graham 1969; Coffman 1972), held by factory and used in its DN-012; shortest-remaining-processing-time (Schrage 1968; Schrage and Miller 1966), the named result that a single server minimises mean time in system by serving the job with least remaining work first: a finished, kept branch has the least remaining work of any queued task. The session verifies the SRPT citation (the filing stated it from memory) and records the verdict in the decision file; Kanban's "finish before start" pull rule (Sugimori et al. 1977) as the manufacturing form of the same order.
**Failure class:** 4584424b | seen before: first (`failure_classes.py lookup` holds no class for it; the register is partial: seldon's event store has 9 unparsed lines) | cause: `fifo` orders a replay by its own new `created_at` and gives `first` only under `optimistic`, nothing records what a replay lands, and CLI writes stamp a literal `human` (record: the filing's "Where it comes from" items 1 to 4; `seldon/core/dispatch.py:3425`; `seldon/commands/task.py:32`) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.4M tokens. Basis: three Parts, each the SEL-126 build class (actual median 226k, 80th percentile 351k) plus a decision paragraph with a prior-art read, and the full seldon suite run once per Part.
**Parts:** A 0.4, B 0.35, C 0.25.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/dispatch.py, seldon/core/filing.py, seldon/config.py, seldon/commands/task.py, seldon/commands/artifact.py, seldon/commands/events.py, seldon/commands/link.py, seldon/commands/dispatch.py, tests/test_finished_work_lands_first.py, tests/test_replay_says_what_it_lands.py, tests/test_no_write_defaults_to_human.py, docs/evidence/finished_work_first/

Read first: the filing in full, and the evidence it names in factory's primary checkout
(`/Users/brock/GitHub/factory/docs/evidence/diag003/who_ended.md`, `timelines/`); `fifo` and its callers in
`seldon/core/dispatch.py` and `optimistic.redrive_first`; SEL-138's RESULT and its kept-branch parsing in
`seldon/core/filing.py` (this task is after it: reuse its rule for "names a kept branch", do not write a second one).
Glob and read every sibling `*SEL-142*ADDENDUM*.md`.

## Part A: finished work waiting to land goes first under `declared` too

1. Decide item 1 of the filing in `docs/evidence/finished_work_first/decision.md`: whether a redrive of a task with a
   kept branch, and a task registered to land one (Part B's edge), go first among build launches under `declared`.
   Cite the prior art above with what was verified; use the filing's measurements (block to landing 521.6 h against
   284.2 h to first act over 33 landings; conflicts growing 0, 2, 8 with each wait, factory FAC-155 ADDENDUM 01
   section 3). If yes (the expected answer: SRPT and the measured conflict growth agree), build it; if no, write the
   rule that says why with the measurement, build no order change, and write the test file of step 2 as the
   test that pins `declared`'s order unchanged.
2. If built: test first (`tests/test_finished_work_lands_first.py`) and see it fail: under `declared`, a redriven task
   whose kept branch exists, and a task carrying Part B's lands edge to a blocked task, are ordered ahead of every
   other build task, FIFO among themselves, behind the coordination lane; a project with neither orders exactly as
   before; `optimistic` keeps its order. Then extend `fifo`'s `first` set.

Acceptance:
- `check: test -f docs/evidence/finished_work_first/decision.md` passes.
- `check: /opt/anaconda3/bin/python -m pytest tests/test_finished_work_lands_first.py -q -p no:cacheprovider` passes.

## Part B: a replay says what it lands, and its held notice names it

1. Test first (`tests/test_replay_says_what_it_lands.py`): a task filed with a header `**Lands:** <task id or number>`
   (or naming the blocked task's kept branch by SEL-138's rule) gets a recorded edge to that blocked task and its kept
   branch at `seldon cc file`; a lands header naming no blocked task is refused by name at registration; the edge is
   readable from the graph without parsing names (factory reads it today from names, `scripts/silent_intervals.py`
   `names_kept_branch`).
2. A `dispatch_held` notice for a blocked task that a registered open task lands names that task, is written with
   the coordinator as owner (not `HELD_OWNER_PERSON`), and is not sent as a person's to resolve; its remedy names the
   replay, not a redrive.

Acceptance:
- `check: /opt/anaconda3/bin/python -m pytest tests/test_replay_says_what_it_lands.py -q -p no:cacheprovider` passes.

## Part C: no write defaults to `human`

1. Test first (`tests/test_no_write_defaults_to_human.py`): with `CLAUDECODE` or `CLAUDE_CODE_SESSION_ID` set, each
   CLI write that today stamps a literal `human` (`task supersede` and the other `CLI_ACTOR` writes in
   `seldon/commands/task.py`; the `--actor` defaults of `artifact`, `events`, `link` and `dispatch`) stamps the
   session's actor; with neither set it still stamps `human`; an explicit `--actor` wins. Reproduce the filing's case:
   the tick's register then supersede in one `session_id` stamp one actor.
2. Make those defaults resolve through `resolve_cli_actor()` (or the session's recorded identity where one is bound).
   Name in the RESULT any `"human"` literal left and why (paper sync and result commands that a person runs).

Acceptance:
- `check: /opt/anaconda3/bin/python -m pytest tests/test_no_write_defaults_to_human.py -q -p no:cacheprovider` passes.

## For factory

The RESULT has a `## For factory` section with a body (an answering session cannot stop without it, SEL-124): Part
A's decision and the order a factory replay now gets; the `**Lands:**` header's exact form, so factory's replay
filers (the check-in, `coordinator_tick.py`) write it and `silent_intervals.py` reads the edge instead of names; which
actor a tick write now records. If nothing, its first line is `**Nothing to build:** <reason>`.

## What NOT to do

- Do not edit any registered task's header in place (its merge blocks `spec_modified`, AD-038-R48).
- Do not write any factory file; factory's side is the return.
- Do not change `optimistic`'s order or any repository's `dispatch.concurrency`.
- Nothing is asked of the operator; write no `for_operator` item.

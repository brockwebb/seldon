# Filing from factory: the held-task ring reached the operator for a finished coordinator check-in that waited on no person

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-29
**Reporter:** factory FAC-87R Part C, a dispatched Claude Code session, on the operator's words of 2026-11-28 23:57 EST
(factory `docs/2026-11-28_operator_dictation_an_alert_that_was_not_his.md`).

## What was experienced

At 2026-11-29T04:01:39Z (23:01 EST) a desktop notification titled "Seldon" reached the operator for task 000702ad,
"OODA-030 the coordinators check in found 1 changes that need judgment", held 1d0h (factory `seldon_events.jsonl`
`dispatch_held` 2e2c5171: `age_s` 89886, `ring` 2, reason "dispatcher: merge_blocked (exit 0; log ...)", remedy "clear
the cause, then `seldon dispatch redrive 000702ad`"). It was the second ring for that task (`.seldon/dispatch_held.json`:
blocked_at 2026-11-28T03:03:32Z, rings 2). In passing: `held_remedy` tests `reason.startswith("merge_blocked")`, but
the reason the dispatcher writes starts with "dispatcher: ", so the merge-specific remedy never matched and the generic
one was shown. He read it as
something a day old waiting on his judgment. His words: "I get this stupid alert that says something needs my
judgment, and either A, it's stupid and should never have been saved or held to ask for me. I think it said 1 day old."

Nothing in it was his. OODA-030 is a task in factory's coordination lane (`dispatch.coordination_lane`, name
`^OODA-\d+`). It finished its work, and the merge refused it `lane_wrote_outside` because it wrote
`scripts/lessons.yaml`. Three more lane tasks were held the same way and each rang once (OODA-039 12102dac, OODA-049
8d50b518, OODA-051 f50ac5d3); each would have rung again at its own 24 hours. factory closed all four on 2026-11-29
(FAC-87R: their changes applied on main, the tasks superseded).

## What the evidence shows

- `seldon/commands/dispatch.py` `_held` (SEL-052) rings `notify` for every task in `blocked` with a dispatcher reason,
  after `held_alarm_after_s` (900) and again every `held_repeat_s` (86400). Its premise, in `seldon/core/dispatch.py`
  beside `EVENT_HELD`: "A blocked task waits on a person". `held_remedy` words the ring as a person's act.
- The ring does not read whether the blocked task belongs to the coordination lane, whose owner is the project's
  coordinator, not a person. factory's `notify` is a desktop notification on the operator's screen, so every held lane
  task reaches him.
- The ring carries the task's own title. A coordinator check-in is titled "the coordinator's check-in found N change(s)
  that need judgment" (factory `templates/ooda_task.md`), which names the coordinator's judgment but reads, in an alert
  to him, as an ask of his.
- factory's side, for completeness: factory's tick skips every OODA task by design ("an OODA never triggers another",
  factory DN-003 decision 4 item 3; `scripts/coordinator_tick.py` `facts`), and its code landing (`replay_candidate`)
  covers only a return task blocked `ungated`. So no factory rule read these four blocks either. factory removed the
  cause for new check-ins in FAC-79 (the template names the lane).

## What factory asks

That seldon decide whether a held ring for a task the project's coordinator owns (a coordination-lane task, or any
task the project declares coordinator-owned) should go to the operator's notifier at all, or to a channel the
coordinator reads; and whether `lane_wrote_outside` is a block that waits on a person. factory designs nothing here
(factory F-051) and reports what he experienced.

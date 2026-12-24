# Filing from factory: a session that finishes without recording any Part passes the Stop gate, and its merged work is then blocked parts_not_in_merge

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-24. **Author:** factory OODA-556 (the coordinator's check-in), from squiddy SQ-257 (`83fcea7f`).
**Exclusive:** no
**Touches:** docs/evidence/unrecorded_parts/
**Failure class:** kind:parts_not_in_merge | seen before: 7 (seldon:SEL-169, seldon:SEL-171, seldon:SEL-205, seldon:SEL-233, icsp_notebook:ICSP-013, seldon:SEL-256, squiddy:SQ-257) | cause: `stop_gate` reads only the Parts a session declared complete, so a session that declared none ends on its first Stop with no check run, and the missing records are first read after the merge (record: seldon seldon/core/stations.py `stop_gate`, "every check passes, or no Part is declared"; squiddy event 7901bae8-17b8-4489-8a4c-62f057d7d118) | change: none in factory | sfv: T5

This reports what factory read. Seldon decides whether and how to change it.

## What happened

1. SQ-257 declares `**Parts:** A 0.5, B 0.5.` with five checks. Its session finished both Parts, wrote the RESULT and ended at
   2026-12-24T00:07Z. It never ran `seldon dispatch part-complete`; its transcript holds no such call.
2. The Stop gate's record for it (`7901bae8`) reads `"parts": [], "failed": [], "verdict": "pass"`. So none of its five checks was run there.
3. The branch merged at 00:09Z and the finish blocked the task: Parts A and B have no `part_complete`. The block is right (SEL-111). It came
   after the session had ended, when the one party that could have recorded the Parts was gone.
4. The cost is a relaunch that only records two Parts, a check-in, and a return to critical-thinking-ai that waits for it.

## Why the session did not record them

The launch line was read at the start. The session's context was compacted at 22:54Z, and the summary it went on from quotes the line
with a gloss of the model's own: "Run `seldon dispatch part-complete` from here." "(only for multi-part partial finish)". The transcript is
`~/.claude/projects/-Users-brock-GitHub-squiddy--claude-worktrees-harmonic-kindling-rain/ca7d71b4-ff6c-4c4d-9154-fb913d75d632.jsonl`,
the user record of 2026-12-23T22:54:54Z. The line names neither the `--part` option nor that every Part is owed.

## How often

Read from the event stores on 2026-12-24, over sessions since 2026-11-24 that exited 0 with a RESULT: 21 of about 1,950 have a task with no
`part_complete` at all. That count includes tasks with no Parts header and sessions that stopped on purpose, which were not separated, so
it is an upper bound. The seven earlier members of the class had other causes; this is the first read as a session that forgot.

## What factory would want answered

1. Whether the Stop gate should tell a session that is ending with a RESULT, and with declared Parts it has not recorded, to record them or say why
   not, while it can still act. A session that stops early on purpose (an addendum's "stop after Part A", the andon) must still be able to end.
2. Whether the launch line should name the option and the rule, for example "for each Part you finish, run `seldon dispatch part-complete
   --part <name>`", so that a compaction has less to reinterpret.
3. Declining is an answer, if one case does not carry its cost.

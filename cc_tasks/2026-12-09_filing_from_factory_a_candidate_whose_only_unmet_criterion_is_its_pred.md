# Filing from factory: a candidate whose only unmet criterion is its predecessor gets no line in the pass, so the pass says "N candidate(s), nothing launched" and names nothing

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-09. **Author:** factory DIAG-020 (a read-only diagnosis of why seldon's waiting queue keeps being raised), condition 3 of its RESULT.
Governing: seldon DN-006 decision 2 (c2: every predecessor the task waits on is satisfied) and decision 7 (the refusal reasons); SEL-011 Part B (a non-candidate gets its line too); factory DN-015 (the tick reads how long work has waited).

**Failure class:** idle_slot:unnamed | seen before: first | cause: `first_refusal_reason` has no branch for c2, so a candidate that failed only on an unsatisfied predecessor returns no reason and `_refusal_lines` prints no line for it, while the pass's count of candidates includes it (record: seldon seldon/core/dispatch.py:3474 to :3512; seldon/commands/dispatch.py:2465 to :2466; factory docs/evidence/diag020/classify.md section 4) | change: removes the cause | sfv: none (a deterministic rule in the dispatcher's code; the paper's INC-006 boundary)

This reports what factory experienced. It names no fix and does not design seldon's change.

## 1. What the factory saw

- In the 14 days to 2026-12-09T12:36Z seldon's pass log holds 128 passes that printed "nothing launched". 73 of them
  counted one or more candidates and printed no `waits (...) on` line for any. In 43 of those 73, no open task was
  ready at the fire: each stood behind a `precedes` predecessor that was not finished (factory
  `docs/evidence/diag020/classify.md` section 4; the other 30 printed a reason in another form, `ooda_blocked` or
  `source_file_missing`).
- 2026-12-08T16:57:26Z, 17:03:13Z, 17:08:36Z and 22:49:47Z each print "nothing launched (36 open, 1 candidate(s),
  0 running)" and no line for the candidate. The one candidate was SEL-164 (`accepted`), behind SEL-163, held
  `blocked` since 2026-12-06 (factory `docs/evidence/diag020/open_at.py` prints the board at a moment).
- 2026-12-08T10:57:38Z prints "nothing launched (38 open, 3 candidate(s), 1 running)" and no line. Two of the
  candidates were SEL-185 and SEL-187, each behind SEL-178R, then running.
- `first_refusal_reason` (`seldon/core/dispatch.py:3474` to `:3512`) names c8, c12, c7, c16, c4, c5, c10, c11, c13,
  c15, c17 and c18. It has no branch for c2. `_refusal_lines` (`seldon/commands/dispatch.py:2465`) prints a
  candidate's line only when that function returns a reason.

## 2. What it cost

- Factory's tick reads a pass with candidates, a slot free and no reason as an idle slot with an unnamed holder. It
  raised `idle_slot:unnamed` for seldon three times on 2026-12-08 (episodes from 16:46:35Z, 19:34:14Z and
  22:14:45Z), each while nothing in seldon was ready, and each was read as ended by a Desktop thread when that
  thread registered the next task.
- Two check-ins (factory OODA-342 and OODA-343) each spent an addendum working out by hand what the unnamed holder
  was. OODA-343 read the 10:57Z pass as an exclusive candidate waiting behind a running task; the record shows a
  `precedes` edge.
- Factory is changing its own reading so the event store names the predecessor (the fix task DIAG-020 filed in
  factory, Part B). That reads round the gap; it does not put the reason in the pass, in
  `.seldon/dispatch_last_pass.json` or in `seldon go`.

## 3. What factory asks

Whether a candidate held only by c2 should print its line, with the predecessor and that predecessor's state, or
should not be counted as a candidate. Either answer lets a reader of one pass tell "nothing is ready" from "something
is ready and did not launch".

One more observation, for seldon's use and asking nothing: while an exclusive task runs in place the pass lease is
held, no pass finishes, and `.seldon/dispatch_last_pass.json` stays at the pass before the launch. A reader of the
last pass sees no holder for the length of that session (median 1.39 h over 65 sessions in these 14 days).

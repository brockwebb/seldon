# AD-036 ADDENDUM 25: an answering session stops only with its consumer section

**Date:** 2026-12-03. **Status:** Accepted. Decided by SEL-124
(`cc_tasks/2026-12-03_SEL-124_sel112s_sel113s_and_sel115s_returns_are_filed_and_an_answering_session_cannot_stop_without_its_for_consumer_section.md`
Part B), filed by factory OODA-230 on SEL-112's block `return_unfiled (merged)`.
**Amends:** AD-036-R16 (an answer files its own return). **Reads, does not amend:** AD-036-R17 as amended by AD-036
ADDENDUM 24 (when the filings close), SEL-052's `**Nothing to build:**` header, FRICTION-002 Part C and SEL-052 Part B
(the Stop gate and its dirt check), SEL-083's `held_remedy` for `return_unfiled`.
**Code:** `seldon/core/returns.py` (`section_refusal`, `answering_section`, `PROTOCOL_LINE`; `write_return` now refuses
through `section_refusal`), `seldon/core/stations.py` (`answers_section_reading`, `stop_gate`).
**Tests:** `tests/test_sel124_answering_session_stops_with_its_consumer_section.py`.

## 1. Why

A task that answers a filing carries `**Answers:**`, and its RESULT holds a `## For <consumer>` section that the
return is written from. Until now the first reader of that section was the dispatcher's merged finish, which runs
after the session has ended. A RESULT with no such section, or one with no body, was merged, and the finish then
blocked the task `return_unfiled (merged)`. The merge stood, and a redrive would have launched work that was already
merged. Five instances in two days:

- seldon SEL-106 (`b39a338d`), landed by SEL-117;
- seldon SEL-112 (`d0cedd1b`), SEL-113 (`a0f91444`) and SEL-115 (`c22be401`), landed by SEL-124 Part A;
- squiddy SQ-180, which squiddy's own check-in lands.

SEL-124 ADDENDUM 01 added a sixth, seldon SEL-116 (`6852ac41`), also landed by SEL-124 Part A. Two of the task files
were written by factory's check-in and two by SEL-105, so the cause is not one filer's wording. The cause is that
nothing read the section while the session that could write it was still running.

## 2. Prior art

- Poka-yoke and source inspection (Shingo, *Zero Quality Control: Source Inspection and the Poka-yoke System*,
  1986). A defect is checked where it is made, by the step that makes it, not by a later inspection that can only
  reject the result. The Stop gate is the station where the session's work is made. The merged finish is a later
  inspection that can only block.
- Claude Code's Stop hook used as a completion gate ("give Claude a pass/fail check"). This is FRICTION-002 Part C's
  prior art, `docs/research/2026-10-17_vendor_survey_codex_claude_code.html` section 1. SEL-052 Part B used the same
  reasoning for the dirt check: the session that left a path removes it, rather than a person after the merge
  refused it.
- One reader for one judgment. The gate calls the same functions the finish calls, so the two cannot disagree:
  `resolve_all`, `consumer_names` and `consumer_section`, then the refusals of `section_refusal`.

## 3. Ruling

AD-036-R16 is amended (record `seldon:AD-036-R16`, an amend event). Amendment 25.1:

- **The check.** The Stop gate refuses the end of a dispatched session when four things hold:
  - its task carries an `**Answers:**` header;
  - its RESULT exists in the session's tree;
  - that RESULT has no `## For <consumer>` section that `write_return` would accept;
  - the session is under the token ceiling.

  `write_return` does not accept a section when there is none, when it has no body, when it sets a header the writer
  owns, or when its `**Nothing to build:**` header carries no reason.
- **The rules it runs under.** The refusal is a failure like a failing check. It has the same ceiling and the same
  `no_progress` rules, and it is recorded on the `stop_gate` record as `answers_section`. Its message names the
  section, the consumer and the protocol line (`docs/conventions/dispatched_session_protocol.md`, "The RESULT's
  section").
- **When it does not apply.** The check does not apply to a task with no `**Answers:**` header. It also does not
  apply to a RESULT that is not written yet: whatever requires the RESULT judges that case.
- **When it cannot run.** If the Answers header does not resolve, or the graph cannot be read, the check is recorded
  `unrunnable` with its error and never holds the session. This is the Stop gate's rule for any check that could not
  run. The merged finish still judges the section.
- **What does not change.** How the merged finish blocks is unchanged. `write_return` refuses through
  `section_refusal`, the function the gate uses, with the same causes as before. Its refusal of a `**Nothing to
  build:**` header with no reason now comes before a number is allocated. A `returns.headers` value from the
  config is still judged where it was.

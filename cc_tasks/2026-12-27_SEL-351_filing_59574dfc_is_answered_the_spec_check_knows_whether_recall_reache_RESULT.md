# RESULT: SEL-351, factory's answer on recall is applied: LESSON-004 is retired, and the two-minute limit has a task

**Date:** 2026-12-27. **Outcome:** done, Part A. **Returns:** factory:79cc9d8c (FAC-707)

**LESSON-004 is retired, not widened.** FAC-707 pointed out that it reaches only seldon's sessions and describes an old refusal. I reread the logs of all 93 refused sessions, and nothing it warns of is refused any more. Giving it to every repository would have spread advice that is out of date.

**The two-minute limit on shell calls is not changed here.** It is filed as SEL-353, which tests the setting before choosing a value.

Recall used: seldon:LESSON-004

**Failure class:** none (a return: another repository's answer applied)

## What was done with each point

| Point in the answer | What seldon did |
|---|---|
| Spec check, flowsheet, lessons and dispositions, failure-repeat rate | Nothing to build. Factory carries the first two, keeps the third as two things and does not carry the fourth |
| How a coordinator thread gets its guidance | Nothing to build. Two of the three hooks are still missing from his settings, and FAC-707's RESULT has the line to run |
| 1. LESSON-004's scope and text | Retired (`seldon decision deprecate`) |
| 2. The two-minute limit | Filed as SEL-353 |
| 3. The 30-second limit on the context manager's call | Left as it is. The slow part is factory's to fix, as FAC-707 says, and it had not filed that |

## Why LESSON-004 is retired

- **All 99 refusals are one kind:** git run in the task's own primary checkout or another of its worktrees. The lesson warns of compound git commands, heredocs and `cd` chains.
- **Sessions are already told what is still true.** The launch prompt says git aimed at the primary is refused, and the refusal says what to run instead.
- **Few repeat it:** 4 of the 93 sessions were refused again, with no push.

After the merge, seldon's sessions are given two lessons, LESSON-002 and LESSON-003. To undo this, record the lesson again with `seldon decision lesson`.

## The two-minute limit

277 of 346 timed-out calls had set no limit and stopped at the default, in 197 sessions. The logs I read do not show whether those calls would have finished with more time. 44 other calls had set more than two minutes and still ran out. A higher default would reach every repository's sessions, so it needs the test first.

Evidence for both: `docs/evidence/sel351/readings.md`.

## Filed

- **SEL-353** (`af51c70e`): a dispatched session's shell calls get a default time limit chosen from what they need. Factory's DN-029 waits on its answer, set or not.

## Checked

- `seldon decision check`: clean after the retirement.
- Seven test files on the register, lessons and prior art: 109 passed. The whole suite was not run, and neither was `seldon verify`; no code changed.
- The context manager's tool was refused to this session, because the task's Network header says none. The work did not need it.

## Files outside Touches

- `docs/decisions/register/pending/`: the retirement's record.
- `cc_tasks/2026-12-27_SEL-353_a_dispatched_sessions_shell_calls_get_a_default_time_limit_chosen_from_what_they_need.md`: the new task.

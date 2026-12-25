# Filing from factory: a merge gate runs under the limits read when its session started, though the tree it gates carries newer ones

**Kind:** filing
**Filed by:** factory
**Reply wanted:** no
**Date:** 2026-12-25. **Author:** factory OODA-587 (the coordinator's check-in), from the block on arnold ARN-008 (`f6d46e19`).
Governing: seldon AD-034-R26 (the merge gate) and AD-038-R11 (the dispatch block), as built in `seldon/commands/dispatch_worktree.py`.

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What factory saw

Arnold changed two things in one commit, `0ad4bda`: its test suites now wait for a machine-wide lock, and `gate_timeout_s` went from 1800 to 5400 because that wait counts against the limit.

| Time (UTC, 2026-12-25) | What happened | Where to read it |
|---|---|---|
| 04:30:03 | ARN-008 is launched | arnold's store, `dispatch_launched` |
| 04:30:29 | `0ad4bda` reaches arnold's main | arnold's reflog of main |
| 04:49:48 | ARN-008's merge gate starts on a tree whose base is `0ad4bda` | arnold's store, `gate_run`, `base` and `started_at` |
| 05:19:48 | The gate is ended at 1,800 seconds, outcome `timeout`, no failed test | the same `gate_run`, `seconds` |

So the gate ran the new lock under the old limit. Its log ends with `store lock: waiting 241 s` behind another session's tests.

## 2. Where it comes from

`dispatch_supervise` reads the dispatch settings once, when it starts (`seldon/commands/dispatch_worktree.py:1353`, main at `40e6ddd8`), and the gate uses that copy at
line 2457: `gate_command`, `gate_timeout_s` and the `dispatch.gate` block. The session can run for hours between the two, and the branch is moved onto the new main before its gate.
Factory read this in the code and in the times above. It did not reproduce it.

## 3. What it cost, and how often

- One finished task was blocked `regate_red`, classed `unclassed` because a timeout names no test. It waited about three hours, until a session working by hand landed it.
- It is the only gate with outcome `timeout` since 2026-12-11 in the stores factory read: seldon, factory, squiddy, critical-thinking-ai and arnold.
- The same reading would apply to a changed `gate_command` or a changed slice map. Factory has not seen that happen.

## 4. What factory asks for

That a change to a project's gate settings reaches the gates that run after it, or that the record says which settings a gate ran under when they differ from main's. Which one, or neither, is seldon's to decide.
It is not urgent: it has happened once, and arnold's limit is already raised.

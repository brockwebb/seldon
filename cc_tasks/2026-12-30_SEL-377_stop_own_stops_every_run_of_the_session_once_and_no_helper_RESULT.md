# RESULT: SEL-377, stop-own stops every run of the session, once, and no helper

**Date:** 2026-12-30. **Outcome:** done, Part A. No addendum. F-04, F-05 and F-06 of REVIEW-029 are fixed.

1. **A run whose child has a cleaned environment is now stopped.** Before, `stop-own` said "nothing was running" and the run went on.
2. **A process whose parent has ended is signalled once and listed once.**
3. **A PID that is one of the CLI's helpers is refused by name.** So is a PID that `stop-own` itself runs under.
4. **What was left alone is named.** "Nothing was running" is printed only when nothing was found and nothing was spared.

Recall used: seldon:AD-034-R81, seldon:2026-12-28_SEL-364_a_session_s_end_names_the_runs_it_leaves_and_one_command_stops_a_sessi_RESULT

**Failure class:** none (no class holds seldon/core/own_processes.py) | seen before: first | cause: a helper was known by the mark its environment lacks, and a process was compared by its whole row, parent included | change: removes the cause

## How a run is told from a helper now

- **A run** carries the mark of a Bash call (`CLAUDE_PID`), or one of its parents does, or a member of its group does.
- **That stays true when its parents end.** The process that waits on the session looks every 10 s and now saves it, as `from_call` in its
  list. An older list, without that field, still reads.
- **A helper** is in the CLI's own group; or it has no such origin and its environment, shown without the mark, holds the session's id or
  it is the CLI's own child. Its children and its group go with it. On this machine each real helper I could read holds the id (two sessions looked at).
- **A process that shows neither the id nor the mark** was given a cleaned environment by somebody, so it is a run.

## Decided here

- **The PID of a run in the caller's own shell call is stopped,** because it was named. Without a PID that call is still left alone, or
  `stop-own | tail` would cut off its own output. The help says both.
- **The help now says "the process group of its own shell call".** That is what the code always did: a run given a group of its own in the
  same call is stopped.

## What it still misses

- A child that keeps the session's id, loses `CLAUDE_PID`, has a group of its own, and whose parents ended between two looks. It looks
  exactly like a helper. It is left alone, and named.
- A helper that the CLI starts through a shell of macOS's own, in a group of its own, with a cleaned environment, would be taken for a
  run. None was seen.
- The saved origin is written only once a repository's dispatcher runs a release that holds this.

## Evidence

| Check | Result |
|---|---|
| The three queued tests before the code | 3 failed |
| The new file, now 8 tests, on the old code | 6 failed, 2 passed (one is the control for "nothing was running"; the other is the run in the same call, stopped by its PID, which already worked) |
| The new file on the new code | 8 passed |
| 20 test files: the gate's plan of 18, and the two others that name this code | all pass |
| From inside this session: a run with a cleaned child, then `stop-own` in a later call | both stopped; the CLI's git reader and MCP server left and named |

The whole suite was not run; the merge gate selects for this change. The gate's plan says main was already red on
`tests/test_sel063_part_a.py` (scheduled run `1e98b836`); its 10 tests pass on this branch.

**The number to watch:** a `stop-own` that says "none" or "nothing was running" while a run of the session goes on. Expected: 0. It would
show as a run in the finish's `left_running` after a session had called `stop-own`.

**Files outside Touches:** `docs/conventions/dispatched_session_protocol.md`, one sentence, to match the help.

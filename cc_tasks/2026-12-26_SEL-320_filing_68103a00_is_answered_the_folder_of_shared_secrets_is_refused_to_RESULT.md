# RESULT: SEL-320, the folders of shared secrets are refused to every dispatched session, in every project

No dispatched session, in any project, can now name or search `~/.secrets` or `~/.config/factory` in a tool call. No project has to write anything
down for that. A session that only writes about the folder pays one refused call, and the refusal tells it what works.

**Task:** `cc_tasks/2026-12-26_SEL-320_filing_68103a00_is_answered_the_folder_of_shared_secrets_is_refused_to.md` (no addenda). **Date:** 2026-12-26.

Recall used: seldon:AD-038-R44, seldon:AD-038-R45, seldon:LESSON-004

## What it costs

I fed five days of recorded calls to the guard (35,160 calls, 840 transcripts). For `~/.secrets` it would have refused 71:

| What the call did | Calls |
|---|---:|
| Read the file | 7 |
| Listed the folder | 6 |
| Searched the whole disk or home directory | 10 |
| Only wrote the folder's name | 32 |
| Was misread by the guard | 16 |

- **Two thirds stop nothing**, so the refusal now says what to do: use the Write or Edit tool, search for the name without its `~/`, or start the
  search lower. The first two are tried by a test.
- **It happened here too.** The guard refused my first draft of this RESULT, a heredoc that named the board's secrets folder. The Write tool took it.
- **No session needs the default switched off**, so there is no key for it.
- **A pass waits longer once per release:** 64 more planted calls, about 45 seconds at a load of 34. They run two at a time, which halved it.

The count is in `docs/evidence/shared_secrets_folder/replay.md`.

## What changed

- **The list** is one file, `seldon/core/guard_defaults.yaml`. A project's own list adds to it. A broken or empty file is refused when the
  configuration loads.
- **The folder of short-term keys is in it too.** Only factory's tools use it, and the four calls refused for that folder alone were factory's.
- **The refusal** says whether seldon's list or the project's named the folder.
- **The planted request** tries both folders in every project, whether or not they exist. A changed list changes the limits' fingerprint, so each
  project tries it before its next launch (tested).
- **The ruling:** AD-038 ADDENDUM 36 amends AD-038-R44. The number 35 in the task was taken. R44's words that the guard is not a wall are kept.

## Every registered repository

I loaded all eleven dispatch blocks through the new code, read only. All eleven load, and all refuse both folders.

- **seldon, squiddy, aacps-ai-policy, critical-thinking-ai and factory** also refuse the board's own secrets folder, as before.
- **hazbrief-mcp, ai-readiness-kg, icsp_notebook, arnold, red-green-button and slosh-pipe** refuse the two folders and nothing more.

## For factory

**Exclusive:** no
**Touches:** seldon.yaml, CLAUDE.md
**Needs seldon:** SEL-320 (the guard's default list)

This answers filing `68103a00`.

- **What is refused now:** `~/.secrets` and `~/.config/factory`, to every dispatched session in every project. It holds from the first seldon release
  that contains SEL-320's merge, as each project's pass moves to it.
- **Please drop `~/.config/factory` from `dispatch.guard.deny_paths` in `seldon.yaml`**, and the `guard` block with it, since that is its only entry.
  The limits stay the same, so nothing is tried again.
- **`CLAUDE.md` line 46** says the folder is refused by `seldon.yaml` `dispatch.guard`. It is now seldon's own list.
- `tests/test_fac144_api_key_place.py` reads the guard's folders through seldon's `guard_paths`, which holds the default. I read it and did not run it.

## Files outside Touches

- `seldon/core/guard_defaults.yaml`: the list itself.
- `seldon/commands/dispatch.py`: `try_limits`, which only tests call, now goes through the sessions port as a pass does. Without this, several test
  files would each start 64 more processes per try. Their slowest tests took about 300 seconds that way.
- `tests/test_sel062_part_a.py` and `tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py`: their default is a folder of their own,
  so the real probe stays affordable.
- `tests/test_a_session_stops_only_what_it_started.py`: it asserted that a project with no list guards nothing.
- `tests/test_a_finish_names_the_addenda_its_session_was_not_given.py` and `tests/test_a_tasks_scratch_goes_when_its_task_ends.py`: they asked for the
  real probe and assert nothing about it. On the stand-in the first one's two slow tests take 27 and 11 seconds; they had taken over 300.
- `tests/test_dispatch_serial_transcript.py` and its fixture: re-recorded, and equal to the one before once the guard's rows are removed.
- `seldon/core/dispatch.py` is in Touches and needed no change.

## Still open

- **The guard misreads 16 of the 71 calls**, such as `grep -r /Users/brock docs`, where the pattern is taken for a folder. That was already so in
  projects with a guarded path, and now applies in all. I left it: narrowing the guard is a change with its own risk, and nobody asked for it here.
- **Six projects do not refuse the board's secrets folder**, because they declare no board. The filing did not ask about it.

## Tests

- **Red first:** 5 failures and 13 errors on the old code (`docs/evidence/shared_secrets_folder/red.txt`).
- **The acceptance check:** 39 passed. It took 15 minutes with the machine's load between 30 and 70; four real-probe tests are nearly all of it.
- **The other files that touch the guard, its controls or the launch line,** the ones the gate plan selects among them: all pass, in the 22 files
  I ran. One failed at first, the test that asserted an empty guard, and is corrected.
- **Not run:** the whole suite, and the eight other files the gate plan names as over its budget. That is the merge gate's.
- `seldon decision check` is clean, and the prior-art check of the addendum passes.

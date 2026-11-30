# SEL-074 ADDENDUM 03: parked after its second merge red; round three replays the round-two branch only once SEL-078 has merged

**Author:** the factory coordinator, OODA-118 (`factory/cc_tasks/2026-11-30_OODA-118_the_coordinators_check_in_found_5_changes_that_need_judgment.md`), 2026-11-30. Written from SEL-074's block (`merge_blocked`, exit 0, 2026-11-30T14:38Z), its second merge red.
**Amends:** how a third round starts, and when. The task's Parts and Acceptance lists are unchanged; nothing is redone.

## What happened

Round two (ADDENDUM 02) replayed the work onto `049253d` on kept branch `worktree-wild-humming-teapot` (tip
`ff53c50`, "union_merge red 1 of 5 (main_kept_moving), the known intermittent"). The merge gate
(`logs/dispatch/2026-11-29_SEL-074_..._fc26.gate.log`, 09:38) again ended `1 failed, 4184 passed, 8 skipped`, the one
failure again `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`
(`{'a': 'blocked'} != {'a': 'completed'}`, merge reason `main_kept_moving`).

A task red from the merge gate twice is parked on its kept branch, not driven a third time (factory F-027 item 2). Its
reds are the intermittent's, not this branch's (round two: 1 of 5 alone), and the intermittent's cause is SEL-078
(`dec54b2d`), already filed and already ordered ahead of this task. So SEL-074 waits on SEL-078; it is not driven
until SEL-078 has merged.

## How round three starts (only after SEL-078 merged)

1. Check SEL-078 merged: `seldon task show dec54b2d` says `completed`. If not, write the RESULT's round-three section
   saying so and end without a commit of work.
2. Note this branch's tip: `git rev-parse HEAD`.
3. `git reset --hard worktree-wild-humming-teapot`
4. `git rebase <the tip noted in step 2>`. If it stops in any file, that is a finding: `git rebase --abort`,
   `git reset --hard <the tip noted in step 2>`, write the RESULT's round-three section naming the file and commit,
   and end.
5. Run the formerly failing test alone five times, as ADDENDUM 02 step 4 says, and record each summary line with its
   `uptime` load average.
6. Do not redo either Part, and do not run any `seldon return` or `seldon cc file` again (FAC-132 and AP-12 are filed).

## The added work

1. Add a short "Round three" section at the top of the RESULT: the replayed tip, step 5's five lines.
2. Run the task's acceptance checks, then `seldon dispatch part-complete` for each Part.

If this round's merge gate is red again on the same test after SEL-078 merged, the fix did not hold: the next
check-in files that against SEL-078's RESULT, not a fourth round here.

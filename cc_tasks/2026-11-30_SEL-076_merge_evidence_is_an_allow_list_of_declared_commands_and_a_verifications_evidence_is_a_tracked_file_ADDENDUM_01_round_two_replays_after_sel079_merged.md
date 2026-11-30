# SEL-076 ADDENDUM 01: round two replays the kept branch once SEL-079 has merged

**Author:** the factory coordinator, OODA-123 (`factory/cc_tasks/2026-11-30_OODA-123_the_coordinators_check_in_found_5_changes_that_need_judgment.md`), 2026-11-30. Written from SEL-076's block (`merge_blocked`, exit 0, 2026-11-30T17:25:17Z), its first merge red. Form copied from SEL-074 ADDENDUM 03.
**Amends:** how round two starts, and when. The task's Parts and Acceptance lists are unchanged; nothing is redone.

## What happened

The session finished both Parts on kept branch `worktree-woolly-stargazing-matsumoto` (stop gate passed
16:33:39Z). The merge gate (`logs/dispatch/2026-11-30_SEL-076_merge_evidence_is_an_allow_list_of_declared_commands_and_a_verifications_evidence_is_a_tracked_file.gate.log`,
16:33Z) ended `1 failed, 4331 passed, 8 skipped in 3087.18s`. The one failure is
`tests/test_dispatch_parallel.py::test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge`, line 101,
`AssertionError: timed out; states {'a': 'completed', 'b': 'completed'}`: both test tasks had merged and completed;
the test's wait gave up first. That is the load failure SEL-079 (`5320cbf4`) was filed for, citing this very gate
log; SEL-079 waits on SEL-078 (`dec54b2d`, in progress).

This is SEL-076's first red, so it is replayed, not parked (factory F-027 item 2 parks at two). Driving it before
SEL-079 lands would spend another 51-minute gate on the same intermittent, so the coordinator ordered SEL-079 ahead of
this task (`seldon task precede 5320cbf4 68107b7d`) and redrove it; the dispatcher launches it only after SEL-079.

## How round two starts

1. Check SEL-079 merged: `seldon task show 5320cbf4` says `completed`. If not, write the RESULT's round-two section
   saying so and end without a commit of work.
2. Note this branch's tip: `git rev-parse HEAD`.
3. `git reset --hard worktree-woolly-stargazing-matsumoto`
4. `git rebase <the tip noted in step 2>`. If it stops in any file, that is a finding: `git rebase --abort`,
   `git reset --hard <the tip noted in step 2>`, write the RESULT's round-two section naming the file and commit, and
   end.
5. Run the formerly failing test alone five times
   (`python -m pytest tests/test_dispatch_parallel.py::test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge -q -p no:cacheprovider`)
   and record each summary line with its `uptime` load average.
6. Do not redo either Part.

## The added work

1. Add a short "Round two" section at the top of the RESULT: the replayed tip, step 5's five lines.
2. Run the task's acceptance checks, then `seldon dispatch part-complete` for each Part.

If this round's merge gate is red again on the same test after SEL-079 merged, the fix did not hold: the next
check-in files that against SEL-079's RESULT, and this task is parked on its kept branch (F-027 item 2).

# REVIEW-003 ADDENDUM 01: round two replays the kept branch and re-runs the merge gate, whose one red was the known intermittent `main_kept_moving` test

**Author:** the factory coordinator, OODA-095 (`factory/cc_tasks/2026-11-30_OODA-095_the_coordinators_check_in_found_2_changes_that_need_judgment.md`), 2026-11-30. Written from REVIEW-003 round one's block (`merge_blocked`, exit 0; `.seldon/dispatch_held.json` `rings: 1`; its first merge red).
**Amends:** how the round starts. The task's Parts and Acceptance lists are unchanged; nothing is redone.

## What happened (read from the dispatcher's log and the merge gate's log)

Round one finished Parts A and B and wrote its RESULT on kept branch `worktree-shimmering-soaring-snowglobe` (tip
`5ce9f24a`). Its own full suite passed on the branch (4,042 passed, 8 skipped). It fixed F-05 in
`seldon/commands/dispatch_worktree.py` (the lease drops `session_pgid` once the session exits; commits `bda03ef` red
test, `105448d` fix) and queued the other findings to SEL-072 and SEL-073.

The merge gate (`logs/dispatch/2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c.gate.log`)
ended `1 failed, 4041 passed, 8 skipped`. The one failure was
`tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`: task `a` ended `blocked` with merge
reason `main_kept_moving` (3 attempts) while task `b` merged. This test has failed that way before: SEL-047 saw it
fail 2 of 20 runs alone (SEL-048), and `docs/evidence/sel055/README.md` line 25 lists it as a known intermittent failure.

F-05 changed the dispatcher code that this test drives, so round two checks that the red is the known intermittent
instead of assuming it. The working assumption until then is that it is the intermittent: its reason is
`main_kept_moving`, and F-05 touches only the lease's `session_pgid` field, not the merge's retry.

## How round two starts

Do not redo either Part. Before any commit of your own:

1. Note this branch's tip: `git rev-parse HEAD`.
2. `git reset --hard worktree-shimmering-soaring-snowglobe`
3. `git rebase <the tip noted in step 1>`. If it stops in any file, that is a finding: `git rebase --abort`,
   `git reset --hard <the tip noted in step 1>`, write the RESULT's round-two section naming the file and the commit,
   and end.
4. Run the failed test by itself five times, with the Neo4j settings the suite uses (the linked `.env`):
   `python -m dotenv run -- env PYTHONPATH=. python -m pytest "tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid" -q -p no:cacheprovider`
   For each run, record the summary line and the load average from `uptime`.
5. Judge it:
   - At most one red in five, each with merge reason `main_kept_moving`: this is the known intermittent at its known
     rate. Record that and continue; the merge gate re-runs.
   - Two or more reds, or any red with a different reason: this branch may have made it worse. Run the same five
     times in a temporary `git worktree add` of `main`, then remove that worktree. If main does no better, record
     both counts and continue. If main is clearly better, record both counts, end without a fix, and say so in the
     RESULT; the next check-in files the cause.

## The added work

1. Add a short "Round two" section at the top of the RESULT: the replayed tip, step 4's five lines, and step 5's
   judgement.
2. Run the task's acceptance checks, then `seldon dispatch part-complete` for each Part.

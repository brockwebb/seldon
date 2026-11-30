# SEL-074 ADDENDUM 02: round two replays the kept branch and re-runs the merge gate, whose one red was the known intermittent `main_kept_moving` test

**Author:** the factory coordinator, OODA-117 (`factory/cc_tasks/2026-11-30_OODA-117_the_coordinators_check_in_found_4_changes_that_need_judgment.md`), 2026-11-30. Written from SEL-074's block (`merge_blocked`, reason `regate_red`, exit 0; Issue `8e4bea1e`; its first merge red). Follows the REVIEW-003 ADDENDUM 01 precedent (OODA-095), whose round two landed.
**Amends:** how the round starts. The task's Parts and Acceptance lists are unchanged; nothing is redone.

## What happened (read from the dispatcher's log and the merge gate's log)

Round one finished Parts A and B and wrote its RESULT on kept branch `worktree-proud-imagining-lake` (tip
`c60ae5fe`). Its own full suite passed on the branch (4,185 passed, 8 skipped, 0 failed). It also filed its returns
(factory FAC-132 among them); those are done and must not be filed again.

The merge gate (`logs/dispatch/2026-11-29_SEL-074_five_open_filings_are_answered_a_return_that_answers_two_the_held_ring_the_dashboards_other_protected_paths_and_fc26.gate.log`,
full tier) ended `1 failed, 4184 passed, 8 skipped`. The one failure was
`tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`: task `a` ended `blocked` with merge
reason `main_kept_moving` while task `b` merged. This is the known intermittent (SEL-048: 2 of 20 alone;
`docs/evidence/sel055/README.md` line 25; Issue `88c9f4d8`, still open; REVIEW-003's merge red of 2026-11-29; SEL-070
and SEL-072 saw it too).

SEL-074 changed `seldon/core/dispatch.py`, which this test drives, so round two checks that the red is the known
intermittent instead of assuming it.

## How round two starts

Do not redo either Part, and do not run any `seldon return` or `seldon cc file` again. Before any commit of your own:

1. Note this branch's tip: `git rev-parse HEAD`.
2. `git reset --hard worktree-proud-imagining-lake`
3. `git rebase <the tip noted in step 1>`. If it stops in any file, that is a finding: `git rebase --abort`,
   `git reset --hard <the tip noted in step 1>`, write the RESULT's round-two section naming the file and the commit,
   and end.
4. Run the failed test by itself five times, with the Neo4j settings the suite uses (the linked `.env`):
   `python -m dotenv run -- env PYTHONPATH=. python -m pytest "tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid" -q -p no:cacheprovider`
   For each run, record the summary line and the load average from `uptime`.
5. Judge it:
   - At most one red in five, each with merge reason `main_kept_moving`: the known intermittent at its known rate.
     Record that and continue; the merge gate re-runs.
   - Two or more reds, or any red with a different reason: this branch may have made it worse. Run the same five
     times in a temporary `git worktree add` of `main`, then remove that worktree. If main does no better, record both
     counts and continue. If main is clearly better, record both counts, end without a fix, and say so in the RESULT;
     the next check-in files the cause.

## The added work

1. Add a short "Round two" section at the top of the RESULT: the replayed tip, step 4's five lines, and step 5's
   judgement.
2. Run the task's acceptance checks, then `seldon dispatch part-complete` for each Part.

The intermittent's cause is filed to seldon separately by the same check-in; this round does not fix it.

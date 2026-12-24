# SEL-290: a failed record ends no session, a refused claim spends no trial, and a dead supervisor's tree goes

**Status:** proposed
**Author:** REVIEW-018 (a dispatched session that did not write the reviewed code), 2026-12-24, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87
**Found in:** seldon:docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/review.md#F-02
**Failure class:** none (the lookup of holder_gone found no class; seldon/commands/dispatch.py and seldon/commands/dispatch_worktree.py returned only a candidate group) | seen before: first | cause: a step that only keeps a record, or comes before the last refusal, is treated as the act itself (record: docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/findings.yaml F-02 to F-04) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R68 (AD-034 ADDENDUM 48: a task's scratch and tree go with it); AD-037-R30 (a dead supervisor's task); AD-038-R56 (the usage limit's one trial, as amended by SEL-273); AD-037-R6 (the holder's inspection).
**Prior art:** release what was acquired on every path that does not use it, and acquire last (the reservation taken after the last check); a supervisor whose bookkeeping cannot fail its child (Armstrong 2003). It departs from neither.
**Spend:** est. 600k tokens. Basis: three findings, each one small change with a red test first, at SEL-279's estimate for the same count.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py, seldon/commands/dispatch_lane.py, seldon/core/usage_limit.py, tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py, docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/findings.yaml` (F-02, F-03 and F-04) and `reviewer.md` beside it, whose line numbers are at seldon
`0f209f89`; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: three steps of a launch and its end

Write each red test in `tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py`, run it red, then fix.

1. F-02: `holder_inspector`, `recorded_inspector` and the lane's `beside` each write a record from inside `_run`'s wait with
   nothing around the write. When that write fails (a `StoreLockTimeout` after 300 s, a full disk), the exception leaves
   the wait, and since REVIEW-017 F-04 `_run` then ends the session: a healthy paid session dies because a line about it
   could not be written. Make the inspection callback total in one place, where `_run` calls it: a failure is said on
   stderr, the wait goes on, and the next tick inspects again. Keep `_end_unwaited` for a failure of the wait itself.
   Tests: an inspection that fails, whose own error record fails too, leaves the session to finish with its `EXIT=` line;
   a reap returned by a later tick still ends the session; REVIEW-017's F-04 tests pass unchanged.
2. F-03: `_usage_limit_claimed` takes the machine's one trial, and `_claim` can refuse after it (a stop file, a state that
   moved, `StateMoved`). Nothing launches and every repository waits another interval (3,600 s). `last_pass` also says
   `launched`. Give the trial back when the claim that followed it launched nothing (only while it is this process's and
   bound to no session, under the record's lock), at all three launch paths and for the build beside a lane task, and
   write `launched` only for a pass that launched.
   Tests: with a limit in force and its trial due, a claim refused by a stop file leaves the trial due for the next
   repository, serial and parallel, and the pass's outcome is not `launched`; a trial bound to a session is never given
   back.
3. F-04: a parallel or lane supervisor holds `dispatch_worktree_named` in memory until its finish, so when it dies the
   record is never written. `_end_dead_holder` writes a finish that names the tree and no `worktree_kept`. Neither sweep
   then reads the tree, and its scratch folder stays with it. Two such trees are on disk in seldon today. Have
   `_end_dead_holder` record the kept tree as every other unmerged finish does, and have `sweep_stale_kept` also read a
   tree that only an unlanded `dispatch_finished` names, under the rules it already applies to a tree with no record
   (nothing modified, nothing untracked, no commit beyond main, no process in it).
   Tests: a real supervisor killed after its session's `init`, then a pass, the task ended, and another pass: the tree and
   the scratch folder are gone; the same tree with one untracked file stays and says why. List the two trees' readings
   with the sweep's dry run in the RESULT; remove neither by hand.
4. Run the tests the changes touch.
5. Set the rows of F-02, F-03 and F-04 in `docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/findings.yaml` to `disposition: fixed` with their `test:` (or `rejected` or `wont_fix` with
   `evidence:`), keep their `task:`, and re-run `/opt/anaconda3/bin/python
   /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py -q -p no:cacheprovider` passes.

**This task may not:** let a session run with no process waiting on it, launch past a stop file or a refused usage limit,
remove a tree that holds work, or edit a file in another repository.

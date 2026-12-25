All three REVIEW-018 findings (F-02, F-03, F-04) are fixed, each with tests that failed first. All four cases ADDENDUM 01
named were real, and each has a test.

# RESULT: SEL-290, a failed record ends no session, a refused claim spends no trial, and a dead supervisor's tree goes

**Task:** `cc_tasks/2026-12-24_SEL-290_a_failed_record_ends_no_session_a_refused_claim_spends_no_trial_and_a_dead_supervisors_tree_goes.md`, with ADDENDUM 01. **Date:** 2026-12-25.

Recall used: seldon:AD-038-R56, seldon:AD-034-R68

## What changed

| Finding | Before | Now |
|---|---|---|
| F-02 | An inspection whose own record could not be written ended the healthy session it was watching | `_run` calls the inspection through one total step (`_in_the_wait`). The failure goes to stderr, the wait goes on, and the next tick inspects again |
| F-03 | A claim refused after the usage-limit trial was taken spent it, and every repository waited another 3,600 s. The pass said `launched` | The trial is given back and is due at once (`usage_limit.give_back_trial`). `launched` is written only once a claim is made |
| F-04 | A dead parallel or lane supervisor's tree was on no record a sweep reads, so the tree and its scratch folder stayed | Its finish writes `worktree_kept`. The sweep also reads a tree that only an unlanded finish names |

**F-02.** The step also covers the record of a reap. That record failing used to lose the finish of a session already ended.
`_end_unwaited` is unchanged for a failure of the wait itself.

**F-03.**
- There is one rule, in `_unclaimed`, which both launchers use: a claim that launched nothing gives the trial back, and
  the next round asks the gate and claims again. The trial is no longer carried between rounds.
- Only this process's own claim, with no session bound to it, is undone. `last_trial_at` is put back too.
- A pass whose claims were all refused now records `nothing_launched`, an outcome that already existed.
- A parallel pass that launched in one round and nothing in the next still says `launched`. It used to say
  `nothing_eligible`.

**F-04.** A tree kept because its holder died goes only when it is empty: nothing modified, nothing untracked, no commit
beyond main, no process in it. For other kept trees, an ended task's untracked files are still named and removed with the
tree (AD-034-R54). I made dead holders stricter because the task requires a tree with one untracked file to stay.

## One case where the trial is still spent

A launch that fails after its claim succeeded (`launch_failed`) keeps the trial spent for one interval. AD-038 ADDENDUM 28
rules that for a launch that fails before its first record, so that it is not retried on every pass. The pass no longer
says `launched` for it.

## The two trees on disk

Both sweeps were run dry on the primary checkout with this code. They would remove nothing. Both trees are now read, and
both stay because they hold commits main does not have:

| Tree | Task | Reading |
|---|---|---|
| `sprightly-noodling-leaf` | SEL-204, `holder_gone` 2026-12-09, now completed | stays: 6 commits beyond main |
| `serialized-forging-koala` | SEL-205, `holder_gone` 2026-12-09, now completed | stays: 1 commit beyond main |

No sweep will ever remove these two while their branches hold those commits. Neither was touched.

## Tests

- **Red first:** 34 of 37 cases failed on the base code. The other three are controls that already held
  (`docs/reviews/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87/red_before_fix_sel290.txt`).
- **Acceptance check:** 37 passed.
- **Related test files:** 62 files that use the changed code: 1,003 passed, 1 skipped, 1 failed. The failure,
  `tests/test_dispatch_parallel_held.py::test_every_dispatch_block_in_the_portfolio_is_held_at_one`, also fails on main
  without this change. It reads the live configuration of the other repositories: factory and critical-thinking-ai run
  `max_parallel: 2` with no accepted AD-037-R9 record naming them. I left it, because the fix is a record or a setting
  in those repositories, and I filed nothing for it.
- **The whole suite was not run.** The merge gate selects its own.

## Review record

F-02, F-03 and F-04 are `fixed` with their tests in `findings.yaml`. `review_findings.py issues` updated 3 Issues with 0
failures, `check` is OK, and it re-rendered the table in `review.md`.

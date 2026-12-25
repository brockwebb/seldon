# RESULT: SEL-309, seldon runs two tasks at once from this merge, and only one of them changes its code

- **Runs beside a fix from now on:** a diagnosis, a review, a release move, a record. The first likely pair is one fix with DIAG-014, DIAG-015 or REVIEW-020.
- **Still runs one after the other:** two tasks that change code under `seldon/`.
- **A gap remains.** The dispatcher holds two tasks apart only when they name the same file. I tied together the six code tasks open today by hand. A code task filed later is not tied until SEL-310 puts the rule in the planner.
- **The baseline, at one lane:** last 7 days: 40 launch(es), wait median 2.3 h, p80 10.1 h, 0 over 24 h; 38 merged, 9 merge-blocked (19% of finishes).
- **That bar is easy to pass.** All 9 blocks came at whole-suite merge gates. The 11 merges after the last of those had none.
- **It is not working if:** more than 19% of finishes are blocked, two code tasks run at once, or a block is caused by the other lane. SEL-311 reads this on 1 January. The count stays at two until he says otherwise.
- **Needs him:** nothing.
- **Where to look:** `docs/evidence/second_lane/opt_in.md`

---

**Date:** 2026-12-25. **Task:** 17be7d02. **Session:** dispatched, worktree `jaunty-fluttering-candle`, claude-opus-5-6. Part A is done. No addendum exists.

Recall used: seldon:2026-12-07_SEL-181_the_parallel_opt_in_reader_names_seldon_from_a_worktree_then_seldon_opts_into_two_lanes_as_sel179_prepared_RESULT, seldon:2026-12-18_SEL-265_seldon_returns_to_one_lane_by_sel_181_opt_in_s_return_rule_RESULT, seldon:AD-037-R9, seldon:LESSON-004

**Failure class:** none (a setting he asked for)

## Did whole-suite gates cause the blocks last time?

Partly. Of the 12 blocks of 9 to 16 December, 8 came at a whole-suite gate, but only 5 were tests that failed once and then passed alone. The rest were two faults in the branch, two of main's, two register refusals and one conflict. Without those 5 the share was 0.080, still above that record's bar of 0.0748. None was shown to come from the second lane.

SEL-293 and SEL-294 did end that kind of gate: the store holds no whole-suite merge gate after 2026-12-24T22:29Z.

## What changed

- **Record:** `seldon:SEL-309-OPT-IN`, accepted, operator-stated, pending its number at the merge. It departs from AD-037-R9 on one point, as factory's F-083 does: a worse week is reported and filed, and does not return seldon to one.
- **`seldon.yaml`:** `dispatch.max_parallel: 2`, its comment rewritten.
- **Other places that stated the count:** `README.md`, the paragraph on the standing dispatcher. It is outside Touches. I found no other.
- **Test:** `tests/test_a_second_lane_is_open.py`, the setting, the record and the planner.
- **Edges:** 12 of kind `writes`, listed in `docs/evidence/second_lane/writes_edges.txt`. They are already in the graph. The other 3 pairs share a file.

## Filed

- **SEL-311** (`67532fb3`): the reading, held to 2027-01-01.
- **SEL-310** (`4f09800c`): the planner rule. The task did not ask for this filing; step 4 asks for a rule that no code holds.

## One statement in the task is not true of seldon

"Do not write three: the dispatcher would run one." Seldon has two earlier readings on record, more than seven days apart, so its reader sets no limit (`qc.parallel_cap` gives None) and three would run three. Only the record and the comment hold it at two.

## Checked

- Both acceptance checks pass. Seldon's reader says opted in, with no finding. `seldon decision check`: clean.
- The new test and `test_sel171`: 33 passed. Files that read the setting: `test_sel113`, `test_sel075`, `test_sel083`, `test_sel086_part_a` passed; `test_sel073_part_b` failed on my first README wording, and its two README tests pass on the final one. The whole suite was not run.
- **Red before this task:** `test_every_dispatch_block_in_the_portfolio_is_held_at_one` names three other projects whose records are in their own registers. It does not name seldon. SEL-300 is filed for it, and this branch's planned merge gate does not select it.
- **The first stop gate was red on one test of 352**, `test_a_slot_the_new_order_frees_is_filled_beside_what_launched`. Its log shows both tasks merged and completed: the helper gave up at 90 s, with the machine's load near 100. It passes alone and does not read this setting. I raised that ceiling to 300 s in `tests/test_sel097_writes_edge_dispatch.py` (outside Touches). Four other test files carry the same 90 s and are unchanged: `test_sel096_store_placement`, `test_sel098_optimistic_launch`, `test_sel103_cut_over`, `test_the_context_managers_thin_callers_in_seldon`. With two lanes the load can rise, so watch these.
- **Not yet seen:** two seldon tasks running at once. That starts with the first pass after this merge.

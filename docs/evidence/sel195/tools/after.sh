#!/bin/bash
# SEL-195, after the branch commit: one run at a time, in this order.
# 1. Rule breaks RB1..RB3 on the base and on the branch: in-process files plus plan item 5's whole-pass tests.
# 2. The branch's call sites: WB1, WB3b and WB4 on the branch, over the tests that caught them on the base.
# 3. SEL-169 seeds (the R5 set) each alone on the branch, over the kept whole-pass tests and the rule file.
# 4. Timing: the branch's touched files, then the base's again (two base runs show the instrument's noise).
cd /tmp/sel195
run() {  # tar label break args...
  local tar=$1 label=$2 b=$3; shift 3
  rm -rf brk/$label
  python breaks.py $tar $b $label "$@" 2>/dev/null
  while ! grep -q '^EXIT=' out/$label.log 2>/dev/null; do sleep 5; done
}
P=tests/test_dispatch_parallel.py
ITEM5_BASE="$P::test_main_moving_under_the_write_set_reruns_the_gate $P::test_a_duplicate_event_id_in_a_union_file_is_merge_blocked $P::test_a_busy_shared_ledger_does_not_cost_a_merge_attempt"
KEPT="$P::test_main_moving_under_the_write_set_reruns_the_gate $P::test_a_duplicate_event_id_in_a_union_file_is_merge_blocked"
UNIT=tests/test_worktree_shared_state.py
for b in RB1_union_counted_in_overlap RB2_shared_paths_not_housekeeping RB3_duplicates_ignored; do
  run base.tar "${b%%_*}_base" $b -n 4 $UNIT $ITEM5_BASE
  run branch.tar "${b%%_*}_branch" $b -n 4 tests/test_merge_decision.py $UNIT $KEPT
done
run branch.tar wb1_branch WB1_regate_skipped -n 3 $P::test_main_moving_under_the_write_set_reruns_the_gate
run branch.tar wb3b_branch WB3b_union_never_checked -n 3 $P::test_a_duplicate_event_id_in_a_union_file_is_merge_blocked
run branch.tar wb4_branch WB4_housekeeping_never -n 5 $(cat files_hk.txt)
for s in "S04:seldon/core/dispatch.py:read_stuck_state" "S13:seldon/commands/hooks.py:hooks_pre_commit" \
         "S14:seldon/commands/hooks.py:hooks_commit_msg" "S15:seldon/commands/hooks.py:hooks_prepare_commit_msg" \
         "S21:tests/dispatch_scaffold.py:install_commit_gate" "S01:seldon/core/adopt.py:_kit_dir" \
         "S02:seldon/core/completion_gate.py:merged_finish" "S03:seldon/core/decisions.py:number_register" \
         "S08:seldon/core/lane.py:review_project_premises"; do
  run branch.tar "seed_${s%%:*}" "SEED:$s" -n 3 tests/test_merge_decision.py $KEPT
done
run branch.tar branch_timing NONE -n 4 $P tests/test_disp003_regate.py tests/test_merge_decision.py
run base.tar base_timing2 NONE -n 4 $P tests/test_disp003_regate.py
echo DONE > out/after.done

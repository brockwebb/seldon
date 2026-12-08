#!/bin/bash
# Rule breaks RB1..RB5 (+ NONE), on the base archive and on the branch archive, one run at a time.
# Each run: the in-process files, plus the scaffold tests of plan item 4 that exist in that tree.
cd /tmp/sel193
IP="tests/test_dispatch_concurrency.py tests/test_finished_work_lands_first.py tests/test_sel098_kept_hold.py tests/test_sel098_optimistic_launch.py"
DESEL="--deselect tests/test_sel098_kept_hold.py::test_a_merge_meeting_a_held_path_waits_then_proceeds_and_records_the_lapse --deselect tests/test_sel098_kept_hold.py::test_a_waiting_merge_proceeds_as_soon_as_the_holder_ends --deselect tests/test_sel098_optimistic_launch.py::test_two_undeclared_tasks_launch_together_under_optimistic_and_both_merge --deselect tests/test_sel098_optimistic_launch.py::test_the_same_two_tasks_under_declared_run_one_at_a_time --deselect tests/test_sel098_optimistic_launch.py::test_under_optimistic_a_writes_edge_still_holds_two_undeclared_tasks_apart"
BASE_SCAF="tests/test_dispatch_parallel.py::test_overlapping_tasks_serialize tests/test_dispatch_parallel.py::test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones"
BRANCH_SCAF="$BASE_SCAF"
for b in RB1_touches_overlap_empty RB2_exclusive_holds_nothing RB3_fifo_ignores_first RB4_finished_first_no_kept RB5_redrive_first_empty; do
  for side in base branch; do
    tar=/tmp/sel193/base.tar; scaf="$BASE_SCAF"
    [ $side = branch ] && tar=${BRANCH_TAR:-/tmp/sel193/branch1.tar} && scaf="$BRANCH_SCAF"
    label="${b%%_*}_$side"
    rm -rf /tmp/sel193/brk/$label
    python /tmp/sel193/breaks.py $tar $b $label -n 4 $IP $scaf $DESEL 2>/dev/null
    while ! grep -q '^EXIT=' /tmp/sel193/out/$label.log 2>/dev/null; do sleep 5; done
  done
done
echo DONE > /tmp/sel193/out/rb_all.done

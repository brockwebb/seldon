#!/bin/bash
# After rb_all: SEL-169 seeds S04, S13, S14, S15, S21, each alone, on the branch, over the kept whole-pass tests of
# plan item 4; then the branch's timing run of the three files (the base run's shape).
while [ ! -f /tmp/sel193/out/rb_all.done ]; do sleep 10; done
cd /tmp/sel193
KEPT="tests/test_dispatch_parallel.py::test_overlapping_tasks_serialize tests/test_dispatch_parallel.py::test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones tests/test_sel098_kept_hold.py::test_the_holders_redrive_goes_first_among_launches"
for s in "S04:seldon/core/dispatch.py:read_stuck_state" "S13:seldon/commands/hooks.py:hooks_pre_commit" "S14:seldon/commands/hooks.py:hooks_commit_msg" "S15:seldon/commands/hooks.py:hooks_prepare_commit_msg" "S21:tests/dispatch_scaffold.py:install_commit_gate"; do
  label="seed_${s%%:*}"
  rm -rf /tmp/sel193/brk/$label
  python /tmp/sel193/breaks.py /tmp/sel193/branch2.tar "SEED:$s" $label -n 3 $KEPT 2>/dev/null
  while ! grep -q '^EXIT=' /tmp/sel193/out/$label.log 2>/dev/null; do sleep 5; done
done
rm -rf /tmp/sel193/brk/branch_timing
python /tmp/sel193/breaks.py /tmp/sel193/branch2.tar NONE branch_timing -n 4 tests/test_dispatch_parallel.py tests/test_sel098_kept_hold.py tests/test_dispatch_concurrency.py 2>/dev/null
while ! grep -q '^EXIT=' /tmp/sel193/out/branch_timing.log 2>/dev/null; do sleep 5; done
rm -rf /tmp/sel193/brk/base_timing2
python /tmp/sel193/breaks.py /tmp/sel193/base.tar NONE base_timing2 -n 4 tests/test_dispatch_parallel.py tests/test_sel098_kept_hold.py tests/test_dispatch_concurrency.py 2>/dev/null
while ! grep -q '^EXIT=' /tmp/sel193/out/base_timing2.log 2>/dev/null; do sleep 5; done
echo DONE > /tmp/sel193/out/seeds_all.done

#!/bin/bash
# SEL-195: the wiring breaks WB1..WB4 on the base archive, one run at a time, each over the files that reach `_merge`
# and name its claim (lists written by reach_files.py into /tmp/sel195/files_*.txt).
cd /tmp/sel195
run() {  # label break files...
  local label=$1 b=$2; shift 2
  rm -rf /tmp/sel195/brk/$label
  python /tmp/sel195/breaks.py /tmp/sel195/base.tar $b $label -n 5 "$@" 2>/dev/null
  while ! grep -q '^EXIT=' /tmp/sel195/out/$label.log 2>/dev/null; do sleep 5; done
}
run wb3 WB3_union_unchecked $(cat files_union.txt)
run wb4 WB4_housekeeping_never $(cat files_hk.txt)
run wb1 WB1_regate_skipped $(cat files_regate.txt)
run wb2 WB2_regate_red_ignored $(cat files_regate.txt)
echo DONE > /tmp/sel195/out/wb_all.done

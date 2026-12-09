#!/bin/bash
# SEL-196: write hand_made_breaks.txt from the JUnits in data/junit. Run from the worktree root.
J=docs/evidence/sel196/data/junit
R=docs/evidence/sel196/tools/breaks_report.py
{
  echo "# SEL-196 hand-made breaks and seeds: each run's failing tests (tools/breaks_report.py over data/junit/)"
  echo "# Breaks are defined in tools/breaks.py (BREAKS on the base, BRANCH_BREAKS on the branch); files by tools/launch.sh key:"
  echo "#   base: record = test_sel024_gate_record, test_gate_record_computed_limit, test_sel076_part_a;"
  echo "#         nodecl = test_dispatch_serial_transcript + test_sel024::test_no_declaration_merges_as_today;"
  echo "#   branch: recrule = record + test_gate_record_rule; transcript = test_dispatch_serial_transcript;"
  echo "#   seeds (branch): allrule = recrule + test_dispatch_serial_transcript. NONE_* are the timing runs (all + rule file)."
  echo "# 'in-process' = a test that runs no merge round; 'pass' = one that does. '(no log)': the run logs stayed in /tmp/sel196/out; the JUnit is the record."
  echo
  echo "######## BASE"
  python $R $J NONE_base WB1_refusal_ignored_base WB1b_refusal_ignored_both_sites_base WB2_after_on_old_tip_base \
    WB3_fail_line_not_committed_base WB4_no_huddle_base WB5_record_key_always_base WB6_undeclared_refused_base \
    WB7_load_skips_parse_base WB8_lease_recheck_never_blocks_base RB1_oldest_decides_base RB2_housekeeping_ignored_base \
    RB3_unrunnable_last_unrecorded_base RB4_after_unchecked_base RB5_deferred_dropped_base
  echo "######## BRANCH"
  python $R $J NONE_branch WB1_refusal_ignored_branch WB1b_refusal_ignored_both_sites_branch WB2_after_on_old_tip_branch \
    WB3_fail_line_not_committed_branch WB4_no_huddle_branch WB5_record_key_always_branch WB6_undeclared_refused_branch \
    WB8_lease_recheck_never_blocks_branch RB1_oldest_decides_branch RB2_housekeeping_ignored_branch \
    RB3_unrunnable_last_unrecorded_branch RB4_after_unchecked_branch RB5_deferred_dropped_branch
  echo "######## SEEDS on the branch, each alone. test_sel076_part_a's corpus tests are left out of the lists below:"
  echo "######## every seed that breaks a scaffold commit fails all of them, and they are not this seam's tests."
  python $R $J S04_branch S06_branch S11_branch S17_branch S21_branch S13_branch S14_branch S15_branch \
    | grep -v "test_sel076_part_a::"
} > docs/evidence/sel196/hand_made_breaks.txt
wc -l docs/evidence/sel196/hand_made_breaks.txt

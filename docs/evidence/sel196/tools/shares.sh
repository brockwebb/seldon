#!/bin/bash
# SEL-196: the selection shares before and after, into data/selection_share.txt. Run from the worktree root.
J=$SELDON_PRIMARY_CHECKOUT/logs/dispatch/2026-12-07_SEL-186_the_merge_gate_is_switched_to_a_short_run_of_1000_unit_seconds_for_the_migration_from_the_replays_own_numbers.gate.20261208T051248Z-709dcb81.p17978.junit.xml
R=$SELDON_PRIMARY_CHECKOUT/state/reach_table.json.gz
T=docs/evidence/sel196/tools/rule_share.py
D=docs/evidence/sel196/data
{
  echo "## before (nothing retired or moved)"
  python $T $R $J
  echo "## after (data/retired.txt taken out, data/moved.txt at 0.05 s each)"
  python $T $R $J $D/retired.txt $D/moved.txt
  echo "## _ensure_record and GR.coverage, by docs/evidence/sel183/tools/reach_share.py"
  python docs/evidence/sel183/tools/reach_share.py $R $J seldon/commands/dispatch_worktree.py _ensure_record
  python docs/evidence/sel183/tools/reach_share.py $R $J seldon/core/gate_record.py coverage
} > $D/selection_share.txt
cat $D/selection_share.txt

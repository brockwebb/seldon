#!/bin/bash
# SEL-195: selection shares before and after, from SEL-186's whole-suite gate JUnit and the recorded reach table.
# Usage (from the worktree root): bash docs/evidence/sel195/tools/shares.sh > docs/evidence/sel195/data/selection_share.txt
J=/Users/brock/GitHub/seldon/logs/dispatch/2026-12-07_SEL-186_the_merge_gate_is_switched_to_a_short_run_of_1000_unit_seconds_for_the_migration_from_the_replays_own_numbers.gate.20261208T051248Z-709dcb81.p17978.junit.xml
RT=/Users/brock/GitHub/seldon/state/reach_table.json.gz
echo "## before (nothing retired)"
python docs/evidence/sel195/tools/rule_share.py $RT $J
echo "## after (data/retired.txt taken out)"
python docs/evidence/sel195/tools/rule_share.py $RT $J docs/evidence/sel195/data/retired.txt
echo "## _merge, by docs/evidence/sel183/tools/reach_share.py"
python docs/evidence/sel183/tools/reach_share.py $RT $J seldon/commands/dispatch_worktree.py _merge docs/evidence/sel195/data/retired.txt

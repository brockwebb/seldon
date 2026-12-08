#!/bin/bash
# SEL-188R: rebuild every derived file of this evidence from the inputs, in order.
# Usage: bash tools/rebuild.sh <worktree> <primary checkout> <first-pass chunk dir>
# Inputs: data/tests.json (tools/inventory.py), data/blind_*.tsv, data/full_*.tsv, data/adj_*.tsv (the subagents'
# readings), data/reach_table_copy_38a53fb0.json.gz, SEL-186's JUnit in <primary>/logs/dispatch/, and
# docs/evidence/sel163/data/seeds_judged.json.
set -euo pipefail
WT="$1"; PRIMARY="$2"; CHUNKS="$3"
EV="$WT/docs/evidence/sel188"
cd "$EV"
JUNIT=$(ls "$PRIMARY"/logs/dispatch/*SEL-186*051248Z*junit.xml)
python3 tools/compare.py "$CHUNKS" data > data/compare.json
python3 tools/merge_blind.py "$CHUNKS" data > data/blind_merged.json
python3 tools/build_all.py data ../sel183 "$CHUNKS" > data/all.json
python3 tools/cite_check.py "$WT" data/all.json > data/cite_check.json
python3 tools/size.py data "$JUNIT" ../sel163/data/seeds_judged.json > data/size.json
python3 tools/check_report.py data "$CHUNKS" > data/check_report.json
python3 tools/gen_docs.py .
python3 tools/gen_plan.py . > data/plan_items.md
# plan_extension.md is the hand-written head (data/plan_extension_head.md) followed by the generated items
cat data/plan_extension_head.md data/plan_items.md > plan_extension.md
echo "EXIT=0"

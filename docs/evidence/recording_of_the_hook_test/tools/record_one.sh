#!/bin/sh
# SEL-288: record the hook test's file in a scratch clone and try to make a table of its row.
# usage: record_one.sh <tree> <out>
# The recorder is the tree's own. The primary checkout is named only so the unit command finds its .env.
UNIT=tests/test_a_helper_that_runs_no_project_code_does_not_spoil_a_recording.py
cd /tmp || exit 2
PYTHONPATH="$1" python -m seldon.core.gate_reach record "$1" "$2" --env-primary "$SELDON_PRIMARY_CHECKOUT" \
  --table "$2/table.json.gz" --no-carry --only "$UNIT"
echo "EXIT $?"

#!/bin/sh
# SEL-280: record named units of a scratch clone. usage: record_units.sh <recorder seldon root> <tree> <out> <unit>...
# The recorder (driver and hook) is the seldon at the first argument; the tree under test is the second, which also
# stands for the primary checkout, so nothing is written to the real one.
# EXTRA (environment) holds further options, such as "--table <path> --no-carry".
SRC="$1"; TREE="$2"; OUT="$3"; shift 3
cd /tmp || exit 2
PYTHONPATH="$SRC" python -m seldon.core.gate_reach record "$TREE" "$OUT" --env-primary "$TREE" $EXTRA --only "$@"
echo "EXIT $?"

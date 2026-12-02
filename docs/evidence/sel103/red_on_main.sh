#!/bin/sh
# SEL-103 Part A step 2: run the cut-over test against main's code (red proof).
set -e
WT=$(git rev-parse --show-toplevel)   # run from the task branch's checkout
OUT=${TMPDIR:-/tmp}/sel103_main
rm -rf "$OUT"
mkdir -p "$OUT"
cd "$WT"
MAIN=$(git rev-parse main)
git archive "$MAIN" | tar -x -C "$OUT"
cp "$WT/tests/test_sel103_cut_over.py" "$OUT/tests/"
cp "$WT/.env" "$OUT/.env" 2>/dev/null || cp "$SELDON_PRIMARY_CHECKOUT/.env" "$OUT/.env"
cd "$OUT"
echo "main $MAIN"
PYTHONPATH="$OUT" python -m dotenv -f .env run -- python -m pytest tests/test_sel103_cut_over.py -q -p no:cacheprovider 2>&1 | tail -80
# (the pytest summary line is the reading; `$?` here would be tail's status)

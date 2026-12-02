#!/bin/sh
# SEL-096 Part B step 3: run the placement test against main's code (red proof).
set -e
WT=$(git rev-parse --show-toplevel)   # run from the task branch's checkout
OUT=${TMPDIR:-/tmp}/sel096_main
rm -rf "$OUT"
mkdir -p "$OUT"
cd "$WT"
MAIN=$(git rev-parse main)
git archive "$MAIN" | tar -x -C "$OUT"
cp "$WT/tests/test_sel096_store_placement.py" "$OUT/tests/"
cp "$WT/tests/dispatch_scaffold.py" "$OUT/tests/"
cp "$WT/.env" "$OUT/.env" 2>/dev/null || cp "$SELDON_PRIMARY_CHECKOUT/.env" "$OUT/.env"
cd "$OUT"
echo "main $MAIN"
PYTHONPATH="$OUT" python -m dotenv -f .env run -- python -m pytest tests/test_sel096_store_placement.py -q -p no:cacheprovider -x 2>&1 | tail -60
# (the pytest summary line is the reading; `$?` here would be tail's status)

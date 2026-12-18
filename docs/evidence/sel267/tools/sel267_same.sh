#!/bin/sh
# SEL-267 step 3: re-record a sample of seldon's test files with the recorder before (d0cb5524) and after (this branch),
# over one fixed tree (a clone at d0cb5524), and write both tables for comparison.
set -eu
WT=/Users/brock/GitHub/seldon/.claude/worktrees/sparkling-growing-quill
BASE=d0cb5524
W=/tmp/sel267
UNITS="$1"
rm -rf "$W"
mkdir -p "$W"
git clone -q --no-hardlinks "$WT" "$W/tree"
git -C "$W/tree" checkout -q "$BASE"
cd "$W"
for side in before after; do
  if [ "$side" = before ]; then SRC="$W/tree"; else SRC="$WT"; fi
  PYTHONPATH="$SRC" python -c "import seldon.core.gate_reach as g; print('$side recorder', g.__file__)"
  # shellcheck disable=SC2086
  PYTHONPATH="$SRC" python -m seldon.core.gate_reach record "$W/tree" "$W/out_$side" --table "$W/table_$side.json.gz" \
    --env-primary "$SELDON_PRIMARY_CHECKOUT" --only $UNITS > "$W/$side.log" 2>&1
  echo "$side exit $?"
  tail -2 "$W/$side.log"
done
echo EXIT 0

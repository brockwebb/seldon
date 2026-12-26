set -u
C="$TMPDIR/SEL-324_squiddy"
SQ="$(dirname "$SELDON_PRIMARY_CHECKOUT")/squiddy"
df -g "$TMPDIR" | tail -1
git clone -q --no-checkout "$SQ" "$C" && git -C "$C" checkout -q --detach f1c1a88db6a9c1365af1e8034cfc810a916014c6 || exit 9
export REPLAY_TMPDIR="$(getconf DARWIN_USER_TEMP_DIR)SEL-324_replay"
mkdir -p "$REPLAY_TMPDIR"
export REPLAY_RELEASE="$1"
for w in declared undeclared; do
  PYTHONPATH="$2" python "$TMPDIR/replay.py" $w "$C" "$TMPDIR" > "$TMPDIR/replay_$w.json"
  echo "$w EXIT=$?"
  git -C "$C" status --short | head
done
rm -rf "$C" "$REPLAY_TMPDIR"
echo DONE

#!/bin/bash
# SEL-176 Part B step 3: replay the SEL-171 case (release c73a75ec against main at b576053e) in a throwaway clone.
# Arm "before": release c73a75ec as it was. Arm "after": c73a75ec with this branch's seldon/ change applied.
# Everything is under /tmp/sel176_replay: the clone (no origin), its releases home, its registered list.
# The clone's notify is replaced by `true` (no banner reaches the operator) and its registered list names the clone
# alone (the other repositories' smoke passed at the real 02:59Z promotion, and the primary checkout now carries
# SEL-175's key, which b576053e refuses). Neither edit touches `dispatch.gate.coverage_map`, the value under test.
set -u
WT="$1"          # this worktree (for the patch helper's PYTHONPATH)
PRIMARY="$2"     # the primary checkout (clone source and .env)
MAIN="${CASE_MAIN:-b576053e}"   # the merge whose seldon.yaml the running release cannot read
RUN="${CASE_RUN:-c73a75ec}"     # the release that was running
R="${CASE_DIR:-/tmp/sel176_replay}"
OUT="$R/replay_log.txt"
[ -d "$R" ] && chmod -R u+w "$R"
rm -rf "$R"
mkdir -p "$R"
# The block names siblings beside the primary (`../squiddy` for standing_band_ref, `../factory` for the lane
# check and the hive): the same checkouts are linked beside the clone, read as they are by the real pass.
for sib in squiddy factory arnold ai-readiness-kg icsp_notebook workbench; do
  [ -e "$(dirname "$PRIMARY")/$sib" ] && ln -s "$(dirname "$PRIMARY")/$sib" "$R/$sib"
done
: > "$OUT"
log() { echo "$*" | tee -a "$OUT"; }

git clone -q --shared "$PRIMARY" "$R/seldon"
cd "$R/seldon" || exit 9
git remote remove origin
# The store is `refs/seldon/events` (AD-040, placement common_dir); a clone does not carry it unless fetched.
git fetch -q "$PRIMARY" 'refs/seldon/*:refs/seldon/*'
STARTED=$(date -u +%Y-%m-%dT%H:%M:%S)
git checkout -q -B main "$MAIN"
git checkout -q -b sel176-fix-on-run "$RUN"
git apply --3way /tmp/sel176_fix.patch || { log "PATCH FAILED"; exit 9; }
git -c core.hooksPath=/dev/null -c user.name=replay -c user.email=replay@localhost commit -q -am "replay: $RUN with SEL-176's seldon/ change"
FIX=$(git rev-parse HEAD)
git checkout -q main
log "clone main: $(git rev-parse HEAD)   fix commit ($RUN + SEL-176): $FIX"
log "newest package commit on main: $(git log -1 --format=%H main -- seldon pyproject.toml)"

cat > "$R/portfolio.yaml" <<EOF
portfolio:
  repositories:
    seldon: $R/seldon
EOF
python - "$R" <<'PY'
import re, sys
from pathlib import Path
r = Path(sys.argv[1])
p = r / "seldon" / "seldon.yaml"
s = p.read_text()
s = s.replace("internal_roots_from: ../factory/seldon.yaml#portfolio.repositories",
              f"internal_roots_from: {r}/portfolio.yaml#portfolio.repositories")
s = re.sub(r"  notify: >-\n(    .*\n)+", "  notify: 'true'\n", s, count=1)
p.write_text(s)
PY
log "clone seldon.yaml edits (diff against $MAIN):"
git diff --stat | tee -a "$OUT"
cp "$PRIMARY/.env" "$R/seldon/.env"

export SELDON_RELEASES_HOME="$R/releases"
unset SELDON_RELEASE SELDON_RELEASE_PINNED PYTHONPATH
PYTHONPATH="$WT" python - "$R/seldon" "$SELDON_RELEASES_HOME" "$RUN" "$FIX" <<'PY' | tee -a "$OUT"
import subprocess, sys
from pathlib import Path
from seldon import release as REL
clone, home = Path(sys.argv[1]), Path(sys.argv[2])
for ref in sys.argv[3:]:
    sha = subprocess.run(["git", "-C", str(clone), "rev-parse", ref], capture_output=True, text=True).stdout.strip()
    print("built", REL.build(clone, sha, home))
c73 = subprocess.run(["git", "-C", str(clone), "rev-parse", sys.argv[3]], capture_output=True, text=True).stdout.strip()
print("promoted", REL.promote(home, c73))
PY

pass_once() {   # $1 = label; runs the console script as launchd does, from the clone
  local t0 t1 rc
  t0=$(date -u +%H:%M:%SZ)
  python -m dotenv -f .env run -- seldon dispatch once > "$R/pass_$1.txt" 2>&1
  rc=$?
  t1=$(date -u +%H:%M:%SZ)
  log "pass $1: start $t0 end $t1 rc=$rc current=$(basename "$(readlink "$SELDON_RELEASES_HOME/current")" | cut -c1-12)"
  grep -E "release|DispatchConfigError|cannot read|AD-037-R32" "$R/pass_$1.txt" | tail -6 | sed 's/^/    /' | tee -a "$OUT"
}

log "=== arm BEFORE: current = $RUN as it was (3 passes)"
pass_once before_1
pass_once before_2
pass_once before_3

log "=== arm AFTER: current = $FIX ($RUN + SEL-176)"
PYTHONPATH="$WT" python -c "import sys; from pathlib import Path; from seldon import release as REL; print('promoted', REL.promote(Path(sys.argv[1]), sys.argv[2]))" "$SELDON_RELEASES_HOME" "$FIX" | tee -a "$OUT"
pass_once after_1
log "=== the pass after: the console script on current, \`dispatch status\` (reads the same block with the same loader; a real pass would act on the graph)"
python -m dotenv -f .env run -- seldon dispatch status > "$R/pass_after_2_status.txt" 2>&1
src=$?
log "status under current=$(basename "$(readlink "$SELDON_RELEASES_HOME/current")" | cut -c1-12): rc=$src"
grep -E "DispatchConfigError|release" "$R/pass_after_2_status.txt" | head -5 | sed 's/^/    /' | tee -a "$OUT"
head -3 "$R/pass_after_2_status.txt" | sed 's/^/    /' | tee -a "$OUT"
log "=== the clone's records of this replay"
python -m dotenv -f .env run -- python -P -c "
import sys; sys.path.insert(0, '$WT')
from pathlib import Path
from seldon.core.events import read_events
for e in read_events(Path('.')):
    if e['event_type'] in ('dispatch_config_unreadable', 'release_built', 'release_promoted', 'release_held') and e['timestamp'] >= '$STARTED':
        p = e['payload']; print(' ', e['event_type'], {k: p.get(k) for k in ('key', 'release', 'sha', 'from', 'to') if k in p})
" 2>&1 | tail -12 | tee -a "$OUT"
log "EXIT replay done"

#!/bin/bash
# SEL-305: the owed release trial of one consumer, under the current release and a launchd job's environment (a
# dispatched session's own SELDON_*, CLAUDE* and TMPDIR must not reach the consumer's tests).
#   run.sh <consumer root>
# Exit: 0 the trial passed or none is due, 1 it did not pass, 2 or 3 it did not start. Ends with an `EXIT=` line.
set -u
REPO="$1"
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HOME/.seldon/releases/current" && pwd -P)"
creds=()
for ENVF in "$REPO/.env" "$HOME/.wintermute/.env"; do        # NEO4J_* only, as scripts/jobs/seldon_dispatch.sh reads them
  [ ${#creds[@]} -gt 0 ] && break
  [ -f "$ENVF" ] || continue
  while IFS= read -r line; do
    case "$line" in
      NEO4J_*=*) v="${line#*=}"; v="${v%\"}"; v="${v#\"}"; v="${v%\'}"; v="${v#\'}"; creds+=("${line%%=*}=$v") ;;
    esac
  done < "$ENVF"
done
echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) | $REPO under $(basename "$ROOT")"
cd "$REPO" || exit 2
/usr/bin/env -i HOME="$HOME" USER="$USER" LOGNAME="$USER" SHELL="${SHELL:-/bin/zsh}" \
  TMPDIR="$(getconf DARWIN_USER_TEMP_DIR)" \
  PATH="/opt/anaconda3/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin" \
  PYTHONPATH="$ROOT" SELDON_RELEASE="$(basename "$ROOT")" SELDON_RELEASE_PINNED=1 \
  "${creds[@]}" /opt/anaconda3/bin/python -P "$HERE/run_owed_trial.py"
rc=$?
echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) | EXIT=$rc"
exit $rc

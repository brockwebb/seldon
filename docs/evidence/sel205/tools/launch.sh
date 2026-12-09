#!/bin/bash
# SEL-205: launch break runs over a tar, one after another in the background of this script's caller.
# usage: launch.sh <tar> <suffix> <files-key> <break ids...>
# files-key: finish = the finish set (prediction.md section 4); finishrule = finish + tests/test_finish_rule.py;
#            touched = test_dispatch_launch + the serial transcript (+ the rule file on the branch, if present).
tools=$(cd "$(dirname "$0")" && pwd -P)
tar=$1; suffix=$2; key=$3; shift 3
FIN="tests/test_dispatch_launch.py tests/test_dispatch_serial_transcript.py tests/test_friction002_worktree_only.py
tests/test_sel042_stopped_session_never_merges.py tests/test_friction002_stop_hook_gate.py
tests/test_sel040_interrupted_session_resumed.py tests/test_disp002_breaker.py tests/test_dispatch_model_receipt.py
tests/test_friction002_auto_mode.py tests/test_disp001_launch.py tests/test_dispatch_notify.py
tests/test_disp004r_cross_repo_push.py tests/test_sel065_seven_filings.py"
# test_sel065_seven_filings.py (1,212 s) is run only for its andon tests
K=(-k "andon or not test_sel065_seven_filings")
case $key in
  finish) files="$FIN";;
  finishrule) files="$FIN tests/test_finish_rule.py";;
  touched) K=(); files="tests/test_dispatch_launch.py tests/test_dispatch_serial_transcript.py";;
  touchedrule) K=(); files="tests/test_dispatch_launch.py tests/test_dispatch_serial_transcript.py tests/test_finish_rule.py";;
  rule) K=(); files="tests/test_finish_rule.py";;
  *) echo "unknown key $key"; exit 2;;
esac
for b in "$@"; do
  label="${b%%:*}_$suffix"
  [[ $b == SEED:* ]] && label="$(echo "$b" | cut -d: -f2)_$suffix"
  python "$tools/breaks.py" "$tar" "$b" "$label" -n 4 "${K[@]}" $files
done

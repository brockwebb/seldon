#!/bin/bash
# SEL-196: launch a group of break runs over a tar. usage: launch.sh <tar> <suffix> <files-key> <break ids...>
# files-key: record = the three files that reach the record step; nodecl = the serial transcript + the no-declaration
# test; all = record + the serial transcript; rule = the new rule-test file alone.
tools=$(cd "$(dirname "$0")" && pwd -P)
tar=$1; suffix=$2; key=$3; shift 3
REC="tests/test_sel024_gate_record.py tests/test_gate_record_computed_limit.py tests/test_sel076_part_a.py"
case $key in
  record) files="$REC";;
  nodecl) files="tests/test_dispatch_serial_transcript.py tests/test_sel024_gate_record.py::test_no_declaration_merges_as_today";;
  all) files="$REC tests/test_dispatch_serial_transcript.py";;
  allrule) files="$REC tests/test_dispatch_serial_transcript.py tests/test_gate_record_rule.py";;
  rule) files="tests/test_gate_record_rule.py";;
  recrule) files="$REC tests/test_gate_record_rule.py";;
  transcript) files="tests/test_dispatch_serial_transcript.py";;
  *) echo "unknown key $key"; exit 2;;
esac
for b in "$@"; do
  label="${b%%:*}_$suffix"
  [[ $b == SEED:* ]] && label="$(echo "$b" | cut -d: -f2)_$suffix"
  python "$tools/breaks.py" "$tar" "$b" "$label" -n 4 $files
done

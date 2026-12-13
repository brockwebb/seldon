#!/usr/bin/env bash
# SEL-245: SEL-242's share sample (the eleven whole-pass files of tree_state_split.txt) at six workers with
# count_plugin, into $1/share.{junit.xml,count.jsonl,txt}. Answers which files run the seven sites and their share.
set -u
dir="${1:?usage: run_share.sh OUTDIR}"
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$dir"
files="tests/test_dispatch_launch.py tests/test_dispatch_parallel.py tests/test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone.py tests/test_sel024_gate_record.py tests/test_sel040_interrupted_session_resumed.py tests/test_sel114_supervisor_lost.py tests/test_sel111_completion_reads_the_merged_launch.py tests/test_sel054_launch_path.py tests/test_a_serial_pass_launches_a_build_beside_its_check_in.py tests/test_dispatch_premises.py tests/test_sel043_environment_window.py"
echo "start $(date -u +%Y-%m-%dT%H:%M:%SZ) load { $(sysctl -n vm.loadavg) } files: $files" > "$dir/share.txt"
SEL245_COUNT_OUT="$dir/share.count.jsonl" PYTHONPATH="$here" \
  python -m dotenv -f .env run -- python -m pytest -q -p no:cacheprovider -p count_plugin -n 6 \
  --junitxml="$dir/share.junit.xml" $files 2>&1 | tail -1 >> "$dir/share.txt"
rc=$?
echo "end $(date -u +%Y-%m-%dT%H:%M:%SZ) load { $(sysctl -n vm.loadavg) }" >> "$dir/share.txt"
echo "EXIT $rc"

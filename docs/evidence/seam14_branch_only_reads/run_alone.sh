#!/usr/bin/env bash
# SEL-245: run one test file alone in its own serial pytest process (no xdist), with count_plugin loaded, writing its
# JUnit XML to $1/<stem>.<label>.junit.xml, its status counts to $1/<stem>.<label>.count.jsonl, and one line (file,
# label, UTC start, load average before and after, pytest's summary) to $1/runs.txt. SEL-243's run_alone.sh plus the
# plugin. Run from the worktree root.
set -u
dir="${1:?usage: run_alone.sh OUTDIR tests/test_x.py LABEL}"
file="${2:?test file}"
label="${3:?label}"
here="$(cd "$(dirname "$0")" && pwd)"
stem="$(basename "$file" .py)"
mkdir -p "$dir"
start="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
load0="$(sysctl -n vm.loadavg | awk '{print $2}')"
summary="$(SEL245_COUNT_OUT="$dir/$stem.$label.count.jsonl" PYTHONPATH="$here" \
  python -m dotenv -f .env run -- python -m pytest -q -p no:cacheprovider -p count_plugin \
  --junitxml="$dir/$stem.$label.junit.xml" "$file" 2>&1 | tail -1)"
rc=$?
load1="$(sysctl -n vm.loadavg | awk '{print $2}')"
echo "$stem $label $start load_before=$load0 load_after=$load1 | $summary" >> "$dir/runs.txt"
echo "EXIT $rc"

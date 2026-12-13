#!/usr/bin/env bash
# SEL-243 Part B step 4 (copied from SEL-242's run_alone.sh): run one test file alone in its own serial pytest process (no xdist), writing its JUnit XML to
# $1/<stem>.<label>.junit.xml and one line (file, label, UTC start, load average before and after, pytest's summary)
# to $1/runs.txt. SEL-240's run_alone.sh, per file, with the per-test seconds taken from JUnit (a piped
# `--durations` list came out truncated under nohup in this session; the JUnit is the record a gate keeps anyway).
# Run from the worktree root; call three times with labels run1..run3.
set -u
dir="${1:?usage: run_alone.sh OUTDIR tests/test_x.py LABEL}"
file="${2:?test file}"
label="${3:?label}"
stem="$(basename "$file" .py)"
mkdir -p "$dir"
start="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
load0="$(sysctl -n vm.loadavg | awk '{print $2}')"
summary="$(python -m dotenv -f .env run -- python -m pytest -q -p no:cacheprovider \
  --junitxml="$dir/$stem.$label.junit.xml" "$file" 2>&1 | tail -1)"
rc=$?
load1="$(sysctl -n vm.loadavg | awk '{print $2}')"
echo "$stem $label $start load_before=$load0 load_after=$load1 | $summary" >> "$dir/runs.txt"
echo "EXIT $rc"

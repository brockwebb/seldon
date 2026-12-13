#!/usr/bin/env bash
# SEL-239: run each of seam 11's five tests alone (a separate pytest process each), with the timing plugin, appending
# one JSON line per test to $1 and the --durations call line to $1.durations. Run from the worktree root; run it three
# times for the three runs recorded in base_three_runs.jsonl. SEL-238's run_alone.sh, with this seam's tests.
set -u
out="${1:?usage: run_alone.sh OUT.jsonl}"
tests=(
  "test_disabled_writes_no_event_and_launches_nothing"
  "test_a_stop_file_is_observed_once_per_appearance"
  "test_a_held_lease_is_refused_once_per_acquisition_and_not_once_per_pass"
  "test_the_refusal_names_the_acquisition_it_is_about"
  "test_a_second_acquisition_is_refused_again_because_the_condition_changed"
)
for t in "${tests[@]}"; do
  SEL239_MEASURE_OUT="$out" PYTHONPATH="$(pwd -P):$(pwd -P)/docs/evidence/seam11_standing_conditions" \
    python -m dotenv -f .env run -- python -m pytest -q -p measure_plugin -p no:cacheprovider --durations=0 \
    "tests/test_dispatch_launch.py::$t" 2>&1 | grep -E " call |passed|failed|error" >> "$out.durations"
done
echo "EXIT $?"

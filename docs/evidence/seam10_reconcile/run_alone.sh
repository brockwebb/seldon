#!/usr/bin/env bash
# SEL-238: run each of seam 10's five tests alone (a separate pytest process each), with the timing plugin, appending
# one JSON line per test to $1 and the --durations call line to $1.durations. Run from the worktree root; run it three
# times for the three runs recorded in base_three_runs.jsonl.
set -u
out="${1:?usage: run_alone.sh OUT.jsonl}"
tests=(
  "test_an_untracked_addendum_beside_a_registered_task_is_committed_with_it"
  "test_the_dispatcher_commits_nothing_else_that_is_lying_in_the_checkout"
  "test_a_registered_file_that_is_already_tracked_is_not_committed_again"
  "test_the_dispatcher_does_not_commit_into_a_checkout_a_claim_is_in_flight_in"
  "test_a_record_is_not_committed_while_a_claim_is_in_flight"
)
for t in "${tests[@]}"; do
  SEL238_MEASURE_OUT="$out" PYTHONPATH="$(pwd -P):$(pwd -P)/docs/evidence/seam10_reconcile" \
    python -m dotenv -f .env run -- python -m pytest -q -p measure_plugin -p no:cacheprovider --durations=0 \
    "tests/test_dispatch_launch.py::$t" 2>&1 | grep -E " call |passed|failed|error" >> "$out.durations"
done
echo "EXIT $?"

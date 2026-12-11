#!/usr/bin/env bash
# SEL-227: run each of the seam's five tests alone (a separate pytest process each), with the counting plugin, and
# append one JSON line per test to $1. Run from the worktree root.
set -u
out="${1:?usage: run_alone.sh OUT.jsonl}"
tests=(
  "tests/test_dispatch_launch.py::test_an_allowlist_task_is_launched_with_its_hosts"
  "tests/test_dispatch_launch.py::test_a_pass_with_nothing_eligible_writes_no_event"
  "tests/test_dispatch_launch.py::test_a_dirty_tree_refuses_the_candidate_names_the_paths_and_writes_no_event"
  "tests/test_dispatch_launch.py::test_status_renders_a_non_candidate_without_a_criteria_vector"
  "tests/test_dispatch_parallel.py::test_an_unparseable_declaration_refuses_with_the_grammar_and_status_shows_waits"
)
for t in "${tests[@]}"; do
  SEAM9_COUNT_OUT="$out" PYTHONPATH="docs/evidence/seam9_eligibility:." \
    python -m dotenv -f .env run -- python -m pytest -q -p count_evaluate_reads -p no:cacheprovider "$t" 2>&1 | tail -1
done
echo "EXIT $?"

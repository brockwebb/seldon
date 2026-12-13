#!/usr/bin/env bash
# SEL-240: run seam 12's two tests (rows 3 and 4 of docs/evidence/sel183/classification_launch.md) each alone, a
# separate pytest process each, appending pytest's --durations call line to $1. Run from the worktree root, three
# times for three runs. SEL-239's run_alone.sh without its timing plugin: this is a rule seam, so the seconds to
# predict are the tests' own call phases, not reads inside them.
set -u
out="${1:?usage: run_alone.sh OUT.txt [test-file] [test ...]}"
shift
file="${1:-tests/test_dispatch_launch.py}"
shift || true
if [ "$#" -gt 0 ]; then tests=("$@"); else tests=(
  "test_an_allowlist_task_is_launched_with_its_hosts"
  "test_a_none_task_never_inherits_an_allowlist"
); fi
for t in "${tests[@]}"; do
  python -m dotenv -f .env run -- python -m pytest -q -p no:cacheprovider --durations=0 \
    "$file::$t" 2>&1 | grep -E " call |passed|failed|error" >> "$out"
done
echo "EXIT $?"

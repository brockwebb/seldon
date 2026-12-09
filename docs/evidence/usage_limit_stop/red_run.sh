#!/bin/bash
# SEL-155 red run: main's code (HEAD of the task branch before any change) with only the test and its fixtures added.
set -u
WT=/Users/brock/GitHub/seldon/.claude/worktrees/robust-sprouting-sphinx
R=/tmp/sel155_red_main
rm -rf "$R"; mkdir -p "$R"
cd "$WT" && git archive HEAD | tar -x -C "$R"
cp "$WT/tests/test_usage_limit_stop_is_redriven_at_its_reset.py" "$R/tests/"
mkdir -p "$R/tests/fixtures/usage_limit_stop" && cp "$WT"/tests/fixtures/usage_limit_stop/* "$R/tests/fixtures/usage_limit_stop/"
if [ -f "$WT/.env" ]; then cp "$WT/.env" "$R/.env"; else cp "$SELDON_PRIMARY_CHECKOUT/.env" "$R/.env"; fi
cd "$R" && PYTHONPATH="$R" python -m dotenv -f .env run -- python -m pytest tests/test_usage_limit_stop_is_redriven_at_its_reset.py -q -p no:randomly --no-header -rfE 2>&1
echo "EXIT=${PIPESTATUS[0]}"

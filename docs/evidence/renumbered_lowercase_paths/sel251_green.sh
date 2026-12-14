#!/bin/sh
# SEL-251 step 4: the new test file plus every existing test file naming `rereferenced` or `number_taken`.
cd /Users/brock/GitHub/seldon/.claude/worktrees/deep-drifting-crane || exit 2
ENV="$SELDON_PRIMARY_CHECKOUT/.env"
[ -f .env ] && ENV=.env
FILES="tests/test_a_renumbered_task_carries_its_own_lowercase_paths.py $(grep -l 'rereferenced\|number_taken' tests/*.py | grep -v test_a_renumbered_task | tr '\n' ' ')"
echo "files: $FILES"
/opt/anaconda3/bin/python -m dotenv -f "$ENV" run -- /opt/anaconda3/bin/python -m pytest $FILES -q -p no:cacheprovider 2>&1 | tail -25
echo "EXIT ${PIPESTATUS:-$?}"

#!/bin/sh
# SEL-268 same_rows evidence: record a sample of seldon's test files twice on a clone (the second after a commit that
# changes only a document), then build the second table four ways and compare (see /tmp/sel268_compare.py).
set -eu
WT=/Users/brock/GitHub/seldon/.claude/worktrees/crispy-questing-noodle
PRIMARY="$SELDON_PRIMARY_CHECKOUT"
CLONE=/tmp/sel268_clone
OUT=/tmp/sel268_out
rm -rf "$CLONE" "$OUT"
git clone -q "$WT" "$CLONE"
git -C "$CLONE" config user.email t@t
git -C "$CLONE" config user.name t
SAMPLE="tests/test_templates.py tests/test_testdb.py tests/test_sel119_zero_finish_baseline.py tests/test_sel043_release_rows.py tests/test_seldon_yaml_switches_red_alone_on.py tests/test_gate_record_rule.py tests/test_state.py tests/test_dotenv.py tests/test_the_push_fold_keeps_a_rehit_line.py tests/test_std001_tracked_dirs.py tests/test_sel110_check_shell_syntax.py tests/test_a_round_whose_only_difference_is_volatile_output_reads_as_no_progress.py"
export PYTHONPATH="$WT"
unset PYTEST_ADDOPTS PYTEST_XDIST_WORKER PYTEST_XDIST_TESTRUNUID PYTEST_CURRENT_TEST || true
echo "first recording on $(git -C "$CLONE" rev-parse HEAD)"
python -m seldon.core.gate_reach record "$CLONE" "$OUT/first" --env-primary "$PRIMARY" --no-carry \
  --table "$OUT/first.json.gz" --only $SAMPLE
echo "sel268 evidence: a document change only" >> "$CLONE/docs/evidence/sel268_clone_note.md"
git -C "$CLONE" add -A
git -C "$CLONE" commit -qm "sel268 evidence: unrelated document change"
echo "second recording on $(git -C "$CLONE" rev-parse HEAD)"
python -m seldon.core.gate_reach record "$CLONE" "$OUT/second" --env-primary "$PRIMARY" --no-carry --only $SAMPLE
python /tmp/sel268_compare.py "$CLONE" "$OUT" "$PRIMARY" $SAMPLE
echo EXIT 0

#!/bin/sh
# DIAG-001: the task's third check, as written and then with the dispatcher's primary-checkout variable removed,
# to show which path each run resolves `factory` to. Diagnostic only: the check as written is the acceptance.
R=cc_tasks/2026-12-02_DIAG-001_why_idle_slot_exclusive_keeps_waiting_diagnosed_read_only_RESULT.md
echo "--- as written (primary-checkout variable is: ${SELDON_PRIMARY_CHECKOUT:-unset})"
/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/coordinator_tick.py verify-diag "$R" --home seldon --root /Users/brock/GitHub/factory
echo "exit=$?"
echo "--- with the variable removed"
env -u SELDON_PRIMARY_CHECKOUT /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/coordinator_tick.py verify-diag "$R" --home seldon --root /Users/brock/GitHub/factory
echo "exit=$?"

"""SEL-211 step 1: what two serial passes do over SQ-206's planted state, printed, not asserted.

Run from the repository root (it borrows the test module's plant and the suite's fixtures):

    python -m dotenv -f .env run -- python -m pytest -p tests.conftest -q -s -p no:cacheprovider \
        docs/evidence/serial_dead_claim/tools/observe_two_passes.py

On the base code the prediction is: each pass ends `nothing_eligible` with `claim_in_flight: true`, both candidates
refused `dirty_tree`, no `dispatch_finished`, the stuck file empty, the named line uncommitted. After SEL-211 the
first pass blocks the task and the second finds nothing of it.
"""
from __future__ import annotations

import json

import pytest

from seldon.commands.dispatch import dispatch_group
from tests.dispatch_scaffold import run_cli
from tests.test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone import (  # noqa: F401 - fixtures
    _died_mid_session, _no_api_key, _state, dc, observe)


@pytest.mark.usefixtures("neo4j_available")
def test_observe_two_passes(tmp_path, neo4j_driver, dc, monkeypatch):
    w = _died_mid_session(tmp_path, neo4j_driver, dc, monkeypatch, "sel211_observe")
    print(f"\nplant: task {w['tid'][:8]} in_progress, candidates {[c[:8] for c in w['cands']]}")
    for n in (1, 2):
        res = run_cli(w["p"], dispatch_group, ["once"])
        print(f"pass {n}: exit {res.exit_code}; task state {_state(neo4j_driver, w['tid'])}")
        print(f"pass {n} output:\n  " + "\n  ".join(res.output.strip().splitlines()))
        print(f"pass {n} reading: {json.dumps(observe(w), default=str)}")

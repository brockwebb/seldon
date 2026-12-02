"""SEL-091: every Neo4j-backed test starts on an empty graph, whatever ran before it on the same worker.

The red SEL-076's round-two gate recorded (`tests/test_friction002_auto_mode.py:76` and `:102`, both `IndexError` on
xdist worker gw1) was an order-dependent test: a *victim* that passes alone and fails after a *polluter* (Gyori et al.,
"Reliable Testing: Detecting State-Polluting Tests to Prevent Test Dependency", ISSTA 2015; Shi et al., "iFixFlakies",
ESEC/FSE 2019). The polluter is any test that leaves a dispatcher claim (`state: in_progress`, `claimed_by:
dispatcher:...`) in the worker's test database, as `test_dispatch_launch.py`'s claim-in-flight tests do on purpose. The
victim's `seldon dispatch once` then reads that claim as c6 ("a claim is in flight"), skips the reconcile, leaves its own
registration line dirty (c7), prints `nothing eligible` and exits 0, so the list the test indexes is empty.

`tests/testdb.py` already said every Neo4j-backed test clears the graph before it runs; that was true only for the tests
that asked for `clean_test_db`. The cleaner is now applied to every test that uses `neo4j_driver` (`tests/conftest.py`,
`_neo4j_tests_start_on_an_empty_graph`), which is iFixFlakies' repair (give the victim the cleaner's setup) made once
for every victim rather than per test: 51 tests had the victim's shape when this was found.

The pair is run in a child pytest in a fixed order (`-p no:randomly`, no xdist), because the outer run's order is random
and an order-dependent failure is only reproducible with its order pinned.
"""
from __future__ import annotations

import os
import subprocess
import sys

import pytest

from tests.dispatch_scaffold import SELDON_REPO

POLLUTER = "tests/test_dispatch_launch.py::test_a_record_is_not_committed_while_a_claim_is_in_flight"
VICTIMS = [
    "tests/test_friction002_auto_mode.py::test_a_classifier_breaker_becomes_a_line_stop_with_the_classifiers_reason",
    "tests/test_friction002_auto_mode.py::test_a_session_with_no_blocks_records_zero_and_is_not_stopped",
]


@pytest.mark.usefixtures("neo4j_available")
def test_sel091_a_dispatcher_claim_left_by_an_earlier_test_does_not_stop_a_later_tests_pass():
    env = dict(os.environ)
    # The child is its own pytest process: its own ephemeral database (tests/testdb.py), never this worker's, and never
    # an operator override this run may carry.
    for var in ("SELDON_TEST_DATABASE", "PYTEST_XDIST_WORKER", "PYTEST_XDIST_WORKER_COUNT", "PYTEST_ADDOPTS"):
        env.pop(var, None)
    env["PYTHONPATH"] = os.pathsep.join([str(SELDON_REPO), *filter(None, [env.get("PYTHONPATH")])])
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:randomly", "-p", "no:xdist",
         POLLUTER, *VICTIMS],
        cwd=SELDON_REPO, env=env, capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    assert proc.returncode == 0, out[-6000:]
    assert "3 passed" in out, out[-6000:]

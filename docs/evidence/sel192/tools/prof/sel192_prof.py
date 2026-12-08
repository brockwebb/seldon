"""SEL-192 Part A instrument (pytest plugin, as SEL-183's sel183_prof without the Neo4j wrap): each test's wall window
and its phases' outcomes, to $SEL192_TEST_LOG, so every git call can be placed in the test that caused it."""
import json
import os
import time

import pytest


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    t0 = time.time()
    phases = {}
    item._sel192 = phases
    yield
    rec = {"nodeid": item.nodeid, "t0": t0, "t1": time.time(), "phases": phases}
    with open(os.environ["SEL192_TEST_LOG"], "a") as f:
        f.write(json.dumps(rec) + "\n")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    out = yield
    rep = out.get_result()
    getattr(item, "_sel192", {})[rep.when] = {"s": rep.duration, "outcome": rep.outcome}

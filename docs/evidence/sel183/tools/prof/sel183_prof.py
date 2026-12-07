"""SEL-183 profile instrument (pytest plugin): per test, the wall window of setup/call/teardown, and in-process Neo4j
time (Session.run and the managed-transaction calls, plus driver creation). Writes JSONL to $SEL183_TEST_LOG."""
import json
import os
import time

import pytest

_neo = {"s": 0.0, "n": 0}


def _wrap(cls, name):
    orig = getattr(cls, name, None)
    if orig is None:
        return

    def w(*a, **k):
        t = time.perf_counter()
        try:
            return orig(*a, **k)
        finally:
            _neo["s"] += time.perf_counter() - t
            _neo["n"] += 1
    setattr(cls, name, w)


def pytest_configure(config):
    try:
        from neo4j._sync.work.session import Session
        for n in ("run", "execute_read", "execute_write", "read_transaction", "write_transaction"):
            _wrap(Session, n)
        import neo4j
        _wrap(neo4j.GraphDatabase, "driver")
    except ImportError as e:  # report, do not swallow: the Neo4j column will read zero
        print(f"SEL183: neo4j not instrumented: {e}")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    t0 = time.time()
    n0, s0 = _neo["n"], _neo["s"]
    phases = {}
    item._sel183 = phases
    yield
    rec = {"nodeid": item.nodeid, "t0": t0, "t1": time.time(), "phases": phases,
           "neo4j_s": _neo["s"] - s0, "neo4j_calls": _neo["n"] - n0}
    with open(os.environ["SEL183_TEST_LOG"], "a") as f:
        f.write(json.dumps(rec) + "\n")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    out = yield
    rep = out.get_result()
    getattr(item, "_sel183", {})[rep.when] = {"s": rep.duration, "outcome": rep.outcome}

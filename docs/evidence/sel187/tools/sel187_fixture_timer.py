"""SEL-187 step 4: a pytest plugin that times every `tests.dispatch_scaffold.make_project` call (the fixture's share).

Loaded with `-p sel187_fixture_timer` from a directory on PYTHONPATH. `pytest_configure` runs before collection, so the
test modules' `from tests.dispatch_scaffold import make_project` binds the timed wrapper. Each call's seconds are
appended to `$SEL187_FIXTURE_LOG` as one line, `<seconds>\t<test nodeid>`; on the after tree the first call in the
process includes the template's build, as it does in a real run.
"""
import os
import time

_current = {"id": "?"}


def pytest_configure(config):
    from tests import dispatch_scaffold as S
    real = S.make_project

    def timed(*a, **kw):
        t = time.perf_counter()
        try:
            return real(*a, **kw)
        finally:
            with open(os.environ["SEL187_FIXTURE_LOG"], "a") as fh:
                fh.write(f"{time.perf_counter() - t:.4f}\t{_current['id']}\n")
    S.make_project = timed


def pytest_runtest_setup(item):
    _current["id"] = item.nodeid

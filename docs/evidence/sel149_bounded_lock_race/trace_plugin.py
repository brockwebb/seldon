"""Pytest plugin for SEL-154's diagnosis: timestamp every `cc._git` call and the planted lock's removal."""
import os
import time

import pytest

T0 = [None]
LOG = []


@pytest.fixture(autouse=True)
def _trace(monkeypatch):
    import seldon.commands.cc as CC
    real = CC._git
    lock_path = []

    def traced(d, *args):
        if T0[0] is None and args[:1] == ("add",):
            T0[0] = time.monotonic()
        start = time.monotonic()
        r = real(d, *args)
        end = time.monotonic()
        base = T0[0] or start
        if not lock_path:
            lock_path.append(os.path.join(d, ".git", "index.lock"))
        LOG.append(f"{args[0]:>7} start={start - base:6.3f} end={end - base:6.3f} rc={r.returncode} "
                   f"lock_now={os.path.exists(lock_path[0])}")
        return r
    monkeypatch.setattr(CC, "_git", traced)
    yield
    print("\nTRACE\n" + "\n".join(LOG))

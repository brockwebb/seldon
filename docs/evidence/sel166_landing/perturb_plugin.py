"""SEL-221 red/green evidence: a pytest plugin that puts factory DIAG-021's two perturbations into the sel175 tests'
calls of `seldon.core.gate_reach.record`, chosen by `SEL221_PERTURB`:

  delay  `say` sleeps 0.2 s, between the recorder's clock start and its first unit (DIAG-021 A1; the ceiling test).
  slow   every unit's command first sleeps 16 s, so a unit meant to pass misses a 15 s unit timeout (DIAG-021 B1, as a
         slow process start rather than a 1 s timeout, so a test that does not lower the timeout is not also failed
         by the perturbation itself; the retry test).

Loaded with `-p perturb_plugin` and this directory on PYTHONPATH (red.py does both)."""
import os
import time

import pytest

#: DIAG-021 A1's delay: twice the ceiling test's 0.1 s.
DELAY_S = 0.2
#: One second past the 15 s timeout the old retry test shared among its three units.
SLOW_START_S = 16


@pytest.fixture(autouse=True)
def _sel221_perturb(monkeypatch):
    from seldon.core import gate_reach as GR
    mode = os.environ.get("SEL221_PERTURB", "")
    real = GR.record

    def record(tree, out, rcfg, copies, **kw):
        if mode == "delay":
            say = kw.get("say") or (lambda s: None)
            kw["say"] = lambda s: (time.sleep(DELAY_S), say(s))
        elif mode == "slow":
            rcfg = {**rcfg, "unit_command": f"sleep {SLOW_START_S}; " + rcfg["unit_command"]}
        return real(tree, out, rcfg, copies, **kw)

    monkeypatch.setattr(GR, "record", record)
    yield

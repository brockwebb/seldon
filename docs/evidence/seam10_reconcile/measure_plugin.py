"""SEL-238 Part A: a pytest plugin that times `seldon.core.reconcile.classify` and each read it makes itself.

Loaded with `-p measure_plugin` (this directory on PYTHONPATH). Writes one JSON line per test to the file named by
SEL238_MEASURE_OUT: the test's call-phase seconds, how many times `classify` ran, its total seconds, and the seconds
and calls of each helper below. Helpers are wrapped at module level, so a call from `classify` and a call from
elsewhere are told apart by a depth counter: only calls made while `classify` is on the stack are charged to it.
"""
import json
import os
import time
from collections import defaultdict

_stats = None
_depth = [0]


def _wrap(mod, name, key, inside_only=True):
    orig = getattr(mod, name)

    def wrapper(*a, **k):
        if inside_only and _depth[0] == 0:
            return orig(*a, **k)
        t = time.perf_counter()
        try:
            return orig(*a, **k)
        finally:
            _stats[key]["n"] += 1
            _stats[key]["s"] += time.perf_counter() - t
    setattr(mod, name, wrapper)


def pytest_configure(config):
    from seldon.core import reconcile as R
    from seldon.core import hooks as H
    from seldon.commands import dispatch as S

    orig_classify = R.classify

    def classify(*a, **k):
        _depth[0] += 1
        t = time.perf_counter()
        try:
            return orig_classify(*a, **k)
        finally:
            _depth[0] -= 1
            if _stats is not None:
                _stats["classify"]["n"] += 1
                _stats["classify"]["s"] += time.perf_counter() - t
    R.classify = classify
    for name in ("dirty_entries", "appended_rows", "cadence_only", "filing_path", "_quiet_for", "governed_paths",
                 "_desktop_allowlist", "desktop_quiet_s"):
        _wrap(R, name, f"classify.{name}")
    _wrap(H, "seldon_hook_scripts", "classify.seldon_hook_scripts")
    # Outside classify, counted separately (the caller's reads and the precondition the task keeps apart).
    for name in ("_registered_files", "_claim_in_flight", "_claims_in_flight", "_reconcile", "_unreconciled"):
        if hasattr(S, name):
            _wrap(S, name, f"dispatch.{name}", inside_only=False)
    _wrap(R, "reconcile", "reconcile.reconcile", inside_only=False)


def pytest_runtest_call(item):
    global _stats
    _stats = defaultdict(lambda: {"n": 0, "s": 0.0})
    item._sel238_t = time.perf_counter()


def pytest_runtest_teardown(item):
    global _stats
    if _stats is None or not hasattr(item, "_sel238_t"):
        return
    # pytest_runtest_call fires before the call; teardown follows it, so this spans the call phase plus nothing
    # else of note (setup is before). The JUnit-style call seconds are read from --durations as well.
    row = {"test": item.name, "call_to_teardown_s": round(time.perf_counter() - item._sel238_t, 3),
           "stats": {k: {"n": v["n"], "s": round(v["s"], 4)} for k, v in sorted(_stats.items())}}
    with open(os.environ["SEL238_MEASURE_OUT"], "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    _stats = None

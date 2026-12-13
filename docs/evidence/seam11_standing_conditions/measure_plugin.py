"""SEL-239 Part A: a pytest plugin that times the three things seam 11 would turn into rules, and the reads inside them.

SEL-238's form (`docs/evidence/seam10_reconcile/measure_plugin.py`). Loaded with `-p measure_plugin` (this directory
on PYTHONPATH). Writes one JSON line per test to the file named by SEL239_MEASURE_OUT.

What is timed:
- `_stop_already_observed` and `_lease_acquisition_already_refused`, whole; and, charged to them only while one of
  them is on the stack, the reads they make: `_last_payload` (the event-store read, `read_events`) and the STOP file's
  `stat` (counted through `_stop_already_observed` minus `_last_payload`).
- `dispatch_once`'s early refusals: the reads before the lease that decide them. `D.api_key_present` (the environment),
  `D.present_stop` (stat of the stop files), `_standing_cleared` (the api-key state file and the stuck-state file),
  `_config_readable_again`, and `H.ensure_installed` (git: the commit gate). These are counted whenever they run
  (they run only at pass entry).
- Not moved, for context: `_dispatch_once` whole, `_open_project`, `D.load_dispatch_config`, the lease attempt
  (`D.Lease.__enter__`), `_emit`, `_record_outcome`, and what a held lease does after its refusal
  (`_lease_holder_streak`, `_push_reset`, `_push_unless_tried`, `inspect_for_held_lease`).
"""
import json
import os
import time
from collections import defaultdict

_stats = None
_depth = [0]


def _charge(key, t):
    if _stats is not None:
        _stats[key]["n"] += 1
        _stats[key]["s"] += time.perf_counter() - t


def _wrap(mod, name, key, inside_only=False, scope=False):
    orig = getattr(mod, name)

    def wrapper(*a, **k):
        if inside_only and _depth[0] == 0:
            return orig(*a, **k)
        if scope:
            _depth[0] += 1
        t = time.perf_counter()
        try:
            return orig(*a, **k)
        finally:
            if scope:
                _depth[0] -= 1
            _charge(key, t)
    setattr(mod, name, wrapper)


def pytest_configure(config):
    from seldon.commands import dispatch as S
    from seldon.commands import dispatch_stations as ST
    from seldon.core import dispatch as D
    from seldon.core import hooks as H

    # The two once-per-appearance suppressions: their whole time, and the store read inside them.
    _wrap(S, "_stop_already_observed", "rule._stop_already_observed", scope=True)
    _wrap(S, "_lease_acquisition_already_refused", "rule._lease_acquisition_already_refused", scope=True)
    _wrap(S, "_last_payload", "rule.read._last_payload", inside_only=True)
    # Pass entry's early refusals: the reads that decide them.
    _wrap(D, "api_key_present", "entry.read.api_key_present")
    _wrap(D, "present_stop", "entry.read.present_stop")
    _wrap(S, "_standing_cleared", "entry.read._standing_cleared")
    _wrap(S, "_config_readable_again", "entry.read._config_readable_again")
    _wrap(H, "ensure_installed", "entry.read.ensure_installed")
    # Context, not moved.
    _wrap(S, "_dispatch_once", "ctx._dispatch_once")
    _wrap(S, "_open_project", "ctx._open_project")
    _wrap(D, "load_dispatch_config", "ctx.load_dispatch_config")
    _wrap(S, "_emit", "ctx._emit")
    _wrap(S, "_record_outcome", "ctx._record_outcome")
    _wrap(S, "_lease_holder_streak", "ctx._lease_holder_streak")
    _wrap(S, "_push_reset", "ctx._push_reset")
    _wrap(S, "_push_unless_tried", "ctx._push_unless_tried")
    _wrap(ST, "inspect_for_held_lease", "ctx.inspect_for_held_lease")
    orig_enter = D.Lease.__enter__

    def enter(self):
        t = time.perf_counter()
        try:
            return orig_enter(self)
        finally:
            if getattr(self, "kind", None) == D.LOCK_PASS_LEASE:
                _charge("ctx.Lease.__enter__(pass)", t)
    D.Lease.__enter__ = enter


def pytest_runtest_call(item):
    global _stats
    _stats = defaultdict(lambda: {"n": 0, "s": 0.0})
    item._sel239_t = time.perf_counter()


def pytest_runtest_teardown(item):
    global _stats
    if _stats is None or not hasattr(item, "_sel239_t"):
        return
    row = {"test": item.name, "call_to_teardown_s": round(time.perf_counter() - item._sel239_t, 3),
           "stats": {k: {"n": v["n"], "s": round(v["s"], 4)} for k, v in sorted(_stats.items())}}
    with open(os.environ["SEL239_MEASURE_OUT"], "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    _stats = None

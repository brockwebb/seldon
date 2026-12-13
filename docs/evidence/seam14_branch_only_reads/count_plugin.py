"""SEL-245 Part A step 3 and Part B step 4: count and time the `git status --porcelain` calls a test run makes, and
those of them made for a branch-only `tree_state` site.

SEL-242's `measure_plugin.py` form, narrowed to this seam. Loaded with `-p count_plugin` (this directory on
PYTHONPATH). Wrapping happens at plugin import, before conftest and collection, so `D.tree_state` and
`subprocess.run` are wrapped for every in-process caller (the sites call `D.tree_state` through the module, so a
late binding sees the wrapper). Child processes (hooks, detached supervisors) are not seen; this is the same reach as
SEL-242's 136-call count.

Writes one JSON line per pytest process to $SEL245_COUNT_OUT at session end (xdist workers each write their own):
- `status`: every in-process `git ... status --porcelain` (any form), count and seconds;
- `tree_state`: every `tree_state` call, by caller function;
- `discarded`: the `status` calls made inside a `tree_state` whose caller is one of the seven branch-only sites.
After the change those sites no longer call `tree_state`, so `discarded` is 0 and `status` falls by what they made.
"""
import json
import os
import subprocess
import sys
import time
from collections import defaultdict

SITES = frozenset({"_reconcile", "_record_own_lines", "_record_journals", "_push", "_commit_shared", "_merge",
                   "commit_journal_append"})

_stats = defaultdict(lambda: {"n": 0, "s": 0.0})
_in_site = [0]

_orig_run = subprocess.run


def _run(*a, **k):
    argv = a[0] if a else k.get("args")
    is_status = (isinstance(argv, (list, tuple)) and argv and os.path.basename(str(argv[0])) == "git"
                 and "status" in argv and "--porcelain" in argv)
    if not is_status:
        return _orig_run(*a, **k)
    t = time.perf_counter()
    try:
        return _orig_run(*a, **k)
    finally:
        dt = time.perf_counter() - t
        _stats["status"]["n"] += 1
        _stats["status"]["s"] += dt
        if _in_site[0]:
            _stats["discarded"]["n"] += 1
            _stats["discarded"]["s"] += dt


subprocess.run = _run

from seldon.core import dispatch as _D  # noqa: E402

_orig_tree_state = _D.tree_state


def _tree_state(*a, **k):
    caller = sys._getframe(1).f_code.co_name
    site = caller in SITES
    _stats[f"tree_state:{caller}"]["n"] += 1
    if site:
        _in_site[0] += 1
    t = time.perf_counter()
    try:
        return _orig_tree_state(*a, **k)
    finally:
        _stats[f"tree_state:{caller}"]["s"] += time.perf_counter() - t
        if site:
            _in_site[0] -= 1


_D.tree_state = _tree_state


def pytest_sessionfinish(session, exitstatus):
    row = {"pid": os.getpid(), "worker": os.environ.get("PYTEST_XDIST_WORKER", "main"),
           "stats": {k: {"n": v["n"], "s": round(v["s"], 4)} for k, v in sorted(_stats.items()) if v["n"]}}
    with open(os.environ["SEL245_COUNT_OUT"], "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")

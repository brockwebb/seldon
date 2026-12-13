"""SEL-242 Part A step 4: a pytest plugin that splits each test's call phase by the parts of the dispatcher SEL-183 did
not measure. SEL-239's form (`docs/evidence/seam11_standing_conditions/measure_plugin.py`), widened from named functions
to whole modules.

Loaded with `-p measure_plugin` (this directory on PYTHONPATH). The wrapping is done when the plugin is imported,
which pytest does for `-p` plugins before conftest and test collection, so a later `from seldon.core.stations import
f` binds the wrapped `f`. Writes one JSON line per test to the file named by SEL242_MEASURE_OUT.

Groups (each its own depth counter, so a group's time is the time spent with at least one of its functions on the
stack: inclusive, never counted twice within a group; two groups may overlap):
- `checkin`: every function and method defined in `seldon.core.stations` and `seldon.commands.dispatch_stations`
  (the stations: premise review, first article, milestone and CPI, andon and huddle, inspection);
- `release`: every function defined in `seldon.release` and `seldon.commands.release`, and the pass's release
  wrappers in `seldon.commands.dispatch` (`_release_step`, `_release_trial`, `_promote_release`,
  `_config_readable_again`, `_config_unreadable`);
- `ensure_installed`: `seldon.core.hooks.ensure_installed`;
- `pass`: `seldon.commands.dispatch._dispatch_once`, the whole pass (context);
- `git`: `subprocess.run`/`check_output`/`Popen.communicate`-free path: `subprocess.run` whose argv[0] is `git`
  (context: the share of the pass that is git children);
- `py_child`: `subprocess.run` whose argv[0] is a Python interpreter or `seldon` (hooks, tool gate children).
"""
import inspect
import json
import os
import subprocess
import sys
import time
from collections import defaultdict

_stats = None
_depth = defaultdict(int)


def _wrap_fn(fn, group):
    def wrapper(*a, **k):
        if _stats is None:
            return fn(*a, **k)
        _depth[group] += 1
        t = time.perf_counter()
        try:
            return fn(*a, **k)
        finally:
            _depth[group] -= 1
            # Charged only by the outermost call of the group: the group's total, and which function it entered by.
            if _depth[group] == 0 and _stats is not None:
                dt = time.perf_counter() - t
                _stats[group]["s"] += dt
                _stats[group]["n"] += 1
                _stats[f"{group}:{fn.__qualname__}"]["s"] += dt
                _stats[f"{group}:{fn.__qualname__}"]["n"] += 1
    wrapper.__wrapped__ = fn
    wrapper.__name__ = getattr(fn, "__name__", "wrapped")
    wrapper.__qualname__ = getattr(fn, "__qualname__", wrapper.__name__)
    wrapper.__doc__ = getattr(fn, "__doc__", None)
    return wrapper


def _wrap_module(mod, group, only=None):
    for name, obj in list(vars(mod).items()):
        if only is not None and name not in only:
            continue
        if inspect.isfunction(obj) and obj.__module__ == mod.__name__:
            setattr(mod, name, _wrap_fn(obj, group))
        elif only is None and inspect.isclass(obj) and obj.__module__ == mod.__name__:
            for mname, mobj in list(vars(obj).items()):
                if inspect.isfunction(mobj) and not mname.startswith("__"):
                    setattr(obj, mname, _wrap_fn(mobj, group))


_orig_run = subprocess.run


def _run(*a, **k):
    args = a[0] if a else k.get("args")
    first = os.path.basename(str(args[0] if isinstance(args, (list, tuple)) and args else str(args).split()[0]))
    if _stats is None:
        return _orig_run(*a, **k)
    group = "git" if first == "git" else ("py_child" if first.startswith("python") or first == "seldon"
                                          or str(first) == os.path.basename(sys.executable) else None)
    if group is None:
        return _orig_run(*a, **k)
    t = time.perf_counter()
    try:
        return _orig_run(*a, **k)
    finally:
        dt = time.perf_counter() - t
        _stats[group]["s"] += dt
        _stats[group]["n"] += 1
        if group == "git" and _stats is not None:
            # The subcommand, skipping `-C <dir>` and `-c k=v` and other leading options.
            rest, sub = list(args[1:]), "?"
            while rest:
                a0 = rest.pop(0)
                if a0 in ("-C", "-c"):
                    rest = rest[1:]
                elif not str(a0).startswith("-"):
                    sub = str(a0)
                    break
            _stats[f"gitcmd:{sub}"]["s"] += dt
            _stats[f"gitcmd:{sub}"]["n"] += 1


subprocess.run = _run

from seldon import release as _REL  # noqa: E402
from seldon.commands import dispatch as _S  # noqa: E402
from seldon.commands import dispatch_stations as _ST  # noqa: E402
from seldon.commands import release as _RC  # noqa: E402
from seldon.core import hooks as _H  # noqa: E402
from seldon.core import stations as _QS  # noqa: E402

_wrap_module(_QS, "checkin")
_wrap_module(_ST, "checkin")
_wrap_module(_REL, "release")
_wrap_module(_RC, "release")
_wrap_module(_S, "release", only={"_release_step", "_release_trial", "_promote_release", "_config_readable_again",
                                  "_config_unreadable"})
_wrap_module(_H, "ensure_installed", only={"ensure_installed"})
_wrap_module(_S, "pass", only={"_dispatch_once"})

# `tree_state` by its caller (SEL-192's leftover: sites that read only ["branch"] run a `git status` they discard).
from seldon.core import dispatch as _D  # noqa: E402

_orig_tree_state = _D.tree_state


def _tree_state(*a, **k):
    if _stats is None:
        return _orig_tree_state(*a, **k)
    f = sys._getframe(1)
    caller = f"{os.path.basename(f.f_code.co_filename)}:{f.f_code.co_name}"
    t = time.perf_counter()
    try:
        return _orig_tree_state(*a, **k)
    finally:
        dt = time.perf_counter() - t
        _stats["tree_state"]["s"] += dt
        _stats["tree_state"]["n"] += 1
        _stats[f"tree_state:{caller}"]["s"] += dt
        _stats[f"tree_state:{caller}"]["n"] += 1


_D.tree_state = _tree_state


def pytest_runtest_call(item):
    global _stats
    _stats = defaultdict(lambda: {"n": 0, "s": 0.0})
    _depth.clear()
    item._sel242_t = time.perf_counter()


def pytest_runtest_teardown(item):
    global _stats
    if _stats is None or not hasattr(item, "_sel242_t"):
        return
    row = {"file": item.location[0], "test": item.name,
           "call_s": round(time.perf_counter() - item._sel242_t, 3),
           "stats": {k: {"n": v["n"], "s": round(v["s"], 4)} for k, v in sorted(_stats.items()) if v["n"]}}
    with open(os.environ["SEL242_MEASURE_OUT"], "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    _stats = None

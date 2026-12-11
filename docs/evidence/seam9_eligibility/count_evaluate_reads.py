"""SEL-227 Part A step 2: count and time the git reads `evaluate` makes for c1 (`is_tracked`), c11
(`worktree_state`) and c12 (`disk_state` -> `tree_bytes`), per test.

A pytest plugin, loaded with `-p count_evaluate_reads` and this directory on PYTHONPATH. It wraps the module attributes
of `seldon.core.dispatch` that `evaluate` calls, and counts only calls made while `evaluate` is on the stack, so a
`worktree_state` read by the status view or a station is not counted as eligibility's. Each test's counts and
seconds are appended as one JSON line to the file `SEAM9_COUNT_OUT` names.

Measurement only: it changes no behaviour (each wrapper calls the original and returns its value).
"""
import json
import os
import time

import pytest

import seldon.core.dispatch as D

_OUT = os.environ.get("SEAM9_COUNT_OUT")
if not _OUT:
    raise RuntimeError("SEAM9_COUNT_OUT is not set: name the JSONL file the per-test counts go to")

_state = {"depth": 0}
_tally: dict = {}


def _reset():
    _tally.clear()
    _tally.update({"evaluate_calls": 0, "evaluate_s": 0.0, "candidate_evaluations": 0,
                   "git_calls": {"c1_is_tracked": 0, "c11_check_ignore": 0, "c12_ls_tree": 0},
                   "git_s": {"c1_is_tracked": 0.0, "c11_check_ignore": 0.0, "c12_ls_tree": 0.0}})


def _wrap(name, key):
    orig = getattr(D, name)

    def wrapper(*a, **k):
        if _state["depth"] == 0:
            return orig(*a, **k)
        t0 = time.perf_counter()
        try:
            return orig(*a, **k)
        finally:
            _tally["git_calls"][key] += 1
            _tally["git_s"][key] += time.perf_counter() - t0
    setattr(D, name, wrapper)


_orig_evaluate = D.evaluate


def _evaluate(*a, **k):
    _state["depth"] += 1
    t0 = time.perf_counter()
    try:
        row = _orig_evaluate(*a, **k)
    finally:
        _state["depth"] -= 1
        _tally["evaluate_calls"] += 1
        _tally["evaluate_s"] += time.perf_counter() - t0
    if row.get("candidate"):
        _tally["candidate_evaluations"] += 1
    return row


D.evaluate = _evaluate
# `worktree_state` is one `git check-ignore`; `tree_bytes` is `disk_state`'s one `git ls-tree`; `is_tracked` is one
# `git ls-files`. Each is called through the module, so replacing the attribute reaches every call `evaluate` makes.
_wrap("is_tracked", "c1_is_tracked")
_wrap("worktree_state", "c11_check_ignore")
_wrap("tree_bytes", "c12_ls_tree")
_reset()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    _reset()
    t0 = time.perf_counter()
    yield
    rec = {"test": item.nodeid, "call_s": round(time.perf_counter() - t0, 3), **_tally,
           "git_s": {k: round(v, 4) for k, v in _tally["git_s"].items()},
           "evaluate_s": round(_tally["evaluate_s"], 4)}
    rec["git_total_calls"] = sum(_tally["git_calls"].values())
    rec["git_total_s"] = round(sum(_tally["git_s"].values()), 4)
    with open(_OUT, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")

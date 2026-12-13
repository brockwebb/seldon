"""SEL-243 Part A: time `hooks.ensure_installed` on the scaffold, real, and a one-call `git config` read of
`hooks.status`'s config values, and check the one-call read returns the same dict.

Run from the repository root: `PYTHONPATH=. python docs/evidence/seam13_ensure_installed/measure.py`.
Each timing is one call inside `workspace_port.pass_scope()` (as `seldon dispatch once` calls it), on a fresh scaffold
copy each repetition, so the toplevel memo is cold as at a pass's start. Git calls are counted by wrapping
`subprocess.run`.
"""
from __future__ import annotations

import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from seldon.core import hooks as H
from seldon.core import workspace_port as WP
from tests.dispatch_scaffold import make_project

REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 3  # the task's "three times"; more on request

_real_run = subprocess.run
CALLS: list = []


def counting_run(argv, *a, **k):
    if argv and argv[0] == "git":
        CALLS.append(" ".join(argv[3:6]))
    return _real_run(argv, *a, **k)


def one_call_config(repo: Path) -> dict:
    """Every scope's config entries in one `git config --show-scope --list -z` read: {(scope, key): [values]}."""
    out = H._git(repo, "config", "--show-scope", "--list", "-z", check=False).stdout
    entries: dict = {}
    parts = out.split("\0")
    # -z with --show-scope: scope NUL key LF value NUL ...
    i = 0
    while i + 1 < len(parts):
        scope, kv = parts[i], parts[i + 1]
        key, _, value = kv.partition("\n")
        entries.setdefault(key, []).append((scope, value))
        i += 2
    return entries


def status_one_call(repo: Path) -> dict:
    """`hooks.status` with its seven `git config` reads (five values; `core.hooksPath` read in four forms, and
    drafts_enabled's) answered from one listing. Everything else as `hooks.status`."""
    repo = H.toplevel(Path(repo))
    cfg = one_call_config(repo)

    def last(key, scope=None):
        vals = [v for s, v in cfg.get(key.lower(), []) if scope is None or s == scope]
        return vals[-1].strip() if vals else ""

    hp = last("core.hooksPath")
    hp_scopes = [s for s, _ in cfg.get("core.hookspath", [])]
    scope = hp_scopes[-1] if hp_scopes else ""
    py = last(H.PYTHON_KEY)
    effective = H._git(repo, "rev-parse", "--git-path", "hooks").stdout.strip()
    extension = last("extensions.worktreeConfig") == "true"
    own = last("core.hooksPath", "worktree") if extension else ""
    shared = last("core.hooksPath", "local")
    problems, advisories = [], []
    if own == H.HOOKS_DIR:
        try:
            want = H.shared_hooks_path(repo)
        except H.HookError as exc:
            want = None
            advisories.append(f"the shared core.hooksPath was not checked: {exc}")
        if want is not None and shared != want:
            advisories.append("advisory")
    elif own:
        problems.append("own")
    else:
        problems.append("unset")
    hf = H.hook_file(repo)
    if not hf.is_file():
        problems.append("missing")
    else:
        if hf.read_text(encoding="utf-8") != H.HOOK_SCRIPT:
            problems.append("not seldon's")
        if not os.access(hf, os.X_OK):
            problems.append("not executable")
        if H._git(repo, "ls-files", "--error-unmatch", f"{H.HOOKS_DIR}/{H.PRE_COMMIT}", check=False).returncode:
            problems.append("untracked")
    if not py:
        if shutil.which("seldon") is None:
            problems.append("no interpreter")
    elif not os.access(py, os.X_OK):
        problems.append("py not executable")
    f = H.commit_msg_file(repo)
    drafts = (f.is_file() and os.access(f, os.X_OK) and f.read_text(encoding="utf-8") == H.COMMIT_MSG_SCRIPT
              and hp == H.HOOKS_DIR)
    return {"installed": not problems, "problems": problems, "advisories": advisories, "hooks_path": hp or None,
            "scope": scope or None, "shared_hooks_path": shared or None, "effective": effective, "python": py or None,
            "drafts": drafts, "sequenced": H.prepare_commit_msg_file(repo).is_file()}


def ensure_installed_one_call(repo: Path) -> dict:
    repo = H.toplevel(Path(repo))
    if not H.hook_file(repo).is_file():
        return {"ok": False}
    st = status_one_call(repo)
    return {"ok": st["installed"], "changed": False, "error": None}


def timed(fn, p):
    CALLS.clear()
    with WP.pass_scope():
        t = time.perf_counter()
        out = fn(p)
        dt = time.perf_counter() - t
    return dt, out, list(CALLS)


def main() -> None:
    subprocess.run = counting_run
    rows = {"real": [], "one_call": []}
    calls = {}
    same = None
    root = Path(tempfile.mkdtemp(prefix="sel243_"))
    try:
        make_project(root / "warm")  # builds the template once (SEL-187), outside the timings
        for i in range(REPS):
            for name, fn in (("real", H.ensure_installed), ("one_call", ensure_installed_one_call)):
                p = make_project(root / f"{name}{i}")
                dt, out, c = timed(fn, p)
                assert out["ok"], (name, out)
                rows[name].append(round(dt, 4))
                calls[name] = c
        p = make_project(root / "cmp")
        real_st, one_st = H.status(p), status_one_call(p)
        keys = ["installed", "hooks_path", "scope", "shared_hooks_path", "effective", "python", "drafts",
                "sequenced"]
        same = {k: (real_st[k], one_st[k]) for k in keys if real_st[k] != one_st[k]}
        same["advisory_count"] = (len(real_st["advisories"]), len(one_st["advisories"]))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print(json.dumps({"seconds": rows,
                      "median": {k: statistics.median(v) for k, v in rows.items()},
                      "git_calls": {k: len(v) for k, v in calls.items()},
                      "git_call_list": calls,
                      "differences_real_vs_one_call": same,
                      "load": os.getloadavg(),
                      "python": sys.version.split()[0]}, indent=1))


if __name__ == "__main__":
    main()

"""SEL-172's session wiring: every pytest session of this suite gives its children the tree under test, and fails,
naming the child, when one of them imported the installed seldon instead. The hook itself is
`tests/sel172_child_tree/sitecustomize.py`; its docstring says why and how.

This is built like AD-036-R9's instrument (`tests/r9_shim.py`). The controller sets it up in `pytest_configure` through
`os.environ`, so xdist's workers, git hooks and every subprocess a test starts inherit it. The controller reads the
record in `pytest_sessionfinish`.

- **The fix runs always.** The hook directory goes first on `PYTHONPATH` and the tree goes in `SELDON_TEST_TREE`.
- **The sensor runs only where it can mean something.** That is when the installed seldon (what an interpreter
  without `PYTHONPATH` imports, found with `python -I`) is not the tree under test: a worktree's or a clone's merge
  gate. In the primary checkout the two are the same file, so no import can be told apart, and the session's header
  says the sensor is off. The standing test
  `tests/test_sel172_a_tests_child_imports_the_tree_under_test.py` covers that case by copying the tree.
- **A nested pytest** (a test that runs pytest in a child) finds the log already named. It keeps the outer log, and
  the outer session reports what its children did.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
HOOK_DIR = Path(__file__).resolve().parent / "sel172_child_tree"
TREE_ENV = "SELDON_TEST_TREE"
LOG_ENV = "SELDON_TEST_IMPORT_LOG"
INSTALLED_ENV = "SELDON_TEST_INSTALLED"
#: Seconds `python -I -c "import seldon"` may take. **No measured basis beyond one reading**: it imports the package's
#: `__init__` only (0.1 s on 2026-12-07); a hang that long means the interpreter is broken, and the session says so.
INSTALLED_PROBE_TIMEOUT_S = 60


def installed_root() -> Path | None:
    """The checkout an interpreter with no PYTHONPATH and no working-directory entry imports `seldon` from (`-I`), or
    None when it imports none (no install: a child without the tree then fails loudly on its own)."""
    # `find_spec`, not `import`: the package's code is located and never run. Importing it ran the installed
    # `seldon/__init__.py` in this child, and under the reach recorder (whose coverage `.pth` starts in every child)
    # that put `seldon/__init__.py` in every unit's `primary_files` (first SEL-172 recording, 2026-12-07).
    code = ("import importlib.util, os; s = importlib.util.find_spec('seldon'); "
            "print(os.path.dirname(os.path.dirname(os.path.realpath(s.origin))) if s and s.origin else '')")
    r = subprocess.run([sys.executable, "-I", "-c", code], cwd=tempfile.gettempdir(), capture_output=True, text=True,
                       timeout=INSTALLED_PROBE_TIMEOUT_S)
    if r.returncode != 0:
        raise RuntimeError(f"SEL-172: cannot find the installed seldon: `python -I` exited {r.returncode}: "
                           f"{r.stderr.strip()[-500:]}")
    return Path(r.stdout.strip()).resolve() if r.stdout.strip() else None


def _load_hook():
    """Run the hook in this process (the controller and a serial run's test process start children too). A process
    that already ran it as its `sitecustomize` keeps that one."""
    if getattr(sys.modules.get("sitecustomize"), "SELDON_CHILD_TREE_HOOK", False):
        sys.modules["sitecustomize"].install()
        return
    spec = importlib.util.spec_from_file_location("_seldon_sel172_child_tree", HOOK_DIR / "sitecustomize.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)


def install() -> dict:
    """Set the session up; returns what the controller reports on."""
    os.environ[TREE_ENV] = str(TREE)
    parts = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p and p != str(HOOK_DIR)]
    os.environ["PYTHONPATH"] = os.pathsep.join([str(HOOK_DIR), *parts])
    state = {"owner": False, "log": None, "installed": None, "why_off": None}
    if os.environ.get(LOG_ENV):
        state["why_off"] = f"nested: the outer session reads {os.environ[LOG_ENV]}"
    else:
        installed = installed_root()
        state["installed"] = installed
        if installed is None:
            state["why_off"] = "no installed seldon"
        elif installed == TREE:
            state["why_off"] = f"the tree under test is the installed checkout ({TREE})"
        else:
            log = Path(tempfile.mkdtemp(prefix="seldon-sel172-")) / "installed_imports.jsonl"
            os.environ[LOG_ENV] = str(log)
            os.environ[INSTALLED_ENV] = str(installed)
            state.update(owner=True, log=log)
    _load_hook()
    return state


def read_rows(log) -> list:
    if log is None or not Path(log).is_file():
        return []
    return [json.loads(x) for x in Path(log).read_text(encoding="utf-8").splitlines() if x.strip()]


def report(rows: list, *, tree, installed) -> str:
    imports = [r for r in rows if r.get("kind") == "installed_import"]
    errors = [r for r in rows if r.get("kind") != "installed_import"]
    lines = [f"\nSEL-172: {len(imports)} child process(es) imported seldon from the installed checkout ({installed}), "
             f"not the tree under test ({tree}), so they tested main's code; the session fails."]
    seen = {}
    for r in imports:
        argv = r.get("argv") or []
        key = (" ".join(argv[1:4]) if argv[:1] == ["-m"] else " ".join(argv[:3]), r.get("file"))
        seen[key] = seen.get(key, 0) + 1
    for (cmd, f), n in sorted(seen.items()):
        lines.append(f"  {n} x {cmd or '(no argv)'} -> {f}")
    if errors:
        lines.append(f"SEL-172: the child-tree hook recorded {len(errors)} error(s): {errors[:3]}")
    return "\n".join(lines) + "\n"


def pytest_configure(config):
    if hasattr(config, "workerinput"):
        _load_hook()   # a worker ran it at start-up from PYTHONPATH; this is a no-op there, and installs it otherwise
        return
    config._seldon_sel172 = install()


def pytest_report_header(config):
    st = getattr(config, "_seldon_sel172", None)
    if st is None:
        return None
    if st["owner"]:
        return f"SEL-172 child-tree sensor: on (installed seldon {st['installed']}, tree {TREE})"
    return f"SEL-172 child-tree sensor: off ({st['why_off']}); children are still given the tree"


def pytest_sessionfinish(session, exitstatus):
    st = getattr(session.config, "_seldon_sel172", None)
    if not st or not st["owner"]:
        return
    rows = read_rows(st["log"])
    if rows:
        sys.stderr.write(report(rows, tree=TREE, installed=st["installed"]))
        session.exitstatus = 1

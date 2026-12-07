"""SEL-172: every Python process a test starts imports the tree under test, and one that imports the installed seldon
instead is named. Test scaffolding only; nothing under `seldon/` imports it.

**Why it exists.** A dispatched session's environment carries no `PYTHONPATH` (`seldon.release.session_env`,
SEL-114/AD-037-R26). In production that is right: the session's `seldon` resolves to its release or to the installed
code, which is the code the dispatcher runs. In a test the dispatcher runs the tree under test, but the installed code
is the editable install of the primary checkout. Everything the stand-in session started then ran main's code: its
git hooks (`python -m seldon hooks ...`), the launch's Stop hook line (`python -P -m seldon dispatch stop-gate`) and
`dispatch part-complete`. That was 51 test files in SEL-169's recording. A supervisor (a separate process) launches
sessions too, so a monkeypatch in the pytest process would not reach every launch. The environment does reach every
launch.

**How.** `tests/conftest.py` (through `tests/sel172_sensor.py`) puts this directory first on `PYTHONPATH` and names
the tree in `SELDON_TEST_TREE`. Python imports `sitecustomize` at start-up from the first `sys.path` entry that holds
one, so every Python child that inherits the environment runs this file. It does three things:

1. **Gives the tree back.** It inserts `SELDON_TEST_TREE` into `sys.path` just before the first site-packages entry.
   Anything the child's own `PYTHONPATH` or working directory names first still wins: a release root a test pins, a
   copy of the package under `tmp_path`, a planted fake. Only the fall-through to the installed checkout is replaced.
2. **Survives an explicit environment.** A `subprocess.Popen` audit hook puts this directory back first on
   `PYTHONPATH`, and the SEL-172 variables back in, in any `env=` mapping that lacks them (the mapping is changed
   before the child is spawned). This is the same method as the reach recorder's hook
   (`seldon/core/gate_reach_hook/sitecustomize.py`, from factory's FAC-312). It also keeps every other
   `sitecustomize` directory that this process's `PYTHONPATH` carries, so the recorder's own hook is not dropped.
   The hooks run in the order they were registered, and the recorder's would otherwise put itself first on the next
   start-up and hide this one.
3. **Names an import of the installed seldon** (the sensor). When `SELDON_TEST_IMPORT_LOG` and `SELDON_TEST_INSTALLED`
   are set, a finder first on `sys.meta_path` sees which file `seldon` and each `seldon.*` module resolve to. If
   that file is under the installed checkout (which the controller sets only when it is not the tree under test), the
   finder appends one JSON line to the log. The controller fails the session on any line
   (`tests/sel172_sensor.py`). The line is written at import, not at exit, so a child that leaves by `os._exit` or
   `exec` is still named. Submodules count because setuptools' editable finder resolves `seldon.<sub>` from its own
   mapping, whatever the package's `__path__` says. When a scratch `seldon/__init__.py` is found first (a test's
   stand-in for seldon's checkout), its `__main__`, `cli` and the rest come from the installed checkout.
   `test_sel176` did this, and SEL-172's recording found it.

When it was loaded as the process's `sitecustomize`, it then runs the next `sitecustomize.py` on `sys.path`, if any,
so a recorder hook behind it still loads.

**Known limits.** It cannot see a child started with `-I`, `-E` or `-S`, a non-Python child, or a child started with
`env=None` from a process that took this directory out of its own `os.environ`. Such a child is neither given the tree
nor named.

Every failure inside a hook is written to the log as an `error` row, and the session fails on it. An exception is
never raised into the code under test, and none is silently swallowed.
"""
import os
import sys

#: Marks this module, so `tests/sel172_sensor.py` does not install it a second time in a process that already ran it.
SELDON_CHILD_TREE_HOOK = True
TREE_ENV = "SELDON_TEST_TREE"
LOG_ENV = "SELDON_TEST_IMPORT_LOG"
INSTALLED_ENV = "SELDON_TEST_INSTALLED"
KEEP = (TREE_ENV, LOG_ENV, INSTALLED_ENV)
HERE = os.path.dirname(os.path.abspath(__file__))


def _emit(row):
    log = os.environ.get(LOG_ENV)
    if not log:
        return
    import json
    try:
        fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, (json.dumps(row, sort_keys=True) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    except OSError:
        pass   # the log itself cannot be written: there is nowhere left to report to (the recorder hook's rule)


def _error(where, exc):
    _emit({"kind": "error", "where": where, "error": f"{type(exc).__name__}: {exc}"[:300], "pid": os.getpid(),
           "argv": sys.argv[:6]})


def _site_index():
    """Index of the first site-packages entry on sys.path (the installed code's), or the end."""
    import site
    sites = set()
    try:
        sites.update(site.getsitepackages())
    except AttributeError:
        pass   # an interpreter whose `site` has no getsitepackages (old virtualenv): only the name test below applies
    try:
        sites.add(site.getusersitepackages())
    except AttributeError:
        pass   # as above
    for i, p in enumerate(sys.path):
        if p in sites or os.path.basename(p.rstrip(os.sep)) == "site-packages":
            return i
    return len(sys.path)


def give_tree():
    tree = os.environ.get(TREE_ENV)
    if not tree:
        return
    tree = os.path.abspath(tree)
    if tree not in sys.path:
        sys.path.insert(_site_index(), tree)


def _sitecustomize_dirs(pythonpath):
    return [p for p in pythonpath.split(os.pathsep)
            if p and p != HERE and os.path.isfile(os.path.join(p, "sitecustomize.py"))]


def on_popen(env):
    """Give an explicit child environment this hook (first), the other hooks this process carries, and the SEL-172
    variables, when it lacks them. The mapping is the one Popen is about to use."""
    if not isinstance(env, dict) or not os.environ.get(TREE_ENV):
        return
    for k in KEEP:
        if k in os.environ and k not in env:
            env[k] = os.environ[k]
    parts = [p for p in str(env.get("PYTHONPATH") or "").split(os.pathsep) if p and p != HERE]
    others = [p for p in _sitecustomize_dirs(os.environ.get("PYTHONPATH", "")) if p not in parts]
    env["PYTHONPATH"] = os.pathsep.join([HERE, *others, *parts])


class InstalledImportFinder:
    """First on sys.meta_path: asks the finders behind it where `seldon` or a `seldon.*` module resolves, writes a row
    when that is the installed checkout, and returns their answer unchanged. Finders of this kind skip one another (two
    copies of this file can be loaded in one process: a nested pytest's own and the one it inherited)."""

    SELDON_SEL172_FINDER = True

    def __init__(self, installed, tree):
        self.installed = installed
        self.tree = tree

    def find_spec(self, name, path=None, target=None):
        if name != "seldon" and not name.startswith("seldon."):
            return None
        for finder in sys.meta_path:
            if getattr(finder, "SELDON_SEL172_FINDER", False) or not hasattr(finder, "find_spec"):
                continue
            spec = finder.find_spec(name, path, target)
            if spec is not None:
                try:
                    self._check(spec)
                except Exception as exc:  # noqa: BLE001 -- written to the log as a row; the import goes on
                    _error("find_spec", exc)
                return spec
        return None

    def _check(self, spec):
        origin = spec.origin or (list(spec.submodule_search_locations or []) or [None])[0]
        if not origin:
            return
        real = os.path.realpath(origin)
        # A worktree sits inside the primary checkout (`.claude/worktrees/<name>`), so the tree is tested first: a
        # file under the tree is the tree's, whatever directory holds it.
        if real == self.tree or real.startswith(self.tree + os.sep):
            return
        if real == self.installed or real.startswith(self.installed + os.sep):
            _emit({"kind": "installed_import", "module": spec.name, "pid": os.getpid(), "ppid": os.getppid(),
                   "argv": sys.argv[:6], "cwd": os.getcwd(), "file": real, "tree": self.tree})


#: Set on `sys` when the behaviours are installed, so a second copy of this file in the same process (a nested
#: pytest's own, loaded by path after the inherited one ran as `sitecustomize`) installs nothing twice.
_PROCESS_FLAG = "_seldon_sel172_child_tree_installed"


def install():
    """Install the three behaviours once in this process (idempotent across copies of this file)."""
    if getattr(sys, _PROCESS_FLAG, False) or not os.environ.get(TREE_ENV):
        give_tree()   # the tree a nested session names may differ from the one installed at start-up
        return
    setattr(sys, _PROCESS_FLAG, True)
    give_tree()

    def hook(event, args):
        if event != "subprocess.Popen":
            return
        try:
            on_popen(args[3] if len(args) > 3 else None)
        except Exception as exc:  # noqa: BLE001 -- written to the log as a row, never raised into the test
            _error("on_popen", exc)
    sys.addaudithook(hook)
    log, installed = os.environ.get(LOG_ENV), os.environ.get(INSTALLED_ENV)
    if log and installed:
        installed = os.path.realpath(installed)
        tree = os.path.realpath(os.environ[TREE_ENV])
        if installed != tree:
            sys.meta_path.insert(0, InstalledImportFinder(installed, tree))


def _chain():
    """Run the next `sitecustomize.py` on sys.path, as Python would have if this directory were not first."""
    import importlib.util
    seen_here = False
    for p in list(sys.path):
        if not p:
            continue
        if os.path.abspath(p) == HERE:
            seen_here = True
            continue
        f = os.path.join(p, "sitecustomize.py")
        if seen_here and os.path.isfile(f):
            spec = importlib.util.spec_from_file_location("_sitecustomize_after_sel172", f)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = mod
            spec.loader.exec_module(mod)
            return


try:
    install()
except Exception as _exc:  # noqa: BLE001 -- reported in the log; the process goes on
    _error("install", _exc)

if __name__ == "sitecustomize":
    try:
        _chain()
    except Exception as _exc:  # noqa: BLE001 -- reported in the log; the process goes on
        _error("chain", _exc)

"""SEL-175 (AD-034 ADDENDUM 33): the reach table recorder's process hook, moved into the package unchanged from SEL-169's
`docs/evidence/sel163/tools/hook/sitecustomize.py`; only its environment names changed (SEL169_ -> SELDON_REACH_).
`seldon.core.gate_reach.record` puts this directory first on each unit's `PYTHONPATH`. It is the recorder of what a
test process REACHES in the repository: the code it executes, in its own process and in every Python child and
grandchild, and the files it reads. It is not imported by anything in the package.

Derived from factory's FAC-312 recorder (factory/docs/evidence/fac312/tools/hook/sitecustomize.py, 2026-12-06), which
recorded paths read; its text below is kept, with its environment names renamed FAC312_ -> SELDON_REACH_. Two things are
added for code reach, because SEL-041 (docs/evidence/sel041/testmon/README.md) showed testmon missing 39 of 41 test
files that reach `seldon hooks pre-commit` through `git commit` (a grandchild process):

- `COVERAGE_PROCESS_START` joins the variables a child started with an explicit `env` mapping is given back, so
  coverage.py's own start-up hook (its `.pth`, "Measuring subprocesses" in coverage.py's documentation) starts
  measurement in that child too. The rc file it names sets `parallel = True` (one data file per process) and
  `patch = subprocess, _exit, execv` (coverage.py 7.10+), so children that leave by `os._exit` or replace themselves
  by `exec` still save their data;
- if `COVERAGE_PROCESS_START` is set and no `.pth` has started coverage (an interpreter without coverage.py's hook),
  this file starts it.

Python imports a module named `sitecustomize` at start-up from the first `sys.path` entry that holds one, so putting
this directory on `PYTHONPATH` loads the recorder into the pytest process AND into every Python child it starts that
inherits the environment (a test that runs `scripts/x.py` reads the tree in the child, not in pytest). This file sits
alone in its directory, beside only an empty `__init__.py` (which makes setuptools ship the directory with the package),
so that nothing else becomes importable by a top-level name (seldon SEL-094's reason).

It does nothing unless `SELDON_REACH_READS_LOG` (the unit's raw log, appended) and `SELDON_REACH_ROOT` (the checkout under
measurement) are both set. `SELDON_REACH_PRIMARY` (optional) is the primary checkout, whose paths are recorded as
`primary:<path>`; `SELDON_REACH_EXCLUDE` is an `os.pathsep` list of first path segments to leave out (the driver's config).

What is recorded, one JSON line per distinct (kind, path) per process:

- `r` / `w`: the `open` audit event (builtin `open`, `io.open`, `os.open`), by its mode or flags;
- `l`: the `os.listdir` and `os.scandir` audit events (`Path.iterdir`, `glob`, `os.walk` all end in one of them);
- `s`: `os.stat` and `os.lstat`. CPython raises no audit event for them, so the module attributes are wrapped
  (`Path.exists`, `os.path.isfile` and the rest look `os.stat` up at call time). The import system's own stats go
  through `posix.stat` and are not seen; its opens and directory listings are;
- `a`: a `subprocess.Popen` argument that names an existing path under the root;
- `c`: a `subprocess.Popen` whose working directory is under the root, with the command's first words (a `git` child is
  not Python and its reads are not seen: the command is the record);
- `src` / `ls` (SEL-274, REVIEW-016 F-18): beside `r` and `l`, a `.py` file opened, or a directory listed, by the
  process's own code. An import opens and lists the same paths, and the call's frames tell the two apart (`_own_call`).

A child started with an explicit `env` mapping that lacks the recorder gets it added (the mapping is mutated before
the child is spawned; one `inject` line records it), since otherwise such a child's reads would be invisible.

Known limits, stated in `docs/evidence/fac312/reads.md`: non-Python children; a child started with `-I`, `-S` or `-E`;
`dir_fd`-relative paths (`os.open` is wrapped so that such a call is left out, not misread); `os.access` and
`os.readlink`; paths reached through a symlink outside the root; source named to a child that is not Python (`grep`), and
source copied by `shutil` and read in the copy (what a copy of a `copy_roots` package executes is measured).

An exception inside an audit hook would reach the code under measurement, so every failure of the recorder is caught
and written to the log as a `hook_error` line, which the table counts. It is never silent.
"""
import os
import sys

_LOG = os.environ.get("SELDON_REACH_READS_LOG")
_ROOT = os.environ.get("SELDON_REACH_ROOT")


#: Modules between a test and the file it reads: the call is their caller's (SEL-274).
_PLUMBING = frozenset(("io", "_pyio", "codecs", "encodings", "tokenize", "linecache", "inspect", "ast", "pathlib", "os",
                       "posixpath", "genericpath", "glob", "fnmatch", "pkgutil", "contextlib", "functools"))
#: Modules that open or list source for a purpose of their own, never the test's: the import system and what runs a
#: file as code, the test runner (it rewrites and collects test files), coverage.py, what prints a traceback or a
#: warning, and copying (a copy is measured where it runs).
_TOOLS = frozenset(("importlib", "_frozen_importlib", "_frozen_importlib_external", "zipimport", "runpy", "_pytest",
                    "pytest", "pluggy", "coverage", "traceback", "warnings", "shutil"))
#: The import system's functions that hand a caller a module's source (`pkgutil.get_data`, `linecache`): plumbing there.
_LOADER_READS = frozenset(("get_data", "get_source"))


def _own_call(frame):
    """Whether the open or listing made from `frame` is the process's own code reading, and not an import: walk out past
    the plumbing to the first module with a purpose. No such frame (the interpreter opening its main script): not."""
    while frame is not None:
        if frame.f_code.co_filename != __file__:
            name = (frame.f_globals.get("__name__") or "").split(".", 1)[0]
            frozen = frame.f_code.co_filename.startswith("<frozen importlib")
            if (frozen or name in _TOOLS) and frame.f_code.co_name not in _LOADER_READS:
                return False
            if not frozen and name not in _PLUMBING:
                return True
        frame = frame.f_back
    return False


def _install(log_path, root_arg):
    import json

    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(root_arg)
    bases = [(root, "")]
    real = os.path.realpath(root)
    if real != root:
        bases.append((real, ""))
    primary = os.environ.get("SELDON_REACH_PRIMARY") or ""
    if primary:
        for p in (os.path.abspath(primary), os.path.realpath(primary)):
            if (p, "primary:") not in bases and p != root and p != real:
                bases.append((p, "primary:"))
    exclude = set(x for x in os.environ.get("SELDON_REACH_EXCLUDE", "").split(os.pathsep) if x)
    fd = os.open(log_path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    seen = set()
    busy = [False]
    real_stat, real_lstat = os.stat, os.lstat
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC
    keep = ("SELDON_REACH_READS_LOG", "SELDON_REACH_ROOT", "SELDON_REACH_PRIMARY", "SELDON_REACH_EXCLUDE", "COVERAGE_PROCESS_START")

    def emit(row):
        os.write(fd, (json.dumps(row, sort_keys=True) + "\n").encode("utf-8"))

    def locate(path, cwd=None):
        """`path` as a recorded name (`a/b`, `primary:a/b`, `.`), or None when it is outside every root or excluded."""
        if path is None:
            path = "."
        if isinstance(path, int):
            return None
        p = os.fspath(path)
        if isinstance(p, bytes):
            p = os.fsdecode(p)
        if not os.path.isabs(p):
            p = os.path.join(cwd if cwd is not None else os.getcwd(), p)
        p = os.path.normpath(p)
        for base, prefix in bases:
            if p == base:
                return prefix + "."
            if p.startswith(base + os.sep):
                rel = p[len(base) + 1:]
                parts = rel.split(os.sep)
                if parts[0] in exclude or "__pycache__" in parts:
                    return None
                return prefix + rel
        return None

    def note(kind, path, cwd=None, **more):
        name = locate(path, cwd)
        if name is None:
            return
        key = (kind, name, more.get("cmd"))
        if key in seen:
            return
        seen.add(key)
        emit({"k": kind, "p": name, **more})

    def guarded(fn):
        def run(*args):
            if busy[0]:
                return
            busy[0] = True
            try:
                fn(*args)
            except Exception as exc:  # noqa: BLE001 -- written to the log as a row, never raised into the test
                try:
                    emit({"k": "hook_error", "p": f"{type(exc).__name__}: {exc}"[:300]})
                except OSError:
                    pass   # the log itself cannot be written: nothing is left to report to
            finally:
                busy[0] = False
        return run

    def on_popen(executable, args, cwd, env):
        where = os.fspath(cwd) if cwd is not None else os.getcwd()
        if isinstance(where, bytes):
            where = os.fsdecode(where)
        words = [args] if isinstance(args, (str, bytes)) else list(args or [])
        words = [os.fsdecode(w) if isinstance(w, bytes) else str(w) for w in words]
        if len(words) == 1 and " " in words[0]:
            words = words[0].split()
        if words and words[0].rsplit("/", 1)[-1] == "git":
            # `git -C <dir>` runs as if started in <dir>: the first full run recorded `git -C <temporary repository>
            # status -- for_operator` (46 times) as an argument naming the real `for_operator/`. Each -C is relative to
            # the one before it (git's own rule), and the names that follow are relative to the last.
            i = 1
            while i + 1 < len(words) and words[i].startswith("-"):
                if words[i] == "-C":
                    where = os.path.normpath(os.path.join(where, words[i + 1]))
                    i += 2
                elif words[i] == "-c":
                    i += 2
                else:
                    i += 1
        note("c", where, cmd=" ".join(words)[:400])
        for w in words:
            if not w or w.startswith("-") or len(w) > 1024:
                continue
            target = w if os.path.isabs(w) else os.path.join(where, w)
            if locate(target) is None:
                continue
            try:
                real_stat(target)
            except OSError:
                continue
            note("a", target)
        if isinstance(env, dict):
            added = False
            for k in keep:
                if k in os.environ and k not in env:
                    env[k] = os.environ[k]
                    added = True
            parts = [x for x in str(env.get("PYTHONPATH") or "").split(os.pathsep) if x]
            if here not in parts:
                env["PYTHONPATH"] = os.pathsep.join([here] + parts)
                added = True
            if added:
                key = ("inject", words[0] if words else "")
                if key not in seen:
                    seen.add(key)
                    emit({"k": "inject", "p": (words[0] if words else "")[:200]})

    def on_event(event, args):
        if event == "open":
            path, mode, flags = (tuple(args) + (None, None, None))[:3]
            if isinstance(mode, str):
                writing = any(c in mode for c in "wax+")
            else:
                writing = bool(isinstance(flags, int) and flags & write_flags)
            note("w" if writing else "r", path)
            if not writing and isinstance(path, (str, bytes)) and os.fsdecode(path).endswith(".py") \
                    and _own_call(sys._getframe()):
                note("src", path)
        elif event in ("os.listdir", "os.scandir"):
            note("l", args[0] if args else None)
            if _own_call(sys._getframe()):
                note("ls", args[0] if args else None)
        elif event == "subprocess.Popen":
            on_popen(*args[:4])

    hook = guarded(on_event)
    note_stat = guarded(lambda path: note("s", path))

    def stat(path, *a, **kw):
        if kw.get("dir_fd") is None:
            note_stat(path)
        return real_stat(path, *a, **kw)

    def lstat(path, *a, **kw):
        if kw.get("dir_fd") is None:
            note_stat(path)
        return real_lstat(path, *a, **kw)

    real_os_open = os.open

    def os_open(path, flags, mode=0o777, *, dir_fd=None):
        # A `dir_fd` open names its path relative to a descriptor (shutil.rmtree walks a temporary tree that way), and
        # the audit event carries only the bare name, which would be misread as a path under the working directory.
        # The event of such a call is not recorded (the pilot showed `basetemp`, `objects`, `cc_tasks` as false reads).
        if dir_fd is None:
            return real_os_open(path, flags, mode)
        was, busy[0] = busy[0], True
        try:
            return real_os_open(path, flags, mode, dir_fd=dir_fd)
        finally:
            busy[0] = was

    # The standard library asks `os.stat in os.supports_dir_fd` and the like to choose a code path (shutil.rmtree,
    # shutil.copystat); the wrappers join every set the real functions are in, so those choices do not change.
    os.open = os_open
    for wrapper, original in ((stat, real_stat), (lstat, real_lstat), (os_open, real_os_open)):
        for name in ("supports_dir_fd", "supports_fd", "supports_follow_symlinks", "supports_effective_ids"):
            group = getattr(os, name, None)
            if isinstance(group, set) and original in group:
                group.add(wrapper)
    os.stat, os.lstat = stat, lstat
    sys.addaudithook(lambda event, args: hook(event, args))


if _LOG and _ROOT:
    try:
        _install(_LOG, _ROOT)
    except Exception as _exc:  # noqa: BLE001 -- reported in the unit's log; the process under measurement goes on
        try:
            with open(_LOG, "a", encoding="utf-8") as _fh:
                _fh.write('{"k": "hook_error", "p": "install: %s"}\n' % type(_exc).__name__)
        except OSError:
            pass   # the log cannot be written: nothing is left to report to


def _start_coverage():
    """Start coverage.py in this process when the driver asked for it and no `.pth` already did."""
    if not os.environ.get("COVERAGE_PROCESS_START"):
        return
    try:
        import coverage
    except ImportError:
        # SEL-267 (filing 38940c97): an interpreter without coverage.py measures nothing here, and a row without this
        # process's functions under-selects. It is written to the unit's log as a `no_coverage` line naming the
        # interpreter; the driver puts it in the row, and no table is made from such a row.
        if _LOG:
            import json
            with open(_LOG, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"k": "no_coverage", "p": sys.executable}, sort_keys=True) + "\n")
        return
    if getattr(coverage.process_startup, "coverage", None) is None and coverage.Coverage.current() is None:
        coverage.process_startup()


try:
    _start_coverage()
except Exception as _exc:  # noqa: BLE001 -- reported in the unit's log; the process under measurement goes on
    if _LOG:
        try:
            with open(_LOG, "a", encoding="utf-8") as _fh:
                _fh.write('{"k": "hook_error", "p": "coverage: %s"}\n' % type(_exc).__name__)
        except OSError:
            pass   # the log cannot be written: nothing is left to report to

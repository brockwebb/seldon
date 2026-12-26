"""A seldon test session takes a private basetemp and removes only that (SEL-166; SQ-010 ADDENDUM 02 D3.3).

**Disk bound (SQ-010 ADDENDUM 02 D3.3).** squiddy/docs/evidence/sq010/disk_incident.md: on 2026-10-11 the suites'
basetemps under `$TMPDIR/pytest-of-<user>` held about 1.1 GB when the data volume filled. pytest's default retention
keeps the last three sessions' directories, and the many suites on this machine (squiddy's, seldon's, the dispatcher's
gates) each kept theirs. So a seldon session removes its own basetemp when it ends, passed or failed.

**Why the basetemp is private, outside pytest's shared numbered root (SEL-166, answering factory's filing cdeb2ec7;
factory FAC-230 made the same change).** Until SEL-166 this module removed the session's own numbered
`pytest-of-<user>/pytest-N` at session teardown, while the process was still alive. pytest numbers a new basetemp
one past the highest existing (`_pytest/pathlib.py make_numbered_dir`), so another session starting in that window
took N again, and this session's atexit (`register_cleanup_lock_removal`) then unlinked THAT session's `.lock`; an
unlocked numbered directory is fair game to any later session's cleanup, so a live basetemp was deleted. Factory
reproduced it (factory:docs/evidence/fac230/reproduce.py, cause.md): 17 of 40 and 14 of 40 victims lost their
basetemp, 0 in the controls, and OODA-235's merge gate lost 802 tests to it.

The fix: when no `--basetemp` was given, the controller sets one in a directory from `tempfile.mkdtemp`. Its random
name is never reused by another session and never matched by pytest's numbered-directory cleanup, and an explicit
basetemp takes no lock and registers no atexit, so nothing this session does reaches another session's directory. The
basetemp is `<private root>/basetemp`, not the mkdtemp directory itself, because pytest removes and re-makes a given
basetemp that exists, and the unique mkdtemp name must stay ours throughout. pytest-xdist hands each worker
`<basetemp>/popen-gw<N>`, so the workers' directories sit under the same private root, and the controller removes the
root whole at the end (`pytest_unconfigure`, after pytest's own `pytest_sessionfinish` has read the basetemp). Nothing
under `pytest-of-<user>` is touched. A `--basetemp` the user gave is theirs, as before: the plugin neither chooses nor
removes it. A session that is killed runs no `pytest_unconfigure`; its root carries the controller's pid in
`owner.pid`, and the next session's start removes every root whose owner has exited (factory FAC-230's owner file).

**Why not pytest's own `tmp_path_retention_policy = "none"`.** Under "none" a session takes no lock on its own
basetemp (`_pytest/pathlib.py make_numbered_dir_with_cleanup`: "Only lock the current dir when keep is not 0"), and
at exit it deletes every unlocked numbered basetemp in the shared root, which includes the directories of other
pytest sessions still running. Found 2026-10-11 by SQ-010 ADDENDUM 02 D3: a seldon session under "none" lost its
live test project mid-test, and a running squiddy test (test_r160) lost its files.

**What is still at work in the folder when the session ends (SEL-321).** A detached process that still writes under the
root makes its removal fail, and a session whose tests all passed then exits 1 with no failed test: SEL-314's merge gate,
2026-12-26, by a supervisor still removing its merged tree (AD-034-R76). So each test ends after the supervisors its
passes started (`dispatch_scaffold.join_supervisors`), and a session that finds any other process working under its root
names it and waits for it, up to `END_WAIT_S`, before it removes the root. A root that still cannot be removed is an
error, as before.

Registered by `tests/conftest.py` (`pytest_plugins`), and loadable on its own with `-p tests.pytest_basetemp`, which
is how `tests/test_pytest_tmp_retention.py` and `tests/test_sel166_private_basetemp.py` run it against toy suites.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

#: name prefix of a seldon session's private temp root; pytest's basetemp is `<root>/basetemp`
PRIVATE_ROOT_PREFIX = "seldon-pytest-"
#: file in the private root naming the controller's pid; a root whose owner is alive is never pruned (factory FAC-230)
OWNER_FILE = "owner.pid"
#: how long a session waits for a process still working under its root before it removes the root anyway
END_WAIT_S = 120
#: a guard on the two readings of the process table
READ_TIMEOUT_S = 60
#: the attribute on the config recording the private root this plugin chose (absent when it chose none)
_ROOT_ATTR = "_seldon_private_basetemp_root"


def _temproot() -> Path:
    """The directory pytest itself would put `pytest-of-<user>` in (`_pytest/tmpdir.py getbasetemp`): the private root
    goes where the session's temp files went before, and a test that isolates pytest with `PYTEST_DEBUG_TEMPROOT`
    isolates this root too."""
    return Path(os.environ.get("PYTEST_DEBUG_TEMPROOT") or tempfile.gettempdir())


def _owner_alive(root: Path) -> bool:
    """False only when the root's owner file names a process that no longer exists. A root with no owner file yet
    (made, not yet stamped) or an unreadable one counts as alive: keeping it is the safe direction. A recycled pid
    reads as alive too, which only delays a prune."""
    try:
        pid = int((root / OWNER_FILE).read_text(encoding="utf-8").strip())
    except (FileNotFoundError, ValueError):
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # the process exists and is another user's
    return True


def _prune_killed_sessions_roots(temproot: Path) -> None:
    """Remove private roots whose owner has exited. A session that ends normally removes its own root; a killed one
    (a gate timeout's SIGTERM, a stall kill) runs no pytest_unconfigure and leaves it. pytest's numbered root pruned
    such leftovers by its retention count, so this keeps the disk bound D3.3 holds. Seldon keeps no failed session's
    root (it removes its basetemp passed or failed), so every dead owner's root goes."""
    for old in temproot.glob(f"{PRIVATE_ROOT_PREFIX}*"):
        if not old.is_dir() or old.is_symlink() or _owner_alive(old):
            continue
        try:
            shutil.rmtree(old)
        except FileNotFoundError:
            pass  # another session starting at the same time pruned it first: the outcome wanted


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    # tryfirst: pytest's tmpdir plugin reads `config.option.basetemp` in its own pytest_configure. An xdist worker
    # (`workerinput`) is handed `<controller basetemp>/popen-gw<N>` by the controller, so it chooses nothing.
    if config.option.basetemp is not None or hasattr(config, "workerinput"):
        return
    _prune_killed_sessions_roots(_temproot())
    root = Path(tempfile.mkdtemp(prefix=PRIVATE_ROOT_PREFIX, dir=_temproot())).resolve()
    (root / OWNER_FILE).write_text(str(os.getpid()), encoding="utf-8")
    setattr(config, _ROOT_ATTR, root)
    config.option.basetemp = str(root / "basetemp")


@pytest.fixture(autouse=True)
def _a_test_ends_after_its_supervisors():
    """Set up before a test file's own fixtures and so torn down after them: what a file does to let a held supervisor
    go on has been done. A suite that never imported the scaffold started none."""
    yield
    scaffold = sys.modules.get("tests.dispatch_scaffold")
    if scaffold is not None:
        scaffold.join_supervisors()


def working_under(root: Path) -> dict:
    """The processes whose working directory is under `root`: pid to how long each has run and its command line."""
    read = subprocess.run(["lsof", "-w", "-a", "-u", str(os.getuid()), "-d", "cwd", "-Fpn"], capture_output=True,
                          text=True, timeout=READ_TIMEOUT_S)     # exits 1 when any process could not be read
    pids, pid = [], None
    for line in read.stdout.splitlines():
        if line[:1] == "p":
            pid = int(line[1:])
        elif line[:1] == "n" and pid != os.getpid() and Path(line[1:]).is_relative_to(root):
            pids.append(pid)
    out = {}
    for pid in pids:
        ps = subprocess.run(["ps", "-o", "etime=,command=", "-p", str(pid)], capture_output=True, text=True,
                            timeout=READ_TIMEOUT_S)
        if ps.stdout.strip():                                    # empty: it ended between the two readings
            out[pid] = ps.stdout.strip()
    return out


def _wait_for_the_last(root: Path) -> str:
    """Name on stderr what still works under the root, and wait for it. Returns what is left, or why it is not known."""
    named: set = set()
    deadline = time.monotonic() + END_WAIT_S
    while True:
        try:
            left = working_under(root)
        except (OSError, subprocess.SubprocessError) as exc:
            return f"the processes under it could not be read ({type(exc).__name__}: {exc})"
        for pid in sorted(set(left) - named):
            print(f"pytest_basetemp: process {pid} still works under {root} at the session's end: {left[pid]}",
                  file=sys.stderr)
        named |= set(left)
        if not left or time.monotonic() >= deadline:
            return f"still working under it: {left or 'no process'}"
        time.sleep(1)


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config):
    root = getattr(config, _ROOT_ATTR, None)
    if root is None:
        return  # a --basetemp the user gave is theirs to keep; a worker's directory goes with the controller's root
    left = _wait_for_the_last(root)
    # No ignore_errors: a root that cannot be removed is a leak, and a leak is reported, not swallowed.
    try:
        shutil.rmtree(root)
    except OSError as exc:
        raise OSError(f"the session's private folder {root} could not be removed: {exc}; {left}") from exc

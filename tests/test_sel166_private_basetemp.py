"""SEL-166 (filing cdeb2ec7, factory FAC-230): a seldon test session takes a private basetemp and removes only that.

`tests/pytest_basetemp.py` holds the why. In pytest's shared numbered root (`<temproot>/pytest-of-<user>/pytest-N`) a
session that removed its own `pytest-N` before it exited freed N; a default-retention session then took N again, and
the first session's atexit unlinked that session's `.lock`, after which any session's cleanup could delete a live
basetemp (factory docs/evidence/fac230/cause.md). A session that loads the plugin now makes nothing in that shared root.

Every session here is a toy suite run in a subprocess under a private `PYTEST_DEBUG_TEMPROOT`, in the style of
`tests/test_pytest_tmp_retention.py`, so nothing here touches `$TMPDIR/pytest-of-<user>`.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.pytest_basetemp import PRIVATE_ROOT_PREFIX

REPO = Path(__file__).resolve().parents[1]

#: how long a toy session waits for a signal file before it gives up; generous, a gate host can be loaded
WAIT_S = 120

#: each toy test writes its tmp_path into $SEL166_RECORDS/<test name>, so the harness can see where it ran
TOY = (
    "import os, pathlib\n"
    "def _record(name, tmp_path):\n"
    "    (tmp_path / 'f').write_text('x')\n"
    "    pathlib.Path(os.environ['SEL166_RECORDS'], name).write_text(str(tmp_path))\n"
    "def test_one(tmp_path):\n"
    "    _record('one', tmp_path)\n"
    "def test_two(tmp_path):\n"
    "    _record('two', tmp_path)\n"
)

#: a toy conftest whose process, after its last test, holds before it exits until the harness says go: the window in
#: which factory's victim session started and took the freed number
HOLD_AT_EXIT = (
    "import os, pathlib, time\n"
    "def pytest_unconfigure(config):\n"
    "    pathlib.Path(os.environ['SEL166_SIGNALS'], 'a_tests_done').write_text('1')\n"
    "    go = pathlib.Path(os.environ['SEL166_SIGNALS'], 'go_a')\n"
    f"    deadline = time.monotonic() + {WAIT_S}\n"
    "    while not go.exists() and time.monotonic() < deadline:\n"
    "        time.sleep(0.05)\n"
)

#: a default-retention session's test: it reports its basetemp and holds, alive, until the harness says go
VICTIM = (
    "import os, pathlib, time\n"
    "def test_victim(tmp_path_factory):\n"
    "    signals = pathlib.Path(os.environ['SEL166_SIGNALS'])\n"
    "    (signals / 'b_basetemp').write_text(str(tmp_path_factory.getbasetemp()))\n"
    "    go = signals / 'go_b'\n"
    f"    deadline = time.monotonic() + {WAIT_S}\n"
    "    while not go.exists() and time.monotonic() < deadline:\n"
    "        time.sleep(0.05)\n"
)


def _suite(where: Path, test_source: str, conftest: str | None = None) -> Path:
    where.mkdir(parents=True)
    (where / "test_toy.py").write_text(test_source, encoding="utf-8")
    if conftest is not None:
        (where / "conftest.py").write_text(conftest, encoding="utf-8")
    return where


def _env(tmp_path: Path, root: Path) -> dict:
    records = tmp_path / "records"
    signals = tmp_path / "signals"
    records.mkdir(exist_ok=True)
    signals.mkdir(exist_ok=True)
    return {**os.environ, "PYTEST_DEBUG_TEMPROOT": str(root), "SEL166_RECORDS": str(records),
            "SEL166_SIGNALS": str(signals),
            "PYTHONPATH": os.pathsep.join(filter(None, [str(REPO), os.environ.get("PYTHONPATH")]))}


def _argv(suite: Path, *extra: str, plugin: bool = True) -> list:
    return [sys.executable, "-m", "pytest", *(["-p", "tests.pytest_basetemp"] if plugin else []),
            "-p", "no:randomly", "-p", "no:cacheprovider", "-q", "--rootdir", str(suite), *extra,
            str(suite / "test_toy.py")]


def _run(suite: Path, env: dict, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(_argv(suite, *extra), cwd=suite, env=env, capture_output=True, text=True, timeout=WAIT_S * 2)


def _wait_for(path: Path, proc: subprocess.Popen) -> None:
    deadline = time.monotonic() + WAIT_S
    while not path.exists():
        if proc.poll() is not None:
            out, err = proc.communicate()
            raise AssertionError(f"the toy session exited before writing {path.name}:\n{out}\n{err}")
        if time.monotonic() > deadline:
            raise AssertionError(f"{path.name} not written in {WAIT_S}s")
        time.sleep(0.05)


def _private_roots(root: Path) -> list:
    return sorted(root.glob(f"{PRIVATE_ROOT_PREFIX}*"))


def test_a_session_with_no_basetemp_uses_a_private_root_and_removes_it(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    env = _env(tmp_path, root)
    r = _run(_suite(tmp_path / "toy", TOY), env)
    assert "2 passed" in r.stdout, r.stdout + r.stderr
    used = Path((tmp_path / "records" / "one").read_text())
    # the session's tmp_path sat under a private root made in the temp root pytest would have used
    assert used.parent.parent.parent == root and used.parent.parent.name.startswith(PRIVATE_ROOT_PREFIX), used
    assert not list(root.glob("pytest-of-*")), "the session made pytest's shared numbered root"
    assert _private_roots(root) == [], f"the private root outlived its session: {_private_roots(root)}"


def test_an_explicit_basetemp_is_kept(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    given = tmp_path / "given"
    r = _run(_suite(tmp_path / "toy", TOY), _env(tmp_path, root), "--basetemp", str(given))
    assert "2 passed" in r.stdout, r.stdout + r.stderr
    used = Path((tmp_path / "records" / "one").read_text())
    assert used.parent == given.resolve(), used
    assert (used / "f").is_file(), "a --basetemp the user gave was removed"
    assert _private_roots(root) == [] and not list(root.glob("pytest-of-*"))


def test_a_default_session_beside_it_keeps_its_basetemp_and_lock(tmp_path):
    """Factory's synchronised sequence, made deterministic by signal files: this plugin's session A finishes its
    tests and holds before it exits; a default-retention session B starts then, takes its numbered basetemp, and stays
    alive; A exits. Under the old fixture A had removed its own `pytest-0`, B took 0 again, and A's atexit unlinked
    B's `.lock`."""
    root = tmp_path / "root"
    root.mkdir()
    env = _env(tmp_path, root)
    signals = Path(env["SEL166_SIGNALS"])
    a_suite = _suite(tmp_path / "a", TOY, conftest=HOLD_AT_EXIT)
    b_suite = _suite(tmp_path / "b", VICTIM)
    a = subprocess.Popen(_argv(a_suite), cwd=a_suite, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True)
    b = None
    try:
        _wait_for(signals / "a_tests_done", a)
        b = subprocess.Popen(_argv(b_suite, plugin=False), cwd=b_suite, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True)
        _wait_for(signals / "b_basetemp", b)
        b_basetemp = Path((signals / "b_basetemp").read_text())
        (signals / "go_a").write_text("1")
        a_out, a_err = a.communicate(timeout=WAIT_S)
        assert a.returncode == 0, a_out + a_err
        assert b_basetemp.is_dir(), "the default session's live basetemp was removed"
        assert (b_basetemp / ".lock").is_file(), "the plugin session's exit unlinked the default session's .lock"
    finally:
        (signals / "go_a").write_text("1")
        (signals / "go_b").write_text("1")
        for p in (a, b):
            if p is not None:
                p.communicate(timeout=WAIT_S)
    assert b.returncode == 0


def test_under_xdist_each_workers_directory_sits_under_the_private_root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    env = _env(tmp_path, root)
    r = _run(_suite(tmp_path / "toy", TOY), env, "-n", "2")
    assert "2 passed" in r.stdout, r.stdout + r.stderr
    for name in ("one", "two"):
        used = Path((tmp_path / "records" / name).read_text())
        # <root>/<private root>/basetemp/popen-gw<N>/<test dir>
        worker_dir = used.parent
        assert re.fullmatch(r"(popen-)?gw\d+", worker_dir.name), used  # xdist names it popen-gw<N>
        assert worker_dir.parent.name == "basetemp", used
        assert worker_dir.parent.parent.name.startswith(PRIVATE_ROOT_PREFIX), used
        assert worker_dir.parent.parent.parent == root, used
    assert not list(root.glob("pytest-of-*")), "an xdist session made pytest's shared numbered root"
    assert _private_roots(root) == [], f"the private root outlived its session: {_private_roots(root)}"


#: a toy test that leaves a detached process writing in its tmp_path when the session ends, as a supervisor's finish does
#: while it removes its merged tree (SEL-321)
LEAVES_A_WRITER = (
    "import subprocess, sys\n"
    "def test_leaves_a_writer(tmp_path):\n"
    "    work = tmp_path / 'tree'\n"
    "    work.mkdir()\n"
    "    code = ('import pathlib, time\\n'\n"
    "            'end = time.monotonic() + 5\\n'\n"
    "            'n = 0\\n'\n"
    "            'while time.monotonic() < end:\\n'\n"
    "            '    n += 1\\n'\n"
    "            '    pathlib.Path(\"held\").mkdir(exist_ok=True)\\n'\n"
    "            '    pathlib.Path(\"held\", str(n)).touch()\\n')\n"
    "    subprocess.Popen([sys.executable, '-c', code], cwd=work, start_new_session=True)\n"
)


@pytest.mark.parametrize("workers", [(), ("-n", "2")], ids=["one process", "xdist"])
def test_a_session_waits_for_a_process_still_at_work_in_its_root_and_names_it(tmp_path, workers):
    """SEL-321: the removal raised `Directory not empty` and a session whose tests all passed exited 1 (SEL-314's merge
    gate, 2026-12-26), naming neither the process nor its test."""
    root = tmp_path / "root"
    root.mkdir()
    r = _run(_suite(tmp_path / "toy", LEAVES_A_WRITER), _env(tmp_path, root), *workers)
    assert "1 passed" in r.stdout and r.returncode == 0, r.stdout + r.stderr
    assert "still works under" in r.stderr and "import pathlib, time" in r.stderr, r.stderr
    assert _private_roots(root) == [], f"the private root outlived its session: {_private_roots(root)}"


def test_a_root_that_cannot_be_removed_is_still_an_error(tmp_path):
    """SEL-166's rule stands: nothing is at work in the root, it cannot be removed, and the session says so and fails."""
    root = tmp_path / "root"
    root.mkdir()
    stuck = ("def test_stuck(tmp_path):\n"
             "    (tmp_path / 'd').mkdir()\n"
             "    (tmp_path / 'd' / 'f').touch()\n"
             "    (tmp_path / 'd').chmod(0o500)\n")
    r = _run(_suite(tmp_path / "toy", stuck), _env(tmp_path, root))
    [left] = _private_roots(root)
    for d in left.rglob("d"):
        d.chmod(0o700)
    assert "1 passed" in r.stdout and r.returncode != 0, r.stdout + r.stderr
    assert "could not be removed" in r.stderr and "still working under it: no process" in r.stderr, r.stderr


def test_a_killed_sessions_root_is_pruned_at_the_next_start_and_a_live_ones_is_not(tmp_path):
    """A killed session runs no pytest_unconfigure, so its private root outlives it; under pytest's numbered root the
    retention count pruned such leftovers, so the next session prunes them here (factory FAC-230's owner file). A root
    whose owner is alive, or that has no owner file yet, is never touched."""
    from tests.pytest_basetemp import OWNER_FILE
    root = tmp_path / "root"
    root.mkdir()
    gone = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
    dead_pid = int(gone.stdout)
    killed = root / f"{PRIVATE_ROOT_PREFIX}killed"
    (killed / "basetemp").mkdir(parents=True)
    (killed / OWNER_FILE).write_text(str(dead_pid), encoding="utf-8")
    live = root / f"{PRIVATE_ROOT_PREFIX}live"
    (live / "basetemp").mkdir(parents=True)
    (live / OWNER_FILE).write_text(str(os.getpid()), encoding="utf-8")
    unstamped = root / f"{PRIVATE_ROOT_PREFIX}unstamped"
    unstamped.mkdir()
    r = _run(_suite(tmp_path / "toy", TOY), _env(tmp_path, root))
    assert "2 passed" in r.stdout, r.stdout + r.stderr
    assert not killed.exists(), "a killed session's private root outlived the next session's start"
    assert (live / "basetemp").is_dir(), "a live session's private root was pruned"
    assert unstamped.is_dir(), "a root with no owner file yet was pruned"
    assert _private_roots(root) == [live, unstamped]

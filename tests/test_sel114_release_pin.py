"""SEL-114 Part A: a dispatcher process runs one release of seldon from start to finish.

The reproduction is the 2026-12-02 death in miniature (factory OODA-200 and FAC-189): a process holds `events` in
memory, a commit lands in the checkout it imports from, and its first import of `reconcile` afterwards asks the old
`events` for a name only the new one has. The fixture is a temporary git repository holding a two-module package of
that shape. The planted control starts the child the way a supervisor was started before this task (`PYTHONPATH` at
the moving checkout) and must keep dying with `cannot import name`, so the test proves it can see the death; the
child started through the release pin must survive it and print the commit it started with.

The rest holds `seldon.release` and `repin()` to the task's rules: a release is built under a temporary name and
renamed, read-only; `current` moves by `os.replace` and keeps `previous`; only the `seldon` console script is repinned
(`python -m seldon` and a click runner are not); a pinned process is not touched; `SELDON_RELEASE` picks a release by
name; with none promoted the process runs live and says so; the exec'd process asserts it imports the release; a pass
hands its release to the supervisor, the hooks and the session; and checkout data is read from the checkout.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

WORKTREE = Path(__file__).resolve().parent.parent

#: How long a child may take to import and say it is ready. NO MEASURED BASIS beyond "an import of two modules";
#: generous so a loaded host does not fail the test.
READY_WAIT_S = 60

EVENTS_OLD = "A = 1\n"
EVENTS_NEW = "A = 1\nB = 2\n"
RECONCILE_OLD = "def governed():\n    from pkgx.events import A\n    return A\n"
RECONCILE_NEW = "def governed():\n    from pkgx.events import A, B\n    return A + B\n"

#: The child: import `events`, say so, wait for the signal, then make the first import of `reconcile` and print the
#: commit of the checkout it imported from.
CHILD = r'''
import os, subprocess, sys, time
import pkgx.events
ready, signal = sys.argv[1], sys.argv[2]
open(ready, "w").close()
while not os.path.exists(signal):
    time.sleep(0.05)
from pkgx import reconcile
reconcile.governed()
here = os.path.dirname(os.path.dirname(os.path.abspath(pkgx.events.__file__)))
head = subprocess.run(["git", "-C", here, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
print("commit", head)
'''

GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}


def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env={**os.environ, **GIT_ENV})
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _commit(repo: Path, files: dict, message: str) -> str:
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _make_writable(path: Path) -> None:
    """A release is read-only by design; the test's temporary tree must still be removable."""
    for root, dirs, files in os.walk(path):
        os.chmod(root, os.stat(root).st_mode | stat.S_IWUSR)
        for name in files:
            p = os.path.join(root, name)
            if not os.path.islink(p):
                os.chmod(p, os.stat(p).st_mode | stat.S_IWUSR)


@pytest.fixture
def home(tmp_path):
    h = tmp_path / "releases"
    yield h
    if h.exists():
        _make_writable(h)


@pytest.fixture
def pkgx(tmp_path):
    repo = tmp_path / "src"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    sha = _commit(repo, {"pkgx/__init__.py": "", "pkgx/events.py": EVENTS_OLD,
                         "pkgx/reconcile.py": RECONCILE_OLD}, "the pair before the change")
    return repo, sha


def _base_env() -> dict:
    return {k: v for k, v in os.environ.items()
            if k not in ("PYTHONPATH", "SELDON_RELEASE", "SELDON_RELEASE_PINNED", "SELDON_RELEASE_ASSERT",
                         "SELDON_RELEASES_HOME", "SELDON_MODELS_HOME")}


def _start_child(tmp_path: Path, env: dict, tag: str):
    ready, signal = tmp_path / f"{tag}.ready", tmp_path / f"{tag}.signal"
    proc = subprocess.Popen([sys.executable, "-P", "-c", CHILD, str(ready), str(signal)], cwd=tmp_path, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    deadline = time.monotonic() + READY_WAIT_S
    while not ready.exists():
        assert proc.poll() is None, proc.stdout.read()
        assert time.monotonic() < deadline, "the child never imported events"
        time.sleep(0.05)
    return proc, signal


def _the_merge(repo: Path) -> str:
    """SEL-101's shape: `events` gains a name and `reconcile` imports it."""
    return _commit(repo, {"pkgx/events.py": EVENTS_NEW, "pkgx/reconcile.py": RECONCILE_NEW}, "the merge")


# ================================================================================================ the reproduction

def test_planted_control_a_child_on_the_moving_checkout_dies_at_its_first_import_after_the_merge(tmp_path, pkgx):
    repo, _ = pkgx
    proc, signal = _start_child(tmp_path, {**_base_env(), "PYTHONPATH": str(repo)}, "control")
    _the_merge(repo)
    signal.touch()
    out, _ = proc.communicate(timeout=READY_WAIT_S)
    print(out)
    assert proc.returncode != 0
    assert "cannot import name" in out


def test_a_child_started_through_the_release_pin_survives_the_merge_and_runs_the_commit_it_started_with(
        tmp_path, pkgx, home):
    from seldon import release as REL
    repo, sha0 = pkgx
    REL.build(repo, sha0, home)
    REL.promote(home, sha0)
    picked = REL.resolve(_base_env(), home)
    assert picked["sha"] == sha0 and picked["why"] is None
    proc, signal = _start_child(tmp_path, REL.child_env(picked["root"], picked["sha"], _base_env()), "pinned")
    sha1 = _the_merge(repo)
    signal.touch()
    out, _ = proc.communicate(timeout=READY_WAIT_S)
    print(out)
    assert proc.returncode == 0, out
    assert f"commit {sha0}" in out

    # A second child, started after the change and after a promotion, runs the new commit.
    REL.build(repo, sha1, home)
    moved = REL.promote(home, sha1)
    assert moved == {"from": sha0, "to": sha1}
    picked = REL.resolve(_base_env(), home)
    assert picked["sha"] == sha1
    (tmp_path / "second.signal").touch()
    proc, _ = _start_child(tmp_path, REL.child_env(picked["root"], picked["sha"], _base_env()), "second")
    out, _ = proc.communicate(timeout=READY_WAIT_S)
    print(out)
    assert proc.returncode == 0, out
    assert f"commit {sha1}" in out


# ====================================================================================================== the release

def test_a_release_is_built_under_a_temporary_name_renamed_read_only_and_returned_as_it_is(pkgx, home):
    from seldon import release as REL
    repo, sha = pkgx
    root = REL.build(repo, sha, home)
    assert root == home / sha
    assert sorted(p.name for p in home.iterdir()) == [sha], "no half-built name may remain"
    manifest = json.loads((root / REL.MANIFEST).read_text(encoding="utf-8"))
    assert manifest["sha"] == sha and manifest["source"] == str(repo.resolve()) and manifest["built_at"]
    assert _git(root, "rev-parse", "HEAD") == sha
    assert not os.access(root / "pkgx" / "events.py", os.W_OK)
    assert not os.access(root / "pkgx", os.W_OK)
    mtime = (root / REL.MANIFEST).stat().st_mtime
    assert REL.build(repo, sha, home) == root
    assert (root / REL.MANIFEST).stat().st_mtime == mtime, "an existing release is never rebuilt"


def test_promote_replaces_current_atomically_and_keeps_previous_and_rollback_returns_to_it(pkgx, home):
    from seldon import release as REL
    repo, sha0 = pkgx
    assert REL.current(home) is None
    REL.build(repo, sha0, home)
    assert REL.promote(home, sha0) == {"from": None, "to": sha0}
    sha1 = _the_merge(repo)
    REL.build(repo, sha1, home)
    REL.promote(home, sha1)
    assert REL.current(home) == (home / sha1).resolve()
    assert REL.previous(home) == (home / sha0).resolve()
    assert REL.rollback(home) == {"from": sha1, "to": sha0}
    assert REL.current(home) == (home / sha0).resolve()
    with pytest.raises(REL.ReleaseError, match="no release"):
        REL.promote(home, "0" * 40)


# ========================================================================================================= repin()

FAKE_MAIN = ("import json, os, sys\nimport seldon\n"
             "print(json.dumps({'file': os.path.abspath(seldon.__file__), 'argv': sys.argv[1:],\n"
             "    'release': os.environ.get('SELDON_RELEASE'), 'pinned': os.environ.get('SELDON_RELEASE_PINNED'),\n"
             "    'models_home': os.environ.get('SELDON_MODELS_HOME'), 'safe_path': sys.flags.safe_path}))\n")

CONSOLE_SCRIPT = ("import sys\nfrom seldon.cli import main\nif __name__ == '__main__':\n"
                  "    sys.exit(main())\n")


@pytest.fixture
def fake(tmp_path):
    """A repository holding a stand-in `seldon` package that prints where it was imported from."""
    repo = tmp_path / "fake"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    a = _commit(repo, {"seldon/__init__.py": "", "seldon/__main__.py": FAKE_MAIN}, "a")
    b = _commit(repo, {"seldon/b.py": ""}, "b")
    return repo, a, b


def _console(tmp_path: Path) -> Path:
    """The installed console script's body, under the name `seldon`, importing THIS worktree's cli."""
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    script = bindir / "seldon"
    script.write_text(CONSOLE_SCRIPT, encoding="utf-8")
    return script


def _run_console(tmp_path, home, *args, **env):
    e = {**_base_env(), "PYTHONPATH": str(WORKTREE), "SELDON_RELEASES_HOME": str(home), **env}
    return subprocess.run([sys.executable, str(_console(tmp_path)), *args], cwd=tmp_path, env=e,
                          capture_output=True, text=True, timeout=120)


def test_the_console_script_execs_into_current_with_the_same_arguments(tmp_path, fake, home):
    from seldon import release as REL
    repo, a, b = fake
    REL.build(repo, b, home)
    REL.promote(home, b)
    r = _run_console(tmp_path, home, "dispatch", "once", "--dry-run")
    assert r.returncode == 0, r.stderr
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got["file"].startswith(str((home / b).resolve()))
    assert got["argv"] == ["dispatch", "once", "--dry-run"]
    assert got["release"] == b and got["pinned"] == "1" and got["safe_path"] == 1
    assert got["models_home"] == str(repo.resolve() / "models")


def test_seldon_release_names_a_release_other_than_current(tmp_path, fake, home):
    from seldon import release as REL
    repo, a, b = fake
    REL.build(repo, a, home)
    REL.build(repo, b, home)
    REL.promote(home, b)
    r = _run_console(tmp_path, home, "x", SELDON_RELEASE=a)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout.strip().splitlines()[-1])["file"].startswith(str((home / a).resolve()))


def test_with_no_release_promoted_the_process_runs_live_and_says_so(tmp_path, home):
    r = _run_console(tmp_path, home, "--version")
    assert r.returncode == 0, r.stderr
    assert "version" in r.stdout
    assert "release: unpinned (" in r.stderr


def test_seldon_release_live_runs_the_live_checkout(tmp_path, fake, home):
    from seldon import release as REL
    repo, a, b = fake
    REL.build(repo, b, home)
    REL.promote(home, b)
    r = _run_console(tmp_path, home, "--version", SELDON_RELEASE="live")
    assert r.returncode == 0, r.stderr
    assert "version" in r.stdout and "release: unpinned (SELDON_RELEASE=live)" in r.stderr


def test_a_pinned_process_is_not_touched(tmp_path, fake, home):
    from seldon import release as REL
    repo, a, b = fake
    REL.build(repo, b, home)
    REL.promote(home, b)
    r = _run_console(tmp_path, home, "--version", SELDON_RELEASE_PINNED="1")
    assert r.returncode == 0, r.stderr
    assert "version" in r.stdout and "release:" not in r.stderr


def test_python_dash_m_seldon_is_never_repinned(tmp_path, fake, home):
    """AD-037-R14: a check runs the tree's own code, and `commands/verify.py` shells out with `-m seldon`."""
    from seldon import release as REL
    repo, a, b = fake
    REL.build(repo, b, home)
    REL.promote(home, b)
    env = {**_base_env(), "PYTHONPATH": str(WORKTREE), "SELDON_RELEASES_HOME": str(home)}
    r = subprocess.run([sys.executable, "-P", "-m", "seldon", "--version"], cwd=tmp_path, env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    assert "version" in r.stdout and "release:" not in r.stderr


def test_a_click_runner_call_of_main_is_not_touched(tmp_path, fake, home, monkeypatch):
    from click.testing import CliRunner
    from seldon import release as REL
    from seldon.cli import main
    repo, a, b = fake
    REL.build(repo, b, home)
    REL.promote(home, b)
    monkeypatch.setenv("SELDON_RELEASES_HOME", str(home))
    monkeypatch.setattr(sys, "argv", [str(tmp_path / "bin" / "seldon")])
    r = CliRunner().invoke(main, ["--version"])
    assert r.exit_code == 0 and "version" in r.output


def test_the_execd_process_exits_2_when_it_does_not_import_the_release(tmp_path):
    env = {**_base_env(), "PYTHONPATH": str(WORKTREE), "SELDON_RELEASE_ASSERT": str(tmp_path / "elsewhere")}
    r = subprocess.run([sys.executable, "-P", "-m", "seldon", "--version"], cwd=tmp_path, env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 2
    assert str(tmp_path / "elsewhere") in r.stderr and str(WORKTREE / "seldon") in r.stderr


def test_no_code_path_reads_current_but_repin_and_the_release_commands():
    """Step 6: a process moves to a new release only by ending."""
    allowed = {WORKTREE / "seldon" / "release.py", WORKTREE / "seldon" / "commands" / "release.py"}
    pattern = re.compile(r"\b(?:REL|release)\.(?:current|CURRENT|resolve)\b")
    offenders = [f"{p.relative_to(WORKTREE)}:{n}" for p in (WORKTREE / "seldon").rglob("*.py") if p not in allowed
                 for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if pattern.search(line)]
    assert offenders == []


# ============================================================================== what a pass hands to what it starts

@pytest.fixture
def a_release(tmp_path):
    root = tmp_path / "rel"
    (root / "seldon").mkdir(parents=True)
    (root / "RELEASE.json").write_text(json.dumps({"sha": "c0ffee" * 6 + "abcd", "built_at": "x",
                                                   "source": str(tmp_path / "checkout")}), encoding="utf-8")
    return root


def test_a_pinned_pass_starts_its_supervisor_on_the_release_root(a_release):
    from seldon.commands import dispatch_worktree as W
    env = W.supervisor_env(a_release, {"PYTHONPATH": "/x/live", "HOME": "/h"})
    assert env["PYTHONPATH"].split(os.pathsep)[0] == str(a_release)
    assert env["SELDON_RELEASE"] == "c0ffee" * 6 + "abcd" and env["SELDON_RELEASE_PINNED"] == "1"


def test_an_unpinned_pass_starts_its_supervisor_on_its_package_root_as_before(tmp_path):
    from seldon.commands import dispatch_worktree as W
    env = W.supervisor_env(tmp_path, {"PYTHONPATH": "/x/live", "SELDON_RELEASE": "stale"})
    assert env["PYTHONPATH"] == os.pathsep.join([str(tmp_path), "/x/live"])
    assert "SELDON_RELEASE" not in env and "SELDON_RELEASE_PINNED" not in env


def test_each_hook_line_names_the_release_and_the_session_carries_it_without_pythonpath(tmp_path, a_release,
                                                                                         monkeypatch):
    from seldon import release as REL
    from seldon.commands import dispatch as S
    from seldon.core import dispatch as D
    from tests.dispatch_scaffold import make_project
    p = make_project(tmp_path / "proj")
    cfg = D.load_dispatch_config(p)
    sha = "c0ffee" * 6 + "abcd"
    monkeypatch.setattr(REL, "running", lambda root=None: {"sha": sha, "root": str(a_release),
                                                             "source": str(tmp_path / "checkout")})
    settings = S._session_settings(p, cfg)
    lines = [h["command"] for hooks in settings["hooks"].values() for block in hooks for h in block["hooks"]
             if "-m seldon" in h["command"]]
    assert lines and all(line.startswith(f"env PYTHONPATH={a_release} ") for line in lines)
    env = S._session_env({"PYTHONPATH": "/x", "SELDON_RELEASE_PINNED": "1", "SELDON_RELEASE_ASSERT": "/y",
                          "HOME": "/h"})
    assert "PYTHONPATH" not in env and "SELDON_RELEASE_PINNED" not in env and "SELDON_RELEASE_ASSERT" not in env
    assert env["SELDON_RELEASE"] == sha and env["HOME"] == "/h"


def test_an_unpinned_pass_writes_hook_lines_as_before(tmp_path, monkeypatch):
    from seldon import release as REL
    from seldon.commands import dispatch as S
    from seldon.core import dispatch as D
    from tests.dispatch_scaffold import make_project
    p = make_project(tmp_path / "proj")
    monkeypatch.setattr(REL, "running", lambda root=None: None)
    settings = S._session_settings(p, D.load_dispatch_config(p))
    command = settings["hooks"]["Stop"][0]["hooks"][0]["command"]
    assert not command.startswith("env ") and " -P -m seldon dispatch stop-gate " in command
    assert "SELDON_RELEASE" not in S._session_env({"SELDON_RELEASE": "inherited"})


# ======================================================================================= data of the checkout

def test_a_release_reads_the_checkouts_data_from_the_checkout(tmp_path):
    """Step 5: run from a copy of the package carrying a RELEASE.json whose source is this worktree, the four
    checkout readers name the worktree (and its primary, for the kit), never the copy."""
    root = tmp_path / "copy"
    shutil.copytree(WORKTREE / "seldon", root / "seldon", ignore=shutil.ignore_patterns("__pycache__"))
    (root / "RELEASE.json").write_text(json.dumps({"sha": "x", "built_at": "x", "source": str(WORKTREE)}),
                                       encoding="utf-8")
    probe = ("import json, seldon\n"
             "from seldon.core import qc, adopt\nfrom seldon.commands import ontology\nfrom seldon import models\n"
             "print(json.dumps({'file': seldon.__file__, 'qc': str(qc.SELDON_ROOT), 'kit': str(adopt._kit_dir()),"
             " 'ontology': str(ontology._seldon_repo_dir()), 'models': str(models.models_home())}))\n")
    env = {**_base_env(), "PYTHONPATH": str(root)}
    env.pop("SELDON_ONTOLOGY_EVENT_DIR", None)
    r = subprocess.run([sys.executable, "-P", "-c", probe], cwd=tmp_path, env=env, capture_output=True, text=True,
                       timeout=120)
    assert r.returncode == 0, r.stderr
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got["file"].startswith(str(root))
    assert got["qc"] == str(WORKTREE) and got["ontology"] == str(WORKTREE)
    assert got["models"] == str(WORKTREE / "models")
    assert not got["kit"].startswith(str(root))

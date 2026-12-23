"""SEL-283 (filings 22a2f64a and 36081464; AD-034 ADDENDUM 48): a dispatched task's scratch has an owner.

A session's copies of the repository went to the shared temporary folders and nothing removed them: 57 GB of finished
tasks' copies stood on the disk on 2026-11-18 when three hazbrief sessions were stopped, and the volume fell to 2.1 GB
free on 2026-12-21. Each launch now gets a folder of its own as `TMPDIR`, its path is on `dispatch_launched`, and the
sweep that removes the launch's worktree removes the folder. The same sweep reads a tree whose launch left no finish,
once its task has ended. Prior art: systemd.exec `PrivateTmp=`, Bazel's `TEST_TMPDIR`: scratch bound to its maker, not
to its age.

The sweep cases are planted in a temporary git repository, the task's state read from a table, as
`test_sel112_sweep_keeps_the_branch.py` plants them. The two launch cases drive a pass with the stub CLI.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

STEM = "2026-12-23_SEL-283_a_task_with_a_long_name_that_would_not_fit_a_socket_path"


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch) -> Path:
    """The test's own scratch home: nothing here touches the machine's."""
    h = tmp_path / "scratch_home"
    monkeypatch.setenv(D.SCRATCH_HOME_ENV, str(h))
    return h.resolve()


@pytest.fixture
def states(monkeypatch):
    table: dict = {}
    monkeypatch.setattr(S, "_state_of", lambda driver, database, task_id: table.get(task_id))
    return table


def _event(p: Path, kind: str, **payload) -> None:
    append_event(p, make_event(kind, "dispatcher", "accepted", payload))


def _wt(p: Path, name: str, *, commit: bool = False) -> tuple:
    rel, branch = f".claude/worktrees/{name}", f"worktree-{name}"
    git(p, "worktree", "add", "-q", rel, "-b", branch, "main")
    if commit:
        (p / rel / f"{name}.txt").write_text("work\n", encoding="utf-8")
        git(p / rel, "add", f"{name}.txt")
        git(p / rel, "commit", "-q", "-m", f"work {name}", "--", f"{name}.txt")
    return rel, branch


def _launch(p: Path, task: str, child: str, *, tree: str | None = None, commit: bool = False, scratch=None) -> dict:
    """A launch's records and what it left: its scratch folder (with a copy in it) and, with `tree`, its worktree."""
    made = {"scratch": scratch} if scratch is not None else D.make_scratch(STEM, child)
    if scratch is None:
        (Path(made["scratch"]) / "copy").mkdir()
        (Path(made["scratch"]) / "copy" / "f.txt").write_text("a copy\n", encoding="utf-8")
    _event(p, D.EVENT_LAUNCHED, task_id=task, child_session_id=child, stem=STEM, **made)
    out = {"task": task, "child": child, "scratch": Path(made["scratch"]), "rel": None, "branch": None}
    if tree:
        out["rel"], out["branch"] = _wt(p, tree, commit=commit)
        _event(p, W.EVENT_WORKTREE_NAMED, task_id=task, child_session_id=child, stem=STEM, worktree=out["rel"],
               branch=out["branch"], linked=[])
    return out


def _finish(p: Path, x: dict, outcome: str) -> None:
    _event(p, D.EVENT_FINISHED, task_id=x["task"], child_session_id=x["child"], outcome=outcome,
           ok=outcome == "merged", worktree=x["rel"], branch=x["branch"])
    if outcome != "merged":
        _event(p, D.EVENT_WORKTREE_KEPT, task_id=x["task"], worktree=x["rel"], branch=x["branch"], outcome=outcome,
               reason=outcome)


def _records(p: Path, kind: str) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


def _sweeps(p: Path, **kw) -> list:
    """What a pass runs, in its order: the two tree sweeps, then the folders'."""
    trees = W.sweep(p, **kw) + W.sweep_stale_kept(p, None, "db", **kw)
    return trees + W.sweep_scratch(p, state_of=lambda task_id: S._state_of(None, "db", task_id), going=trees, **kw)


def _after_merge(p: Path) -> list:
    """What a merge runs: no task state is read, only which launch landed."""
    return W.sweep_after_merge(p, None, {"writes": []})


# ------------------------------------------------------------------------------------------ the folder and its name

def test_a_launchs_folder_is_its_own_private_and_named_for_the_task_and_the_launch(home):
    a, b = (Path(D.make_scratch(STEM, c)["scratch"]) for c in ("1c61502e-41b4", "2d72613f-52c5"))
    assert a == home / "SEL-283-1c61502e" and b == home / "SEL-283-2d72613f"
    assert a.is_dir() and a.stat().st_mode & 0o077 == 0 and home.stat().st_mode & 0o077 == 0


def test_a_task_with_no_code_still_gets_a_short_name(home):
    got = Path(D.make_scratch("a stem/with no code and a great many words in it", "1c61502e-41b4")["scratch"])
    assert got.parent == home and len(got.name) <= D.SCRATCH_NAME_CHARS + 9


def test_the_default_home_leaves_a_socket_path_the_room_it_had(monkeypatch):
    """A Unix socket path holds about 104 bytes on macOS, and the folder this replaces, `/var/folders/<..>/T`, takes
    49 of them."""
    monkeypatch.delenv(D.SCRATCH_HOME_ENV)
    monkeypatch.setenv("HOME", "/Users/brock")
    assert len(str(D.scratch_home() / "SEL-283-1c61502e")) <= 49


def test_a_folder_that_cannot_be_made_is_recorded_and_the_launch_goes_on(home):
    home.parent.mkdir(exist_ok=True)
    home.write_text("a file is in the way\n", encoding="utf-8")
    got = D.make_scratch(STEM, "1c61502e-41b4")
    assert got["scratch"] is None and got["scratch_error"]


# ---------------------------------------------------------------------------------------------- folders that go

def test_a_landed_tasks_folder_goes_with_its_worktree(tmp_path):
    p = make_project(tmp_path)
    x = _launch(p, "t-landed", "c-landed", tree="landed", commit=True)
    _finish(p, x, "merged")
    _after_merge(p)
    assert not (p / x["rel"]).exists() and not x["scratch"].exists()
    [rec] = _records(p, D.EVENT_SCRATCH_REMOVED)
    assert rec["scratch"] == str(x["scratch"]) and rec["task_id"] == "t-landed" and rec["child_session_id"] == "c-landed"
    _after_merge(p)
    assert len(_records(p, D.EVENT_SCRATCH_REMOVED)) == 1


@pytest.mark.parametrize("ended", ["completed", "superseded", "withdrawn"])
def test_a_kept_tasks_folder_stays_until_its_task_ends(tmp_path, states, ended):
    p = make_project(tmp_path)
    x = _launch(p, "t-kept", "c-kept", tree="kept", commit=True)
    _finish(p, x, "session_failed")
    for state in ("blocked", "accepted", "in_progress"):
        states["t-kept"] = state
        _sweeps(p)
        assert x["scratch"].is_dir() and (p / x["rel"]).is_dir(), state
    states["t-kept"] = ended
    _sweeps(p)
    assert not x["scratch"].exists() and not (p / x["rel"]).exists()


def test_a_folder_stays_while_its_worktree_does(tmp_path, states):
    """The tree's tests are the folder's: a modified tracked file keeps both."""
    p = make_project(tmp_path)
    x = _launch(p, "t-mod", "c-mod", tree="mod", commit=True)
    _finish(p, x, "merged")
    (p / x["rel"] / "mod.txt").write_text("changed\n", encoding="utf-8")
    states["t-mod"] = "completed"
    _sweeps(p)
    assert (p / x["rel"]).is_dir() and x["scratch"].is_dir()


def test_every_launch_of_an_ended_task_loses_its_folder(tmp_path, states):
    """A redriven task's first launch left its folder; its second landed."""
    p = make_project(tmp_path)
    first = _launch(p, "t-two", "c-one", tree="one")
    _finish(p, first, "session_failed")
    second = _launch(p, "t-two", "c-two", tree="two", commit=True)
    _finish(p, second, "merged")
    states["t-two"] = "completed"
    _sweeps(p)
    assert not first["scratch"].exists() and not second["scratch"].exists()


def test_a_folder_holding_a_read_only_directory_goes(tmp_path):
    p = make_project(tmp_path)
    x = _launch(p, "t-ro", "c-ro", tree="ro")
    (x["scratch"] / "copy").chmod(0o500)
    _finish(p, x, "merged")
    try:
        _after_merge(p)
        assert not x["scratch"].exists()
    finally:
        if x["scratch"].exists():                       # or the test session could not remove its own basetemp
            (x["scratch"] / "copy").chmod(0o700)


# --------------------------------------------------------------------------------------------- folders that stay

def test_a_running_sessions_folder_stays_whatever_its_tasks_state(tmp_path, states):
    p = make_project(tmp_path)
    x = _launch(p, "t-run", "c-run", tree="run")
    states["t-run"] = "withdrawn"
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], start_new_session=True)
    try:
        lease = D.worktree_lease_path(p, D.load_dispatch_config(p), STEM)
        lease.parent.mkdir(parents=True, exist_ok=True)
        lease.write_text(json.dumps({"holder": None, "worktree": x["rel"], "child_session_id": "c-run",
                                     W.SESSION_PGID_FIELD: proc.pid}), encoding="utf-8")
        assert _sweeps(p) == []
        assert x["scratch"].is_dir() and (p / x["rel"]).is_dir()
    finally:
        proc.kill()
        proc.wait()


def test_a_launch_with_no_finish_and_no_tree_keeps_its_folder(tmp_path, states):
    """Nothing says its session ended, so it is not read as ended."""
    p = make_project(tmp_path)
    x = _launch(p, "t-none", "c-none")
    states["t-none"] = "completed"
    assert _sweeps(p) == [] and x["scratch"].is_dir()


def test_a_folder_no_launch_recorded_is_never_touched(tmp_path, states, home):
    p = make_project(tmp_path)
    x = _launch(p, "t-l", "c-l", tree="l")
    _finish(p, x, "merged")
    stranger = home / "SEL-283-deadbeef"
    stranger.mkdir()
    _sweeps(p)
    assert stranger.is_dir() and not x["scratch"].exists()


@pytest.mark.parametrize("case", ["symlink", "outside", "through_dots", "the_home", "nested"])
def test_a_recorded_path_that_is_not_a_plain_folder_of_the_home_is_refused(tmp_path, states, home, capsys, case):
    p = make_project(tmp_path)
    victim = tmp_path / "victim"
    (victim / "sub").mkdir(parents=True)
    (victim / "keep.txt").write_text("mine\n", encoding="utf-8")
    home.mkdir()
    (home / "a" / "b").mkdir(parents=True)
    if case == "symlink":
        (home / "SEL-283-link").symlink_to(victim)
    path = {"symlink": home / "SEL-283-link", "outside": victim, "through_dots": f"{home}/../victim", "the_home": home,
            "nested": home / "a" / "b"}[case]
    x = _launch(p, "t-bad", "c-bad", tree="bad", scratch=str(path))
    _finish(p, x, "merged")
    states["t-bad"] = "completed"
    _sweeps(p)
    assert (victim / "keep.txt").is_file() and (victim / "sub").is_dir() and (home / "a" / "b").is_dir()
    assert not _records(p, D.EVENT_SCRATCH_REMOVED)
    assert "refused" in capsys.readouterr().err


def test_a_link_inside_the_folder_is_removed_and_not_followed(tmp_path):
    p = make_project(tmp_path)
    victim = tmp_path / "victim"
    victim.mkdir()
    (victim / "keep.txt").write_text("mine\n", encoding="utf-8")
    x = _launch(p, "t-in", "c-in", tree="in")
    (x["scratch"] / "link").symlink_to(victim)
    _finish(p, x, "merged")
    _after_merge(p)
    assert not x["scratch"].exists() and (victim / "keep.txt").is_file()


def test_the_dry_run_names_what_would_go_and_removes_nothing(tmp_path, states):
    p = make_project(tmp_path)
    x = _launch(p, "t-dry", "c-dry", tree="dry", commit=True)
    _finish(p, x, "merged")
    y = _launch(p, "t-orphan", "c-orphan", tree="orphan")
    states.update({"t-dry": "completed", "t-orphan": "completed"})
    before = len(read_events(p))
    got = _sweeps(p, dry_run=True)
    assert {r["scratch"] for r in got if r.get("scratch")} == {str(x["scratch"]), str(y["scratch"])}
    assert {r["worktree"] for r in got if not r.get("scratch")} == {x["rel"], y["rel"]}
    assert all(r["dry_run"] for r in got) and len(read_events(p)) == before
    assert x["scratch"].is_dir() and y["scratch"].is_dir() and (p / y["rel"]).is_dir()


# --------------------------------------------------------------------------- a tree whose launch left no finish

@pytest.mark.parametrize("ended", ["completed", "superseded", "withdrawn"])
def test_a_clean_tree_with_no_finish_goes_once_its_task_has_ended(tmp_path, states, ended):
    p = make_project(tmp_path)
    x = _launch(p, "t-orphan", "c-orphan", tree="orphan")
    for state in ("in_progress", "blocked", "accepted", "proposed", None):
        states["t-orphan"] = state
        assert _sweeps(p) == [], state
    states["t-orphan"] = ended
    _sweeps(p)
    assert not (p / x["rel"]).exists() and not x["scratch"].exists()
    [rec] = _records(p, D.EVENT_WORKTREE_REMOVED)
    assert rec["reason"] == "no_finish" and rec["task_state"] == ended


@pytest.mark.parametrize("held, why", [("modified", "modified: README"), ("untracked", "untracked: RESULT.md"),
                                       ("commit", "1 commit(s) beyond main")])
def test_a_tree_with_no_finish_that_holds_something_stays_and_says_so(tmp_path, states, capsys, held, why):
    p = make_project(tmp_path)
    (p / "README").write_text("one\n", encoding="utf-8")
    git(p, "add", "README")
    git(p, "commit", "-q", "-m", "readme", "--", "README")
    x = _launch(p, "t-holds", "c-holds", tree="holds", commit=held == "commit")
    if held != "commit":
        (p / x["rel"] / ("README" if held == "modified" else "RESULT.md")).write_text("two\n", encoding="utf-8")
    states["t-holds"] = "completed"
    assert _sweeps(p) == []
    assert (p / x["rel"]).is_dir() and x["scratch"].is_dir()
    assert why in capsys.readouterr().err


def test_a_tree_with_no_finish_that_a_process_works_in_stays(tmp_path, states, capsys):
    """Its supervisor and its lease are gone, so only the machine can say that the session still runs."""
    p = make_project(tmp_path)
    x = _launch(p, "t-lost", "c-lost", tree="lost")
    states["t-lost"] = "withdrawn"
    ready = tmp_path / "ready"
    proc = subprocess.Popen([sys.executable, "-c", f"open({str(ready)!r}, 'w').close(); import time; time.sleep(120)"],
                            cwd=p / x["rel"], start_new_session=True)
    try:
        deadline = time.monotonic() + 30
        while not ready.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        assert _sweeps(p) == []
        assert (p / x["rel"]).is_dir() and x["scratch"].is_dir()
        assert "a process works in it" in capsys.readouterr().err
    finally:
        proc.kill()
        proc.wait()
    assert [r["worktree"] for r in _sweeps(p) if not r.get("scratch")] == [x["rel"]]


def test_a_tree_with_no_finish_stays_when_the_machine_cannot_be_asked(tmp_path, states, monkeypatch, capsys):
    p = make_project(tmp_path)
    x = _launch(p, "t-ask", "c-ask", tree="ask")
    states["t-ask"] = "completed"
    monkeypatch.setattr(D, "working_directories", lambda: None)
    assert _sweeps(p) == [] and (p / x["rel"]).is_dir()
    assert "cannot be read" in capsys.readouterr().err


def test_this_processs_own_working_directory_is_among_those_read():
    assert os.path.realpath(os.getcwd()) in D.working_directories()


# ------------------------------------------------------------------------------------------------- the launch

@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("dispatch_extra", [{}, {"max_parallel": 2}], ids=["serial", "parallel"])
def test_a_launch_gives_its_session_the_folder_it_recorded(tmp_path, neo4j_driver, clean_test_db, monkeypatch, home,
                                                           dispatch_extra):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    p = make_project(tmp_path, real_probe=True, dispatch_extra=dispatch_extra)
    add_task(p, "t1")
    dumped = tmp_path / "env.json"
    write_stub(p, {"t1": {"complete": True, "dump_env": str(dumped), "dump_env_prefix": "TMPDIR"}})
    register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "t1", "2026-09-15T00:00:01Z")
    out = run_cli(p, dispatch_group, ["once"])
    deadline = time.monotonic() + 90
    while not _records(p, D.EVENT_FINISHED) and time.monotonic() < deadline:
        time.sleep(0.2)
    assert [f["outcome"] for f in _records(p, D.EVENT_FINISHED)] == ["merged"], out.output
    [launched] = _records(p, D.EVENT_LAUNCHED)
    assert Path(launched["scratch"]).parent == home
    assert json.loads(dumped.read_text(encoding="utf-8")) == {"TMPDIR": launched["scratch"]}
    while Path(launched["scratch"]).exists() and time.monotonic() < deadline:
        time.sleep(0.2)
    assert not Path(launched["scratch"]).exists(), "the merge's own sweep removes it"

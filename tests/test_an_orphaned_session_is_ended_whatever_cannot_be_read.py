"""REVIEW-029: a session whose supervisor died is ended also when a helper reading fails, and no stranger is signalled.

F-01 (unbounded_spend): since SEL-364 an unread process table, or a saved list that could not be read or written, left the
orphan running and spending, and its task was ended all the same. F-02 (data_loss): the dead supervisor's own group was
signalled by its bare number, which after a restart may be anyone's. F-03 (unbounded_spend): the process table was read
between a session's start and the lease that names it, and a supervisor that died in between left it to nobody.

Every process here is real and is started by this file (see `test_a_sessions_own_runs_are_named_and_stopped.py`, whose
stand-ins it uses). No Neo4j.
"""
from __future__ import annotations

import json
import os
import signal
import sys
import threading

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import own_processes as OWN
from tests import test_review003_session_pgid as R3
from tests.dispatch_scaffold import make_project
from tests.test_a_sessions_own_runs_are_named_and_stopped import (  # noqa: F401
    PARENT, _alive, _finish, _orphan, _wait, child, runs)


@pytest.fixture
def orphan(runs, child):  # noqa: F811
    """A live session with four children and the lease a dead supervisor left. Its parent here is this test and not
    launchd, so a thread waits for it: a zombie would look alive."""
    proc, body = _orphan(runs, child)
    threading.Thread(target=proc.wait, daemon=True).start()
    return proc, {**body, W.SESSION_STARTED_FIELD: W._process_started(proc.pid)}


#: The mark a supervisor is started with (`own_processes.SUPERVISOR_VAR`).
MARK = "SELDON_SUPERVISOR_OF"


def _unread():
    raise OWN.TableUnread("ps: refused")


# ------------------------------------------------------------------------------------------ F-01: the orphan is ended

def _damaged(path):
    path.parent.mkdir(parents=True)
    path.write_text('{"seen": [', encoding="utf-8")


def _no_folder(path):
    path.parent.parent.mkdir(parents=True, exist_ok=True)
    path.parent.write_text("a file where the folder belongs")


def _cannot_be_written(path):
    path.parent.mkdir(parents=True)
    path.parent.chmod(0o500)


@pytest.mark.parametrize("plant", [_damaged, _no_folder, _cannot_be_written])
def test_an_orphan_is_ended_with_its_children_when_its_saved_list_is_no_use(tmp_path, runs, child, orphan, capsys,  # noqa: F811
                                                                          plant):
    proc, body = orphan
    path = S.own_processes_path(tmp_path / "logs", child)
    plant(path)
    try:
        assert W._terminate_orphaned_session(body, tmp_path / "logs") is True
    finally:
        if path.parent.is_dir():
            path.parent.chmod(0o700)
    assert not _alive(proc.pid) and runs.living() == []
    assert str(path) in capsys.readouterr().err, "a list that is no use is said"


@pytest.mark.parametrize("started", [True, False], ids=["start recorded", "a lease from before SEL-364"])
def test_an_orphan_is_ended_when_the_process_table_cannot_be_read(tmp_path, runs, child, orphan, monkeypatch, capsys,  # noqa: F811
                                                                started):
    proc, body = orphan
    if not started:
        body.pop(W.SESSION_STARTED_FIELD)
    monkeypatch.setattr(OWN, "table", _unread)
    assert W._terminate_orphaned_session(body, tmp_path / "logs") is True
    _wait(lambda: not _alive(proc.pid), "the session to end")
    fin = _finish(make_project(tmp_path / "p"), child)
    assert fin["left_running"] is None and "ps: refused" in fin["left_running_error"], "its runs were not all found"
    assert "ps: refused" in capsys.readouterr().err


def test_a_deaf_orphan_is_killed_when_the_process_table_cannot_be_read(tmp_path, runs, child, monkeypatch):  # noqa: F811
    from tests.test_a_sessions_own_runs_are_named_and_stopped import DEAF
    pid = runs.start("deaf", child, DEAF)
    threading.Thread(target=runs.started[-1].wait, daemon=True).start()
    monkeypatch.setattr(OWN, "table", _unread)
    monkeypatch.setattr(S, "REAP_GRACE_S", 0.5)
    body = {"supervising": True, "child_session_id": child, W.SESSION_PGID_FIELD: pid,
            W.SESSION_STARTED_FIELD: W._process_started(pid)}
    assert W._terminate_orphaned_session(body) is True
    _wait(lambda: not _alive(pid), "the session to end")


def test_with_no_process_table_a_stranger_under_the_sessions_pid_is_not_signalled(tmp_path, runs, child, monkeypatch):  # noqa: F811
    pid = runs.start("stranger", "another-session")
    monkeypatch.setattr(OWN, "table", _unread)
    body = {"supervising": True, "child_session_id": child, W.SESSION_PGID_FIELD: pid}
    assert W._terminate_orphaned_session(body) is False
    assert W._terminate_orphaned_session({**body, W.SESSION_STARTED_FIELD: "Mon Jan 1 00:00:00 2001"}) is False
    assert runs.living() == ["stranger"]


def test_a_look_whose_list_cannot_be_saved_still_names_what_it_saw(tmp_path, runs, child, capsys):  # noqa: F811
    pid = runs.start("run", child)
    path = S.own_processes_path(tmp_path / "logs", child)
    _no_folder(path)
    watch = OWN.Watch(child, path)
    assert [p.pid for p in watch.look()] == [pid] == [p.pid for p in watch.look()]
    assert len(capsys.readouterr().err.splitlines()) <= 2, "said once for the read and once for the write"


def test_a_run_only_the_saved_list_knows_is_ended_with_the_orphan(tmp_path, runs, child, orphan):  # noqa: F811
    """The supervisor saw it under its parent; its own environment names no session (R81's third fact)."""
    proc, body = orphan
    pid = runs.start("hidden", None)
    path = S.own_processes_path(tmp_path / "logs", child)
    watch = OWN.Watch(child, path)
    watch.add(pid)
    assert W._terminate_orphaned_session(body, tmp_path / "logs") is True
    assert not _alive(proc.pid) and runs.living() == [] and not path.exists()


# --------------------------------------------------------------------------------- F-02: the dead supervisor's group

def _supervisor(pgid: int, **more) -> dict:
    return {"supervising": True, "pgid": pgid, **more}


@pytest.mark.parametrize("more", [{"pgid_started": "Mon Jan 1 00:00:00 2001"}, {}],
                         ids=["another start", "a lease that recorded none"])
def test_a_group_that_was_given_a_dead_supervisors_number_is_not_signalled(runs, capsys, more):  # noqa: F811
    pid = runs.start("stranger", None)
    assert W._terminate_orphaned_session(_supervisor(pid, **more)) is False
    assert runs.living() == ["stranger"]
    assert str(pid) in capsys.readouterr().err


def _leaderless(runs, monkeypatch, supervisor_of: str | None) -> tuple:  # noqa: F811
    """A process group whose leader has ended and one of whose members lives: `(the group's number, the member's pid)`."""
    monkeypatch.delenv(MARK, raising=False)
    if supervisor_of:
        monkeypatch.setenv(MARK, supervisor_of)
    leader = runs.start("leader", None, PARENT, str(runs.folder / "gate"))
    gate = runs.pid("gate")
    os.kill(leader, signal.SIGKILL)
    runs.started[-1].wait()
    return leader, gate


@pytest.mark.parametrize("more", [{"pgid_started": "Mon Jan 1 00:00:00 2001"}, {}], ids=["recorded", "none recorded"])
def test_what_a_dead_supervisor_left_in_its_group_is_still_ended(runs, child, monkeypatch, more):  # noqa: F811
    """The control: its leader gone, a member that carries the supervisor's mark shows whose group it is."""
    leader, gate = _leaderless(runs, monkeypatch, child)
    assert W._terminate_orphaned_session(_supervisor(leader, child_session_id=child, **more)) is True
    _wait(lambda: not _alive(gate), "the supervisor's own child to end")


@pytest.mark.parametrize("whose", [None, "another-session"], ids=["the operator's job", "another task's supervisor"])
def test_a_strangers_group_whose_own_leader_has_ended_is_not_signalled(runs, child, monkeypatch, capsys, whose):  # noqa: F811
    """REVIEW-030 F-01: after a restart the number may be a stranger's, and a stranger's leader can end first too (a
    shell pipeline whose first command is done)."""
    leader, _gate = _leaderless(runs, monkeypatch, whose)
    assert W._terminate_orphaned_session(_supervisor(leader, child_session_id=child)) is False
    assert runs.living() == ["gate"]
    assert str(leader) in capsys.readouterr().err


def test_a_leaderless_group_is_left_alone_when_the_process_table_cannot_be_read(runs, child, monkeypatch, capsys):  # noqa: F811
    leader, _gate = _leaderless(runs, monkeypatch, child)
    monkeypatch.setattr(OWN, "table", _unread)
    assert W._terminate_orphaned_session(_supervisor(leader, child_session_id=child)) is False
    assert runs.living() == ["gate"] and "ps: refused" in capsys.readouterr().err


def test_a_supervisor_records_when_it_started():
    assert W._supervising() == {"supervising": True, "pgid": os.getpgrp(),
                                "pgid_started": W._process_started(os.getpgrp())}


# ------------------------------------------------------------------------------- F-03: the session is recorded first

def test_the_session_is_recorded_before_the_process_table_is_read(tmp_path, child, monkeypatch):  # noqa: F811
    order, real = [], OWN.table
    monkeypatch.setattr(OWN, "table", lambda: (order.append("table"), real())[1])
    p = make_project(tmp_path)
    assert S._run([sys.executable, "-c", "pass"], p, p / "s.log", child, on_spawn=lambda proc: order.append("lease")) == 0
    assert order[0] == "lease", order


def test_the_lease_names_the_session_before_its_start_is_read(tmp_path, monkeypatch):
    at_read = []
    lease = lambda: json.loads(next((tmp_path / ".seldon/leases").glob("*.lock")).read_text())  # noqa: E731
    monkeypatch.setattr(W, "_process_started", lambda pid: (at_read.append(lease().get(W.SESSION_PGID_FIELD)), "then")[1])
    R3.test_the_lease_stops_naming_the_session_group_once_the_session_has_exited(tmp_path, monkeypatch)
    assert at_read == [R3._Proc.pid]

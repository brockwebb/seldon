"""SEL-379 (REVIEW-030 F-03 to F-05): what a finish could not read is recorded as not read, and never as empty.

F-03: an orphan's stop whose process table was lost midway said that it had signalled nothing. F-04: a start record that
lacks the fields it is read by passed for a session that loaded only what was declared (AD-034-R82). F-05: a list its
supervisor could not write was taken for an empty one, or an old one for a current one (AD-034-R81).

Every process here is real and is started by this file. No Neo4j.
"""
from __future__ import annotations

import json
import threading

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import own_processes as OWN
from tests.dispatch_scaffold import make_project
from tests.test_a_session_loads_a_declared_list_of_plugins import HEAD, _config
from tests.test_a_session_loads_a_declared_list_of_plugins import _finish as _loads_finish
from tests.test_a_sessions_own_runs_are_named_and_stopped import _alive, _finish, _orphan, _wait, child, runs  # noqa: F401


@pytest.fixture
def orphan(runs, child):  # noqa: F811
    proc, body = _orphan(runs, child)
    threading.Thread(target=proc.wait, daemon=True).start()
    return proc, {**body, W.SESSION_STARTED_FIELD: W._process_started(proc.pid)}


def test_a_stop_whose_process_table_is_lost_midway_still_says_it_signalled(tmp_path, runs, child, orphan, monkeypatch):  # noqa: F811
    """F-03."""
    proc, body = orphan
    real = OWN.table

    def table():
        if not _alive(proc.pid):
            raise OWN.TableUnread("ps: refused")
        return real()
    monkeypatch.setattr(OWN, "table", table)
    assert W._terminate_orphaned_session(body, tmp_path / "logs") is True
    assert not _alive(proc.pid)


@pytest.mark.parametrize("init", [
    {"mcp_servers": []},
    {"plugins": [], "mcp_servers": [{"name": "claude.ai Gmail", "status": "connected"}]},
    {"plugins": []},
], ids=["no plugins field", "a server without its source", "no servers field"])
def test_a_start_record_without_the_fields_it_is_read_by_is_not_a_clean_session(tmp_path, init):
    """F-04."""
    log = HEAD + json.dumps({"type": "system", "subtype": "init", **init}) + "\n"
    p = _loads_finish(tmp_path, _config(tmp_path, session_plugins=[], session_account_servers=False), log)
    assert p["session_loads"] is None and p["session_loads_error"]


def test_a_list_the_supervisor_could_not_write_is_said_on_the_orphans_finish(tmp_path, runs, child, orphan):  # noqa: F811
    """F-05: what the supervisor saw is lost with it, so the finish may not read as if nothing was missed."""
    _proc, body = orphan
    path = S.own_processes_path(tmp_path / "logs", child)
    path.parent.mkdir(parents=True)
    path.parent.chmod(0o500)
    try:
        OWN.Watch(child, path).look()                     # the supervisor's look: it sees the session and cannot save it
        assert W._terminate_orphaned_session(body, tmp_path / "logs") is True
    finally:
        path.parent.chmod(0o700)
    assert _finish(make_project(tmp_path / "p"), child).get("left_running_error")


# ------------------------------------------------------------------------------------------------ F-04: what is asked for

#: The start record of CLI 2.1.358 (`logs/dispatch/`, 2026-12-30), cut to what is read here, with made-up names.
REAL = {"type": "system", "subtype": "init", "claude_code_version": "2.1.358", "plugins": [
    {"name": "one", "path": "/p/one", "source": "one@synced"},
    {"name": "two", "path": "/p/two", "source": "two@market", "version": "1.0.0"}],
    "mcp_servers": [{"name": "plugin:two:two", "status": "connected", "source": "plugin"},
                    {"name": "mine", "status": "connected", "source": "user"},
                    {"name": "claude.ai Some Service", "status": "needs-auth", "source": "claudeai"}]}
BOTH = {"session_plugins": ["one@synced", "two@market"], "session_account_servers": False}


def _loads(tmp_path, declared: dict, init: dict) -> dict:
    return _loads_finish(tmp_path, _config(tmp_path, **declared), HEAD + json.dumps(init) + "\n")


def test_a_real_start_record_is_read(tmp_path):
    p = _loads(tmp_path, BOTH, REAL)
    assert p["session_loads"] == {"plugins_undeclared": [], "plugins_missing": [],
                                  "account_servers_undeclared": ["claude.ai Some Service"]}
    assert "session_loads_error" not in p and p["outcome"] == "done"


@pytest.mark.parametrize("field, init", [
    ("plugins", {**REAL, "plugins": None}),
    ("mcp_servers", {k: v for k, v in REAL.items() if k != "mcp_servers"}),
    ("mcp_servers[].source", {**REAL, "mcp_servers": [{"name": "mine", "status": "connected"}]}),
    ("plugins[].source", {**REAL, "plugins": [{"name": "one", "path": "/p/one"}]}),
])
def test_the_error_names_the_field_that_is_absent_and_the_outcome_stands(tmp_path, field, init):
    p = _loads(tmp_path, BOTH, init)
    assert p["session_loads"] is None and f"`{field}`" in p["session_loads_error"] and p["outcome"] == "done"


@pytest.mark.parametrize("declared, absent", [({"session_plugins": ["one@synced", "two@market"]}, "mcp_servers"),
                                              ({"session_account_servers": False}, "plugins")])
def test_a_field_the_declaration_does_not_need_is_not_asked_for(tmp_path, declared, absent):
    p = _loads(tmp_path, declared, {k: v for k, v in REAL.items() if k != absent})
    assert p["session_loads"] and "session_loads_error" not in p


# ------------------------------------------------------------------------------------------- F-05: no list, or an old one

@pytest.fixture
def lone(runs, child):  # noqa: F811
    """A live session that started nothing, and the lease a dead supervisor left."""
    pid = runs.start("session", child)
    threading.Thread(target=runs.started[-1].wait, daemon=True).start()
    return pid, {"supervising": True, "child_session_id": child, W.SESSION_PGID_FIELD: pid,
                 W.SESSION_STARTED_FIELD: W._process_started(pid)}


def test_a_session_that_started_nothing_is_not_a_reading_that_failed(tmp_path, child, lone):  # noqa: F811
    pid, body = lone
    OWN.Watch(child, S.own_processes_path(tmp_path / "logs", child)).add(pid)
    assert W._terminate_orphaned_session(body, tmp_path / "logs") is True
    fin = _finish(make_project(tmp_path / "p"), child)
    assert fin["left_running"] == [] and "left_running_error" not in fin


def test_a_look_that_finds_nothing_is_kept_as_an_empty_list(tmp_path, runs, child, lone):  # noqa: F811
    """The session was over before the first look: nothing was seen, and that was read."""
    pid, body = lone
    runs.end()
    path = S.own_processes_path(tmp_path / "logs", child)
    OWN.Watch(child, path).add(pid)
    assert json.loads(path.read_text())["seen"] == []
    assert W._terminate_orphaned_session(body, tmp_path / "logs") is False
    fin = _finish(make_project(tmp_path / "p"), child)
    assert fin["left_running"] == [] and "left_running_error" not in fin


def test_a_supervisor_that_started_no_session_owes_no_list(tmp_path, child):  # noqa: F811
    assert W._terminate_orphaned_session({"supervising": True, "child_session_id": child}, tmp_path / "logs") is False
    assert "left_running_error" not in _finish(make_project(tmp_path / "p"), child)


def test_a_list_that_could_not_be_brought_up_to_date_is_not_taken_as_current(tmp_path, runs, child, lone):  # noqa: F811
    pid, body = lone
    path = S.own_processes_path(tmp_path / "logs", child)
    supervisor = OWN.Watch(child, path)
    supervisor.add(pid)
    runs.start("later", child)
    path.parent.chmod(0o500)
    try:
        supervisor.look()
        assert W._terminate_orphaned_session(body, tmp_path / "logs") is True
    finally:
        path.parent.chmod(0o700)
    assert str(path) in _finish(make_project(tmp_path / "p"), child)["left_running_error"]


def test_a_list_that_can_be_written_again_is_current_again(tmp_path, runs, child, lone):  # noqa: F811
    """Also when the session is back to what was last written: the list was emptied since."""
    pid, _body = lone
    path = S.own_processes_path(tmp_path / "logs", child)
    supervisor = OWN.Watch(child, path)
    supervisor.add(pid)
    later = runs.start("later", child)
    path.parent.chmod(0o500)
    try:
        assert len(supervisor.look()) == 2
    finally:
        path.parent.chmod(0o700)
    runs.started[-1].kill()
    runs.started[-1].wait()
    _wait(lambda: not _alive(later), "the later run to end")
    supervisor.look()
    again = OWN.Watch(child, path)
    assert again.unread is None and [k[0] for k in again.known] == [pid]


def test_a_list_that_can_be_neither_written_nor_emptied_is_said_once(tmp_path, runs, child, lone, capsys):  # noqa: F811
    path = S.own_processes_path(tmp_path / "logs", child)
    path.mkdir(parents=True)                                    # stands for a file system that takes no change at all
    watch = OWN.Watch(child, path)
    capsys.readouterr()
    assert [p.pid for p in watch.look()] == [lone[0]] == [p.pid for p in watch.look()]
    said = capsys.readouterr().err.splitlines()
    assert len(said) == 2 and "out of date" in said[1], said


@pytest.mark.parametrize("damaged", [True, False], ids=["a damaged list", "a sound list"])
def test_a_second_look_by_the_same_pass_says_what_the_first_one_said(tmp_path, child, lone, damaged):  # noqa: F811
    """`_end_dead_holder` is made twice for work that can be landed, and the first call removes the list."""
    pid, body = lone
    path = S.own_processes_path(tmp_path / "logs", child)
    OWN.Watch(child, path).add(pid)
    if damaged:
        path.write_text('{"seen": [', encoding="utf-8")
    assert W._terminate_orphaned_session(body, tmp_path / "logs") is True
    assert W._terminate_orphaned_session(body, tmp_path / "logs") is False
    assert ("left_running_error" in _finish(make_project(tmp_path / "p"), child)) is damaged

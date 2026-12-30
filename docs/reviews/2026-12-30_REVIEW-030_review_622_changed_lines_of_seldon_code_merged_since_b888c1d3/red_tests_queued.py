"""REVIEW-030, the tests that show F-03 to F-05, red on this code. The follow-up task moves them into tests/ and fixes them.

Run: python -m dotenv -f .env run -- python -m pytest -p tests.conftest -q <this file>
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
from tests.test_a_sessions_own_runs_are_named_and_stopped import _alive, _finish, _orphan, child, runs  # noqa: F401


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

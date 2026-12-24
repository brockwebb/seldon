"""SEL-287 Part A (answers factory filing 0a2d2765): whoever files an addendum is told whether a session will read it.

A session reads its task's addenda once, before it starts. `seldon cc file` and `seldon_cc_file` accepted an addendum
filed later and said it is "read beside its task at launch", whether or not a launch was still to come: 17 of the 20
late addenda factory FAC-546 found were instructions nobody received, and no filer was told. The addendum is still
filed in every case here (some late ones are right: they are written for a stopped task's next launch); only the reply
changes. The fact is the task's state in the graph and its launch record, never the clock.
"""
from __future__ import annotations

import pytest

from seldon.core import dispatch as D
from seldon.core import filing as F
from seldon.core.events import append_event, make_event
from tests.dispatch_scaffold import NEO4J_DB, add_task, git, make_project, register, run_cli
from tests.test_sel008_cross_project_waits_and_block_reason import domain_config  # noqa: F401  (fixture)

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

BASE = "2026-12-23_SEL-900_base_task"
NAME = f"{BASE}_ADDENDUM_01_a_correction.md"
ADDENDUM = "# SEL-900 ADDENDUM 01: a correction\n\n**Date:** 2026-12-23.\n\nStep 3 reads the other file.\n"
#: The reply of `seldon_cc_file` before SEL-287, true for a task whose launch is still to come.
TODAY = "registers nothing: an addendum is its task's, read beside it at launch (AD-038-R26)"


@pytest.fixture
def proj(tmp_path, monkeypatch):
    for var in (*D.API_KEY_VARS, "SELDON_SESSION_ID"):
        monkeypatch.setenv(var, "x")
        monkeypatch.delenv(var)
    return make_project(tmp_path)


@pytest.fixture
def base(proj, neo4j_driver, domain_config):  # noqa: F811
    add_task(proj, BASE)
    tid = register(proj, neo4j_driver, domain_config, BASE, "2026-12-23T00:00:00Z")

    def put(state: str, *events: tuple) -> str:
        with neo4j_driver.session(database=NEO4J_DB) as s:
            s.run("MATCH (t:ResearchTask {artifact_id: $i}) SET t.state = $s", i=tid, s=state)
        for kind, payload in events:
            append_event(proj, make_event(kind, "dispatcher", "accepted", {"task_id": tid, **payload}))
        return tid
    return put


def _launch(child="c-1", **kw) -> tuple:
    return D.EVENT_LAUNCHED, {"child_session_id": child, "criteria": {"c3": {"addenda": []}}, **kw}


def _finish(outcome: str, child="c-1", **kw) -> tuple:
    return D.EVENT_FINISHED, {"child_session_id": child, "outcome": outcome, "ok": outcome == "merged", **kw}


def _mcp(p) -> str:
    from seldon import mcp_server as M
    tool = getattr(M.seldon_cc_file, "__wrapped__", M.seldon_cc_file)
    return tool(ADDENDUM, project_dir=str(p), filename=NAME)


def _cli(p, tmp_path) -> str:
    from seldon.commands.cc import cc_group
    draft = tmp_path / "draft.md"
    draft.write_text(ADDENDUM, encoding="utf-8")
    out = run_cli(p, cc_group, ["file", "--content-file", str(draft), "--name", NAME])
    assert out.exit_code == 0, out.output
    return out.output


def _filed(p) -> None:
    assert (p / "cc_tasks" / NAME).is_file()
    assert git(p, "status", "--porcelain", "--", "cc_tasks").stdout == "", "written and committed"


def _said_by_both(p, tmp_path) -> str:
    """The notice, after checking that the MCP tool and the CLI print the same one, and that both filed."""
    reply = _mcp(p)
    _filed(p)
    git(p, "rm", "-q", "--", f"cc_tasks/{NAME}")
    git(p, "commit", "-q", "-m", "take it back, to file it again", "--", f"cc_tasks/{NAME}")
    output = _cli(p, tmp_path)
    _filed(p)
    assert reply.startswith("Filed addendum:") and "filed addendum:" in output
    assert "read beside it at launch" not in reply, reply
    notice = reply.splitlines()[-1].strip()
    assert notice in output, f"the CLI says something else:\n{output}\n--- the MCP tool ---\n{reply}"
    return notice


@pytest.mark.parametrize("state", ["proposed", "accepted"])
def test_a_task_whose_launch_is_to_come_gets_todays_reply(proj, base, tmp_path, state):
    base(state)
    assert _mcp(proj).splitlines()[-1].strip() == TODAY
    _filed(proj)


def test_a_redriven_task_is_waiting_for_a_launch_too(proj, base):
    base("accepted", _launch(), _finish("session_failed"))
    assert _mcp(proj).splitlines()[-1].strip() == TODAY


def test_a_running_task_says_this_session_is_not_due_to_read_it(proj, base, tmp_path):
    base("in_progress", _launch())
    said = _said_by_both(proj, tmp_path)
    assert "not due to read" in said and "relaunch" in said and "new task" in said, said


def test_a_task_claimed_by_hand_is_running_too(proj, base, tmp_path):
    base("in_progress")
    assert "not due to read" in _said_by_both(proj, tmp_path)


@pytest.mark.parametrize("state", ["completed", "verified", "superseded", "withdrawn", "rejected"])
def test_an_ended_task_says_no_session_is_due_and_a_new_task_is_the_way(proj, base, tmp_path, state):
    base(state, _launch(), _finish("merged"))
    said = _said_by_both(proj, tmp_path)
    assert "no session is due to read" in said and "new task" in said and state in said, said
    assert "relaunch" not in said and "next launch" not in said, said


def test_a_merged_task_blocked_on_its_return_is_finished(proj, base, tmp_path):
    """`return_unfiled` is a merge whose completion waits; its remedy is `cc return`, not a launch."""
    base("blocked", _launch(), _finish("return_unfiled"))
    said = _said_by_both(proj, tmp_path)
    assert "no session is due to read" in said and "new task" in said, said


@pytest.mark.parametrize("events", [
    (), (_launch(), _finish("session_failed")), (_launch(), _finish("merge_blocked", branch="worktree-kept")),
    (_launch(), _finish("interrupted", branch="worktree-kept")), (_launch(), _finish("parts_not_in_merge")),
], ids=["blocked_before_launch", "failed", "merge_blocked", "interrupted", "parts_not_in_merge"])
def test_a_stopped_task_says_the_next_launch_reads_it_if_there_is_one(proj, base, tmp_path, events):
    base("blocked", *events)
    said = _said_by_both(proj, tmp_path)
    assert "next launch" in said and "if there is one" in said, said


def test_an_unreadable_launch_record_is_said_and_promises_nothing(proj, base, tmp_path, monkeypatch):
    base("proposed")

    def broken(_path):
        raise OSError("the store is not there")
    monkeypatch.setattr("seldon.core.events.read_events", broken)
    said = _said_by_both(proj, tmp_path)
    assert "could not be read" in said and "the store is not there" in said and "not known" in said, said


def test_a_sessions_own_addendum_is_said_to_be_its_own(proj, base, tmp_path, monkeypatch):
    """The author has read it, so "this session is not due to read it" would be false; that nobody else will is not."""
    base("in_progress", _launch("c-own"))
    monkeypatch.setenv("SELDON_SESSION_ID", "c-own")
    said = _said_by_both(proj, tmp_path)
    assert "this session" in said and "no other session" in said and "RESULT" in said, said
    assert "not due to read" not in said
    body = git(proj, "log", "-1", "--format=%B", "--", f"cc_tasks/{NAME}").stdout
    assert f"{F.FILED_BY_SESSION}: c-own" in body, "the finish reads who filed it from the commit"


def test_another_sessions_addendum_on_a_running_task_is_an_ordinary_late_one(proj, base, tmp_path, monkeypatch):
    base("in_progress", _launch("c-1"))
    monkeypatch.setenv("SELDON_SESSION_ID", "c-coordinator")
    assert "not due to read" in _said_by_both(proj, tmp_path)
